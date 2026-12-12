"""Deliver the verified WWF selector and check the installed music with Mesen."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys
import run_wwf_continuous_1212 as Test
import install_scrooge_music_1212 as Prev

C,B,H,PIN=Test.C,Test.B,Test.H,Test.PIN
OUT=C.ROOT/'build/wwf-delivery-1212/receipt.json'
DOC=C.ROOT/'docs/qa'
PROOFS=('packet','retire','rooms','select','table-slot','track','music-fx','music-irq','continuous')


def qualify(raw,image):
    assert H(raw)==C.PARENT==Prev.PIN and H(image)==PIN and C.inverse(image)==raw
    assert len(image)==len(raw)==2097168 and raw[:16]==image[:16]
    hashes={}
    for name in PROOFS:
        path=DOC/f'wwf-{name}-1212.json'
        q=json.loads(path.read_bytes())
        assert q['passed'],name
        hashes[name]=H(path.read_bytes())
        for k,v in q.get('bindings',{}).items():
            if 'wwf' in k and '1212' in k and k.endswith('.py'):
                f=C.ROOT/k if '/' in k or '\\' in k else C.ROOT/'tools/audit'/k
                assert H(f.read_bytes())==v,k
        if name=='retire':
            assert q['input_SHA256']==C.PARENT and q['retirement_granted'] and q['scratch0_raw_latch_granted']
            continue
        assert q['parent_SHA256']==C.PARENT,name
        if name=='packet':
            assert q['actual_music_candidate_SHA256']==C.OLD
        elif name=='rooms':
            assert q['ROM_SHA256']==C.OLD and len(q['cases'])==30
        elif name=='continuous':
            assert q['ROM_SHA256']==PIN and len(q['cases'])==30 and q['measured_Main']==2880
            assert q['all_expected_requests'] and q['all_six_ground_tracks_continuous'] and q['ground_audio_unchanged']
        else:
            assert q['candidate_SHA256']==PIN
            if name=='select':
                assert q['cases']==26112 and q['identity_and_stack_preserved'] and q['all_other_bytes_unchanged']
            if name=='table-slot':
                assert q['stream_graph_states']==4675 and not q['data_and_directory_reads_into_slot']
            if name=='track':
                assert q['natural_updater_frames']==14400 and q['forced_actor_area_restarts']==30
                assert q['queue_mask_fixtures']==1536 and q['same_song_requests_preserve_source_phase']
            if name=='music-fx':
                assert q['attempts']==1170 and q['ordered_intents']==18628
            if name=='music-irq':
                assert len(q['rows'])==6 and {r['name']for r in q['rows']}==set(C.NAMES)
                assert all(r['passed'] and r['identity_unchanged'] for r in q['rows'])
    for i,name in enumerate(C.NAMES):
        rows=q['cases'][i::6]
        assert all(r['name']==name and r['result']['passed'] for r in rows)
        assert tuple(r['area']for r in rows)==tuple(C.ROLES)
        assert tuple(r['theme']for r in rows)==C.TRACKS[i]
        assert len({r['pitch_SHA256']for r in rows})==5
    hashes.update(check_roster())
    return q,hashes


def check_roster():
    # A queued request alone cannot change the room flags used by Rogue Dawn.
    # The remaining ambiguous short samples have delayed first notes.
    reports={}
    hashes={}
    for name in ('area-music','area-starts','rogue-area'):
        payload=(DOC/f'{name}-1212.json').read_bytes()
        hashes[name]=H(payload)
        r=reports[name]=json.loads(payload)
        assert r['passed'] and r['ROM_SHA256']==PIN
    short,long,rooms=(reports[n] for n in ('area-music','area-starts','rogue-area'))
    assert short['requests']==505 and len(short['rows'])==101 and short['complete']
    assert set(short['flagged_now'])==long['rows'].keys()
    assert long['remaining_flags']==['ROGUE DAWN'] and long['frames']==180
    for name,entry in short['rows'].items():
        if name=='ROGUE DAWN':
            samples=rooms['cases']
            assert [v['theme']for v in samples]==[[1],[4],[2],[5],[0]]
            assert len({v['pitch_SHA256'] for v in samples if v['notes']})==5
        else:
            samples=long['rows'][name]['rows'] if name in long['rows'] else entry['results']
            assert len({v['pitch']for v in samples if v.get('tones',v['writes'])})==5,name
    return hashes


def replay(image,out):
    # Only the WWF image in CHR changed. Other hosts keep their old observer
    # addresses. The FF verifier also reconstructs the new full image.
    prev=json.loads((DOC/'scrooge-delivery-1212.json').read_bytes())
    assert prev['passed'] and prev['candidate_SHA256']==C.PARENT
    proxy=SimpleNamespace(ROOT=C.ROOT,Area=Prev.C.Area,program=Prev.C.program,__file__=C.__file__,
                          compose=C.compose,parent=C.parent)
    address=proxy.program()['symbols']['JPiReturn']
    assert address==prev['Pit_return_PC']['current']
    result={'scrooge':Prev.Test.playlist(image,True)}
    with patch.multiple(Prev,C=proxy,PIN=PIN,OUT=out):
        result['pit'],result['FF'],result['parodius']=Prev.replay_others(image,dict(current=address))
    for key,count in (('scrooge',7),('pit',10),('FF',28),('parodius',15)):
        a=result[key]
        assert a['passed'] and a['ROM_SHA256']==PIN and len(a['rows'])==count,key
        for r,s in zip(a['rows'],prev[key]['rows'],strict=True):
            for k in ('hero','name','area','index','ticks','APU_writes','pixel_hash',
                      'first260_pitch_SHA256' if key=='FF' else 'pitch_SHA256'):
                assert r[k]==s[k],(key,k,r[k],s[k])
    return result


def class_rooms(out):
    verify=Prev.Test.FF
    with patch.multiple(verify.FF,Sky=SimpleNamespace(PARENT=PIN),OUT=out):
        verify.FF.main()
    q=json.loads(out.read_bytes())
    control=json.loads((DOC/'scrooge-native-1212.json').read_bytes())['FF_rooms']
    assert q['ROM_SHA256']==PIN and control['ROM_SHA256']==C.PARENT
    verify.compare(q,control)
    q['identical_pitch_sequences']=20
    return q


def main():
    assert sys.argv[1:]==['--install'] and __debug__
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    before=B.check(B.ROM)
    idle=script.read_bytes()
    assert not before['matching_patch_files'] and idle.startswith(b'-- Shared Mesen queue idle.')
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    image=C.compose(raw)
    trial,hashes=qualify(raw,image)
    print('QUALIFIED',PIN,flush=True)
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,pre_guard=before,
           installer_SHA256=H(Path(__file__).read_bytes()),proof_SHA256=hashes,backups=0,releases=0,captures=0,
           scope='Downloads six WWF and four FF 1-1 openings and 60 controller-only Audio Test selections. Private other rooms used direct starts.')
    if OUT.exists():
        old=json.loads(OUT.read_bytes())
        assert not old['installed'] and old['candidate_SHA256']==PIN
        q['previous_failure']=old['failure']
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==before and script.read_bytes()==idle
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(B.ROM)
        assert not q['post_guard']['matching_patch_files'] and target.read_bytes()==B.ROM.read_bytes()==image
        print('DOWNLOADS_BYTES_MATCH',PIN,flush=True)
        q['openings']=Test.run(image,OUT,installed=True)
        openings=q['openings']
        assert openings['passed'] and openings['mode']=='downloads' and len(openings['cases'])==6
        for x,y in zip(openings['cases'],trial['cases'][:6],strict=True):
            assert x['result']['passed'] and x['result']['ROM_SHA256']==PIN
            assert {k:v for k,v in x.items()if k!='result'}=={k:v for k,v in y.items()if k!='result'},x['name']
        save()
        q.update(replay(image,OUT))
        save()
        q['FF_rooms']=class_rooms(OUT)
        q['final_guard']=B.check(B.ROM)
        assert not q['final_guard']['matching_patch_files'] and target.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes()==idle and set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True,paired_openings=6,all_selections=60)
    except BaseException as e:
        q['failure']=repr(e)[:700]
        B.ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==before
        raise
    finally:
        save()
        print('DELIVERY',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
