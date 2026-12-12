"""Real controller/level-select timing across additional phrases in four sky rooms."""
import json
from pathlib import Path
from unittest.mock import patch
import run_rogue_reader_music_1212 as Trial

W,C=Trial.Worlds,Trial.C
N,B,V=W.N,W.B,W.V
OUT=C.ROOT/'build/rogue-long-music-1212/receipt.json'


def launch(image,row,case):
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    text=N.controller(image,row)
    area={'day':11,'night':20}[case['room']]
    text=N.once(text,'r(0x754)==5','r(0x754)==%d and r(0x746)==3'%area)
    text=N.once(text,'Ordinary 1-1 with two lives','Cloud room with two lives')
    text=N.once(text,"for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                "assert(r(0x753)==1,'Cloud map type')")
    text=N.once(text,'local row={events={}}','local row={events={},theme=r(0x705a),cloud=r(0x746),area=r(0x753)}')
    text=N.once(text,'#audio.frames<=192','#audio.frames<=560')
    for old,new in (('ticks<48','ticks<176'),('ticks==48','ticks==176'),('ticks<64','ticks<192'),
                    ('ticks==64','ticks==192'),('ticks>=64','ticks>=192'),('idle48','idle176'),
                    ('64 actual Main','192 actual Main'),('empty64-Main','empty192-Main')):
        assert old in text,old
        text=text.replace(old,new)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    target.write_bytes(image)
    script.write_bytes(text.encode())
    run=case['result']=B.Native.run(script,target,B.SHARED/'capture',C.H(image),120,long_no_capture=True)
    obs=run.pop('receipt')
    assert run['passed'] and not run['images'] and not run['outputs_written'],obs.get('reason')
    assert obs['measured_Main']==192 and obs['script_RAM_writes']==0
    frames=obs['audio']['frames']
    assert len(frames)>=192
    pitch=[[(at,v) for at,v in f['events'] if 0x4000<=at<0x400c and at%4>=2] for f in frames[:192]]
    case.update(pitch=C.H(json.dumps(pitch,separators=(',',':')).encode()),
                tones=sum(map(len,pitch)),lag=obs['native_lag_NMI'],duration=obs['inclusive_video_frames'],
                zero=obs['zero_completion_frames'],updates=192,
                theme=sorted(set(f['theme'] for f in frames[-64:])),cloud=sorted(set(f['cloud'] for f in frames[-64:])),
                area=sorted(set(f['area'] for f in frames[-64:])),frames=len(frames))
    print('LONG',case['stage'],case['version'],case['theme'],case['lag'],case['duration'],case['zero'],flush=True)


def main():
    with patch.multiple(V,C=C,PIN=Trial.PIN,launch=launch),patch.multiple(W,C=C,OUT=OUT):
        W.main()
    q=json.loads(OUT.read_bytes())
    assert q['passed'] and len(q['cases'])==8
    q['bindings'][str(Path(__file__).resolve())]=C.H(Path(__file__).read_bytes())
    q['timing']='176 idle then 16 Right. 192 Main updates per opening, NmiSkipped is modulo 256. Also compare inclusive duration and zero-update frames.'
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
