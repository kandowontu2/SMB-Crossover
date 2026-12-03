"""Canonical-stack non84 predicate lemma; no CPU/ROM/output writer.

The old instruction stream is bound from the closed route review and actual
linked SFC template. At high canonical SP, this proves predicate preservation,
not byte identity or an arbitrary near-call/overflow/handler contract.
"""
from hashlib import sha256
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU
import check_shared_wwf_side_route_1203 as Route
import study_shared_main_calls_1203 as Profile

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
ROUTE_SHA='c51d416ea9df9a48df84a1e338a50463db34ece2a013814b348bee06ee971404'


def stream(raw):
 assert H(Path(Route.__file__).read_bytes())==ROUTE_SHA
 q=Route.normal_route(raw);phases=q['phases']
 w=Profile.T.W;b=w.Symbols.bundle();at=w.location(b,'FarCallCommon')
 template=raw[at:at+33]
 assert w.address(b,'FarCallCommon')==0x15a
 assert w.address(b,'FarcallJmpTarget_SMC')==0x16b
 assert template==bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
 def smc(pc):
  op=template[pc-0x15a];mn,mode=MPU.disassemble[op];n=Route.SIZES[mode]
  return(-1,pc,template[pc-0x15a:pc-0x15a+n].hex(),mn,mode)
 def fixed(pc):
  code=raw[Route.C.off(127,pc):Route.C.off(127,pc)+8]
  op=code[0];mn,mode=MPU.disassemble[op];return(127,pc,code[:Route.SIZES[mode]].hex(),mn,mode)
 for bank in(119,120,125,127):
  at2=Route.C.off(bank,0xfe2c)
  assert raw[at2:at2+8]==bytes.fromhex('8d620168684c6101')
 d7=[]
 for row in phases['D7']['heads']:
  if row[1]==0xb0a7:break
  d7.append(row)
 assert d7[-1][1]==0xb0a6
 nxt=[smc(pc)for pc in(0x161,0x163,0x166,0x169,0x16b)]
 events=phases['D9']['heads']+[fixed(pc)for pc in(0xfe2c,0xfe2f,0xfe30,0xfe31)]+nxt+phases['CF']['heads']+[smc(0x15d),smc(0x160)]+nxt+d7
 assert events[0][1:4]==(0xbc58,'08','PHP')or events[0][1:4]==[0xbc58,'08','PHP']
 # Candidate's early test follows exactly the same retained PHP, with no
 # intervening stack/transport stores on its selected29 owning prefix.
 image=Route.C.compose(raw)
 early=Route.Walk(image,89,0xbc58).run(0xa97a)
 assert len(early.stack)==1 and early.stack[0][0]=='P'and not early.writes
 assert all(row[3]not in('PHA','PLA','PLP','JSR','RTS')for row in early.heads)
 return events,dict(template_ROM_offset=at,template_SHA256=H(template),
  runtime_SFC_entry='015A',reused_entry='0161',absolute_JSR='016B',
  canonical_JSR_return_word='016D',fixed_naked_tail='FE2C: STA0162; PLA; PLA; JMP0161',
  candidate_guard_PC='D9:A97A',old_marker_read_PC='D7:B0A7',
  candidate_prefix_heads=early.heads,actual_old_foreground_heads=events)


