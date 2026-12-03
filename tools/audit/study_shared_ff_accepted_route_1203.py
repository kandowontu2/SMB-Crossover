"""UNQUALIFIED accepted-key FF route/layout study, no image/output writer.

The existing complete key membership/trap remains. This only demonstrates
source-owned byte funding and measures the old repeated forwarding scopes.
It is not an ABI, reader, interrupt, candidate or native qualification.
"""
import ast
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_fc_key_lookup_1130 as Key
import compose_shared_nr_public_tail_1130 as Nr
import study_shared_main_calls_1203 as Main

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
FIELDS=(0xb7d0,0xb600,0xb6d0,0xb6c0,0xb6a0,0xb820,0xb690,0xb610,0xb620)
ELIGIBLE_FIELDS=(0xb600,0xb6a0,0xb690,0xb610,0xb620)
MEASURED_701C=dict(
 input_SHA256='701c113fd0238b54e9607d5da9fa7aae7a9f29cb8b9f8aafc82115cd8e58b94f',
 executed_study_SHA256='27f0205f0a41c4b0794e56bb92b02a62f3adeb4428b597957435c1e2538bc36f',
 name='FF FIGHTER',warm_updates=16,Main_cycles=41437,NMI_cycles=4259,
 CF_forwarder_calls=9,CF_forwarder_exclusive_each=168,total_CF_exclusive=1512,
 actual_A1CC_eligible_calls=5,eligible_gross_removable=840,
 eligible_fields=['B600 Movement','B6A0 Head','B690 Visible','B610 Graphics','B620 Draw'],
 ineligible_here=['B6C0/B6D0 use delivered C2 metadata path','B7D0 UI/B820 object-tail invoke CF directly'],
 estimated_net_about=715,net_is_unexecuted_estimate=True,
 hypothetical_foreign_negative_key_tax_about=14,
 status='PARKED below requested1000-cycle target; no candidate/equivalence/native proof')


def program():
 """Exact104B core, original10B tail, reclaimed15B data and10B duplicates."""
 table=[0x10 if i<16 else 0 for i in range(9,32)]
 for row,key in enumerate(Key.KEYS[:-1]):table[(key&31)-9]=(key&0xf0)|row
 parsed=ast.parse(Path(Key.__file__).read_text())
 function=next(n for n in parsed.body if isinstance(n,ast.FunctionDef)and n.name=='program')
 assignment=next(n for n in function.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='source'for t in n.targets))
 source=eval(compile(ast.Expression(assignment.value),str(Key.__file__),'eval'),dict(vars(Key),table=table))
 old_tail=source.split('PublicTail:\n',1)[1].split('Reset:\n',1)[0]
 common=''' txa
 asl a
 asl a
 asl a
 asl a
LowStore:
 sta $016c
 lda #$b4
 ldx #$be
 bcs StoreHighBank
 lda #$b6
 ldx #$cf
StoreHighBank:
 sta $016d
 stx $0162
 jmp $a824
'''
 source=source.replace(old_tail,common,1)
 old=''' cmp #20
 beq $a563
 cmp #21
 beq $a563
 cmp #23
 beq $a563
'''
 new=''' eor #22
 beq ResetLegacy
 cmp #4
 bcc $a563
ResetLegacy:
'''
 assert source.count(old)==1;source=source.replace(old,new,1)
 left=source.index('.segment "TAIL"');right=source.index('.segment "CHECK"',left)
 source=source[:left]+'''.segment "TAIL"
 tya
 tax
 pla
 pla
 pla
 tay
 plp
 jmp $fe2f
'''+source[right:]
 source+='''
.segment "FF_PREFIX"
 ; Only accepted rows0..14 enter. Preserve original X in saved Y; the
 ; original non-wrapped stack contract makes0101,X the own pushed row.
 txa
 pha
 asl a
 tsx
 adc $0101,x
 inx
 txs
 sec
 jmp LowStore
 nop
 nop
.segment "FF_GUARD"
 lda $6002
 cmp #22
 bne $a719
 jmp $a0fb
'''
 layout=dict(Key.LAYOUT,FF_PREFIX=(0xa0fb,15),FF_GUARD=(0xa6c9,10))
 result=Key.A1.Original.M.assemble(source,layout)
 assert result['used']=={name:size for name,(_,size)in layout.items()}
 assert result['symbols']['PublicTail']==0xa52b
 assert result['symbols']['Reset']==0xa546
 assert result['symbols']['CheckSelected']==0xa556
 return dict(assembly=result,source=source,source_SHA256=H(source.encode()))


