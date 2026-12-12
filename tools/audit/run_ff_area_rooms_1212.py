"""Check FF music at gameplay entry, separately from the Audio Test bridge.

Ground opens through Downloads normally. Four private runs per class change
one room index in the shared candidate to enter the real SMB scene directly.
The cloud room also needs the regular level-start entrance and timer bits.
No artificial music events, RAM writes, videos or output ROMs.
"""
from pathlib import Path
from unittest.mock import patch
import json
import run_ff_music_native_1211 as N
import compose_ff_class_music_1211 as Classes
import compose_rogue_sky_music_1212 as Sky

B,H=N.Base,Classes.H
OUT=Classes.ROOT/'build/ff-area-rooms-1212/receipt.json'
POINTER=1035633
ROOMS=(0x25,0x01,0x40,0x60,0x2b)
AREA_TABLE=bytes.fromhex('2529c02660282901276224352063')


def controller(image,row,room):
    # Track the mounted return address, which moved after the original host.
    with patch.object(N,'C',Classes):
        text=N.controller(image,row)
    expected=(room>>5,room&31,int(room==0x2b)*3)
    if room!=0x25:
        text=N.once(text,'r(0x754)==5','r(0x754)==%d'%(room&31))
        text=N.once(text,'Ordinary 1-1 with two lives','Private first area with two lives')
        text=N.once(text,"for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                    "assert(r(0x753)==%d and r(0x746)==%d,'Expected scene type and cloud flag')"%(expected[0],expected[2]))
    text=N.once(text,'local row={events={}}','local row={events={},scene={r(0x753),r(0x754),r(0x746)}}')
    text=N.once(text,'#audio.frames<=192','#audio.frames<=320')
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    raw=B.ROM.read_bytes()
    assert H(raw)==Sky.PARENT and raw.count(AREA_TABLE)==1 and raw.index(AREA_TABLE)==POINTER
    roster=B.O.G.Current.Cadence.Previous.roster(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    previous=script.read_bytes()
    assert previous.startswith(b'-- Shared Mesen queue idle.')
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(passed=False,captures=0,ROM_SHA256=H(raw),cases=[],first_area_index=POINTER,
           scope='Four natural 1-1 openings. Other rooms entered through a private first-room index redirect. Sky also uses the 1-1 entrance and timer bits in place of vine entry. No traversal claim.',
           bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in
                     (__file__,N.__file__,B.__file__,Classes.__file__,B.Native.__file__,Classes.ROOT/'src/common.s')})
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for role in (4,0,1,2,3):
            room=ROOMS[role]
            image=raw[:POINTER]+bytes([room])+raw[POINTER+1:]
            if room==0x2b:
                # The real entrance is from a vine with time remaining.
                # Starting cold there instead left Fighter in entry/death cycles.
                table=bytes.fromhex('00c14c00f44f0d020242434f52c2de005ac24dc7fd')
                assert raw.count(table)==1 and raw.index(table)==21448
                q['sky_start']=dict(offset=21448,old=0,new=0x50)
                image=image[:21448]+bytes([0x50])+image[21449:]
            if target.read_bytes()!=image:target.write_bytes(image)
            for variant,name in enumerate(Classes.NAMES):
                expected=Classes.track(variant,role+1)
                case=dict(name=name,room=room,area=Classes.ROLES[role],expected=expected,
                          title=Classes.TRACKS[expected],private_redirect=room!=0x25)
                q['cases'].append(case)
                script.write_bytes(controller(image,roster[name],room).encode())
                run=case['result']=B.Native.run(script,target if room!=0x25 else B.ROM,B.SHARED/'capture',
                                              H(image),120,long_no_capture=True)
                obs=run.pop('receipt')
                if not run['passed']:
                    case['diagnostic']={k:obs.get(k) for k in ('reason','terminal','settled_Main','measured_Main')}
                    case['requests']=[v['regs'][0] for v in obs['ff']['calls'] if v['kind']=='init']
                assert run['passed'] and not run['images'] and not run['outputs_written'],(name,room,obs.get('reason'))
                assert obs['measured_Main']==64 and obs['script_RAM_writes']==0
                frames=obs['audio']['frames']
                assert len(frames)>=64 and all(f['scene']==[room>>5,room&31,3 if room==0x2b else 0] for f in frames[-32:])
                calls=obs['ff']['calls']
                case['requests']=[v['regs'][0] for v in calls if v['kind']=='init']
                case['driver']=N.source_replay(calls)
                case['lag']=obs['native_lag_NMI']
                case['video_frames']=obs['inclusive_video_frames']
                pitch=[[(at,v) for at,v in f['events'] if 0x4000<=at<=0x400b and at%4>=2] for f in frames[:64]]
                case['tone_writes']=sum(map(len,pitch))
                case['pitch_SHA256']=H(json.dumps(pitch,separators=(',',':')).encode())
                print('GAMEPLAY',name,case['area'],case['title'],case['requests'],case['lag'],case['pitch_SHA256'][:12],flush=True)
                assert case['tone_writes'] and case['requests'][-1]==expected,(case['requests'],expected)
                save()
            assert len({c['pitch_SHA256'] for c in q['cases'][-4:]})==4
        for name in Classes.NAMES:
            assert len({c['pitch_SHA256'] for c in q['cases'] if c['name']==name})==5
        assert all(H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
        q.update(passed=True,driver_calls=sum(c['driver']['original_calls'] for c in q['cases']),
                 ordered_intents=sum(c['driver']['ordered_APU_intents'] for c in q['cases']))
    except BaseException as e:
        q['failure']=repr(e)[:610]
        raise
    finally:
        script.write_bytes(previous)
        if target.read_bytes()!=raw:target.write_bytes(raw)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()
        print('FF_AREAS',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
