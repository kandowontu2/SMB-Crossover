"""Real menu and initial lives-screen screenshots; two images per native run."""
import json
import importlib
import sys
from pathlib import Path
from hashlib import sha256
import trace_gb_audio_1214 as T
import run_sound_menu_current_1130 as Menu


def name_glyphs(tiles):
    """Compare the displayed name; preserve every letter and internal space."""
    tiles=list(tiles)
    while tiles and tiles[0]==36:tiles.pop(0)
    while tiles and tiles[-1]==36:tiles.pop()
    return tiles


def stage_display_contract(name,row,menu,stage,values):
    """Keep canonical names except for the source-owned native HUD cells.

    These are narrow payload checks, not an exemption for a whole owner or
    HUD row. All canonical-name cells outside the authored packet stay exact.
    """
    menu,stage=list(menu),list(stage)
    canonical=bool(menu)and name_glyphs(menu)==name_glyphs(stage[:18])
    if canonical:return dict(passed=True,kind='canonical_name',canonical_name_exact=True)
    assert len(menu)==16 and len(stage)==32,('Incomplete stage name observation',name)
    expected=menu+[36]
    def patch(start,data,source):
        wanted=expected[:];wanted[start-1:start-1+len(data)]=data
        return dict(passed=stage[1:18]==wanted,kind='native_HUD_override',
            canonical_name_exact=False,PPU_start=0x2040+start,payload=data,
            source=source,all_other_canonical_name_cells_exact=all(
                stage[i]==expected[i-1]for i in range(1,18)if not start<=i<start+len(data)))
    def decimal3(value):return [value//100,(value//10)%10,value%10]
    if name=='ZELDA II LINK':
        assert values.get('Z2HudCacheValid')==1,('Unpublished Zelda II HUD cache',values)
        data=[17,25]+decimal3(values['Z2HudCacheHp'])+[36,22,25]+decimal3(values['Z2HudCacheMp'])+[36]*3
        return patch(2,data,'src/zelda2_link_ui.s:Z2Hud ($2042,14), HPddd MPddd')
    if name in('CHIP','DALE'):
        return patch(11,[36,17,25,values['CdHealth']],
            'src/chip_hud_queue.s:CdQueueHud ($204B,4)')
    if name=='DARKWING DUCK':
        gas=values['DwGas'];mode=values['DwAdaptor']if values['DwMode']&1 else 0
        assert mode in range(4),('Typed Darkwing HUD mode',mode)
        return patch(9,[17,values['DwHealth'],36,16,gas//10,gas%10,36,[23,17,10,29][mode]],
            'src/darkwing_pickups.s:DwHud ($2049,8)')
    # The current legacy inventory owners can publish only the seven-cell
    # weapon meter here. Roll/Z2/private owners bypass this old inventory;
    # owner-specific packets above are checked before this base-ID route.
    if row['raw']in(1,2,3,4,5,9,10,11):
        ammo=values['InvHudAmmo'];segments=(0 if ammo==255 else ammo)>>3;data=[]
        for _ in range(7):
            data.append(47 if segments>=2 else 46 if segments else 36)
            segments=max(0,segments-2)
        return patch(10,data,'src/inventory.s:InventoryHud::Meter ($204A,7)')
    return dict(passed=False,kind='unexpected_stage_name_change',canonical_name_exact=False)


def hud_source_check(output):
    """Bound the HUD exception cells to current source, without Mesen."""
    raw=T.B.ROM.read_bytes();bundle=Menu.E.W.Symbols.bundle();bindings=[]
    for name,start,end in (('Z2Hud',0,465),('CdQueueHud',0,56),('DwHud',0,115),('InventoryHud',59,350)):
        symbol=bundle['syms'][name];segment=bundle['segs'][symbol['seg']]
        at=int(segment['ooffs'])+int(symbol['val'],0)-int(segment['start'],0)+start
        blob=raw[at:at+end-start]
        assert blob==bundle['raw'][at:at+end-start],('Native HUD publisher binding changed',name,start,end)
        bindings.append(dict(name=name,function_offsets=[start,end],file_offset=at,bytes=end-start,SHA256=sha256(blob).hexdigest()))
    fields=('Z2HudCacheValid','Z2HudCacheHp','Z2HudCacheMp','CdHealth','DwHealth','DwGas','DwMode','DwAdaptor','InvHudAmmo')
    addresses={n:Menu.E.W.address(bundle,n)for n in fields}
    # Recheck the root's real initial-stage Zelda row against the authored
    # cold HP/MP values. Do not manufacture a replacement native receipt.
    records=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes());witnesses=[]
    for image,rows in (item for group in ('lives_native_transitions','lives_native_settled')for item in records.get(group,{}).items()):
        row=rows.get('ZELDA II LINK',{}).get('receipt',{}).get('qm',{})
        menu=row.get('menu_name_tiles',[]);stage=row.get('stage_top_name_row',[])
        if len(menu)!=16 or len(stage)!=32 or stage[2:16]!=[17,25,1,2,7,36,22,25,1,2,7,36,36,36]:continue
        values=dict(Z2HudCacheValid=1,Z2HudCacheHp=127,Z2HudCacheMp=127)
        result=stage_display_contract('ZELDA II LINK',{'raw':4},menu,stage,values)
        assert result['passed'],('Actual root Zelda stage display',image,result)
        bad=stage[:];bad[16]=10 if stage[16]!=10 else 11
        assert not stage_display_contract('ZELDA II LINK',{'raw':4},menu,bad,values)['passed']
        witnesses.append(dict(image_SHA256=image,authored_initial_HP=127,authored_initial_MP=127,
            exact_root_row_passed=True,non_HUD_corruption_rejected=True,
            scope='Existing real root capture; the old observer did not snapshot HUD caches. New native rerun must supply the live cache fields.'))
    assert witnesses,'Expected retained root Zelda native stage-row witness'
    result=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,ROM_SHA256=sha256(raw).hexdigest(),
        source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),current_publisher_bindings=bindings,
        native_snapshot_fields=addresses,actual_Zelda_root_witnesses=witnesses,
        HUD_overrides=dict(ZeldaII=['2042..204F','HPddd MPddd and three spaces'],ChipDale=['204B..204E','space HP health'],
            Darkwing=['2049..2050','H health space G gas2 space adaptor'],legacy_inventory=['204A..2050','exact seven-cell ammo meter']),
        strict_name_owners='All others including Sunny. CV3/River City/Mac/TMNT/SMB3/Parodius health meters occupy higher HUD rows, not2041..2051.',
        canonical_menu_and_lives_assertions_unchanged=True,native_updated_observer_qualification_pending=True)
    path=Path(output)/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Lives_native_HUD_observer_1214']=result
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('LIVES_NATIVE_HUD_OBSERVER_SOURCE',len(bindings),len(witnesses),flush=True)


