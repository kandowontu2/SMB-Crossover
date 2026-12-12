"""Check one regular opening and two private cloud-room redirects. No deployment."""
from pathlib import Path
import json

import compose_rogue_sky_music_1212 as C
import run_darkwing_music_baselines_native_1211 as N

B,H=N.Base,C.H
OUT=C.ROOT/'build/rogue-sky-native-1212/receipt.json'
PIN='78003167dd6b4d6aa5ab60dc10f465769dfd84a023f9c52b9633245ccf80ea3b'


def launch(image,row,case):
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    text=N.controller(image,row)
    if case['redirected']:
        area={'day':11,'night':20}[case['room']]
        text=N.once(text,'r(0x754)==5','r(0x754)==%d and r(0x746)==3'%area)
        text=N.once(text,'Ordinary 1-1 with two lives','Private cloud room with two lives')
        text=N.once(text,"for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                    "assert(r(0x753)==1,'Cloud map type')")
    text=N.once(text,'local row={events={}}',
                'local row={events={},theme=r(0x705a),cloud=r(0x746),area=r(0x753)}')
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    target.write_bytes(image)
    script.write_bytes(text.encode())
    res=B.Native.run(script,target,B.SHARED/'capture',H(image),120,long_no_capture=True)
    obs=res.pop('receipt')
    case['result']=res
    assert res['passed'] and not res['images'] and not res['outputs_written'],obs.get('reason')
    assert obs['measured_Main']==64 and obs['script_RAM_writes']==0
    frames=obs['audio']['frames']
    assert len(frames)>=64
    pitch=[[(at,v) for at,v in f['events'] if 0x4000<=at<0x400c and at%4>=2] for f in frames[:64]]
    ordered=[f['events'] for f in frames[:64]]
    digest=lambda r:H(json.dumps(r,separators=(',',':')).encode())
    case.update(pitch=digest(pitch),APU=digest(ordered),tones=sum(map(len,pitch)),lag=obs['native_lag_NMI'],
                theme=sorted(set(f['theme'] for f in frames[-32:])),cloud=sorted(set(f['cloud'] for f in frames[-32:])),
                area=sorted(set(f['area'] for f in frames[-32:])),frames=len(frames))
    print('ROGUE_OPEN',case['room'],case['version'],case['theme'],case['cloud'],case['lag'],case['pitch'][:12],flush=True)


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert H(image)==PIN and C.inverse(image)==raw
    row=B.O.G.Current.Cadence.Previous.roster(image)['ROGUE DAWN']
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    original=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    table=bytes.fromhex('2529c02660282901276224352063')
    assert raw.count(table)==image.count(table)==1
    ptr=raw.index(table)
    assert ptr==image.index(table)==1035633
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,cases=[],captures=0,
           redirected_first_area_byte_at=ptr,Downloads_changed=False,
           scope='Controller cold starts. Day and night are private redirects to intact cloud rooms in world 1. No vine, campaign or other-world claim.',
           bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in
                     (__file__,C.__file__,N.__file__,B.__file__,B.Native.__file__,C.ROOT/'src/level_tiles.s')})
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for room,value in (('normal',0x25),('day',0x2b),('night',0x34)):
            for version,code in (('current',raw),('trial',image)):
                scene=code[:ptr]+bytes([value])+code[ptr+1:]
                case=dict(room=room,version=version,redirected=value!=0x25)
                q['cases'].append(case)
                launch(scene,row,case)
                save()
                assert case['cloud']==[0 if value==0x25 else 3] and case['area']==[1] and case['tones']>0
                assert case['theme']==[int(value==0x25 or version=='current')]
            a,z=q['cases'][-2:]
            if value==0x25:assert a['APU']==z['APU'] and a['lag']==z['lag']
            else:assert a['pitch']!=z['pitch']
        assert all(H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:500]
        raise
    finally:
        script.write_bytes(original)
        target.write_bytes(raw)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()
        print('ROGUE_NATIVE',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
