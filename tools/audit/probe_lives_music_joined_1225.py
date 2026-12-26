"""Root native temporal controls of the exact private joined candidate."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import compose_lives_music_candidate_1225 as J
import probe_card_music_bpl_native_1225 as B
import probe_music_c108_native_1225 as M

H=lambda b:sha256(b).hexdigest()
CHILD='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'


def script(raw,row,new,obj,score,delay):
    text=B.script(raw,row,new)
    marker='local lifeArmed,lifeSeen,lifeNmi';assert text.count(marker)==1
    if score:
        z=obj['symbols'];watch=M.WATCH.replace('$SCORE',str(score)).replace('$LOAD',str(z['LoadIfNeeded'])).replace('$RETURN',str(z['Confirm']))
        text=text.replace(marker,watch+'\n'+marker,1)
    if delay:
        mark='qm.confirm_frame=frame;';assert text.count(mark)==1
        text=text.replace(mark,'for joinedIdle=1,'+str(delay)+' do coroutine.yield()end\n '+mark,1)
    return text


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==J.PIN
    image,p,records,grant=J.plan(raw);assert H(image)==CHILD and J.inverse(image)==raw
    layout=json.loads((B.Plan.ROOT/'build/lives-music-composition-1225/receipt.json').read_bytes())
    assert layout['candidate_SHA256']==CHILD and layout['source_SHA256']==H(Path(J.__file__).read_bytes())
    target=B.C.T.B.SHARED/'candidate.nes';controller=B.C.T.B.SHARED/'controller.lua';idle=controller.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    roster=B.C.T.Q.R.PREV.roster(raw);path=a.output/'receipt.json'
    q=json.loads(path.read_bytes())if path.exists()else dict(rows=[],completed=[])
    assert not any([name,a.delay]in q['completed']for name in a.names)
    q.update(source_SHA256=H(Path(__file__).read_bytes()),composition_source_SHA256=H(Path(J.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=CHILD,
        scope='Private joined native controls. Exact paired images/names, music-loading polls and actual first-two-NMI cue packets; source/caller/driver-family qualifications remain separate. No installation or retained images.')
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save()
    try:
        for name in a.names:
            score={'JAY MCCRAY':10,'STEVE HERMANN':11}.get(name);pair=[]
            for kind,payload,obj in(('AEC2',raw,p['parent']['before']),('joined',image,p['obj'])):
                target.write_bytes(payload);controller.write_text(script(payload,roster[name],kind=='joined',obj,score,a.delay),encoding='utf-8')
                r=B.C.T.B.Native.run(controller,target,a.output/'capture',H(payload),180)
                assert r['passed']and len(r['images'])==2
                state=r['receipt']['qm'];menu=state['menu_name_tiles']
                row=dict(name=name,kind=kind,delay=a.delay,qm=state,
                    image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],
                    cue_packets=[(x['NMI'],x['address'],x['value'])for x in state['bpl_probe']['raw_packets']
                        if x['in_NMI']and x['address']not in(0x4014,0x4016)],
                    script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
                    other_processes_untouched=r['other_processes_untouched'])
                q['rows'].append(row);pair.append(row);save()
                assert B.C.name_glyphs(menu)==B.C.name_glyphs(state['lives']['top_name_row'][:18])
                assert B.C.stage_display_contract(name,roster[name],menu,state['stage_top_name_row'],state['stage_hud_values'])['passed']
                if score:
                    w=state['music_probe'];assert w['done']and w['rendered_reads']==0
                    if kind=='joined':assert w['input_free_full_frames']==0
                print('JOINED_NATIVE',name,kind,a.delay,'stage',state['first_stage_frame'],'audio',len(row['cue_packets']),
                    'music',state.get('music_probe',{}).get('input_free_full_frames'),flush=True)
            assert pair[0]['image_SHA256']==pair[1]['image_SHA256'],(name,'images')
            assert pair[0]['cue_packets']==pair[1]['cue_packets'],(name,'cue-relative audio packets')
            q['completed'].append([name,a.delay]);save()
        q['last_batch_completed']=True;save()
    except BaseException as error:
        q['failure']=repr(error);save();raise
    finally:
        controller.write_bytes(idle);target.write_bytes(raw)
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--names',nargs='+',required=True);p.add_argument('--delay',type=int,default=0)
    a=p.parse_args();assert 0<=a.delay<=30;main(a)
