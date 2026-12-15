"""Real menu and initial lives-screen screenshots; two images per native run."""
import json
import importlib
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import run_sound_menu_current_1130 as Menu


def name_glyphs(tiles):
    """Compare the displayed name; preserve every letter and internal space."""
    tiles=list(tiles)
    while tiles and tiles[0]==36:tiles.pop(0)
    while tiles and tiles[-1]==36:tiles.pop()
    return tiles


def controller(raw,row,diagnostic=False,transition=False,settled=False):
    with T.patch.object(T.Q,'WATCH','qm={}\n'):text=T.Q.controller(raw,row,0x25)
    donor=Path('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text()
    begin=donor.index("local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    helper=donor[begin:donor.index("guarded('setup'",begin)]
    bundle=Menu.E.W.Symbols.bundle()
    nmi=Menu.E.W.address(bundle,'NonMaskableInterrupt')
    pc=Menu.E.W.address(bundle,'ExitNMI')
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    memory=[0]*65536;memory[0xe000:]=raw[16+127*8192:16+128*8192]
    dis=Disassembler(MPU(memory=memory))
    for _ in range(24):
        length,_=dis.instruction_at(pc)
        if memory[pc]==0x40:break
        pc+=length
    else:raise AssertionError('Current NMI RTI')
    observer=helper+'''
local lifeArmed,lifeSeen,lifeNmi,lifeReady,lifeFrames=false,false,false,false,0
local hardwareNmiStart=nil
local hardwareMask=0
emu.addMemoryCallback(guarded(function(a,v)hardwareMask=v end),emu.callbackType.write,0x2001)
local chrUpper,chrRegs=0,{}
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then chrUpper=v&3 else chrRegs[tostring(a)]=v+256*chrUpper end
end),emu.callbackType.write,0x5120,0x5130)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeArmed and p and p.memType==emu.memType.nesPrgRom and p.address==3*8192+0x13f0 then
  lifeSeen=true;qm.lives_entry={frame=frame,cycle=emu.getState()['cpu.cycleCount'],owner=r(0x6002)}
 end
end),emu.callbackType.exec,0xb3f0)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeArmed and p and p.memType==emu.memType.nesPrgRom and p.address//8192==127 then
  if lifeSeen then hardwareNmiStart=emu.getState()['cpu.cycleCount']end
  qm.normal_E127_NMI_phases=qm.normal_E127_NMI_phases or {}
  local phase=not lifeSeen and 'before_lives' or not qm.first_stage_frame and 'lives_to_stage' or 'stage'
  local counts=qm.normal_E127_NMI_phases[phase] or {NMIs=0,busy_NMIs=0}
  counts.NMIs=counts.NMIs+1
  if r(0x139)~=0 then counts.busy_NMIs=counts.busy_NMIs+1 end
  qm.normal_E127_NMI_phases[phase]=counts
 end
 if lifeSeen and p and p.memType==emu.memType.nesPrgRom and p.address//8192==127 and r(0x139)==0 then lifeNmi=true end
end),emu.callbackType.exec,NMI_ENTRY)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if hardwareNmiStart then
  qm.max_observed_NMI_cycles=math.max(qm.max_observed_NMI_cycles or 0,emu.getState()['cpu.cycleCount']-hardwareNmiStart)
  hardwareNmiStart=nil
 end
 if lifeNmi and p and p.memType==emu.memType.nesPrgRom and p.address//8192==127 then lifeReady=true end
end),emu.callbackType.exec,NMI_RTI)
emu.addMemoryCallback(guarded(function()
 if not lifeSeen or qm.first_stage_frame then return end
 local line=emu.getState()['ppu.scanline']
 qm.lives_IRQ=qm.lives_IRQ or {calls=0,min_scanline=999,max_scanline=-999}
 local q=qm.lives_IRQ;q.calls=q.calls+1;q.min_scanline=math.min(q.min_scanline,line);q.max_scanline=math.max(q.max_scanline,line)
end),emu.callbackType.exec,IRQ_ENTRY)
emu.addMemoryCallback(guarded(function(a,v)
 if not lifeSeen or qm.first_stage_frame then return end
 local line=emu.getState()['ppu.scanline']
 qm.lives_scroll_writes=qm.lives_scroll_writes or {count=0,visible=0,min_scanline=999,max_scanline=-999}
 local q=qm.lives_scroll_writes;q.count=q.count+1;q.min_scanline=math.min(q.min_scanline,line);q.max_scanline=math.max(q.max_scanline,line)
 if line>=0 and line<240 then q.visible=q.visible+1 end
 q.last_value=v
end),emu.callbackType.write,0x2005)
'''
    observer=observer.replace('NMI_ENTRY',str(nmi)).replace('NMI_RTI',str(pc)).replace('IRQ_ENTRY',str(Menu.E.W.address(bundle,'IrqScrollSplit')))
    marker='local task=coroutine.create(function()'
    assert text.count(marker)==1
    text=text.replace(marker,observer+'\n'+marker,1)
    before=' identity()\n press(16);menuDone=true'
    assert text.count(before)==1
    text=text.replace(before," identity()\n qm.menu_name_tiles={}\n for i=0,15 do qm.menu_name_tiles[#qm.menu_name_tiles+1]=emu.read(0x2328+i,emu.memType.nesPpuDebug)end\n print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))\n lifeArmed=true\n press(16);menuDone=true",1)
    frame=" frame=frame+1;assert(frame<=2000,'Physical bound')"
    assert text.count(frame)==1
    text=text.replace(frame,frame+'''
 local visibleLives=lifeSeen and r(0x77a)&24~=0
 for i,tile in ipairs({0x20,0x18,0x1b,0x15,0x0d})do
  visibleLives=visibleLives and emu.read(0x214a+i,emu.memType.nesPpuDebug)==tile
 end
 if visibleLives then
  lifeFrames=lifeFrames+1
  if lifeFrames==2 then
   qm.lives={frame=frame,owner=r(0x6002),normal_NMI_observed=lifeReady,visible_WORLD_text=visibleLives,mask=r(0x77a),screen_task=r(0x73f),screen_timer=r(0x79d),CHR=chrRegs,hardware_oam={},palette={},top_name_row={},world_name_row={},software_VRAM_queue={}}
   qm.lives.actual_hardware_mask=hardwareMask
   for i=0,63 do
    local cell={};for j=0,3 do cell[#cell+1]=emu.read(4*i+j,emu.memType.nesSpriteRam)end
    qm.lives.hardware_oam[#qm.lives.hardware_oam+1]=cell
   end
   for i=0,8 do qm.lives.world_name_row[#qm.lives.world_name_row+1]=emu.read(0x214b+i,emu.memType.nesPpuDebug)end
   for i=0,84 do qm.lives.software_VRAM_queue[#qm.lives.software_VRAM_queue+1]=r(0x4af+i)end
   for i=0,31 do
    qm.lives.palette[#qm.lives.palette+1]=emu.read(0x3f00+i,emu.memType.nesPpuDebug)
    qm.lives.top_name_row[#qm.lives.top_name_row+1]=emu.read(0x2040+i,emu.memType.nesPpuDebug)
   end
   print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
   finish(true,'Actual selected menu and visible initial lives screen after WORLD text flush');return
  end
 end''',1)
    if diagnostic:text=text.replace('if visibleLives then','if lifeSeen and frame>=qm.lives_entry.frame+12 then',1)
    if settled:
        text=text.replace('if visibleLives then','if visibleLives and hardwareMask&24~=0 then',1)
        text=text.replace('if lifeFrames==2 then','if lifeFrames==8 then',1)
    if transition:
        # Keep the same genuine menu/lives fixture, then observe the ordinary
        # stage Main path. Intentional ScreenTimer holds are not CPU lag.
        text=text.replace('lifeArmed=true\n press(16)',"qm.confirm_frame=frame;qm.confirm_cycle=emu.getState()['cpu.cycleCount']\n lifeArmed=true\n press(16)",1)
        observer='''
local stageStart=nil
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeSeen and p and p.memType==emu.memType.nesPrgRom and p.address//8192==126 and r(0x771)==1 and r(0x773)==3 then
  stageStart=emu.getState()['cpu.cycleCount']
  if not qm.first_stage_frame then qm.first_stage_frame=frame;qm.first_stage_cycle=stageStart end
 end
end),emu.callbackType.exec,0x82d9)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if (a==0x82be or a==0x82d0) and stageStart and p and p.memType==emu.memType.nesPrgRom and p.address//8192==126 then
  qm.stage_Main_costs=qm.stage_Main_costs or {}
  qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart
  stageStart=nil
 end
end),emu.callbackType.exec,0x82be,0x82d0)
'''
        text=text.replace(marker,observer+'\n'+marker,1)
        text=text.replace("finish(true,'Actual selected menu and visible initial lives screen after WORLD text flush');return", "qm.lives_captured=true",1)
        text=text.replace(" frame=frame+1;assert(frame<=2000,'Physical bound')", """ frame=frame+1;assert(frame<=2000,'Physical bound')
 if qm.lives_captured and qm.stage_Main_costs and #qm.stage_Main_costs>=4 then
  qm.confirm_to_lives_frames=qm.lives.frame-qm.confirm_frame
  qm.lives_to_stage_frames=qm.first_stage_frame-qm.lives.frame
  qm.stage_top_name_row={}
  for i=0,31 do qm.stage_top_name_row[#qm.stage_top_name_row+1]=emu.read(0x2040+i,emu.memType.nesPpuDebug)end
  finish(true,'Actual lives screen through first four ordinary stage Main completions; intentional timer hold reported separately');return
 end""",1)
    return text


def main(names):
    diagnostic='--diagnostic'in names
    transition='--transition'in names
    canonical='--canonical'in names
    settled='--settled'in names
    assert not(diagnostic and transition)
    names=[name for name in names if name not in ('--diagnostic','--transition','--canonical','--settled')]
    raw=T.B.ROM.read_bytes();image=raw
    if '--component'in names:
        at=names.index('--component');module=importlib.import_module(names[at+1])
        names=names[:at]+names[at+2:]
        image=module.compose(raw)
        assert module.inverse(image)==raw
    rows=T.Q.R.PREV.roster(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
    group=q.setdefault('lives_native_settled'if settled else'lives_native_transitions'if transition else'lives_native_diagnostics'if diagnostic else'lives_native',{}).setdefault(T.H(image),{})
    if names==['--remaining']:
        names=[name for name in rows if name not in group or len(group[name]['images'])!=2][:16]
    for name in names:
        if name in group and len(group[name]['images'])!=2:
            q.setdefault('lives_native_invalid_observer_fixtures',{})[name]=group.pop(name)
    try:
        target.write_bytes(image)
        for name in names:
            script.write_text(controller(image,rows[name],diagnostic,transition,settled),encoding='utf8')
            response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),180)
            receipt=response['receipt'];receipt.pop('audio',None)
            if canonical:
                state=receipt.get('qm',{})
                menu=state.get('menu_name_tiles',[])
                top=state.get('lives',{}).get('top_name_row',[])
                state['canonical_glyph_padding_exact']=menu==top[1:17]
                state['name_matches_canonical_menu']=bool(menu)and name_glyphs(menu)==name_glyphs(top[:18])
                if transition:state['stage_name_matches_canonical_menu']=bool(menu)and name_glyphs(menu)==name_glyphs(state.get('stage_top_name_row',[])[:18])
            group[name]=dict(receipt=receipt,images=response['images'])
            path.write_text(json.dumps(q))
            assert response['passed']and len(response['images'])==2,(name,receipt.get('reason'))
            if transition:assert receipt.get('qm',{}).get('lives_to_stage_frames')is not None,(name,'Missing true stage Main witness')
            if canonical:assert receipt['qm']['name_matches_canonical_menu'],(name,'Lives name differs from actual character-select name')
            if canonical and transition:assert receipt['qm']['stage_name_matches_canonical_menu'],(name,'Gameplay HUD name differs from actual character-select name')
            print(name,'menu/lives captured',flush=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main(sys.argv[1:])
