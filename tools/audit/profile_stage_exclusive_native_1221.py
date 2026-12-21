"""Root-run passive stage attribution; prepare mode never launches Mesen."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import probe_jay_stage_control_1215 as Base

ROOT=Path(__file__).resolve().parents[2]
T=Base.lives.T
H=lambda b:sha256(b).hexdigest()
NAMES=('MARIO','PRINCE PERSIA','BURNS','OCTOPUS')

HOOK=r'''
local prof={schema='stage-exclusive/v2',Main={},NMI={},IRQ={},partial={},sfc={},rti_events={},
 vector_reads=0,fallback_entries=0,alias_returns=0,ambiguous_returns=0,inner_RTI=0}
qm.stageExclusive=prof
local armed=false
local outside={kind='Outside',cycles=0,regions={},heads={},calls={},elided={},frames={},sfc={}}
local contexts={outside}
local previous=nil
local vectorLow=nil
local vectorPending=nil
local function mapped(a)
 local p=emu.convertAddress(a)
 return p and(tostring(p.memType)..':'..tostring(p.address//8192))or'RAM'
end
local function rank(values,limit)
 local rows={}
 for key,value in pairs(values)do rows[#rows+1]={key=key,cycles=value}end
 table.sort(rows,function(a,b)return a.cycles>b.cycles end)
 while #rows>limit do rows[#rows]=nil end
 return rows
end
local function fresh(kind,now,s)
 return {kind=kind,start=now,cycles=0,regions={},heads={},calls={},elided={},frames={},
  frame=frame,mode=r(0x771),task=r(0x773),screen=r(0x73f),entry_sp=s['cpu.sp'],sfc={}}
end
local function retire(ctx,returned,nowMap)
 local f=table.remove(ctx.frames)
 local target=returned and ctx.calls or ctx.elided
 local row=target[f.target]or{calls=0,foreground_inclusive=0,exclusive=0}
 row.calls=row.calls+1;row.foreground_inclusive=row.foreground_inclusive+ctx.cycles-f.start
 row.exclusive=row.exclusive+f.exclusive;target[f.target]=row
 if returned and f.retMap~=nowMap then prof.alias_returns=prof.alias_returns+1 end
end
local function settle(ctx,a,sp)
 while #ctx.frames>0 do
  local found=nil
  for i=#ctx.frames,1,-1 do
   local f=ctx.frames[i]
   if f.ret==a and f.sp==sp then found=i;break end
  end
  if found then
   while #ctx.frames>found do retire(ctx,false,mapped(a))end
   local f=ctx.frames[#ctx.frames]
   local equivalent=f.retMap==mapped(a)or f.return_bytes==r(a)+256*r(a+1)+65536*r(a+2)
   if not equivalent then prof.ambiguous_returns=prof.ambiguous_returns+1 end
   retire(ctx,equivalent,mapped(a))
  elseif sp>=ctx.frames[#ctx.frames].sp then retire(ctx,false,mapped(a))
  else break end
 end
end
local function charge(delta)
 if not previous then return end
 assert(delta>=0,'Monotonic elapsed clock')
 local c=previous.ctx;c.cycles=c.cycles+delta
 local region=previous.region
 if previous.dma then region='DMA+store:'..region end
 c.regions[region]=(c.regions[region]or 0)+delta
 c.heads[previous.head]=(c.heads[previous.head]or 0)+delta
 if previous.call then previous.call.exclusive=previous.call.exclusive+delta end
end
local function finishContext(c,now,partial)
 while #c.frames>0 do retire(c,false,'context-end')end
 c.inclusive_elapsed=now-c.start;c.partial=partial
 c.nested_interrupt_elapsed=c.nested_interrupt_elapsed or 0
 c.accounted_elapsed=c.cycles+c.nested_interrupt_elapsed
 assert(c.accounted_elapsed==c.inclusive_elapsed,'Context elapsed partition')
 c.top_regions=rank(c.regions,24);c.top_heads=rank(c.heads,32)
 c.regions=nil;c.heads=nil;c.frames=nil
 local bucket=partial and prof.partial or prof[c.kind]
 if bucket and #bucket<64 then bucket[#bucket+1]=c end
end
emu.addMemoryCallback(guarded(function(a,v)
 if not armed then return end
 if a==0xfffa or a==0xfffe then vectorLow={kind=a==0xfffa and'NMI'or'IRQ',low=v}
 elseif vectorLow and(a==0xfffb or a==0xffff)then
  vectorPending={kind=vectorLow.kind,pc=vectorLow.low+256*v};vectorLow=nil
 end
end),emu.callbackType.read,0xfffa,0xffff)
emu.addMemoryCallback(guarded(function()if previous then previous.dma=true end end),emu.callbackType.write,0x4014)
emu.addMemoryCallback(guarded(function(a,opcode)
 if not armed then
  if a~=0x82d9 then return end
  local p=emu.convertAddress(a)
  if not(a==0x82d9 and lifeSeen and r(0x771)==1 and r(0x773)>=2 and p
   and p.memType==emu.memType.nesPrgRom and p.address//8192==126)then return end
  armed=true;prof.start_frame=frame
 end
 local s=emu.getState();local now=s['cpu.cycleCount'];local sp=s['cpu.sp']
 local interrupt=nil
 if vectorPending and vectorPending.pc==a then interrupt=vectorPending.kind;prof.vector_reads=prof.vector_reads+1
 elseif a==NMI_ENTRY or a==IRQ_ENTRY then
  assert(r(0x101+sp)&16==0,'Hardware interrupt saved B=0')
  interrupt=a==NMI_ENTRY and'NMI'or'IRQ';prof.fallback_entries=prof.fallback_entries+1
 end
 vectorPending=nil
 if interrupt then assert(r(0x101+sp)&16==0,'Hardware interrupt saved B=0')end
 local entry=interrupt and 7 or 0
 if previous then charge(now-previous.start-entry)end
 if previous and previous.rti then
  local done=contexts[#contexts]
  assert(done.kind=='NMI'or done.kind=='IRQ','RTI context')
  local actual=previous.rti
  local restoredSP=interrupt and((sp+3)&255)or sp
  local restoredPC=interrupt and(r(0x102+sp)+256*r(0x103+sp))or a
  local event={kind=done.kind,source=previous.head,RTI_sp=actual.sp,frame_PC=actual.pc,
   frame_P=actual.p,actual_post_SP=restoredSP,actual_post_PC=restoredPC,
   hardware_entry_SP=done.entry_sp,hardware_resume_PC=done.resume_PC,
   new_interrupt=interrupt,clock=now,outer=actual.sp==done.entry_sp}
  prof.last_RTI=event
  if #prof.rti_events<16 then prof.rti_events[#prof.rti_events+1]=event end
  assert(restoredSP==((actual.sp+3)&255)and restoredPC==actual.pc,'Actual RTI instruction frame restore; see last_RTI')
  if actual.sp==done.entry_sp then
   done.return_frame_changed=actual.pc~=done.resume_PC
   done.actual_return_PC=actual.pc;done.actual_return_map=mapped(actual.pc)
   finishContext(done,now-entry,false);contexts[#contexts]=nil
   local parent=contexts[#contexts]
   parent.nested_interrupt_elapsed=(parent.nested_interrupt_elapsed or 0)+done.inclusive_elapsed
  else
   assert(actual.sp<done.entry_sp,'Inner RTI below hardware frame; see last_RTI')
   prof.inner_RTI=prof.inner_RTI+1
  end
 end
 local ctx=contexts[#contexts]
 if interrupt then
  local c=fresh(interrupt,now-7,s)
  c.parent_kind=ctx.kind;c.parent_frame=ctx.frame
  c.resume_PC=r(0x102+sp)+256*r(0x103+sp)
  c.cycles=7;c.regions['Hardware-entry']=7;contexts[#contexts+1]=c;ctx=c
 end
 local p=emu.convertAddress(a)
 local native=p and p.memType==emu.memType.nesPrgRom and p.address//8192==126
 if native and a==0x82d9 and ctx.kind=='Outside'and r(0x773)>=2 then
  ctx=fresh('Main',now,s);contexts[#contexts+1]=ctx
 end
 settle(ctx,a,sp)
 if native and(a==0x82be or a==0x82d0)and ctx.kind=='Main'then
  finishContext(ctx,now,false);contexts[#contexts]=nil;ctx=contexts[#contexts]
 end
 if ctx.kind=='Main'and p and p.memType==emu.memType.nesPrgRom and p.address//8192==4 then
  if a==0xa038 or a==0xa155 then
   local nonzero=0;local high=0;local active=0
   for i=1,23 do if r(0x6e1+i)~=0 then nonzero=nonzero+1 end end
   for i=0,5 do if r(0x17+i)>=0x1b then high=high+1 end;if r(0xf+i)~=0 then active=active+1 end end
   ctx.iterator={entry=a,nonzero_object_slots=nonzero,native_high_IDs=high,active_enemy_flags=active,seed=r(0x6e0)}
  end
  if a==0xb6d2 then ctx.empty_guard_entries=(ctx.empty_guard_entries or 0)+1 end
  if a==0xb6f9 then ctx.empty_guard_exits=(ctx.empty_guard_exits or 0)+1 end
 end
 if a==0x15a then
  local ret=r(0x101+sp)+256*r(0x102+sp)
  local key=string.format('%02X:%04X>%02X:%04X',r(0x145),ret,s['cpu.a'],r(0x16c)+256*r(0x16d))
  ctx.sfc[key]=(ctx.sfc[key]or 0)+1;prof.sfc[key]=(prof.sfc[key]or 0)+1
 end
 local op=opcode
 assert(op and op>=0 and op<=255,'Actual opcode callback value')
 local rtiframe=nil
 if op==0x40 and(ctx.kind=='NMI'or ctx.kind=='IRQ')then
  rtiframe={sp=sp,p=r(0x100+((sp+1)&255)),
   pc=r(0x100+((sp+2)&255))+256*r(0x100+((sp+3)&255))}
 end
 if op==0x20 then
  local dest=r(a+1)+256*r(a+2)
  assert(#ctx.frames<64,'Bounded JSR stack')
  ctx.frames[#ctx.frames+1]={target=mapped(dest)..':'..string.format('%04X',dest),
   ret=(a+3)&0xffff,sp=sp,retMap=mapped((a+3)&0xffff),
   return_bytes=r(a+3)+256*r(a+4)+65536*r(a+5),start=ctx.cycles,exclusive=0}
 end
 previous={ctx=ctx,start=now,region=mapped(a)..':'..string.format('%04X',a&0xffe0),
  head=mapped(a)..':'..string.format('%04X',a),call=ctx.frames[#ctx.frames],
  rti=rtiframe}
end),emu.callbackType.exec,0,0xffff)
local function stageProfileFinish()
 if previous then charge(emu.getState()['cpu.cycleCount']-previous.start);previous=nil end
 for i=#contexts,2,-1 do
  local c=contexts[i];finishContext(c,emu.getState()['cpu.cycleCount'],true)
  if c.kind=='NMI'or c.kind=='IRQ'then
   local parent=contexts[i-1]
   parent.nested_interrupt_elapsed=(parent.nested_interrupt_elapsed or 0)+c.inclusive_elapsed
  end
 end
 prof.outside_elapsed=outside.cycles
 prof.complete_Main=#prof.Main;prof.complete_NMI=#prof.NMI;prof.complete_IRQ=#prof.IRQ
 prof.scope='Elapsed native clock, Main/NMI/IRQ separated; JSR inclusive is same-context foreground, includes initiating JSR, and overlaps child scopes. DMA+store includes store and stalls. Incomplete scopes are explicit partials.'
end
'''


def controller(raw,row):
    text=Base.controller(raw,row,transition=True,settled=True,foot=True)
    shot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
    assert text.count(shot)==2;text=text.replace(shot,'-- no image capture')
    nmi=int.from_bytes(raw[16+128*8192-6:16+128*8192-4],'little')
    irq=int.from_bytes(raw[16+128*8192-2:16+128*8192],'little')
    hook=HOOK.replace('NMI_ENTRY',str(nmi)).replace('IRQ_ENTRY',str(irq))
    marker='local stageStart=nil';assert text.count(marker)==1
    text=text.replace(marker,marker+'\n'+hook,1)
    ending="  finish(true,'Control through24 physical stage frames and16 Main completions; intentional timer hold separate')"
    assert text.count(ending)==1;text=text.replace(ending,"  stageProfileFinish();"+ending.lstrip(),1)
    assert 'emu.takeScreenshot'not in text and 'emu.write('not in text
    return text


def run(a):
    raw=T.B.ROM.read_bytes();digest=H(raw);roster=T.Q.R.PREV.roster(raw)
    path=a.output/'receipt.json';source=H(Path(__file__).read_bytes())
    before=path.read_bytes()if path.exists()else None
    q=json.loads(before)if before else dict(prepared=False,native_executed=False,rows={})
    dependencies={str(Path(m.__file__).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(m.__file__).read_bytes())
        for m in(Base,Base.lives,T,T.B,T.B.Native,T.Q,T.Q.R,T.Q.R.PREV)}
    lua={name:controller(raw,roster[name])for name in NAMES}
    scripts={name:H(text.encode())for name,text in lua.items()}
    syntax=T.Q.R.PREV.LuaRuntime().eval('function(s)local f,e=load(s);assert(f,e);return true end')
    assert all(syntax(text)for text in lua.values())
    if a.native or q.get('rows'):
        assert q.get('prepared')and q['ROM_SHA256']==digest,'Prepared ROM binding'
        assert q['observer_dependencies']==dependencies,'Prepared dependency binding'
    if a.native:
        assert q['source_SHA256']==source and q['scripts']==scripts,'Run prepare after an observer revision'
    elif q.get('rows')and q['source_SHA256']!=source:
        old=q['source_SHA256']
        same_lua=q['scripts']==scripts
        history=q.setdefault('observer_history',[])
        history.append(dict(wrapper_source_SHA256=old,observer_dependencies=q['observer_dependencies'],
            planned_script_SHA256=q['scripts'],completed_rows=list(q['rows']),
            pre_revision_receipt_SHA256=H(before),
            change=('Wrapper-only revision, generated Lua unchanged'if same_lua else
                'RTI v2 validates each actual pre-RTI frame; only original hardware depth closes interrupt. Fresh four-name attribution required.')))
        bindings=q.setdefault('row_bindings',{})
        for name,row in q['rows'].items():
            bindings.setdefault(name,dict(wrapper_source_SHA256=old,planned_script_SHA256=q['scripts'][name],
                actual_script_SHA256=row['script_SHA256'],
                row_SHA256=H(json.dumps(row,sort_keys=True,separators=(',',':')).encode()),
                reused_reason='Exactly unchanged generated Lua, dependencies and installed ROM; old wrapper identity retained'))
        if not same_lua:
            q.setdefault('historical_native_batches',[]).append(dict(wrapper_source_SHA256=old,
                planned_script_SHA256=q['scripts'],rows=q['rows'],row_bindings=q['row_bindings'],
                scope='Original two completed v1 rows retained verbatim; superseded for current v2 observer.'))
            q['rows']={};q['row_bindings']={}
            q['native_executed']=False;q['passed']=False
    q.update(prepared=True,source_SHA256=source,ROM_SHA256=digest,ROM_files=0,PNG_files=0,
        observer_dependencies=dependencies,
        planned_names=list(NAMES),scripts=scripts,Lua_syntax_cases=4,
        candidate_operation=dict(owner='Existing physicalPRG4 renderer and object iterators',
            entries=['A000','A038','A155','B6D2'],spans=[['A038','A094'],['A155','A1BA'],['B6D2','B700']],
            source_historical_exclusive_cycles=[901,1034],historical_ROM='6fd1e925f289827394ec3e6032a36690bd3f0ac2d5e1f6ef39a56b770bc30909',
            scope='Historical figure is not current native attribution. Existing empty shortcut is retained; no iterator change proposed before current exclusive cost.'),
        limits='Passive controller-only task2-to24-stage-frame observer; no game RAM/ROM edits, no Mesen in prepare mode. Interrupted Main includes NMI/IRQ; exclusive partitions must be used. Call child inclusive totals overlap.')
    def save():
        a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(q,indent=2)+'\n')
    save()
    if a.native:
        script=T.B.SHARED/'controller.lua';idle=script.read_bytes()
        assert idle.startswith(b'-- Shared Mesen queue idle.')and(T.B.SHARED/'candidate.nes').read_bytes()==raw
        try:
            for name in NAMES:
                if name in q['rows']:continue
                lua=controller(raw,roster[name]);script.write_text(lua,encoding='utf8')
                attempt=dict(name=name,wrapper_source_SHA256=source,planned_script_SHA256=scripts[name],
                    actual_script_SHA256=H(script.read_bytes()),ROM_SHA256=digest)
                try:
                    observed=T.B.Native.run(script,T.B.ROM,T.B.SHARED/'capture',digest,180)
                except Exception as error:
                    attempt.update(passed=False,stage='native_runner_exception',exception=repr(error)[:20000])
                    q.setdefault('attempts',[]).append(attempt);save();raise
                attempt.update(stage='native_result_before_assertions',
                    observed={key:value for key,value in observed.items()if key!='images'},
                    unexpected_image_metadata=[{key:value for key,value in image.items()if key!='base64'}for image in observed['images']])
                q.setdefault('attempts',[]).append(attempt);save()
                assert observed['passed']and not observed['images'],('Persisted native failure',name,observed['receipt'].get('reason'))
                receipt=observed['receipt'];profile=receipt['qm']['stageExclusive']
                assert receipt['script_RAM_writes']==0 and profile['complete_Main']>=16
                q['rows'][name]=dict(passed=True,profile=profile,script_SHA256=observed['script_SHA256'],
                    native_execution={key:observed[key]for key in('ROM_SHA256','emulator_SHA256','seconds','returncode')})
                q.setdefault('row_bindings',{})[name]=dict(wrapper_source_SHA256=source,
                    planned_script_SHA256=scripts[name],actual_script_SHA256=observed['script_SHA256'])
                attempt.update(passed=True,stage='qualified_row_saved')
                save();print('STAGE_EXCLUSIVE',name,profile['complete_Main'],profile['complete_NMI'],profile['complete_IRQ'],flush=True)
        finally:script.write_bytes(idle);assert T.B.ROM.read_bytes()==raw
        q['native_executed']=True;q['passed']=set(q['rows'])==set(NAMES);save()
    print('STAGE_EXCLUSIVE_PREPARED',digest,H(path.read_bytes()),path.stat().st_size,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--native',action='store_true');run(p.parse_args())
