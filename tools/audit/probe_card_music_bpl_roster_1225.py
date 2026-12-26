"""Bounded root-only broader roster controls for the Task11 schedule.

Retain hashes and native observations, never screenshots or installed changes.
"""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import probe_card_music_bpl_native_1225 as B

H=lambda b:sha256(b).hexdigest()


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==B.Plan.PIN
    records=B.Plan.local_records(raw);image=B.Plan.apply(raw,records)
    assert B.Plan.apply(image,records,True)==raw
    original=json.loads((B.Plan.ROOT/'docs/qa/card-music-bpl-native-1225.json').read_bytes())
    assert original['diagnostic_completed']and len(original['rows'])==8 and original['candidate_SHA256']==H(image)
    assert original['source_SHA256']==H(Path(B.__file__).read_bytes())
    target=B.C.T.B.SHARED/'candidate.nes';controller=B.C.T.B.SHARED/'controller.lua';idle=controller.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    roster=B.C.T.Q.R.PREV.roster(raw);assert all(n in roster for n in a.names)
    path=a.output/'receipt.json'
    q=json.loads(path.read_bytes())if path.exists()else dict(rows=[],completed_names=[])
    assert not set(a.names)&set(q['completed_names'])
    q.update(source_SHA256=H(Path(__file__).read_bytes()),controller_source_SHA256=H(Path(B.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),initial_native_proof_SHA256=H(json.dumps(original,separators=(',',':')).encode()),
        scope='Private native roster comparisons. Exact images, canonical names, entry frame and actual first-two-NMI packets; no installation or universal timing claim.')
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save()
    try:
        for name in a.names:
            pair=[]
            for kind,payload in(('AEC2',raw),('private',image)):
                target.write_bytes(payload);controller.write_text(B.script(payload,roster[name],kind=='private'),encoding='utf-8')
                r=B.C.T.B.Native.run(controller,target,a.output/'capture',H(payload),180)
                assert r['passed']and len(r['images'])==2
                state=r['receipt']['qm'];menu=state['menu_name_tiles'];life=state['lives']['top_name_row']
                assert B.C.name_glyphs(menu)==B.C.name_glyphs(life[:18])
                assert B.C.stage_display_contract(name,roster[name],menu,state['stage_top_name_row'],state['stage_hud_values'])['passed']
                audio=[(x['NMI'],x['address'],x['value'])for x in state['bpl_probe']['raw_packets']
                    if x['in_NMI']and x['address']not in(0x4014,0x4016)]
                row=dict(name=name,kind=kind,qm=state,audio_first_two_NMIs=audio,
                    image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],
                    script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
                    other_processes_untouched=r['other_processes_untouched'])
                q['rows'].append(row);pair.append(row);save()
                print('BPL_ROSTER',name,kind,'stage',state['first_stage_frame'],
                    'phases',state['controller_frame_phases'],'audio',len(audio),flush=True)
            for field in('image_SHA256','audio_first_two_NMIs'):
                assert pair[0][field]==pair[1][field],(name,field)
            assert pair[0]['qm']['first_stage_frame']==pair[1]['qm']['first_stage_frame'],(name,'stage entry frame')
            q['completed_names'].append(name);save()
        q['last_batch_completed']=True;save()
    except BaseException as error:
        q['failure']=repr(error);save();raise
    finally:
        controller.write_bytes(idle);target.write_bytes(raw)
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--names',required=True,nargs='+')
    main(p.parse_args())