def qualify(raw):
 assert H(raw)==Route.C.PARENT
 events,binding=stream(raw)
 PHP={p|0x30 for p in range(256)}
 assert len(PHP)==64 and 0x84 not in PHP
 lows={};highs={};writes={};counts={'source_cases':0,'instruction_boundaries':0,'hardware_pushes_at_01FA':0}
 cases=[]
 for entry in range(7,0xfb):
  # Canonical SFC target entry:016D word and its saved A-bank are already
  # present. Fields above those remain caller-owned; no arbitrary near shape.
  memory={0xfa:set(range(256)),entry+1:{0x6d},entry+2:{1},entry+3:set(range(256))}
  # Resolve dictionary overlap with canonical entries after the generic FA.
  memory[entry+1]={0x6d};memory[entry+2]={1};memory[entry+3]=set(range(256))
  sp=entry
  assert events[0][3]=='PHP'
  memory[sp]=set(PHP);sp-=1
  marker=memory.setdefault(0xfa,set(range(256)))
  marker.discard(0x84)
  assert marker,'No impossible fast premise is silently accepted'
  has_U=False;case_hits=[]
  for bank,pc,encoded,mn,mode in events[1:]:
   counts['instruction_boundaries']+=1
   assert sp<=0xfc
   # Only the hardware's first three writes can reachFA: after those pushes
   # the handler SP is at mostF9. Its additional valid nonwrapped frames stay
   # below that point; original handler/live-context correctness is retained.
   if sp>=3:
    status={p&~0x10 for p in range(256)if not has_U or p&0x20}
    hardware=((sp,{pc>>8},'PChi'),(sp-1,{pc&255},'PClo'),(sp-2,status,'P'))
    for address,values,kind in hardware:
     if address!=0xfa:continue
     assert 0x84 not in values,(entry,hex(pc),sp,kind,values)
     marker.update(values);counts['hardware_pushes_at_01FA']+=1
     case_hits.append((f'{pc:04X}',f'{sp:02X}',kind))
     if kind=='PClo':lows[pc]=pc&255
     elif kind=='PChi':highs[pc]=pc>>8
   def push(values,why):
    nonlocal sp
    assert sp>=0
    if sp==0xfa:
     marker.clear();marker.update(values)
     memory[sp]=marker
     assert 0x84 not in marker,(entry,hex(pc),why)
     writes[f'{pc:04X}']=why
    else:memory[sp]=set(values)
    sp-=1
   if mn=='PHP':push(PHP,'PHP forcesB/U and therefore excludes84')
   elif mn=='PHA':
    # The only PHA that can meetFA is the bound SFC015D/0160 save ofCF.
    values={0xcf}if pc==0x160 else set(range(256))
    push(values,'CF bank save'if pc==0x160 else'Caller register, belowFA')
   elif mn in('PLA','PLP'):
    sp+=1;assert sp<=0xff
    if mn=='PLP':
     assert all(p&0x20 for p in memory[sp]);has_U=True
   elif mn=='JSR':
    assert pc==0x16b,'Only source SFC JS Rs precede the old marker read'
    push({(pc+2)>>8},'Bound JSR return high01')
    push({(pc+2)&255},'Bound JSR return low6D')
   assert 0x84 not in marker
  assert sp==entry-7 and sp>=0
  counts['source_cases']+=1
  if entry>=0xf8:cases.append(dict(D9_entry_SP=f'{entry:02X}',old_read_SP=f'{sp:02X}',interrupt_FA_writes=case_hits,final_marker_domain=sorted(marker)))
 assert counts['source_cases']==244
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(Route.C.compose(raw)),
  counts=counts,actual_instruction_binding=binding,
  early_guard_same_retained_PHP=True,canonical_entry_SP_half_open=['07','FB'],
  lower_stack_bound='Foreground nonwrap to B0A7 requires7 cells. Hardware/handler interrupts are admitted only when their original nonwrapped frame also fits.',
  low_SP_case='EntrySP<=F7 implies max two-pop gap<=F9, soFA remains above SP and is live throughout.',
  high_SP_cases=cases,hardware_PC_low_values_at_FA={f'{p:04X}':f'{v:02X}'for p,v in sorted(lows.items())},
  hardware_PC_high_values_at_FA={f'{p:04X}':f'{v:02X}'for p,v in sorted(highs.items())},
  foreground_FA_writes=writes,proved_predicate='If the new guard sees01FA!=84, the unchanged old D7 read also sees!=84 in every admitted canonical nonwrapped frame.',
  literal_FA_byte_identity_for_high_gaps=False,no_arbitrary_near_SP_or_stack_history_claim=True,
  interrupt_contract='Original IRQ/NMI preserves foreground registers/flags and true live stack and uses only its own nonwrapped hardware/additional frames. No nested/overflow/arbitrary-handler theorem.',
  other_mutable_guard_fields='SelectedCharacter and FmGroups stability remain separate source/ISR obligations.',
  source_CPU_only=True,Mesen=False,output_files=0,ROM_copies=0,
  source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in(__file__,Route.__file__,Profile.__file__,ROOT/'src/mmc5.s')})


if __name__=='__main__':
 print('WWF_SIDE_MARKER '+json.dumps(qualify(Profile.T.ROM.read_bytes()),separators=(',',':')),flush=True)
