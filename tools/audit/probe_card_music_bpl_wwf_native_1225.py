"""Check the continuing WWF driver at the same Task11-relative native NMIs.

Keep all raw traffic and compare actual inside-NMI audio writes. The earlier
request-relative failure is retained separately; this probe cannot waive it.
"""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import probe_card_music_bpl_native_1225 as B

H=lambda b:sha256(b).hexdigest()


def script(raw,row,new):
    watch=B.WATCH
    old='   qm.bpl_probe=bpl\n  end'
    assert watch.count(old)==1
    watch=watch.replace(old,"   if a==0xb62c and qm.confirm_frame and emu.read(0x771,emu.memType.nesDebug)==1 and not bplOrigin then\n    bplOrigin=bplNmi;bpl.Task11_origin_frame=frame\n   end\n"+old,1)
    assert watch.count('if n>=1 and n<=2 then')==1
    watch=watch.replace('if n>=1 and n<=2 then','if n>=1 and n<=4 then')
    text=B.C.controller(raw,row,transition=True,settled=True)
    marker='local lifeArmed,lifeSeen,lifeNmi';assert text.count(marker)==1
    return text.replace(marker,watch.replace('$TASK12',str(0xb63c if new else 0xb63b))+'\n'+marker,1)


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==B.Plan.PIN
    records=B.Plan.local_records(raw);image=B.Plan.apply(raw,records);assert B.Plan.apply(image,records,True)==raw
    blocked=B.Plan.ROOT/'docs/qa/card-music-bpl-roster-initial-1225.json'
    failure=json.loads(blocked.read_bytes());assert failure['failure']=="AssertionError(('HULK HOGAN', 'audio_first_two_NMIs'))"
    target=B.C.T.B.SHARED/'candidate.nes';controller=B.C.T.B.SHARED/'controller.lua';idle=controller.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    roster=B.C.T.Q.R.PREV.roster(raw);path=a.output/'receipt.json'
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),watch_source_SHA256=H(Path(B.__file__).read_bytes()),
        initial_counterexample_SHA256=H(blocked.read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),rows=[],
        scope='Private same-Task11-NMI WWF comparison; exact driver-owner/no-restart source binding remains separate. No ROM installation, image files or raw traffic omission.')
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save()
    try:
        for kind,payload in(('AEC2',raw),('private',image)):
            target.write_bytes(payload);controller.write_text(script(payload,roster['HULK HOGAN'],kind=='private'),encoding='utf-8')
            r=B.C.T.B.Native.run(controller,target,a.output/'capture',H(payload),180)
            assert r['passed']and len(r['images'])==2
            state=r['receipt']['qm'];probe=state['bpl_probe'];assert probe['Task11_origin_frame']
            packets=[(x['NMI'],x['address'],x['value'])for x in probe['raw_packets']
                if x['in_NMI']and x['address']not in(0x4014,0x4016)]
            row=dict(kind=kind,qm=state,audio_first_four_Task11_NMIs=packets,
                image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],
                script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'])
            q['rows'].append(row);save()
            print('BPL_WWF_SAME_NMI',kind,probe['Task11_origin_frame'],len(packets),flush=True)
        a0,a1=q['rows'];assert a0['qm']['bpl_probe']['Task11_origin_frame']==a1['qm']['bpl_probe']['Task11_origin_frame']
        assert a0['qm']['first_stage_frame']==a1['qm']['first_stage_frame']
        assert a0['image_SHA256']==a1['image_SHA256']
        assert a0['audio_first_four_Task11_NMIs']==a1['audio_first_four_Task11_NMIs']
        q['diagnostic_completed']=True;save()
    except BaseException as error:
        q['failure']=repr(error);save();raise
    finally:
        controller.write_bytes(idle);target.write_bytes(raw)
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
