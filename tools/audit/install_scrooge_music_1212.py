"""Verify the tested MMC5 candidate, replace the single Downloads ROM, and replay it."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys
import run_scrooge_fast_native_1212 as Test

C,B,H,PIN=Test.C,Test.B,Test.H,Test.PIN
OUT=C.ROOT/'build/scrooge-delivery-1212/receipt.json'
PROOFS=('dw','space','core','host','shared','menu','opening-base','opening','playlist','rooms',
        'ff-base','pool','core-fast','fast-shared','fast-menu','irq','native')


def qualify(raw,image):
    assert H(raw)==C.PARENT and H(image)==PIN and C.inverse(image)==raw
    assert len(raw)==len(image)==2097168 and raw[:16]==image[:16]
    hashes={}
    for name in PROOFS:
        path=C.ROOT/f'docs/qa/scrooge-{name}-1212.json'
        q=json.loads(path.read_bytes())
        assert q['passed'],name
        if name in ('pool','core-fast','fast-shared','fast-menu','irq','native'):
            assert q['parent_SHA256']==C.PARENT and q['candidate_SHA256']==PIN,name
        if name=='core-fast':
            assert q['source_play_calls']==56120 and q['all_native_dirty_last_enable_shadows_checked']
        if name=='fast-shared':
            assert len(q['rows'])==13 and sum(r['NMI_pairs']for r in q['rows'])==520
        if name=='fast-menu':assert q['public_API_source_matches_first_trial']
        for k,v in q.get('bindings',{}).items():
            if 'scrooge' in k and k.endswith('.py'):
                p=C.ROOT/k if '/'in k or '\\'in k else C.ROOT/'tools/audit'/k
                assert H(p.read_bytes())==v,k
        hashes[name]=H(path.read_bytes())
    assert q['openings']['ROM_SHA256']==PIN and q['openings']['passed']
    for group,key,count in (('rooms','cases',5),('browser','rows',42),('menu','rows',7),('FF_rooms','cases',20)):
        row=q[group]
        assert row['passed']and len(row[key])==count and row['ROM_SHA256']==PIN
    assert q['FF_rooms']['identical_pitch_sequences']==20 and q['menu']['distinct_pitch_signatures']==5
    assert q['openings']['cases'][C.NAME]['lag']==4
    return q,hashes


def replay_others(image,addresses):
    previous=Test.Previous
    with patch.object(previous,'PIN',PIN):
        # Observe JPiReturn in the assembled host. Replay the unchanged
        # music data from Pit.Core, independently of the host symbols.
        fixture=SimpleNamespace(program=C.program,Core=previous.Pit.C.Core)
        with patch.object(previous.Pit,'C',fixture):
            pit=previous.playlist(image,True)
        pit['return_PC']=addresses['current']
        reference=json.loads((C.ROOT/'docs/qa/pit-delivery-1212.json').read_bytes())['pit']
        for a,b in zip(reference['rows'],pit['rows'],strict=True):
            for k in ('hero','index','name','area','pitch_SHA256','ticks','APU_writes','pixel_hash'):
                assert a[k]==b[k],(k,a[k],b[k])
        with patch.object(previous,'C',C):
            classes,ships=previous.old_playlists(image,OUT)
    for i in range(7):
        choices=classes['rows'][i::7]
        assert len({v['title'] for v in choices})==len({v['first260_pitch_SHA256'] for v in choices})==4
    for i in range(4):
        assert len({v['title'] for v in classes['rows'][7*i:7*i+7]})==7
    return pit,classes,ships


def main():
    assert sys.argv[1:]==['--install']
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    before=B.check(B.ROM)
    idle=script.read_bytes()
    assert not before['matching_patch_files']and idle.startswith(b'-- Shared Mesen queue idle.')
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    image=C.compose(raw)
    trial,hashes=qualify(raw,image)
    old=Test.Previous.Pit.C.program()['symbols']
    now=C.program()['symbols']
    assert all(old[k]==now[k]for k in ('PiCold','PiTick','PiWrite','JMode','JParam'))
    addresses=dict(previous=old['JPiReturn'],current=now['JPiReturn'])
    print('Pit observer',addresses,flush=True)
    print('QUALIFIED',PIN,flush=True)
    q=dict(passed=False,installed=False,pre_guard=before,proof_SHA256=hashes,parent_SHA256=C.PARENT,candidate_SHA256=PIN,
           installer_SHA256=H(Path(__file__).read_bytes()),Pit_return_PC=addresses,captures=0,backups=0,releases=0,
           scope='Downloads 1-1 openings and controller-only Audio Test. Private non-ground room starts used redirected area indices.')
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
        assert not q['post_guard']['matching_patch_files']and target.read_bytes()==B.ROM.read_bytes()==image
        print('DOWNLOADS_BYTES_MATCH',PIN,flush=True)
        q['openings']=Test.Opening.run(image,'downloads',OUT)
        Test.compare(trial['openings'],q['openings'],True)
        q['scrooge']=Test.playlist(image,True)
        assert q['scrooge']['rows']==trial['menu']['rows']
        save()
        q['pit'],q['FF'],q['parodius']=replay_others(image,addresses)
        q['final_guard']=B.check(B.ROM)
        assert not q['final_guard']['matching_patch_files']and target.read_bytes()==B.ROM.read_bytes()==image
        assert set(B.SHARED.iterdir())=={target,script}and script.read_bytes()==idle
        q.update(passed=True,installed=True,paired_openings=14,Scrooge_selections=7,FF_selections=28,
                 Pit_selections=10,Parodius_selections=15,all_selections=60)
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