def controller(raw,row,diagnostic=False,transition=False,settled=False,walk=False,foot=False):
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
local controllerRead=false
emu.addMemoryCallback(guarded(function()controllerRead=true end),emu.callbackType.read,0x4016)
local function loadingConstructor(a)
 if not lifeArmed then return end
 local p=emu.convertAddress(a)
 if not p then return end
 if a==0xa154 and p.memType==emu.memType.nesPrgRom and p.address==62*8192+0x154
 or a==0xd900 and p.memType==emu.memType.nesWorkRam and p.address==4*8192+0x1900 then
  qm.loading_constructors=qm.loading_constructors or {}
  if #qm.loading_constructors<8 then
   local cookie={};for i=0,3 do cookie[#cookie+1]=emu.read(4*8192+0x1ff0+i,emu.memType.nesWorkRam)end
   qm.loading_constructors[#qm.loading_constructors+1]={PC=a,frame=frame,cycle=emu.getState()['cpu.cycleCount'],cookie=cookie,owner=r(0x6002),menu=r(0x6004)}
  end
 end
end
for _,entry in ipairs({0xa154,0xd900})do
 emu.addMemoryCallback(guarded(loadingConstructor),emu.callbackType.exec,entry)
end
emu.addMemoryCallback(guarded(function(a,v)
 hardwareMask=v
 if lifeSeen then
  local s=emu.getState();local pc=s['cpu.pc'];local p=pc and emu.convertAddress(pc)
  qm.recent_lives_mask_writes=qm.recent_lives_mask_writes or {}
  local list=qm.recent_lives_mask_writes
  if #list>=12 then table.remove(list,1)end
  local point={value=v,frame=frame,scanline=s['ppu.scanline'],PC=pc,physical_type=p and p.memType,physical_address=p and p.address}
  list[#list+1]=point
  if v&24~=0 then
   qm.first_lives_mask_enables=qm.first_lives_mask_enables or {}
   if #qm.first_lives_mask_enables<4 then qm.first_lives_mask_enables[#qm.first_lives_mask_enables+1]=point end
  end
 end
end),emu.callbackType.write,0x2001)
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
    if foot:
        text=text.replace(' identity()\n qm.menu_name_tiles={}',
            ' identity()\n for n=1,8 do coroutine.yield()end\n qm.menu_name_tiles={}',1)
    if walk:
        walk_observer='''local walkActive=false
emu.addEventCallback(guarded(function()
 if not walkActive then return end
 local p=emu.getScreenBuffer();local h=2166136261
 for y=144,195 do for x=112,147 do h=((h~p[y*256+x+1])*16777619)&0xffffffff end end
 local key=string.format('%08x',h);local q=qm.walk_preview
 q.frames=q.frames+1;q.pose_counts[key]=(q.pose_counts[key]or 0)+1
end),emu.eventType.endFrame)
'''
        text=text.replace(marker,walk_observer+'\n'+marker,1)
        text=text.replace(' identity()\n qm.menu_name_tiles={}',
            " identity()\n qm.walk_preview={frames=0,pose_counts={},pixel_rect={112,144,147,195}}\n walkActive=true;for n=1,40 do coroutine.yield()end;walkActive=false\n qm.menu_name_tiles={}",1)
    frame=" frame=frame+1;assert(frame<=2000,'Physical bound')"
    assert text.count(frame)==1
    text=text.replace(frame,frame+'''
 if lifeArmed then
  local phase=not lifeSeen and 'before_lives' or qm.first_stage_frame and 'stage' or qm.first_hardware_visible_frame and 'visible_lives' or 'loading_lives'
  qm.controller_frame_phases=qm.controller_frame_phases or {}
  local q=qm.controller_frame_phases[phase] or {frames=0,input_free_frames=0}
  q.frames=q.frames+1;if not controllerRead then q.input_free_frames=q.input_free_frames+1 end
  if not lifeSeen then
   local pc=emu.getState()['cpu.pc'];local p=emu.convertAddress(pc)
   local key=p and(tostring(p.memType)..':'..tostring(p.address//256))or string.format('%04x',pc)
   qm.loading_PC_pages=qm.loading_PC_pages or {};qm.loading_PC_pages[key]=(qm.loading_PC_pages[key]or 0)+1
   if not qm.loading_kernel_prefix and p and p.memType==emu.memType.nesWorkRam and p.address//256==64 then
    local bytes={};for i=0,127 do bytes[#bytes+1]=string.format('%02x',emu.read(2*8192+i,emu.memType.nesWorkRam))end
    qm.loading_kernel_prefix=table.concat(bytes)
   end
   if p and p.memType==emu.memType.nesWorkRam and p.address//256>=56 and p.address//256<=58 then
    qm.loading_kernel_code=qm.loading_kernel_code or {}
    local page=p.address//256
    if not qm.loading_kernel_code[tostring(page)]then
     local bytes={};for i=0,63 do bytes[#bytes+1]=string.format('%02x',emu.read(page*256+i,emu.memType.nesWorkRam))end
     qm.loading_kernel_code[tostring(page)]={CPU_PC=pc,physical_page=page,first_frame=frame,code_prefix=table.concat(bytes)}
    end
   end
  end
  qm.controller_frame_phases[phase]=q
 end
 controllerRead=false
 local visibleLives=lifeSeen and r(0x77a)&24~=0
 for i,tile in ipairs({0x20,0x18,0x1b,0x15,0x0d})do
  visibleLives=visibleLives and emu.read(0x214a+i,emu.memType.nesPpuDebug)==tile
 end
 if visibleLives and hardwareMask&24~=0 and not qm.first_hardware_visible_frame then qm.first_hardware_visible_frame=frame end
 if visibleLives then
  lifeFrames=lifeFrames+1
  if lifeFrames==2 then
   local frozenCHR={};for key,value in pairs(chrRegs)do frozenCHR[key]=value end
   qm.lives={frame=frame,owner=r(0x6002),normal_NMI_observed=lifeReady,visible_WORLD_text=visibleLives,mask=r(0x77a),screen_task=r(0x73f),screen_timer=r(0x79d),CHR=frozenCHR,hardware_oam={},palette={},top_name_row={},world_name_row={},software_VRAM_queue={}}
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
  qm.stage_hud_values={HUD_VALUES}
  finish(true,'Actual lives screen through first four ordinary stage Main completions; intentional timer hold reported separately');return
 end""",1)
        fields=('Z2HudCacheValid','Z2HudCacheHp','Z2HudCacheMp','CdHealth','DwHealth','DwGas','DwMode','DwAdaptor','InvHudAmmo')
        def hud_read(n):
            at=Menu.E.W.address(bundle,n)
            return ('emu.read('+str(at&8191)+',emu.memType.nesWorkRam)'if 0x6000<=at<0x8000 else'r('+str(at)+')')
        text=text.replace('HUD_VALUES',','.join(n+'='+hud_read(n)for n in fields))
    return text


def main(names):
    diagnostic='--diagnostic'in names
    transition='--transition'in names
    canonical='--canonical'in names
    settled='--settled'in names
    walk='--walk'in names
    foot='--foot'in names
    foot_review='--allow-foot-review'in names
    installed='--downloads'in names
    assert not(walk and foot),'Walking alternative and all101 alignment are separate compositions'
    assert not(diagnostic and transition)
    names=[name for name in names if name not in ('--diagnostic','--transition','--canonical','--settled','--walk','--foot','--downloads','--allow-foot-review')]
    raw=T.B.ROM.read_bytes();image=raw
    if '--component'in names:
        at=names.index('--component');module=importlib.import_module(names[at+1])
        names=names[:at]+names[at+2:]
        image=module.compose(raw)
        assert module.inverse(image)==raw
    assert not installed or image==raw,'Downloads launch must test installed bytes, not a private candidate'
    rows=T.Q.R.PREV.roster(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
    key='lives_native_foot'if foot else'lives_native_walk'if walk else'lives_native_settled'if settled else'lives_native_transitions'if transition else'lives_native_diagnostics'if diagnostic else'lives_native'
    group=q.setdefault(key,{}).setdefault(T.H(image),{})
    if names==['--remaining']:
        names=[name for name in rows if name not in group or len(group[name]['images'])!=2 or not group[name]['receipt'].get('passed')][:16]
    for name in names:
        if name in group and len(group[name]['images'])!=2:
            q.setdefault('lives_native_invalid_observer_fixtures',{})[name]=group.pop(name)
    try:
        target.write_bytes(image)
        for name in names:
            script.write_text(controller(image,rows[name],diagnostic,transition,settled,walk,foot),encoding='utf8')
            response=T.B.Native.run(script,T.B.ROM if installed else target,T.B.SHARED/'capture',T.H(image),180)
            response['launch_context']='Downloads'if installed else'shared_private_candidate'
            receipt=response['receipt'];receipt.pop('audio',None)
            receipt['native_execution']={key:response[key]for key in
                ('ROM_SHA256','script_SHA256','emulator_SHA256','seconds','returncode')}
            receipt['launch_context']=response['launch_context']
            if canonical:
                state=receipt.get('qm',{})
                menu=state.get('menu_name_tiles',[])
                top=state.get('lives',{}).get('top_name_row',[])
                state['canonical_glyph_padding_exact']=menu==top[1:17]
                state['name_matches_canonical_menu']=bool(menu)and name_glyphs(menu)==name_glyphs(top[:18])
                if transition:
                    state['stage_display_contract']=stage_display_contract(name,rows[name],menu,
                        state.get('stage_top_name_row',[]),state.get('stage_hud_values',{}))
                    state['stage_name_matches_canonical_menu']=state['stage_display_contract']['canonical_name_exact']
            group[name]=dict(receipt=receipt,images=response['images'])
            if foot and response['passed']and len(response['images'])==2:
                import base64,io
                from PIL import Image
                pixels=Image.open(io.BytesIO(base64.b64decode(response['images'][0]['base64']))).convert('RGB')
                blue=pixels.getpixel((100,168));black=pixels.getpixel((16,180))
                same_floor=pixels.getpixel((100,196))==blue
                points=[(x,y)for y in range(153,200)for x in range(64,192)
                        if pixels.getpixel((x,y))!=(blue if 96<=x<160 and y>=160 else black)]
                receipt['menu_foot_pixels']=dict(blue_frame_RGB=blue,floor_matches_blue=same_floor,
                    bounds=[min(x for x,y in points),min(y for x,y in points),max(x for x,y in points),max(y for x,y in points)]if points else None,
                    scope='Actual settled native screenshot RGB compared with unchanged black/blue card backgrounds; invisible same-color sprite pixels remain source-qualified separately.')
            latest=json.loads(path.read_bytes())
            latest.setdefault(key,{}).setdefault(T.H(image),{})[name]=group[name]
            path.write_text(json.dumps(latest))
            assert response['passed']and len(response['images'])==2,(name,receipt.get('reason'))
            if foot:
                witness=receipt['menu_foot_pixels']
                correct=witness['floor_matches_blue']and witness['bounds']and witness['bounds'][3]==199
                if not foot_review:assert correct,(name,witness)
                elif not correct:print('FOOT_REVIEW_REQUIRED',name,witness,flush=True)
            if walk:
                witness=receipt['qm']['walk_preview'];assert witness['frames']==40,witness
                if name in('MARIO','MEGA MAN'):assert len(witness['pose_counts'])>=3,(name,witness)
                if name=='LUIGI':assert len(witness['pose_counts'])==1,(name,witness)
            if transition:assert receipt.get('qm',{}).get('lives_to_stage_frames')is not None,(name,'Missing true stage Main witness')
            if canonical:assert receipt['qm']['name_matches_canonical_menu'],(name,'Lives name differs from actual character-select name')
            if canonical and transition:assert receipt['qm']['stage_display_contract']['passed'],(name,'Gameplay display differs from canonical name plus source-owned native HUD',receipt['qm']['stage_display_contract'])
            print(name,'menu/lives captured',flush=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':
    if '--source-hud-check'in sys.argv:
        assert sys.argv[1:]and'--output'in sys.argv
        hud_source_check(sys.argv[sys.argv.index('--output')+1])
    else:main(sys.argv[1:])
