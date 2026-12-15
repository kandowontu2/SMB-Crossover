"""Controller-only BGM browsing checks; aggregate counters, no capture files."""
import json
import importlib
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import run_sound_menu_current_1130 as Menu
import wait_for_native_title_1214 as Title


def controller(raw,held=False,focus=False):
    text=Menu.controller(raw)
    text=text.replace('local function r(n)',
        'L.SoundTestIndex='+str(Menu.E.W.address(Menu.E.W.Symbols.bundle(),'SoundTestIndex'))+'\nlocal function r(n)',1)
    text=text.replace('local results={}','local results={}\nlocal navigationDiagnostics={}',1)
    text=text.replace('characters=#results,results=results,','characters=#results,results=results,navigation_diagnostics=navigationDiagnostics,',1)
    text=text.replace("local function r(n)return emu.read(assert(L[n],n),emu.memType.nesDebug)end", "local function r(n)local a=assert(L[n],n);if a>=0x6000 and a<0x8000 then return emu.read(a&8191,emu.memType.nesWorkRam)end;return emu.read(a,emu.memType.nesDebug)end")
    start=text.index('local task=coroutine.create(function()')
    end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    task='''local nav=nil
local hardwareMask=0
local controllerReads=0
local function Eview()local p=emu.convertAddress(0xe000);return p and p.address//8192 or -1 end
local pendingNMI=nil
local chrUpper,chrMode,chrRegs=0,0,{}
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then chrUpper=v&3
 elseif a==0x5101 then chrMode=v
 elseif a>=0x5120 and a<=0x512b then chrRegs[tostring(a)]=v+256*chrUpper end
end),emu.callbackType.write,0x5101,0x5130)
emu.addMemoryCallback(guarded(function()
 pendingNMI=nil
 if not nav or emu.read(0x139,emu.memType.nesDebug)&128~=0 or emu.read(0x4af,emu.memType.nesDebug)==0 then return end
 if nav.critical_flushes and #nav.critical_flushes>=4 then return end
 local s=emu.getState();pendingNMI={entry_cycle=s['cpu.cycleCount'],entry_scanline=s['ppu.scanline'],E=Eview(),
  target_hero=r('SoundTestHero'),queue_offset=emu.read(0x4ae,emu.memType.nesDebug),queue={},CHR_state_12={},CHR_metadata_15={},reload=emu.read(0x146,emu.memType.nesDebug)}
 for i=0,84 do local v=emu.read(0x4af+i,emu.memType.nesDebug);pendingNMI.queue[#pendingNMI.queue+1]=v end
 for i=0,11 do pendingNMI.CHR_state_12[#pendingNMI.CHR_state_12+1]=emu.read(0x147+i,emu.memType.nesDebug)end
 for i=0,14 do pendingNMI.CHR_metadata_15[#pendingNMI.CHR_metadata_15+1]=emu.read(0x13e0+i,emu.memType.nesWorkRam)end
end),emu.callbackType.exec,NMI_ENTRY)
emu.addMemoryCallback(guarded(function()controllerReads=controllerReads+1 end),emu.callbackType.read,0x4016)
local function chromePixels()
 local h=2166136261;local p=emu.getScreenBuffer()
 for y=0,239 do
  if y<48 or y>=216 then
   for x=0,255 do h=((h~p[y*256+x+1])*16777619)&0xffffffff end
  end
 end
 return h
end
local function producer(a,v)
 local s=emu.getState();local pc=s['cpu.pc'];local p=pc and emu.convertAddress(pc)
 return {register=a,value=v,PC=pc,physical_type=p and p.memType,physical_address=p and p.address,scanline=s['ppu.scanline']}
end
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x2001 then hardwareMask=v end
 if not nav then return end
 if a==0x2001 then
  nav.mask_writes=nav.mask_writes+1
  if v&24==0 then
   nav.render_disable_writes=nav.render_disable_writes+1
   local line=emu.getState()['ppu.scanline']
   if line>=0 and line<240 then nav.visible_render_disable_writes=nav.visible_render_disable_writes+1 end
  end
  if v&24~=0 then
   local line=emu.getState()['ppu.scanline']
   if line>=0 and line<240 then nav.visible_render_enable_writes=nav.visible_render_enable_writes+1 end
   if pendingNMI then
    local s=emu.getState();pendingNMI.mask_enable_cycles=s['cpu.cycleCount']-pendingNMI.entry_cycle
    pendingNMI.mask_enable_scanline=line;pendingNMI.hardware_CHR={};pendingNMI.hardware_CHR_mode=chrMode
    for key,value in pairs(chrRegs)do pendingNMI.hardware_CHR[key]=value end
    nav.critical_flushes=nav.critical_flushes or {};nav.critical_flushes[#nav.critical_flushes+1]=pendingNMI;pendingNMI=nil
   end
  end
 elseif a>=0x2005 and a<=0x2007 then
  local line=emu.getState()['ppu.scanline']
  if line>=0 and line<240 then
   nav.visible_PPU_writes=nav.visible_PPU_writes+1
   if #nav.visible_write_producers<16 then nav.visible_write_producers[#nav.visible_write_producers+1]=producer(a,v)end
  end
 end
end),emu.callbackType.write,0x2001,0x2007)
emu.addMemoryCallback(guarded(function(a,v)
 if not nav then return end
 local line=emu.getState()['ppu.scanline']
 if line>=0 and line<240 then
  nav.visible_PPU_reads=nav.visible_PPU_reads+1
  if #nav.visible_read_producers<6 then nav.visible_read_producers[#nav.visible_read_producers+1]=producer(a,v)end
 end
end),emu.callbackType.read,0x2007)
emu.addEventCallback(guarded(function()
 if nav then
  nav.frames=nav.frames+1
  if chromePixels()~=nav.chrome_hash then nav.chrome_changed_frames=nav.chrome_changed_frames+1 end
  if hardwareMask&24==0 then nav.render_disabled_endframes=nav.render_disabled_endframes+1 end
 end
end),emu.eventType.endFrame)
local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real BGM Test opens')
 wait(3);navigationDiagnostics.entry_sprite_P2={}
 for i=0,2 do navigationDiagnostics.entry_sprite_P2[#navigationDiagnostics.entry_sprite_P2+1]=emu.read(0x3f19+i,emu.memType.nesPpuDebug)end
 local first=r('SoundTestHero')
 for index=1,128 do
  local hero=r('SoundTestHero')
  for _,playing in ipairs({false,true})do
   for _,direction in ipairs({'left','right','up','down'})do
    local loadWait=0
    if playing then
     press('a');wait(45)
     for n=1,600 do
      if hardwareMask&24~=0 and r('SoundTestCommand')==0 then break end
      loadWait=loadWait+1;wait(1)
     end
     assert(hardwareMask&24~=0 and r('SoundTestCommand')==0,'Actual playback loader returned before navigation')
     wait(3)
    end
    nav={hero=hero,playing=playing,direction=direction,frames=0,mask_writes=0,
     render_disable_writes=0,visible_render_disable_writes=0,visible_render_enable_writes=0,visible_PPU_writes=0,render_disabled_endframes=0,
     visible_PPU_reads=0,visible_write_producers={},visible_read_producers={},
     cold_wait_frames=loadWait,hardware_mask_at_start=hardwareMask,
     chrome_hash=chromePixels(),chrome_changed_frames=0}
    press(direction)
    nav.result_hero=r('SoundTestHero');results[#results+1]=nav;nav=nil
    -- Restore the browsing identity using its inverse, outside the sample.
    local inverse={left='right',right='left',up='down',down='up'}
    press(inverse[direction])
    assert(r('SoundTestHero')==hero,'Navigation identity restored before next sample')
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
    task=task.replace('NMI_ENTRY',str(Menu.E.W.address(Menu.E.W.Symbols.bundle(),'NonMaskableInterrupt')))
    text=text[:start]+task+text[end:]
    text=text.replace("frame<16000,'Bounded sustained playback test'", "frame<40000,'Bounded BGM navigation test'")
    if held:
        text=text.replace('    press(direction)',"    buttons={[direction]=true};wait(45);buttons={};wait(10)",1)
        text=text.replace('frame<40000','frame<80000')
    if '--cue3'in sys.argv:
        text=text.replace('    local loadWait=0',"    for n=1,16 do if r('SoundTestIndex')==3 then break end;press('right')end\n    assert(r('SoundTestIndex')==3,'Nonzero cue restored before every direction')\n    local loadWait=0",1)
    if focus:
        text=text.replace(" local first=r('SoundTestHero')", " navigationDiagnostics.to_GBPit={}\n for n=1,128 do navigationDiagnostics.to_GBPit[#navigationDiagnostics.to_GBPit+1]=r('SoundTestHero');if r('SoundTestHero')==41 then break end;press('down')end\n assert(r('SoundTestHero')==41,'GBPit stable playback identity')\n press('a');wait(180);press('start')\n navigationDiagnostics.to_Sunny={}\n for n=1,128 do navigationDiagnostics.to_Sunny[#navigationDiagnostics.to_Sunny+1]={hero=r('SoundTestHero'),kind=r('SoundTestKind'),mode=r('CrossoverMenuState'),command=r('SoundTestCommand'),playing=r('SoundTestPlaying'),mask=hardwareMask,polls=controllerReads,NmiDisable=emu.read(0x139,emu.memType.nesDebug),PC=emu.getState()['cpu.pc']};if r('SoundTestHero')==42 then break end;press('down')end\n assert(r('SoundTestHero')==42,'Sunny stable playback identity')\n local first=r('SoundTestHero')",1)
        text=text.replace("if r('SoundTestHero')==first then",'if index==1 then',1)
    if '--hero-range'in sys.argv:
        assert not focus,'Hero batches and Sunny focus are separate fixtures'
        begin,end=map(int,sys.argv[sys.argv.index('--hero-range')+1].split(':'))
        assert 0<=begin<=end<72
        text=text.replace(" local first=r('SoundTestHero')",
            f" for n=1,{begin} do press('down')end\n local first=r('SoundTestHero')",1)
        text=text.replace("if r('SoundTestHero')==first then",f'if index=={end-begin+1} then',1)
    text=text.replace("PC=emu.getState()['cpu.pc']};if r('SoundTestHero')==42", "PC=emu.getState()['cpu.pc'],E=Eview()};if r('SoundTestHero')==42",1)
    return Title.apply(text)


def main():
    raw=T.B.ROM.read_bytes()
    image=raw
    held='--held'in sys.argv
    focus='--sunny-only'in sys.argv
    if '--component'in sys.argv:
        module=importlib.import_module(sys.argv[sys.argv.index('--component')+1])
        image=module.compose(raw)
        assert module.inverse(image)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        target.write_bytes(image)
        script.write_text(controller(image,held,focus),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),360 if held else 240,long_no_capture=held)
        assert not response['images']
        path=Path('build/global-lag-1214/dispatch.json')
        q=json.loads(path.read_bytes())
        bucket='BGM_navigation_sunny_cue3_native'if focus and '--cue3'in sys.argv else'BGM_navigation_cue3_native'if '--cue3'in sys.argv else'BGM_navigation_sunny_held_native'if focus else'BGM_navigation_held_native'if held else'BGM_navigation_native'
        hero_range=sys.argv[sys.argv.index('--hero-range')+1]if '--hero-range'in sys.argv else None
        if hero_range:bucket='BGM_navigation_batches_native'
        records=q.setdefault(bucket,{}).setdefault(T.H(image),{})if hero_range else q.setdefault(bucket,{})
        record_key=hero_range or T.H(image)
        old=records.get(record_key)
        if old and old.get('fixture_revision')!=7:
            q.setdefault('BGM_navigation_prior_fixtures',{})[bucket+':'+str(old.get('fixture_revision',1))+':'+T.H(image)]=old
        response['receipt']['fixture_revision']=7
        response['receipt']['native_execution']={key:response[key]for key in
            ('ROM_SHA256','script_SHA256','emulator_SHA256','seconds','returncode')}
        response['receipt']['identity_scope']='Physical WRAM0 browser variables, including temporary cold-loader mappings; playback retriggered before each direction.'
        response['receipt']['hero_range']=hero_range
        records[record_key]=response['receipt']
        path.write_text(json.dumps(q))
        assert response['passed'],response['receipt']['reason']
        rows=response['receipt']['results']
        if hero_range:
            begin,end=map(int,hero_range.split(':'));expected=end-begin+1
            assert len(rows)==expected*8 and len({row['hero']for row in rows})==expected
        offenders=[dict(hero=r['hero'],playing=r['playing'],direction=r['direction'],
                        counters={key:r[key]for key in ('chrome_changed_frames','render_disabled_endframes',
                            'visible_render_disable_writes','visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')})
                   for r in rows if any(r[key]for key in ('chrome_changed_frames','render_disabled_endframes',
                       'visible_render_disable_writes','visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads'))]
        response['receipt']['Dpad_flicker_check']=dict(passed=not offenders,offenders=offenders,
            scope='Every observed physical frame: fixed header/footer pixels, actual rendering mask, visible PPU access. Character picture atomicity is checked separately.')
        path.write_text(json.dumps(q))
        assert not offenders,('D-pad flicker or unsafe visible PPU access',offenders[:8])
        print(json.dumps(dict(ROM=T.H(image),samples=len(rows),held=held,
            render_disable_writes=sum(r['render_disable_writes']for r in rows),
            disabled_endframes=sum(r['render_disabled_endframes']for r in rows),
            visible_PPU_writes=sum(r['visible_PPU_writes']for r in rows))))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
        assert target.read_bytes()==raw


if __name__=='__main__':main()
