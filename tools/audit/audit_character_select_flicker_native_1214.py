"""Controller-only roster navigation; aggregate frame/register evidence, no captures."""
import importlib
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import run_sound_menu_current_1130 as Menu
import wait_for_native_title_1214 as Title


def controller(raw,phase=False,slot_range=None):
    text=Menu.controller(raw)
    symbols=Menu.E.W.Symbols.bundle()
    nmi=Menu.E.W.address(symbols,'NonMaskableInterrupt')
    pc=Menu.E.W.address(symbols,'ExitNMI')
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    memory=[0]*65536;memory[0xe000:]=raw[16+127*8192:16+128*8192]
    dis=Disassembler(MPU(memory=memory))
    for _ in range(24):
        if memory[pc]==0x40:break
        pc+=dis.instruction_at(pc)[0]
    else:raise AssertionError('Native NMI RTI')
    roster=T.Q.R.PREV.roster(raw)
    cycles={slot:max(v['cycle']for v in roster.values()if v['slot']==slot)+1
            for slot in sorted({v['slot']for v in roster.values()})}
    start=text.index('local task=coroutine.create(function()')
    end=text.index('\nemu.addEventCallback(guarded(function()\n frame=',start)
    task='local cycles={'+','.join('[%d]=%d'%item for item in cycles.items())+'}\n'+r'''local nav=nil
local mask=0
local chr={}
local function headerPixels()
 local p=emu.getScreenBuffer();local h=2166136261
 for y=0,31 do for x=0,255 do h=((h~p[y*256+x+1])*16777619)&0xffffffff end end
 return h
end
local busyNMI=false
emu.addMemoryCallback(guarded(function()
 busyNMI=emu.read(0x139,emu.memType.nesDebug)&128~=0
end),emu.callbackType.exec,NMI_ENTRY)
emu.addMemoryCallback(guarded(function()busyNMI=false end),emu.callbackType.exec,NMI_RTI)
local function w(a)return emu.read(a&8191,emu.memType.nesWorkRam)end
local function position()return {slot=w(0x7309),variant=w(0x7308),mode=w(0x7307)}end
local function observeWrite(a,v)
 if a==0x2001 then mask=v end
 local changed=false
 if a>=0x5120 and a<=0x5130 then changed=chr[a]~=v;chr[a]=v end
 if not nav then return end
 local line=emu.getState()['ppu.scanline']
 if changed and a>=0x5120 and a<=0x5127 and busyNMI then
  nav.busy_CHR_changes=nav.busy_CHR_changes+1
  if #nav.busy_producers<8 then
   local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
   nav.busy_producers[#nav.busy_producers+1]={register=a,value=v,line=line,PC=s['cpu.pc'],physical=p and p.address}
  end
 end
 if a==0x2001 and v&24==0 then
  nav.mask_off_writes=nav.mask_off_writes+1
  if line>=0 and line<240 then nav.visible_mask_off=nav.visible_mask_off+1 end
 end
 if a==0x2001 and v&24~=0 and line>=0 and line<240 then
  nav.visible_mask_on=nav.visible_mask_on+1
  local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
  nav.ppu_producers[#nav.ppu_producers+1]={register=a,value=v,line=line,PC=s['cpu.pc'],physical=p and p.address}
 end
 if a>=0x2005 and a<=0x2007 and line>=0 and line<240 then
  nav.visible_PPU_writes=nav.visible_PPU_writes+1
  if #nav.ppu_producers<8 then
   local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
   nav.ppu_producers[#nav.ppu_producers+1]={register=a,value=v,line=line,PC=s['cpu.pc'],physical=p and p.address}
  end
 end
 if a>=0x5120 and a<=0x5130 and line>=0 and line<240 then
  nav.visible_CHR_writes=nav.visible_CHR_writes+1
  if #nav.producers<8 then
   local s=emu.getState();local p=emu.convertAddress(s['cpu.pc'])
   nav.producers[#nav.producers+1]={register=a,value=v,line=line,PC=s['cpu.pc'],physical=p and p.address}
  end
 end
end
emu.addMemoryCallback(guarded(observeWrite),emu.callbackType.write,0x2001,0x2007)
emu.addMemoryCallback(guarded(observeWrite),emu.callbackType.write,0x5120,0x5130)
emu.addEventCallback(guarded(function()
 if not nav then return end
 nav.frames=nav.frames+1
 if headerPixels()~=nav.header_hash then nav.header_changed_frames=nav.header_changed_frames+1 end
 if mask&24==0 then nav.blank_frames=nav.blank_frames+1 end
end),emu.eventType.endFrame)
local task=coroutine.create(function()
 wait(420);press('down')
 assert(w(0x7307)==2,'Actual character select')
 local first=w(0x7309)
 for i=1,32 do
  local slot=w(0x7309)
  for alternate=1,assert(cycles[slot])do
  local before=position();before.alternate_ordinal=alternate
  for _,direction in ipairs({'left','right','up','down','select'})do
   nav={before=before,input=direction,frames=0,blank_frames=0,mask_off_writes=0,busy_CHR_changes=0,busy_producers={},visible_mask_on=0,visible_PPU_writes=0,ppu_producers={},
        visible_mask_off=0,visible_CHR_writes=0,producers={}}
   nav.header_hash=headerPixels();nav.header_changed_frames=0
   press(direction);wait(4)
   nav.after=position();results[#results+1]=nav;nav=nil
   if direction~='select' then
    local inverse={left='right',right='left',up='down',down='up'}
    press(inverse[direction]);wait(4)
    assert(w(0x7309)==before.slot,'D-pad returns to original slot')
   end
  end
  end
  press('right');wait(4)
  if w(0x7309)%8==0 then press('down');wait(4)end
 end
 finish(true,'All32 slots and authored alternate counts, actual D-pad and Select; raw flicker evidence retained')
end)
'''
    if slot_range is not None:
        first_slot,last_slot=slot_range
        assert 0<=first_slot<=last_slot<32
        task=task.replace('for i=1,32 do',f'for i=1,{last_slot+1} do',1)
        task=task.replace('  for alternate=1,assert(cycles[slot])do',
            f"  print('SMB_NATIVE_PROGRESS slot '..slot..' frame '..frame)\n  if slot>={first_slot} then\n  for alternate=1,assert(cycles[slot])do",1)
        task=task.replace("  press('right');wait(4)","  end\n  press('right');wait(4)",1)
        task=task.replace('All32 slots and authored alternate counts, actual D-pad and Select; raw flicker evidence retained',
            f'Slots{first_slot} through{last_slot}, all authored alternate counts and actual D-pad/Select; frame evidence retained')
    if phase:
        begin=task.index(' local first=w(0x7309)')
        stop=task.index('\nend)\n',begin)
        task=task[:begin]+r'''
 local function pulse(key)buttons={[key]=true};wait(1);buttons={};wait(1)end
 local function sample(key,delay,label)
  nav={before=position(),input=key,phase_delay=delay,label=label,frames=0,blank_frames=0,
       mask_off_writes=0,busy_CHR_changes=0,busy_producers={},visible_mask_on=0,
       visible_PPU_writes=0,ppu_producers={},visible_mask_off=0,visible_CHR_writes=0,producers={}}
  nav.header_hash=headerPixels();nav.header_changed_frames=0
  pulse(key);wait(12);nav.after=position();results[#results+1]=nav;nav=nil
 end
 for _,delay in ipairs({0,1,2,3,5,8,13,21})do
  assert(w(0x7309)==0,'Mario slot')
  for n=1,32 do if w(0x730a)==7 then break end;press('select')end
  assert(w(0x730a)==7,'Actual alternate preceding Mini8')
  wait(delay);sample('select',delay,'Select into Mini')
  assert(w(0x730a)==8,'Mini8 selected')
  pulse('right');wait(12);wait(delay);sample('left',delay,'Left into retained Mini')
  assert(w(0x7309)==0 and w(0x730a)==8,'Retained Mini8 selected')
 end
 finish(true,'Closed short-pulse Mini Select/Left phase schedule, actual controls only')
'''+task[stop:]
        if '--late-mask'in sys.argv:
            begin=task.index(' local function pulse(')
            stop=task.index('\nend)\n',begin)
            task=task[:begin]+r'''
 for _,target in ipairs({0,1,4})do
  for n=1,8 do if w(0x7309)==target then break end;press('right')end
  assert(w(0x7309)==target,'Top row source slot')
  nav={before=position(),input='up',frames=0,blank_frames=0,mask_off_writes=0,busy_CHR_changes=0,
       busy_producers={},visible_mask_on=0,visible_PPU_writes=0,ppu_producers={},visible_mask_off=0,
       visible_CHR_writes=0,producers={}}
  nav.header_hash=headerPixels();nav.header_changed_frames=0
  press('up');wait(8);nav.after=position();results[#results+1]=nav;nav=nil
  press('down');wait(8)
 end
 finish(true,'Three actual top-row Up transitions with late-mask producer trace')
'''+task[stop:]
    task=task.replace('NMI_ENTRY',str(nmi)).replace('NMI_RTI',str(pc))
    text=text[:start]+task+text[end:]
    text=text.replace("frame<16000,'Bounded sustained playback test'","frame<40000,'Bounded roster navigation'")
    text=Title.apply(text)
    assert text.count("wait(16);press('down')")==1
    return text.replace("wait(16);press('down')","wait(16);press('start')",1)


