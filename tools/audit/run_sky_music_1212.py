"""Fifteen real menu selections via a single capture-free Mesen invocation."""
import json
from pathlib import Path

import compose_mega_sky_music_1212 as M

Legacy=M.Legacy
A,B,Menu=Legacy.A,Legacy.B,Legacy.Menu
ROOT,H=M.ROOT,M.H
BASE=ROOT/'build/sky-music-baseline-1212/receipt.json'


def controller(image):
    text=Legacy.controller(image)
    once=A.once
    text=once(text,'for i=1,7 do press(\'down\')end','for i=1,2 do press(\'down\')end')
    text=once(text,'for i=8,13 do','for i=3,5 do')
    text=once(text,'(i==8 and (cue==2 or cue==4))or(i==10 and cue==4)','cue==4')
    text=once(text,'local tone,hash,lastTone','local tone,hash,lastTone,flag,late,lo,hi,changes')
    text=once(text,'local function wait(n)',"""
emu.addMemoryCallback(guarded(function(addr,v)
 if active and v~=0 then flag=v end
end),emu.callbackType.write,0x6bf7)
local function wait(n)""")
    text=once(text,'tone,hash,lastTone=0,2166136261,0','tone,hash,lastTone,flag,late,lo,hi,changes=0,2166136261,0,0,2166136261,{},{},0')
    text=once(text,'tone=tone+1;lastTone=nmis',"""
  tone=tone+1;lastTone=nmis
  if nmis>400 and nmis<=790 then late=((late~(addr*256+v)~(nmis<<16))*16777619)&0xffffffff end
  if nmis>300 then
   local k=addr//4
   if addr%4==2 then if lo[k]~=nil and lo[k]~=v then changes=changes+1 end;lo[k]=v
   else hi[k]=v end
  end""")
    text=once(text,'local intro=hash','local intro=hash;wait(570)')
    text=once(text,'row.song=emu.read(%d,emu.memType.nesDebug)'%Menu.E.W.address(Menu.E.W.Symbols.bundle(),'RgAudioSong'),"""
  local function rd(a)return emu.read(a,emu.memType.nesDebug)end
  row.late_hash=late;row.pitch_changes=changes
  if i==5 then row.song=flag;row.bank=rd(0x6bf6)
  else row.song=rd(0x6aa2);row.area=rd(0x6aa4);row.engine=rd(0x6aa5)end
  print('MUSIC_SELECTION '..name..' '..row.song..' '..row.late_hash..' '..row.pitch_changes)""")
    text=once(text,'frame<24000','frame<32000')
    text=text.replace('30 Zelda and Castlevania area','15 Mega Man, Proto Man and Samus area')
    text=text.replace('Five themes per character','Five selections per character')
    A.Prev.LuaRuntime().compile(text)
    return text


def run(image,out,mode,bindings=()):
    assert mode in ('baseline','candidate','downloads')
    installed=B.ROM.read_bytes()
    assert H(installed)==(H(image) if mode=='downloads' else M.PARENT)
    if mode=='baseline':assert installed==image
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(passed=False,mode=mode,parent_SHA256=M.PARENT,candidate_SHA256=H(image),
           bindings={str(Path(p).resolve()):H(Path(p).read_bytes()) for p in
                     (__file__,M.__file__,A.__file__,Legacy.__file__,Menu.__file__,Menu.BASE,B.Native.__file__,*bindings)})
    try:
        if mode=='candidate':target.write_bytes(image)
        script.write_bytes(controller(image).encode())
        result=q['result']=B.Native.run(script,B.ROM if mode=='downloads' else target,
                                        B.SHARED/'capture',H(image),340,long_no_capture=True)
        obs=result['receipt']
        assert result['passed'] and not result['images'] and not result['outputs_written'],obs['reason']
        rows=obs['results']
        assert len(rows)==15 and sum(r['long'] for r in rows)==3
        for i,name in enumerate(('MEGA MAN','PROTO MAN','SAMUS')):
            group=rows[5*i:5*i+5]
            assert all(r['ticks']==r['nmis'] and r['static_frames']==30 and r['ticks']>=(4300 if r['long'] else 800) for r in group)
            assert all(r['character']==name+' '+str(k) for k,r in enumerate(group))
            print(name,[(r['song'],r['late_hash'],r['pitch_changes']) for r in group],flush=True)
        assert all(H(Path(k).read_bytes())==v for k,v in q['bindings'].items())
        q.update(passed=True,max_cycles=max(r['max_NMI_cycles'] for r in rows),audio_ticks=sum(r['ticks'] for r in rows))
    except BaseException as e:
        q['failure']=repr(e)[:800]
        raise
    finally:
        script.write_bytes(previous)
        if mode=='candidate':target.write_bytes(installed)
        assert B.ROM.read_bytes()==target.read_bytes()==installed and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('SKY_NATIVE',q['passed'],H(out.read_bytes()),flush=True)
    return q


if __name__=='__main__':
    run(B.ROM.read_bytes(),BASE,'baseline')
