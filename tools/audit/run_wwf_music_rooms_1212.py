"""Play the six WWF characters in each of the five room types in Mesen."""
from pathlib import Path
import json
import compose_wwf_music_1212 as C
import run_wrestler_music_base_1212 as Base
import run_parodius_rooms_1212 as Rooms

B,H,one=Base.Base.B,C.H,Rooms.one
OUT=C.ROOT/'build/wwf-rooms-1212/receipt.json'
PIN='9b637a0dc68093a0a5e36c3f31ff2e0ff55ed893016cac9dc3a0254699e3769a'
PRIOR=C.ROOT/'docs/qa/wrestler-music-base-1212.json'
WATCH=r'''
audio.wwf={calls=0,drives={},inits={},queue={}}
local function wfListen(pc,fn)
 emu.addMemoryCallback(guarded(function()
  local q=emu.convertAddress(pc)
  if not q or q.memType==emu.memType.nesPrgRom or q.address//8192~=1 then return end
  assert(r(0xc02b)==@@WHO@@,'Wrestler identity')
  fn(audio.wwf)
 end),emu.callbackType.exec,pc)
end
wfListen(0xbfb1,function(w)
 w.calls=w.calls+1
 if r(0x101)~=0 then w.queue[#w.queue+1]={w.calls,r(0x101)}end
end)
wfListen(0xa01b,function(w)
 local v=r(0xbfa8)
 assert(v==r(0xbfa7),'Theme latch before init')
 w.inits[#w.inits+1]={w.calls,v}
end)
wfListen(0xa2e1,function(w)
 local code=r(0xbfa8)
 assert(code==8*(r(0xbfa7)+1),'Original driver request')
 if audio.active then audio.active.theme=r(0xbfa7)end
 w.drives[#w.drives+1]=r(0xbfa7)
 assert(#w.drives<=600,'Driver call budget')
end)
'''


def controller(image,row,i,room):
    text=Base.Base.controller(image,row)
    text=one(text,'local function frames(n)',WATCH.replace('@@WHO@@',str(i))+'\nlocal function frames(n)')
    text=one(text,'#audio.frames<=192','#audio.frames<=320')
    text=one(text,'local row={events={}}','local row={events={},scene={r(0x753),r(0x754),r(0x746)}}')
    if room!=0x25:
        text=one(text,'r(0x754)==5','r(0x754)==%d'%(room&31))
        text=one(text,'Ordinary 1-1 with two lives','Private area start')
        text=one(text,"for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
                 "assert(r(0x753)==%d and r(0x746)==%d,'Expected room')"%(room>>5,3 if room==0x2b else 0))
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def opening(raw,i,role,script,target,installed):
    image,room=Rooms.scene(raw,role)
    name=C.NAMES[i]
    assert not installed or (image==raw==B.ROM.read_bytes() and role==0)
    if not installed:target.write_bytes(image)
    roster=B.O.G.Current.Cadence.Previous.roster(raw)
    script.write_bytes(controller(image,roster[name],i,room).encode())
    result=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',H(image),120,long_no_capture=True)
    obs=result.pop('receipt')
    watch=obs.get('audio',{}).get('wwf',{})
    assert result['passed']and not result['images']and not result['outputs_written'],(name,role,obs.get('reason'),watch.get('queue'))
    assert obs['measured_Main']==96 and not obs['script_RAM_writes']
    expected=C.TRACKS[i][role]
    frames=obs['audio']['frames']
    notes=watch.pop('drives')
    assert len(frames)>=96 and len(notes)>=96 and watch['inits'],(name,role,len(notes),len(frames),watch)
    assert all(f['scene']==[room>>5,room&31,3 if room==0x2b else 0]for f in frames[-32:])
    assert all(v==expected for v in notes[-96:])and watch['inits'][-1][1]==expected,(name,role,expected,watch,notes[-5:])
    assert all(f.get('theme')==expected for f in frames[-48:]),(name,role,watch,frames[-1].get('theme'))
    hw=[f['events']for f in frames[:96]]
    pitch=[[(at,v)for at,v in events if 0x4000<=at<=0x400b and at%4>=2] for events in hw]
    assert sum(map(len,pitch))>0
    digest=lambda a:H(json.dumps(a,separators=(',',':')).encode())
    row=dict(name=name,area=C.ROLES[role],room=room,theme=expected,entry_theme_of=C.NAMES[C.THEMES.index(expected)],
             measured_Main=96,lag=obs['native_lag_NMI'],APU_SHA256=digest(hw),pitch_SHA256=digest(pitch),writes=sum(map(len,hw)),
             driver=watch,play_calls=len(notes),result=result)
    if role==0:
        old=json.loads(PRIOR.read_bytes())['cases'][name]
        row.update(lag_delta=row['lag']-old['lag'],ground_audio_unchanged=row['APU_SHA256']==old['APU_SHA256'])
    return row


def run(raw,out=OUT,installed=False):
    assert H(raw)==PIN
    original=B.ROM.read_bytes()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']and target.read_bytes()==original
    assert H(original)==(PIN if installed else C.PARENT)
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and set(B.SHARED.iterdir())=={target,script}
    q=dict(passed=False,ROM_SHA256=PIN,parent_SHA256=C.PARENT,cases=[],mode='downloads'if installed else'candidate',captures=0,
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,C.Packet.__file__,Base.__file__,Rooms.__file__,B.Native.__file__)},
           scope='Ground is normal 1-1. Other rooms are private direct starts. Sky uses the 1-1 entrance and timer. 48 idle and 48 right updates.')
    def save():
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for role in ((0,)if installed else range(5)):
            for i in range(6):
                r=opening(raw,i,role,script,target,installed)
                q['cases'].append(r)
                print(r['name'],r['area'],r['theme'],r['lag'],r['driver']['inits'][:4],r.get('ground_audio_unchanged'),flush=True)
                save()
            assert len({r['pitch_SHA256']for r in q['cases'][-6:]})==6
        if not installed:
            for name in C.NAMES:
                assert len({r['pitch_SHA256']for r in q['cases']if r['name']==name})==5,name
        q.update(passed=True,measured_Main=96*len(q['cases']),all_expected_requests=True)
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:
        script.write_bytes(idle)
        if not installed:target.write_bytes(original)
        assert target.read_bytes()==B.ROM.read_bytes()==original and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        save()
    return q


if __name__=='__main__':run(C.compose(C.parent()))
