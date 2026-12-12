"""Independent real water transition via World 5-2, with no entrance fixture."""
from pathlib import Path
import json
import run_area_music_1211 as A

B,C,Prev=A.B,A.C,A.Prev
OUT=C.ROOT/'build/area-music-water-pipe-1211/receipt.json'
NAME='SMB2 LUIGI'
PLAY=r'''
 local function live()
  return r('WorldNumber')==4 and r('LevelNumber')==1
   and r('OperMode')==1 and r('OperMode_Task')==3 and r('GameEngineSubroutine')==8
 end
 ready(function()return live() and r('AreaType')==1 end,900,'start 5-2')
 assert(r('SelectedCharacter')==25 and r('S2Variant')==C.variant,'SMB2 identity')
 assert(r('RgAudioRam',72)==1 and r('RgAudioRam',29)==1,'Initial ground music')
 local function x()return r('Player_PageLoc')*256+r('Player_X_Position') end
 local function mem(a)return emu.read(a,emu.memType.nesDebug)end
 local first=frame
 local lastJump=-100
 local far=0
 local oldx=x()
 local stall=0
 local jumps=0
 local down=false
 while frame-first<1650 and not (live() and r('AreaType')==0) do
  buttons={}
  if live() then
   local pos=x()
   local bottom=r('Player_Y_Position')+32
   local vx=mem(0x5c20);if vx>=128 then vx=vx-256 end
   local air=mem(0x5c3f)~=0
   if pos==oldx then stall=stall+1 else stall=0 end
   oldx=pos
   if pos>far then far=pos end
   if pos<811 then
    buttons.right=true;buttons.b=true
   else
    local delta=888-pos
    buttons.right=delta>math.max(1,vx/2)
    buttons.left=delta<math.min(-1,vx/2)
    if pos>=884 and pos<=892 and not air then
     buttons={down=true};down=true
    end
   end
   if not air and not down and frame-lastJump>50 and
    ((pos>185 and pos<276 and bottom>144)or(pos>353 and pos<500 and bottom>144)
      or(pos>510 and pos<621 and bottom>160)or(pos>690 and pos<801 and bottom>144)
      or(pos>805 and pos<877 and bottom>160)or stall>15)then
    lastJump=frame;jumps=jumps+1
   end
   if frame-lastJump<32 and not down then buttons.a=true end
   if frame-first>100 and (frame-first)%120==0 then
    q.note=(q.note or '')..table.concat({pos,bottom,vx,mem(0x5c3f),jumps},',')..' '
   end
  end
  wait(1)
 end
 q.farthest=far;q.down=down;q.jumps=jumps
 buttons={}
 assert(live() and r('AreaType')==0,'water route '..view())
 q.start=frame;q.level='5-2';q.driver=r('RgAudioRam',29);q.theme=r('RgAudioRam',72)
 assert(q.driver==2 and q.theme==2,'water music '..view())
 for i=1,90 do
  wait(1)
  assert(r('AreaType')==0 and r('RgAudioRam',72)==2 and r('RgAudioRam',29)==2,'Water music '..view())
 end
 q.frames=frame-q.start
 assert(q.writes>10 and q.tones>10 and q.ticks>=90,'Water playback '..view())
 finish(true,'5-2 pipe to live water music')
'''


def controller(image):
    text=A.water(image,Prev.roster(C.parent())[NAME],'pipe')
    text=A.once(text,' press(\'down\')\n for i=1,5 do press(\'right\')end',
                " press('a');press('down')\n for i=1,17 do press('right')end")
    text=A.once(text,"0x25 and r('CheatInvincible')==0,'2-2 only'","0x31 and r('CheatInvincible')==1,'5-2 with invincibility'")
    s=text.index(" if C.room=='intro' then")
    e=text.index('\nend)\nemu.addEventCallback',s)
    text=text[:s]+PLAY+text[e:]
    Prev.LuaRuntime().compile(text)
    return text


def run(mode='candidate',out=OUT):
    assert mode in ('candidate','downloads')
    installed=B.ROM.read_bytes()
    raw=C.parent()
    image=C.compose(raw)
    assert C.H(image)==A.PIN and installed==(image if mode=='downloads' else raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(passed=False,name=NAME,mode=mode,invincibility=True,
           bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in (__file__,A.__file__,C.__file__)})
    try:
        text=controller(image)
        target.write_bytes(image)
        script.write_bytes(text.encode())
        result=q['result']=B.Native.run(script,B.ROM if mode=='downloads' else target,B.SHARED/'capture',
                                      A.PIN,120,long_no_capture=True)
        print(result['receipt'],flush=True)
        assert result['passed'] and not result['images'] and not result['outputs_written']
        q['passed']=True
    finally:
        script.write_bytes(previous)
        target.write_bytes(installed)
        assert target.read_bytes()==B.ROM.read_bytes()==installed and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('AREA_WATER_PIPE',q['passed'],C.H(out.read_bytes()),flush=True)
    return q


if __name__=='__main__':
    run()