def ledger(raw):
 """Construct a byte ledger, not a qualified image transform."""
 p=program();get=lambda pc,n:raw[16+124*8192+(pc&8191):16+124*8192+(pc&8191)+n]
 old=Key.program()
 assert get(0xa4fb,104)==old['images']['CORE']
 assert get(0xa824,10)==old['images']['TAIL']
 assert get(0xa716,15)==bytes.fromhex('ad0260c929f0034c24a84cc7a8eaea')
 assert get(0xa105,5)==get(0xa2ea,5)==get(0xa372,5)==get(0xa434,5)==bytes.fromhex('e0bed1d198')
 assert get(0xa6c9,5)==get(0xa666,5)==bytes.fromhex('b8a8a7b3bd')
 assert get(0xa6ce,5)==get(0xa66b,5)==bytes.fromhex('cebed1d1fa')
 edits=[]
 def add(pc,before,after,why):
  assert get(pc,len(before))==before and len(before)==len(after)
  edits.append(dict(bank=124,PC=f'{pc:04X}',bytes=len(before),before=before.hex(),after=after.hex(),why=why))
 # Move the two distinct arrays into exactly duplicated bank arrays; the
 # third Movement array shares its existing equal bank array atA434.
 add(0xa2ea,get(0xa2ea,5),get(0xa0fb,5),'Movement low array relocates into duplicate bank array')
 add(0xa372,get(0xa372,5),get(0xa100,5),'Movement high array relocates into duplicate bank array')
 changes={0xa0fb:0xa2ea,0xa100:0xa372,0xa105:0xa434,0xa2ea:0xa434,0xa372:0xa434,0xa6c9:0xa666,0xa6ce:0xa66b}
 operands=[]
 for call in Nr.CALLERS:
  code=get(call+3,21)
  assert code[0]==code[6]==code[12]==0xb9
  for n in(0,6,12):
   base=code[n+1]|code[n+2]<<8
   if base in changes:
    pc=call+4+n;target=changes[base]
    add(pc,base.to_bytes(2,'little'),target.to_bytes(2,'little'),'Owned indexed lookup follows moved/shared exact five-element array')
    operands.append((pc,base,target))
 for name,pc in(('CORE',0xa4fb),('TAIL',0xa824),('FF_PREFIX',0xa0fb),('FF_GUARD',0xa6c9)):
  data=p['assembly']['images'][name];add(pc,get(pc,len(data)),data,'Source reflow '+name)
 add(0xa716,get(0xa716,3),bytes.fromhex('4cc9a6'),'Accepted-key owning guard; public membership/trap unchanged')
 for pc in(0xa71e,0xa8d3):add(pc,bytes.fromhex('24a8'),bytes.fromhex('2ba5'),'Old internal PublicTail references follow original math entry')
 # Reset moved4 bytes only after source-equivalent admission saves4 bytes.
 at=16+93*8192+(0xa095&8191)
 assert raw[at:at+15]==bytes.fromhex('a9428d6c01a9a58d6d01a9fc205a01')
 edits.append(dict(bank=93,PC='A096',bytes=1,before='42',after='46',why='Sole source Reset caller follows relocated source entry'))
 for bank in(119,120,125,127):
  at=16+bank*8192+(0xfe2c&8191)
  assert raw[at:at+8]==bytes.fromhex('8d620168684c6101')
 ranges=sorted((q['bank'],int(q['PC'],16),int(q['PC'],16)+q['bytes'])for q in edits)
 assert all(b!=nb or end<=start for(b,pc,end),(nb,start,stop)in zip(ranges,ranges[1:]))
 return dict(qualified=False,source_only_layout_fits=True,edits=edits,
  image_not_constructed=True,reset_admission_old=[20,21,23],
  reset_admission_xor_rule=[v for v in range(256)if 1<=v^22<4],
  actual_indexed_operand_retargets=operands,
  assembly_source_SHA256=p['source_SHA256'],
  invariant='Key membership/failure and A1CC remain; only accepted selected22 rows0..14 may take the new direct BE path.',
  pending=['Full incoming flags/registers/live stack and all source valid/fault callbacks; all15fields, not just sampled9.',
   'Removed CF mapper transaction/retirement and exact SMC publication/read effects, including IRQ/NMI partial-bank gaps.',
   'Current machine/data readers of moved five-element arrays and changed code, no arbitrary malformed pointer or wrapping-stack claim.',
   'New current-parent C2 skipped-FC-prefix wrapper; frozen whole-FC guards must remain unchanged.',
   'Foreign accepted-key branch tax and actual gameplay/native execution frequency.'])


def measure(raw,name='FF FIGHTER',warm_updates=16):
 with Main.T.context():
  m=Main.T.Q.P.start(raw,name)
  for _ in range(warm_updates):Main.T.B.main_step(m,0,Main.Calls())
  trace=Main.Calls();main,nmi=Main.T.B.main_step(m,0,trace)
 rows=[dict(PC=f'{pc:04X}',**trace.closed[207,pc])for pc in FIELDS]
 eligible=[q for q in rows if int(q['PC'],16)in ELIGIBLE_FIELDS]
 return dict(input_SHA256=H(raw),name=name,warm_updates=warm_updates,Main_cycles=main,NMI_cycles=nmi,
  actual_forwarders=rows,exclusive_forwarder_total=sum(q['exclusive']for q in rows),
  actual_A1CC_eligible_forwarders=eligible,
  eligible_calls=sum(q['calls']for q in eligible),eligible_gross_removable=sum(q['exclusive']for q in eligible),
  estimated_net_about715_for_five_fields_not_measured=True,
  total9_CF_work_is_not_the5_field_design_gain=True,
  note='One actual source idleMain; CF exclusives include routing/transport and cannot be added to overlapping inclusive scopes. No native-average/FPS claim.')


def qualify(raw):
 q=ledger(raw)
 assert q['reset_admission_xor_rule']==[20,21,23]
 return dict(qualified=False,passed_layout=True,parent_SHA256=H(raw),layout=q,
  profile=measure(raw),source_CPU_only=True,Mesen=False,ROM_copies=0,output_files=0,
  source_SHA256={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes())for p in(__file__,Key.__file__,Nr.__file__,Main.__file__)})


if __name__=='__main__':
 print('FF_ACCEPTED_ROUTE_STUDY '+json.dumps(qualify(Main.T.ROM.read_bytes()),separators=(',',':')),flush=True)
