"""Controller-only BGM browsing checks; aggregate counters, no capture files."""
import json
from pathlib import Path
import trace_gb_audio_1214 as T
import run_sound_menu_current_1130 as Menu


def controller(raw):
    text=Menu.controller(raw)
    text=text.replace("local function r(n)return emu.read(assert(L[n],n),emu.memType.nesDebug)end", "local function r(n)local a=assert(L[n],n);if a>=0x6000 and a<0x8000 then return emu.read(a&8191,emu.memType.nesWorkRam)end;return emu.read(a,emu.memType.nesDebug)end")
    start=text.index('local task=coroutine.create(function()')
    end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    task='''local nav=nil
local function chromePixels()
 local h=2166136261;local p=emu.getScreenBuffer()
 for y=0,239 do
  if y<48 or y>=216 then
   for x=0,255 do h=((h~p[y*256+x+1])*16777619)&0xffffffff end
  end
 end
 return h
end
emu.addMemoryCallback(guarded(function(a,v)
 if not nav then return end
 if a==0x2001 then
  nav.mask_writes=nav.mask_writes+1
  if v&24==0 then
   nav.render_disable_writes=nav.render_disable_writes+1
   local line=emu.getState()['ppu.scanline']
   if line>=0 and line<240 then nav.visible_render_disable_writes=nav.visible_render_disable_writes+1 end
  end
 elseif a>=0x2005 and a<=0x2007 then
  local line=emu.getState()['ppu.scanline']
  if line>=0 and line<240 then nav.visible_PPU_writes=nav.visible_PPU_writes+1 end
 end
end),emu.callbackType.write,0x2001,0x2007)
emu.addEventCallback(guarded(function()
 if nav then
  nav.frames=nav.frames+1
  if chromePixels()~=nav.chrome_hash then nav.chrome_changed_frames=nav.chrome_changed_frames+1 end
  if emu.read(0x77a,emu.memType.nesDebug)&24==0 then nav.render_disabled_endframes=nav.render_disabled_endframes+1 end
 end
end),emu.eventType.endFrame)
local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real BGM Test opens')
 local first=r('SoundTestHero')
 for index=1,128 do
  local hero=r('SoundTestHero')
  for _,playing in ipairs({false,true})do
   for _,direction in ipairs({'left','right','up','down'})do
    if playing then press('a');wait(45)end
    nav={hero=hero,playing=playing,direction=direction,frames=0,mask_writes=0,
     render_disable_writes=0,visible_render_disable_writes=0,visible_PPU_writes=0,render_disabled_endframes=0,
     chrome_hash=chromePixels(),chrome_changed_frames=0}
    press(direction)
    nav.result_hero=r('SoundTestHero');results[#results+1]=nav;nav=nil
    -- Restore the browsing identity using its inverse, outside the sample.
    local inverse={left='right',right='left',up='down',down='up'}
    press(inverse[direction])
   end
   press('start');assert(r('SoundTestPlaying')==0,'Stop responds')
  end
  press('down')
  if r('SoundTestHero')==first then
   finish(true,'All BGM identities and four D-pad directions, stopped/playing; flicker counters retained, not asserted absent');return
  end
 end
 error('Bounded BGM roster wrap')
end)
'''
    text=text[:start]+task+text[end:]
    text=text.replace("frame<16000,'Bounded sustained playback test'", "frame<40000,'Bounded BGM navigation test'")
    return text


def main():
    raw=T.B.ROM.read_bytes()
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        script.write_text(controller(raw),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(raw),240)
        assert not response['images']
        path=Path('build/global-lag-1214/dispatch.json')
        q=json.loads(path.read_bytes())
        old=q.get('BGM_navigation_native',{}).get(T.H(raw))
        if old and old.get('fixture_revision')!=3:
            q.setdefault('BGM_navigation_mapped_read_fixture',{})[T.H(raw)]=old
        response['receipt']['fixture_revision']=3
        response['receipt']['identity_scope']='Physical WRAM0 browser variables, including temporary cold-loader mappings; playback retriggered before each direction.'
        q.setdefault('BGM_navigation_native',{})[T.H(raw)]=response['receipt']
        path.write_text(json.dumps(q))
        assert response['passed'],response['receipt']['reason']
        rows=response['receipt']['results']
        print(json.dumps(dict(ROM=T.H(raw),samples=len(rows),
            render_disable_writes=sum(r['render_disable_writes']for r in rows),
            disabled_endframes=sum(r['render_disabled_endframes']for r in rows),
            visible_PPU_writes=sum(r['visible_PPU_writes']for r in rows))))
    finally:
        script.write_bytes(idle)
        assert target.read_bytes()==raw


if __name__=='__main__':main()
