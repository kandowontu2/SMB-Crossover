"""Root native boot, respawn, WWF and sound-menu controls for the joined child."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json,os
import compose_lives_music_candidate_1225 as J
import capture_lives_native_1214 as C
import qualify_visible_splash_native_1214 as Boot
import audit_lives_respawn_native_1215 as Death
import probe_card_music_bpl_wwf_native_1225 as WWF
import audit_bgm_navigation_native_1214 as Navigation

H=lambda b:sha256(b).hexdigest()
CHILD='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'


def execution(r):
    return {k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')}


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==J.PIN
    image=J.compose(raw);assert H(image)==CHILD and J.inverse(image)==raw
    prior=json.loads((J.B.ROOT/'build/card-music-bpl-wwf-native-1225/receipt.json').read_bytes())
    assert prior['diagnostic_completed']and prior['source_SHA256']==H(Path(WWF.__file__).read_bytes())
    target=C.T.B.SHARED/'candidate.nes';controller=C.T.B.SHARED/'controller.lua';idle=controller.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    roster=C.T.Q.R.PREV.roster(raw);path=a.output/'receipt.json'
    initial=J.B.ROOT/'docs/qa/lives-music-followup-initial-1225.json';assert initial.exists()
    old=json.loads(path.read_bytes())if path.exists()else dict(rows=[])
    def make_script(group,payload,kind):
        return(Boot.controller(payload)if group=='boot'else Death.controller(payload)if group=='three_lives'
            else WWF.script(payload,roster['HULK HOGAN'],kind=='joined')if group=='WWF'else Navigation.controller(payload,True,False))
    kept=[]
    for r in old['rows']:
        if not r['execution']['passed']:continue
        payload=raw if r['kind']=='AEC2'else image
        text=make_script(r['group'],payload,r['kind'])
        assert H(text.replace('\n',os.linesep).encode('utf-8'))==r['execution']['script_SHA256'],'Regenerated native controller differs'
        kept.append(r)
    setup_failures=list(old.get('setup_failures',[]))
    if old.get('failure')=="AttributeError(\"'function' object has no attribute 'write_text'\")":
        setup_failures.append(dict(source_SHA256=old['source_SHA256'],error=old['failure'],
            scope='New script factory shadowed controller Path. Stopped before sound-menu emulator launch; six earlier groups remain exact and shared script stayed idle. Factory renamed.'))
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=CHILD,rows=kept,setup_failures=setup_failures,
        previous_attempt=dict(path=initial.relative_to(J.B.ROOT).as_posix(),SHA256=H(initial.read_bytes()),
            scope='Boot,three-lives,WWF completed; legacy37soundfixturefailedonAEC2beforecandidate. Passed groups reused only after exact regeneration of every actual controller SHA.'),
        dependencies={Path(x.__file__).name:H(Path(x.__file__).read_bytes())for x in(J,C,Boot,Death,WWF,Navigation)},
        scope='Private joined native control groups only. Four maximum in-memory screenshots per run; no image/video files, installation or complete no-lag claim.')
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save()
    try:
        for group in('boot','three_lives','WWF','sound_menu'):
            pair=[]
            for kind,payload in(('AEC2',raw),('joined',image)):
                found=[r for r in q['rows']if(r['group'],r['kind'])==(group,kind)]
                assert len(found)<=1
                if found:pair.append(found[0]);continue
                if group=='sound_menu'and a.sound_kind not in('both',kind):continue
                text=make_script(group,payload,kind)
                target.write_bytes(payload);controller.write_text(text,encoding='utf-8')
                r=C.T.B.Native.run(controller,target,a.output/'capture',H(payload),240,long_no_capture=group in('three_lives','sound_menu'))
                row=dict(group=group,kind=kind,receipt=r['receipt'],execution=execution(r),
                    image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']])
                q['rows'].append(row);pair.append(row);save();assert r['passed'],r['receipt'].get('reason')
                if group=='boot':
                    b=r['receipt']['boot'];assert b['first_visible']==5 and b['first_title_flag']==427
                    assert len(r['images'])==4 and len(set(row['image_SHA256'][:3]))==1
                elif group=='three_lives':
                    assert not r['images']and len(r['receipt']['lives'])==len(r['receipt']['stages'])==3
                    assert r['receipt']['game_over_frames']==8
                elif group=='WWF':
                    w=r['receipt']['qm']['WWF_driver'];assert w['initializations']and not any(x['after_Task11']for x in w['initializations'])
                    cues=[x for x in w['queue_reads']if x['request']]
                    assert cues and all(x['request']==1 and x['actor']==5 and x['latches'][0]==1
                        and x['latches'][1]==16 and x['latches'][3]!=0 and any(x['active'])for x in cues)
                else:
                    samples=r['receipt']['results'];assert not r['images']and len(samples)==576
                    keys=('chrome_changed_frames','render_disabled_endframes','visible_render_disable_writes',
                        'visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')
                    counters={k:sum(s[k]for s in samples)for k in keys}
                    row['flicker_counters']=counters;save();assert not any(counters.values()),counters
                print('JOINED_FOLLOWUP',group,kind,'images',len(r['images']),flush=True)
            if len(pair)!=2:continue
            if group=='boot':assert pair[0]['image_SHA256']==pair[1]['image_SHA256']
            elif group=='WWF':
                x,y=[r['receipt']['qm']for r in pair]
                assert pair[0]['image_SHA256']==pair[1]['image_SHA256']and x['first_stage_frame']==y['first_stage_frame']
                assert x['WWF_driver']['entry']==y['WWF_driver']['entry']and x['WWF_driver']['entry_ticks']==y['WWF_driver']['entry_ticks']
                assert x['WWF_driver']['initializations']==y['WWF_driver']['initializations']
                def packets(s):return[(r['NMI'],r['address'],r['value'])for r in s['bpl_probe']['raw_packets']
                    if r['in_NMI']and r['address']not in(0x4014,0x4016)]
                assert packets(x)==packets(y)
        q['passed']=len(q['rows'])==8 and all(r['execution']['passed']for r in q['rows']);save()
    except BaseException as error:
        q['failure']=repr(error);save();raise
    finally:
        controller.write_bytes(idle);target.write_bytes(raw)
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--sound-kind',choices=('AEC2','joined','both'),default='both');main(p.parse_args())
