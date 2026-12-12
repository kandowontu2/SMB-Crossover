"""Resolve Rogue Dawn's repeated queue-only openings with actual Mesen room loads."""
import json
from pathlib import Path
import run_wwf_continuous_1212 as Build
import run_rogue_sky_music_1212 as Rogue

C,B,H,PIN=Build.C,Build.B,Build.H,Build.PIN
OUT=C.ROOT/'build/rogue-area-1212/receipt.json'
Rooms=Build.Trial.Rooms
one=Rooms.one
EXPECTED=(1,4,2,5,0)


def main():
    raw=B.ROM.read_bytes()
    image=C.compose(C.parent())
    assert H(raw) in (C.PARENT,PIN) and H(image)==PIN
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files'] and target.read_bytes()==raw
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and set(B.SHARED.iterdir())=={target,script}
    row=B.O.G.Current.Cadence.Previous.roster(image)['ROGUE DAWN']
    q=dict(passed=False,ROM_SHA256=PIN,cases=[],captures=0,
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,Rooms.__file__,Rogue.N.__file__)},
           scope='Mesen, unmodified private 1-1 plus direct area starts for water, cave, castle and bonus. '
                 'Bonus uses 1-1 timer and entrance. No script RAM writes. World one selection only.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for role,expected in enumerate(EXPECTED):
            rom,room=Rooms.scene(image,role)
            scene=[room>>5,room&31,3 if role==4 else 0]
            text=Rogue.N.controller(rom,row)
            if role:
                text=one(text,'r(0x754)==5','r(0x754)==%d'%(room&31))
                text=one(text,'Ordinary 1-1 with two lives','Private first room')
                text=one(text,"for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                         "assert(r(0x753)==%d and r(0x746)==%d,'Expected room')"%(scene[0],scene[2]))
            text=one(text,'local row={events={}}','local row={events={},scene={r(0x753),r(0x754),r(0x746)},theme=r(0x705a)}')
            text=one(text,'#audio.frames<=192','#audio.frames<=320')
            B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
            script.write_bytes(text.encode())
            target.write_bytes(rom)
            res=B.Native.run(script,target,B.SHARED/'capture',H(rom),120,long_no_capture=True)
            obs=res.pop('receipt')
            assert res['passed'] and not res['images'] and not res['outputs_written'],obs.get('reason')
            assert obs['measured_Main']==64 and obs['script_RAM_writes']==0
            frames=obs['audio']['frames']
            assert len(frames)>=64 and all(f['scene']==scene for f in frames[-32:])
            pitch=[[(at,v)for at,v in f['events']if 0x4000<=at<0x400c and at%4>=2] for f in frames[:64]]
            theme=sorted({f['theme']for f in frames[-32:]})
            case=dict(area=C.ROLES[role],scene=scene,theme=theme,notes=sum(map(len,pitch)),lag=obs['native_lag_NMI'],
                      pitch_SHA256=H(json.dumps(pitch,separators=(',',':')).encode()),result=res)
            q['cases'].append(case)
            print(case['area'],theme,case['notes'],case['pitch_SHA256'][:10],flush=True)
            save()
            assert case['notes'] and theme==[expected],case['area']
        assert len({r['pitch_SHA256']for r in q['cases']})==5
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:500]
        raise
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
        assert set(B.SHARED.iterdir())=={target,script}
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        save()


if __name__=='__main__':main()
