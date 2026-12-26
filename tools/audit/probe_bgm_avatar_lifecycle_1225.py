"""Root-run controller-only BGM transition observer; no pictures/state repair.

The check-only mode compiles Lua and binds current labels without launching
Mesen. Native mode is exclusively for the root-owned emulator queue.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,importlib,json
import run_sound_menu_current_1130 as Menu
import wait_for_native_title_1214 as Title
import capture_lives_native_1214 as Capture
import compose_lives_music_candidate_1225 as Joined
import music_source_pin_1221 as Pin
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
KEY='BGM_avatar_transition_observer_static_1225'
HEROES=(66,67,70,71,42,61,65,41)

WATCH=r'''
local portraitRow=nil
local hmask,hctrl,hupper,hmode,lastCHRset=0,0,0,3,0
local chrRegs={};for i=0,11 do chrRegs[i]=0 end
local function rb(a)
 return emu.read(a>=0x6000 and a<0x8000 and a&8191 or a,
  a>=0x6000 and a<0x8000 and emu.memType.nesWorkRam or emu.memType.nesDebug)
end
local function hexbytes(a,n,kind)
 local out={};for i=0,n-1 do out[#out+1]=string.format('%02x',emu.read(a+i,kind))end
 return table.concat(out)
end
local function hbyte(h,v)return ((h~v)*16777619)&0xffffffff end
local function point()
 local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
 return {frame=frame,cycle=s['cpu.cycleCount'],scanline=s['ppu.scanline'],dot=s['ppu.cycle'],
  PC=s['cpu.pc'],physical_type=p and p.memType,physical_address=p and p.address}
end
local function avatarPixels()
 -- Actual8x16 sprite CHR registers, hardware OAM, palette and the first8
 -- sprites on each scanline. This is a sprite projection, not canonical art.
 assert(hmode==3,'Current native MMC5 CHR1K mode')
 assert(hctrl&32~=0,'Current native8x16 portrait sprites')
 local pixels,occupancy={},{};local visible=0
 for slot=0,63 do
  local y=emu.read(4*slot,emu.memType.nesSpriteRam)
  local t=emu.read(4*slot+1,emu.memType.nesSpriteRam)
  local a=emu.read(4*slot+2,emu.memType.nesSpriteRam)
  local x=emu.read(4*slot+3,emu.memType.nesSpriteRam)
  if y<239 then
   visible=visible+1
   for dy=0,15 do
    local yy=y+1+dy
    if yy<240 then
     occupancy[yy]=(occupancy[yy]or 0)+1
     if occupancy[yy]<=8 then
      local sy=a&128~=0 and 15-dy or dy
      local address=(t&1)*4096+(t&254)*16+(sy>=8 and 16 or 0)+(sy%8)
      local page=assert(chrRegs[address//1024])
      local at=page*1024+address%1024
      local lo=emu.read(at,emu.memType.nesChrRom);local hi=emu.read(at+8,emu.memType.nesChrRom)
      for dx=0,7 do
       local xx=x+dx;local bit=a&64~=0 and dx or 7-dx
       local code=((lo>>bit)&1)+2*((hi>>bit)&1)
       local k=yy*256+xx
       if xx<256 and code~=0 and pixels[k]==nil then
        pixels[k]=emu.read(0x3f10+(a&3)*4+code,emu.memType.nesPpuDebug)
       end
      end
     end
    end
   end
  end
 end
 local hash,opaque=2166136261,0
 for y=0,239 do for x=0,255 do
  local color=pixels[y*256+x]
  if color~=nil then opaque=opaque+1;hash=hbyte(hbyte(hbyte(hash,y),x),color)end
 end end
 return hash,opaque,visible
end
local function screenAvatar()
 local screen=emu.getScreenBuffer();assert(#screen==256*240)
 local hash=2166136261
 for y=64,143 do for x=64,191 do hash=hbyte(hash,screen[y*256+x+1])end end
 return hash
end
local function snapshot()
 local s=point();s.hero=rb(0x73c9);s.kind=rb(0x73ca);s.index=rb(0x73cb)
 s.playing=rb(0x73cc);s.command=rb(0x73cd);s.menu=rb(0x7307);s.pressed=rb(0x7308)
 s.cache=rb(0x2ff);s.pending=rb(0x2fb);s.reload=rb(0x146);s.disable=rb(0x775);s.nmi_disable=rb(0x139)
 s.mask=hmask;s.ctrl=hctrl;s.chr_upper=hupper;s.chr_mode=hmode;s.last_CHR_set=lastCHRset
 s.logical_CHR={};s.hardware_CHR={};s.mapper_CHR={};s.maps={}
 for i=0,11 do s.logical_CHR[i+1]=rb(0x147+i);s.hardware_CHR[i+1]=chrRegs[i]end
 local state=emu.getState();for i=0,7 do s.mapper_CHR[i+1]=state['mapper.chrBanks'..i]end
 for _,pc in ipairs({0x8000,0xa000,0xc000,0xe000})do
  local p=emu.convertAddress(pc);s.maps[#s.maps+1]={type=p and p.memType,address=p and p.address}
 end
 s.CHR_metadata=hexbytes(0x13e0,15,emu.memType.nesWorkRam)
 s.hardware_OAM=hexbytes(0,256,emu.memType.nesSpriteRam)
 s.foreground_OAM=hexbytes(0x200,256,emu.memType.nesDebug)
 s.palette=hexbytes(0x3f00,32,emu.memType.nesPpuDebug)
 s.name=hexbytes(0x2068,16,emu.memType.nesPpuDebug)
 s.queue_offset=rb(0x4ae);s.queue_first=rb(0x4af)
 assert(s.queue_offset<=84,'Native queue remains within85B')
 s.queue=hexbytes(0x4af,s.queue_offset+1,emu.memType.nesDebug)
 s.sprite_hash,s.sprite_opaque,s.visible_parts=avatarPixels()
 s.screen_avatar_hash=screenAvatar()
 return s
end
local function stateKey(s)
 return json({s.hero,s.kind,s.index,s.playing,s.command,s.menu,s.cache,s.pending,s.reload,s.disable,s.nmi_disable,
  s.mask,s.ctrl,s.chr_upper,s.chr_mode,s.last_CHR_set,s.logical_CHR,s.hardware_CHR,s.CHR_metadata,
  s.hardware_OAM,s.foreground_OAM,s.palette,s.name,s.queue,s.maps,s.screen_avatar_hash})
end
local function observe(reason)
 local row=portraitRow;if not row then return end
 local s=snapshot();local key=stateKey(s);local id=row.lookup[key]
 if not id then
  assert(#row.states<192,'Bounded unique transition states')
  id=#row.states+1;row.lookup[key]=id;row.states[id]=s
 end
 local last=row.events[#row.events]
 if last and last.state==id and last.reason==reason then last.last_frame=frame;last.count=last.count+1
 else
  assert(#row.events<768,'Bounded transition event transcript')
  row.events[#row.events+1]={state=id,reason=reason,first_frame=frame,last_frame=frame,count=1}
 end
 if reason=='endFrame'then
  row.physical_frames=row.physical_frames+1
  if hmask&24==0 then row.blackout_frames=row.blackout_frames+1 end
  if s.command==0 and s.pending&128==0 and s.reload==0 and s.disable==0 and s.queue_first==0 and hmask&24~=0 then
   if row.last_stable==key then row.stable=row.stable+1 else row.stable=1;row.last_stable=key end
  else row.stable=0;row.last_stable=nil end
 end
 return s,id
end
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5101 then hmode=v&3
 elseif a==0x5130 then hupper=v&3
 elseif a>=0x5120 and a<=0x512b then chrRegs[a-0x5120]=(v&255)+hupper*256;lastCHRset=a<=0x5127 and 0 or 1 end
end),emu.callbackType.write,0x5101,0x5130)
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x2000 then hctrl=v else hmask=v end
 if portraitRow then
  local row=portraitRow;row.mask_ctrl_writes=row.mask_ctrl_writes+1
  if #row.mask_ctrl_events<64 then local p=point();p.address=a;p.value=v;row.mask_ctrl_events[#row.mask_ctrl_events+1]=p end
  if a==0x2001 and v&24~=0 then observe('render-enable')end
 end
end),emu.callbackType.write,0x2000,0x2001)
local function ppuAccess(a,v,kind)
 local row=portraitRow;if not row then return end
 local p=point()
 if hmask&24~=0 and p.scanline>=0 and p.scanline<240 then
  row.visible_PPU_accesses=row.visible_PPU_accesses+1
  if #row.first_visible_PPU_accesses<8 then p.address=a;p.value=v;p.kind=kind;row.first_visible_PPU_accesses[#row.first_visible_PPU_accesses+1]=p end
 end
end
emu.addMemoryCallback(guarded(function(a,v)ppuAccess(a,v,'write')end),emu.callbackType.write,0x2005,0x2007)
emu.addMemoryCallback(guarded(function(a,v)ppuAccess(a,v,'read')end),emu.callbackType.read,0x2007)
for name,pc in pairs(C.avatar_music_labels)do
 emu.addMemoryCallback(guarded(function(a)
  if not portraitRow then return end
  local p=emu.convertAddress(a)
  if p and p.memType==emu.memType.nesPrgRom and p.address//8192==14 then
   local row=portraitRow;row.loader_entries[name]=(row.loader_entries[name]or 0)+1
   if #row.loader_points<24 then local s,id=observe('loader-'..name);row.loader_points[#row.loader_points+1]={name=name,state=id,point=point()}end
  end
 end),emu.callbackType.exec,pc)
end
emu.addEventCallback(guarded(function()if portraitRow then observe('endFrame')end end),emu.eventType.endFrame)
local function tap(keys)
 buttons={};for _,key in ipairs(keys)do buttons[key]=true end
 wait(2);buttons={};wait(1)
end
local function settle()
 for n=1,900 do
  if portraitRow and portraitRow.stable>=3 then return end
  if not portraitRow and rb(0x73cd)==0 and rb(0x2fb)&128==0 and rb(0x146)==0 and rb(0x775)==0 and rb(0x4af)==0 and hmask&24~=0 then wait(3);return end
  wait(1)
 end
 error('Native BGM transition did not settle')
end
local observedReferences={}
local function operation(label,keys,continuity)
 settle()
 local row={label=label,keys=keys,states={},events={},lookup={},physical_frames=0,blackout_frames=0,stable=0,
  mask_ctrl_writes=0,mask_ctrl_events={},visible_PPU_accesses=0,first_visible_PPU_accesses={},loader_entries={},loader_points={}}
 portraitRow=row;results[#results+1]=row;row.before=observe('before-input')
 tap(keys);settle();row.after=observe('settled');portraitRow=nil
 row.lookup=nil;row.last_stable=nil
 row.first_incomplete_visible_state=nil;row.incomplete_visible_states=0
 for _,event in ipairs(row.events)do
  local s=row.states[event.state]
  if s.mask&24~=0 and(event.reason=='render-enable'or event.reason=='endFrame')then
   local allowed=continuity and s.sprite_hash==row.before.sprite_hash or(not continuity and(s.sprite_hash==row.before.sprite_hash or s.sprite_hash==row.after.sprite_hash))
   if not allowed then row.incomplete_visible_states=row.incomplete_visible_states+event.count;row.first_incomplete_visible_state=row.first_incomplete_visible_state or{state=event.state,event=event}end
  end
 end
 row.continuity_required=continuity
 row.continuity_passed=not continuity or row.before.sprite_hash==row.after.sprite_hash
 local key=row.after.hero..':'..row.after.kind;local previous=observedReferences[key]
 row.revisit_reference_available=previous~=nil
 row.revisit_reference_equal=not previous or previous.sprite_hash==row.after.sprite_hash
 if not previous then observedReferences[key]={sprite_hash=row.after.sprite_hash,name=row.after.name,source_result=#results}end
 row.observed_identity_reference=observedReferences[key]
 portraitDiagnostic.blackout_frames=portraitDiagnostic.blackout_frames+row.blackout_frames
 portraitDiagnostic.incomplete_visible_states=portraitDiagnostic.incomplete_visible_states+row.incomplete_visible_states
 portraitDiagnostic.revisit_failures=portraitDiagnostic.revisit_failures+(row.revisit_reference_equal and 0 or 1)
 portraitDiagnostic.continuity_failures=portraitDiagnostic.continuity_failures+(row.continuity_passed and 0 or 1)
 print('BGM_AVATAR_TRANSITION '..label..' hero '..row.before.hero..'->'..row.after.hero..' blackout '..row.blackout_frames..' incomplete '..row.incomplete_visible_states)
 return row
end
local task=coroutine.create(function()
 wait(420);press('down');press('start');for i=1,3 do press('down')end;press('a')
 assert(r('CrossoverMenuState')==8,'Real SoundTest opens')
 for _,hero in ipairs(C.avatar_heroes)do
  for n=1,128 do if rb(0x73c9)==hero then break end;press('down')end
  settle();assert(rb(0x73c9)==hero and rb(0x73ca)==0,'Requested genuine Music identity')
  operation('hero'..hero..'-Dpad-away',{'down'},false)
  operation('hero'..hero..'-Dpad-return',{'up'},false)
  assert(rb(0x73c9)==hero,'Directory inverse returns requested identity')
  operation('hero'..hero..'-first-A',{'a'},true)
  operation('hero'..hero..'-repeat-A',{'a'},true)
  operation('hero'..hero..'-mixed-A-down',{'a','down'},false)
  operation('hero'..hero..'-mixed-return',{'up'},false)
  operation('hero'..hero..'-Start-stop',{'start'},true)
  assert(rb(0x73c9)==hero and rb(0x73cc)==0,'Stop retains actual selected identity')
 end
 portraitDiagnostic.observed_identity_references=observedReferences
 finish(true,'Bounded controller-only portrait transitions retained; observed references are not canonical art assertions')
end)
'''


def music_labels(raw):
    seal_path=ROOT/'docs/qa/lives-music-nightly-qualification-1225.json';seal=json.loads(seal_path.read_bytes())
    assert seal['qualified']and seal['candidate_SHA256']==H(raw)==PIN
    previous=bytearray(raw)
    for row in seal['record_spans']:
        at=row['offset'];old,new=bytes.fromhex(row['before_hex']),bytes.fromhex(row['after_hex'])
        assert previous[at:at+len(new)]==new;previous[at:at+len(old)]=old
    previous=bytes(previous);assert H(previous)==Joined.PIN
    normalized=Pin.normalize(previous)
    with patch.object(Pin,'read',return_value=(normalized,H(raw))):
        assert Joined.inverse(raw)==previous
        p=Joined.F.program()
    labels={name:p['obj']['symbols'][name]for name in ('LoadIfNeeded','Cold','Restore')}
    return labels,dict(installed=H(raw),local_inverse=H(previous),normalized=H(normalized),seal_SHA256=H(seal_path.read_bytes()),
        exact_current_program_labels=labels,joined_source_SHA256=H(Path(Joined.__file__).read_bytes()),
        program_source_SHA256=H(p['source'].encode()),frozen_fast_source_SHA256=H(Path(Joined.F.__file__).read_bytes()))


def controller(raw,parent,heroes):
    labels,binding=music_labels(parent);text=Menu.controller(raw)
    extra=dict(avatar_music_labels=labels,avatar_heroes=list(heroes))
    declaration='\n'+''.join('C.'+k+'='+Menu.Current.Cadence.Previous.Timing.value(v)+'\n'for k,v in extra.items())
    at=text.index('\nlocal done=false');text=text[:at]+declaration+text[at:]
    text=text.replace('local results={}',
        'local results={}\nlocal portraitDiagnostic={blackout_frames=0,incomplete_visible_states=0,revisit_failures=0,continuity_failures=0}',1)
    text=text.replace('characters=#results,results=results,','characters=#results,results=results,portrait_diagnostic=portraitDiagnostic,',1)
    text=text.replace("scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.'",
        "scope='Complete armed BGM transitions: hardware/foreground OAM, physical/logical CHR, palettes, queues, mask, cache and observed identity continuity. No canonical avatar or full raster-equivalence claim.'",1)
    old="local function r(n)return emu.read(assert(L[n],n),emu.memType.nesDebug)end"
    new="local function r(n)local a=assert(L[n],n);return emu.read(a>=0x6000 and a<0x8000 and a&8191 or a,a>=0x6000 and a<0x8000 and emu.memType.nesWorkRam or emu.memType.nesDebug)end"
    assert text.count(old)==1;text=text.replace(old,new,1)
    start=text.index('local task=coroutine.create(function()');end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    text=text[:start]+WATCH+text[end:];text=text.replace("frame<16000,'Bounded sustained playback test'","frame<40000,'Bounded BGM portrait lifecycle'")
    text=Title.apply(text);Menu.Current.Cadence.Previous.LuaRuntime().compile(text)
    assert 'emu.write'not in text and 'takeScreenshot'not in text and 'io.'not in text
    return text,binding


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    image=raw
    if a.component:
        component=importlib.import_module(a.component);image=component.compose(raw);assert component.inverse(image)==raw
    heroes=tuple(map(int,a.heroes.split(',')))if a.heroes else HEROES;assert heroes and set(heroes)<=set(HEROES)
    text,binding=controller(image,raw,heroes)
    if a.check_output:
        q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),
            parent_SHA256=H(raw),candidate_SHA256=H(image),Lua_SHA256=H(text.encode()),binding=binding,heroes=list(heroes),
            inputs='Actual controller-only title→Options→BGM; Dpad away/return, firstA/repeatA, mixedA+Down/return, Start per identity. Cold is recorded only when actual current Cold executes.',
            capture_files=0,per_frame_files=0,native_executed=False,
            bounds=dict(max_frames=40000,max_operations=7*len(heroes),max_states_per_operation=192,max_events_per_operation=768),
            scope='Prepared root-run observer; only source assembly/label binding and Lua compilation executed.')
        with patch.object(Store,'KEY',KEY):Store.save(a.check_output/'receipt.json',q)
        print('BGM_AVATAR_OBSERVER_READY',q['source_SHA256'],q['Lua_SHA256'],binding['exact_current_program_labels'],flush=True)
        return
    assert a.output,'Root native mode needs one explicit aggregate output'
    a.output.mkdir(parents=True,exist_ok=True)
    script,target=Capture.T.B.SHARED/'controller.lua',Capture.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(text,encoding='utf8')
        result=Capture.T.B.Native.run(script,target,a.output/'capture',H(image),360,long_no_capture=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    assert not result['images']
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),ROM_SHA256=H(image),
        passed=result['passed'],receipt=result['receipt'],binding=binding,
        script_SHA256=result['script_SHA256'],emulator_SHA256=result['emulator_SHA256'],seconds=result['seconds'],
        scope='Native diagnostic retained before assertions. Completed capture is not canonical-avatar certification; inspect portrait_diagnostic and complete state transitions. No emulated RAM writes, PNG/video/audio or per-frame files.')
    path=a.output/'receipt.json';temp=path.with_suffix('.tmp');temp.write_text(json.dumps(q,separators=(',',':'))+'\n');temp.replace(path)
    assert result['passed'],result['receipt'].get('reason')
    assert len(result['receipt']['results'])==7*len(heroes)
    assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
    print('BGM_AVATAR_NATIVE_OBSERVED',len(result['receipt']['results']),result['receipt']['portrait_diagnostic'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);p.add_argument('--check-output',type=Path)
    p.add_argument('--component');p.add_argument('--heroes');main(p.parse_args())
