"""Current FF descriptor instruction-cost study; no candidate or file writer.

Four actual post-menu, 16-idle-update calls are measured at their real RTS
PC/SP boundaries. ROM data reads below are decoded operand observations,
not substitute CPU execution. Frozen Main profiler is imported unchanged.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from py65.disassembler import Disassembler
import study_shared_main_calls_1203 as Main
import check_shared_header_pair_1130 as Clone

T=Main.T
H=lambda b:sha256(b).hexdigest()
ENTRY=(3,0xb4a3)
END=0xb5ff
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble


def program():
 """Reassemble exactly one existing source function, then change three idioms."""
 source=(ROOT/'src/final_fantasy_render.s').read_text()
 source=source.split('.proc FfRenderChunk\n',1)[1].split('.endproc',1)[0]
 source='\n'.join(line.split(';',1)[0].rstrip()for line in source.splitlines())
 source=source.replace(' .repeat 6\n asl\n .endrepeat','\n'.join([' asl']*6))
 fields=dict(FfSlot=0x5c0f,FfTemp=0x5c0d,FfTemp2=0x5c0e,FfGraphicsBank=0xb3c5,
  FfEntryRecord=0xd028,FfRecordLo=0xd0c6,FfRecordHi=0xd116,FfRenderPage=0x5c7f,
  FF_FIRST_CHR=756,SmChrBank=0x6b08,FfRenderYOffset=0x5c7d,
  FfRectX=0x5c16,FfRectY=0x5c18,PlayerOutlinesOff=0x7eb8,FfRenderBuffer=0x5c40,
  **{f'R{i}':i+3 for i in range(8)})
 preamble='\n'.join(f'{name}=${value:04x}'for name,value in fields.items())+'\n.segment "CHUNK"\nFfRenderChunk:\n'
 def build(text):
  number=0
  def lower(m):
   nonlocal number
   inv={'jcs':'bcc','jcc':'bcs','jeq':'bne','jne':'beq'}[m[1]]
   label=f'LongSkip{number}';number+=1
   return f' {inv} {label}\n jmp {m[2]}\n{label}:'
  text=re.sub(r'(?m)^ (jcs|jcc|jeq|jne) (\w+)\s*$',lower,text)
  return assemble(preamble+text,{'CHUNK':(ENTRY[1],END-ENTRY[1])})
 old=build(source)
 shifted='\n'.join([' asl']*6)
 assert source.count(shifted)==1
 new=source.replace(shifted,' beq WindowMerged\n ror\n ror\n ror\n and #$c0\nWindowMerged:')
 assert new.count(' and #$38\n asl\n sec\n sbc #13')==1
 new=new.replace(' and #$38\n asl\n sec\n sbc #13',' and #$38\n asl\n adc #$f3')
 attr=''' lda R7
 asl
 rol
 rol
 and #3
 sta FfRenderBuffer+2,x
 lda R7
 and #32
 beq Face
 lda #3
 sta FfRenderBuffer+2,x'''
 replacement=''' lda R7
 and #32
 beq RealPalette
 lda #3
 bne StorePalette
RealPalette:
 lda R7
 asl
 rol
 rol
 and #3
StorePalette:
 sta FfRenderBuffer+2,x'''
 assert new.count(attr)==1
 new=new.replace(attr,replacement)
 trial=build(new)
 assert old['used']['CHUNK']==348 and trial['used']['CHUNK']==347
 return dict(old=old,trial=trial,old_source=source,new_source=new)


def art_extent(raw):
 """Reproduce the existing packed art bytes before considering any table."""
 text=(ROOT/'src/final_fantasy_art.inc').read_text()
 text='\n'.join(line for line in text.splitlines()
  if not line.strip().startswith(('.pushseg','.popseg','.assert')))
 text=text.replace('.segment "FINAL_FANTASY_ART"','.segment "ART"')
 p=assemble(text,{'ART':(0xd028,0xfd8)});data=p['images']['ART']
 at=16+93*8192+0x1028
 assert raw[at:at+len(data)]==data,'Current packed FF art source reproduction'
 end=0xd028+len(data);tail=raw[at+len(data):16+94*8192]
 source=(ROOT/'tools/reference/final_fantasy_host_palette_v3.s').read_text()
 palette=source.split('.segment "FF_HOST_PALETTE_C"',1)[1].split('FfHostPaletteCEnd:',1)[0]+'FfHostPaletteCEnd:\n'
 def scope(m):
  name,body=m[1],m[2]
  local=re.findall(r'(?m)^(\w+):',body)
  for label in local:body=re.sub(r'\b'+label+r'\b',name+'_'+label,body)
  return name+':\n'+body
 palette=re.sub(r'\.proc (\w+)\n(.*?)\.endproc',scope,palette,flags=re.S)
 bundle=T.W.Symbols.bundle()
 names=('FfPaletteAck','FfVariant','StarInvincibleTimer','GuestPowerupActive',
  'GuestLegacyHurt','GuestPowerupAge','BackgroundColorCtrl','AreaType',
  'VRAM_Buffer1_Offset','VRAM_Buffer1','FrameCounter','R0')
 fields={n:T.W.address(bundle,n)for n in names}
 preamble='\n'.join(f'{name}=${value:04x}'for name,value in fields.items())+'\n.segment "PAL"\n'
 p=assemble(preamble+palette,{'PAL':(end,0xe000-end)});pdata=p['images']['PAL']
 assert tail[:len(pdata)]==pdata,'Actual appended FF C-palette source reproduction'
 tail=tail[len(pdata):];pend=end+len(pdata)
 return dict(source_exact=True,start='D028',end=f'{end:04X}',used_bytes=len(data),
  palette_start=f'{end:04X}',palette_end=f'{pend:04X}',palette_bytes=len(pdata),
  remaining_to_E000=len(tail),all_remaining_FF=all(b==255 for b in tail),
  data_SHA256=H(data),palette_SHA256=H(pdata),table_lease_qualified=False)


def captured_calls(raw):
 """Four real input states, in-memory function replacement only; not delivery."""
 result,seeds=capture(raw);p=program();old=p['old']['images']['CHUNK']
 new=p['trial']['images']['CHUNK'].ljust(len(old),b'\xea')
 hist=Counter();rows=[]
 with T.context():
  for index,seed in enumerate(seeds):
   pair=[Clone.clone(seed),Clone.clone(seed)]
   assert bytes(pair[0].memory.ram[3][0x14a3:0x15ff])==old,'Actual source function reproduction'
   pair[1].memory.ram[3][0x14a3:0x15ff]=new
   assert len(pair[1].memory.ram[3])==8192
   sp=seed.sp;ret=seed.memory[0x101+sp]|seed.memory[0x102+sp]<<8;stop=((ret+1)&65535,sp+2)
   times=[]
   for c in pair:
    begin=c.processorCycles;T.execute(c,stop);times.append(c.processorCycles-begin)
   assert bytes(pair[1].memory.ram[3][0x14a3:0x15ff])==new,'No code self-write'
   # Normalize only the exact reassembled immutable function bytes, after
   # execution. All data, all native queues/SMC/live stack and I/O stay exact.
   normalized=T.N.fork(pair[1].memory)
   normalized.ram[3][0x14a3:0x15ff]=old
   T.equal(pair[0].memory,normalized,('Four source FF body inputs',index),[T.regs(c)for c in pair])
   saving=times[0]-times[1];hist[saving]+=1
   rows.append(dict(input=result['calls'][index]['entry_AXYP_SP_PC'],cycles=times,saving=saving))
 return dict(passed=True,input_SHA256=H(raw),source_CPU_only=True,Mesen=False,rows=rows,
  cycle_saving_histogram=dict(hist),sum_saved=sum(r['saving']for r in rows),
  old_function_bytes=348,new_function_bytes=347,extra_code_or_table_lease_bytes=0,
  exact_full_AXYP_PC_SP_native_RAM_0100_017A_live_stack_private_data_maps_ordered_IO=True,
  normalized_only_declared_immutable_function_code=True,
  not_yet_qualified='No cold/cookie source candidate, full input/ISR/reader closure or installation.',
  source_SHA256=H(Path(__file__).read_bytes()),output_files=0,ROM_copies=0)


def primitives(raw):
 """Exact ALU endpoints, every byte and every incoming NES status byte."""
 variants=(('window_all_A','0a0a0a0a0a0a','6a6a6a29c0',4),
           ('body_Y_all_A','29380a38e90d','29380a69f3',2))
 results=[]
 for name,left,right,saving in variants:
  codes=tuple(bytes.fromhex(q)for q in(left,right));pair=[]
  for code in codes:
   m=T.FlatBus(raw);list.__setitem__(m,slice(0x5800,0x5800+len(code)),code)
   pair.append(T.Strict.Strict(memory=m,pc=0x5800))
  hist=Counter()
  for status in range(256):
   for value in range(256):
    for c,code in zip(pair,codes):
     c.pc=0x5800;c.a=value;c.x=status^0x96;c.y=value^0x39;c.p=status;c.sp=177
     c.processorCycles=0;c.memory.writes.clear()
     while c.pc<0x5800+len(code):
      assert c.memory[c.pc]not in T.Strict.KIL
      assert c.disassemble[c.memory[c.pc]][0]!='???'
      c.step()
     assert c.pc==0x5800+len(code)and not c.memory.writes
    a,b=pair
    assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(name,status,value,T.regs(a),T.regs(b))
    hist[a.processorCycles-b.processorCycles]+=1
  assert hist==Counter({saving:65536}),hist
  results.append(dict(name=name,old=codes[0].hex(),new=codes[1].hex(),cases=65536,
   cycle_saving_histogram=dict(hist),all256_A_all256_P_exact_AXYP_SP=True,
   no_memory_writes=True,PCs_are_each_snippets_explicit_end=True))
 return dict(passed=True,variants=results,source_CPU_only=True,Mesen=False,output_files=0)


def attribute_primitive(raw):
 """Observe the first original CMP after palette emission, all legal slots/P."""
 codes=tuple(bytes.fromhex(q)for q in(
  'a50a0a2a2a29039d425ca50a2920f005a9039d425cad0f5cc902',
  'a50a2920f004a903d007a50a0a2a2a29039d425cad0f5cc902'))
 pair=[]
 for code in codes:
  m=T.FlatBus(raw);list.__setitem__(m,slice(0x5800,0x5800+len(code)),code)
  pair.append(T.Strict.Strict(memory=m,pc=0x5800))
 hist=Counter()
 for slot in range(3):
  for status in range(256):
   for packed in range(256):
    for c,code in zip(pair,codes):
     c.pc=0x5800;c.a=packed^0x65;c.x=status^packed;c.y=status^0xad;c.p=status;c.sp=177
     list.__setitem__(c.memory,0xa,packed);list.__setitem__(c.memory,0x5c0f,slot)
     c.processorCycles=0;c.memory.writes.clear()
     while c.pc<0x5800+len(code):c.step()
     assert c.pc==0x5800+len(code)
     assert all(at==0x5c42+c.x for at,value in c.memory.writes)
    a,b=pair
    assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(slot,status,packed)
    assert a.memory[0x5c42+a.x]==b.memory[0x5c42+b.x]
    hist[a.processorCycles-b.processorCycles]+=1
 assert hist==Counter({0:98304,13:98304}),hist
 return dict(passed=True,cases=196608,legal_slots=[0,1,2],all256_P_all256_packed_parts=True,
  AXYP_SP_and_output_byte_exact_at_original_Face_CMP=True,
  cycle_saving_histogram=dict(hist),
  only_changed_store='Shadow part omits the first attribute store overwritten by literal3.',
  interleaving_consumers_not_qualified=True,source_CPU_only=True,Mesen=False,output_files=0)


def zero_window_primitive(raw):
 """The original AND31/ASL establishes C0 before a zero-window branch."""
 codes=tuple(bytes.fromhex(q)for q in(
  'a50a291f0a9d415cad0e5c0a0a0a0a0a0a1d415c9d415c',
  'a50a291f0a9d415cad0e5cf0056a6a6a29c01d415c9d415c'))
 pair=[]
 for code in codes:
  m=T.FlatBus(raw);list.__setitem__(m,slice(0x5800,0x5800+len(code)),code)
  pair.append(T.Strict.Strict(memory=m,pc=0x5800))
 hist=Counter()
 for status in range(256):
  for packed in range(256):
   for c,code in zip(pair,codes):
    c.pc=0x5800;c.a=packed^0x65;c.x=status^packed;c.y=status^0xad;c.p=status;c.sp=177
    list.__setitem__(c.memory,0xa,packed);list.__setitem__(c.memory,0x5c0e,0)
    c.processorCycles=0;c.memory.writes.clear()
    while c.pc<0x5800+len(code):c.step()
    assert c.pc==0x5800+len(code)
   a,b=pair
   assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(status,packed)
   assert a.memory.writes==b.memory.writes,('Both tile stores remain exact',status,packed)
   hist[a.processorCycles-b.processorCycles]+=1
 assert hist==Counter({9:65536}),hist
 return dict(passed=True,cases=65536,all256_P_all256_packed_parts=True,
  window_zero=True,original_AND31_ASL_carry_precondition_executed=True,
  full_AXYP_SP_and_both_ordered_tile_stores_exact=True,cycle_saving_histogram=dict(hist),
  nonzero_window_is_prior_all_input_ROR_lemma_plus_untaken_BEQ=True,
  source_CPU_only=True,Mesen=False,output_files=0)


class BodyTrace:
 def __init__(self,capture=False):
  self.end=None;self.active=None;self.calls=[];self.seeds=[];self.capture=capture
 def run(self,c,stop):
  for _ in range(2500000):
   m=c.memory;here=T.point(c)
   if self.active and(c.pc,c.sp)==self.active['stop']:
    q=self.active;self.active=None
    q['total_cycles']=c.processorCycles-q.pop('begin')
    q['return_AXYP_SP_PC']=list(T.regs(c))
    q['output_descriptor']=bytes(m[0x5c40:0x5c7d]).hex()
    q['scratch_03_0F']=bytes(m[3:16]).hex()
    q['output_5C0D_5C1C']=bytes(m[0x5c0d:0x5c1c]).hex()
    q['exclusive_cycles']=sum(v['cycles']for v in q['instructions'].values())
    q['instructions']=[dict(PC=f'{pc:04X}',**v)for pc,v in sorted(q['instructions'].items())]
    q['stop']=list(q['stop']);self.calls.append(q)
   if(c.pc,c.sp)==stop:
    assert self.active is None
    self.end=T.regs(c);m.joint_last_Main=self.end;return
   if here==ENTRY:
    assert self.active is None
    sp=c.sp;ret=m[0x101+sp]|m[0x102+sp]<<8
    self.active=dict(begin=c.processorCycles,entry_AXYP_SP_PC=list(T.regs(c)),
     stop=((ret+1)&65535,sp+2),instructions={},source_indirect_reads=[],
     slot=m[0x5c0f],outlines=T.N.get(m,'PlayerOutlinesOff'))
    if self.capture:self.seeds.append(Clone.clone(c))
   own=self.active is not None and here[0]==3 and ENTRY[1]<=c.pc<END
   if own:
    pc=c.pc;op=m[pc];d=Disassembler(c);_,text=d.instruction_at(pc)
    row=self.active['instructions'].setdefault(pc,dict(text=text,calls=0,cycles=0))
    row['calls']+=1
    if op==0xb1:
     zp=m[pc+1];base=m[zp]|m[(zp+1)&255]<<8;address=(base+c.y)&65535
     self.active['source_indirect_reads'].append([f'{pc:04X}',f'{address:04X}',m[address]])
   before=c.processorCycles;c.step()
   if own:row['cycles']+=c.processorCycles-before
  raise AssertionError(('FF decode Main bound',T.point(c),c.sp))


def capture(raw,name='FF FIGHTER',warm_updates=16):
 with T.context():
  m=T.Q.P.start(raw,name)
  for _ in range(warm_updates):T.B.main_step(m,0,Main.Calls())
  assert all(T.N.get(m,'Enemy_Flag',i)==0 for i in range(6))
  trace=BodyTrace(True);main,nmi=T.B.main_step(m,0,trace)
  assert len(trace.calls)==len(trace.seeds)==4
  result=dict(source_CPU_only=True,Mesen=False,input_SHA256=H(raw),name=name,
   warm_updates=warm_updates,Main_cycles=main,NMI_cycles=nmi,calls=trace.calls,
   exclusive_total=sum(q['exclusive_cycles']for q in trace.calls),
   inclusive_total=sum(q['total_cycles']for q in trace.calls),
   kernel_SHA256=H(bytes(m.ram[3])),actual_code_SHA256=H(bytes(m.ram[3][0x14a3:0x15ff])),
   art_SHA256=H(raw[16+93*8192:16+94*8192]),
   source_SHA256=H(Path(__file__).read_bytes()),Main_profiler_SHA256=H(Path(Main.__file__).read_bytes()),
   ROM_copies=0,output_files=0,candidate_qualified=False)
  return result,trace.seeds


if __name__=='__main__':
 result,_=capture(T.ROM.read_bytes())
 print('FF_BODY_DECODE '+json.dumps(result,separators=(',',':')),flush=True)