def main():
    raw=T.B.ROM.read_bytes();image=raw
    if '--component'in sys.argv:
        layer=importlib.import_module(sys.argv[sys.argv.index('--component')+1])
        image=layer.compose(raw);assert layer.inverse(image)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        phase='--phase'in sys.argv or '--late-mask'in sys.argv
        slot_range=tuple(map(int,sys.argv[sys.argv.index('--slots')+1].split(':')))if '--slots'in sys.argv else None
        assert not(phase and slot_range)
        target.write_bytes(image);script.write_text(controller(image,phase,slot_range),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),360,long_no_capture=True)
        assert not response['images']
        path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
        bucket=q.setdefault('character_select_phase_native'if phase else'character_select_flicker_chunks_native'if slot_range else'character_select_flicker_native',{})
        if slot_range:
            bucket=bucket.setdefault(T.H(image),{})
            key=':'.join(map(str,slot_range))
        else:key=T.H(image)
        if key in bucket:
            q.setdefault('character_select_flicker_prior_fixtures',{})[T.H(image)+':'+key]=bucket[key]
        response['receipt']['fixture_revision']=6
        response['receipt']['native_execution']={key:response[key]for key in
            ('ROM_SHA256','script_SHA256','emulator_SHA256','seconds','returncode')}
        response['receipt']['busy_CHR_scope']='NmiDisable bit7 latched at real NMI entry until RTI. Normal ContinueNMI decrement does not count as a busy interrupt.'
        response['receipt']['slot_range']=slot_range
        bucket[key]=response['receipt']
        path.write_text(json.dumps(q))
        assert response['passed'],response['receipt']['reason']
        rows=response['receipt']['results']
        if slot_range:
            roster=T.Q.R.PREV.roster(raw)
            expected=5*sum(max(v['cycle']for v in roster.values()if v['slot']==slot)+1
                           for slot in range(slot_range[0],slot_range[1]+1))
            assert len(rows)==expected and {r['before']['slot']for r in rows}==set(range(slot_range[0],slot_range[1]+1))
        fields=('blank_frames','header_changed_frames','visible_CHR_writes','visible_mask_on','visible_mask_off','visible_PPU_writes','busy_CHR_changes')
        response['receipt']['flicker_indicators']={key:sum(r[key]for r in rows)for key in fields}
        path.write_text(json.dumps(q))
        if image!=raw:assert not any(response['receipt']['flicker_indicators'].values()),response['receipt']['flicker_indicators']
        print(json.dumps(dict(candidate=T.H(image),samples=len(rows),
            blank_frames=sum(r['blank_frames']for r in rows),
            visible_CHR_writes=sum(r['visible_CHR_writes']for r in rows),
            visible_mask_on=sum(r['visible_mask_on']for r in rows),
            visible_PPU_writes=sum(r['visible_PPU_writes']for r in rows),
            busy_CHR_changes=sum(r['busy_CHR_changes']for r in rows))))
    finally:script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main()
