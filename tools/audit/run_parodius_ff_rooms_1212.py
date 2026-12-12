"""Compare 20 gameplay room openings to the class playlists in adb520b5."""
from pathlib import Path
import json

import run_ff_area_rooms_1212 as Rooms
import run_parodius_rooms_1212 as Pa
import compose_parodius_area_1212 as C

OUT=C.ROOT/'build/pa-ff-rooms-1212/receipt.json'
BASE=C.ROOT/'docs/qa/ff-room-replay-1212.json'
H,B=C.H,Rooms.B


def main():
    raw=C.parent()
    image=C.compose(raw)
    proof=json.loads(BASE.read_bytes())
    assert proof['passed'] and proof['ROM_SHA256']==C.PARENT==H(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={script,target}and target.read_bytes()==B.ROM.read_bytes()==raw
    prev=script.read_bytes()
    assert prev.startswith(b'-- Shared Mesen queue idle.')
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(passed=False,ROM_SHA256=H(image),baseline_SHA256=H(BASE.read_bytes()),captures=0,
           scope='All 20 gameplay openings on the private candidate. The 16 non-ground openings use the same direct room redirects as the control. The sky redirect uses the 1-1 entrance and timer.',
           cases=[],bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,Rooms.__file__,Pa.__file__,Rooms.N.__file__)})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        start=B.O.G.Current.Cadence.Previous.roster(image)
        for role in range(5):
            rom,room=Pa.scene(image,role)
            target.write_bytes(rom)
            for variant,name in enumerate(Rooms.Classes.NAMES):
                before=next(x for x in proof['cases']if x['name']==name and x['room']==room)
                script.write_bytes(Rooms.controller(rom,start[name],room).encode())
                run=B.Native.run(script,target,B.SHARED/'capture',H(rom),120,long_no_capture=True)
                obs=run.pop('receipt')
                assert run['passed']and not run['images']and not run['outputs_written'],(name,room,obs.get('reason'))
                assert obs['measured_Main']==64 and obs['script_RAM_writes']==0
                frames=obs['audio']['frames']
                assert len(frames)>=64 and all(f['scene']==[room>>5,room&31,3 if room==0x2b else 0]for f in frames[-32:])
                calls=obs['ff']['calls']
                req=[v['regs'][0]for v in calls if v['kind']=='init']
                assert req==before['requests']and req[-1]==Rooms.Classes.track(variant,role+1)
                pitch=[[(at,v)for at,v in f['events']if 0x4000<=at<=0x400b and at%4>=2]for f in frames[:64]]
                sig=H(json.dumps(pitch,separators=(',',':')).encode())
                assert sig==before['pitch_SHA256'],(name,room,'Different pitch sequence')
                row=dict(name=name,area=before['area'],title=before['title'],pitch_SHA256=sig,requests=req,
                         driver=Rooms.N.source_replay(calls),lag=obs['native_lag_NMI'],baseline_lag=before['lag'],native=run)
                assert row['driver']['passed']
                q['cases'].append(row)
                print(name,row['area'],row['title'],row['lag'],flush=True)
                save()
            assert len({r['pitch_SHA256']for r in q['cases'][-4:]})==4
        for name in Rooms.Classes.NAMES:
            assert len({r['pitch_SHA256']for r in q['cases']if r['name']==name})==5
        q.update(passed=True,identical_pitch_sequences=20,original_calls=sum(r['driver']['original_calls']for r in q['cases']))
    except BaseException as e:
        q['failure']=repr(e)[:550]
        raise
    finally:
        script.write_bytes(prev)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()


if __name__=='__main__':main()
