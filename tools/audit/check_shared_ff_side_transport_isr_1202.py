"""Unqualified source-only FF-side ISR correspondence; no artifact writer.

Symbolic hardware events must be source-bound NMI restores of its own
interrupted logical A bank. Every other ISR event remains ordered/exact.
The side frame's three retired FC/CF/CF transactions are identified outside
the ISR interval. No general mapper filter, native-page1 or footer mask.
"""
from collections import Counter
import argparse
import json
from unittest.mock import patch

import check_shared_ff_side_transport_1202 as F
import compose_shared_collision_metadata_1202 as C2

T=F.T
RESTORES={(0xff,0xe400):'f0ad45018d1551',
 (0xff,0xf084):'2025a4688d1551',
 (0xfe,0x9181):'20f6cb688d1551',
 (0xff,0xf0cf):'d006ea688d1551'}


def prefix_keys(seed,code):
 c=F.Clone.clone(seed,code);T.clear(c.memory);keys=[]
 for _ in range(2500):
  key=(*T.point(c),c.sp)
  retained_BE=any(p==0x5115 and v==0xbe for p,v in c.memory.joint_io_writes)
  keys.append((key,retained_BE))
  if T.point(c)==(0xbe,0xb42a):return keys
  c.step()
 raise AssertionError(('Pre-provider prefix bound',T.point(c)))


def interrupted(seed,code,key,kind,disable):
 c=F.Clone.clone(seed,code);m=c.memory;T.clear(m)
 T.N.put(m,NmiDisable=disable)
 s=c.sp;saved=list.__getitem__(m,0x103+s)
 stop=((list.__getitem__(m,0x104+s)|list.__getitem__(m,0x105+s)<<8)+1,s+5)
 for _ in range(2500):
  if(*T.point(c),c.sp)==key:break
  c.step()
 else:raise AssertionError(('Unreached ISR cut',key))
 if kind=='irq'and c.p&4:return None
 begin=len(m.joint_io_writes);read_begin=len(m.joint_reads);ram_begin=len(m.ram_writes)
 logical=list.__getitem__(m,0x145);before=T.regs(c)
 live=F.peek(m,0x101+c.sp,0x200);smc=F.peek(m,0x140,0x17b)
 restore_sites=[];own_A=[True]
 def watch(q):
  p=q.pc
  if F.peek(q.memory,p,p+3)==bytes.fromhex('8d1551'):
   here=T.point(q)
   if kind=='nmi'and here in RESTORES:
    before=F.peek(q.memory,p-4,p+3)
    assert before.hex()==RESTORES[here]and q.a==logical,('Exact own-A restore source/value',here,before.hex(),q.a,logical)
    restore_sites.append((len(m.joint_io_writes),here,before.hex()));own_A[0]=True
   else:own_A[0]=False
 bus=type(m);get=bus.__getitem__
 def read(memory,address):
  assert not(memory is m and own_A[0]and isinstance(address,int)and 0xa000<=address<0xc000),('ISR consumed interrupted A view',key,kind,disable,hex(address),T.point(c))
  return get(memory,address)
 resume=c.pc,c.sp;getattr(c,kind)()
 with patch.object(bus,'__getitem__',read):T.execute(c,resume,watch)
 after=T.regs(c)
 regs=lambda r:tuple(v&0xef if i==3 else v for i,v in enumerate(r))
 assert regs(before)==regs(after),('Individual ISR CPU',key,kind,disable)
 assert F.peek(m,0x101+c.sp,0x200)==live and F.peek(m,0x140,0x17b)==smc
 end=len(m.joint_io_writes);isr=list(m.joint_io_writes[begin:end])
 a=[i for i,(p,v)in enumerate(isr)if p==0x5115]
 if kind=='nmi':
  assert a and isr[a[-1]]==(0x5115,logical),('Exact NMI interrupted-A restore',key,isr)
  assert m.rawtags[1]==logical
  assert restore_sites and restore_sites[-1][0]==begin+a[-1]
  for index,pc,encoded in restore_sites:
   assert m.joint_io_writes[index]==(0x5115,logical)
   isr[index-begin]=(0x5115,'interrupted logical A')
 else:assert not a,('Native IRQ must not map A',key,isr)
 isr_reads=list(m.joint_reads[read_begin:]);isr_ram=list(m.ram_writes[ram_begin:])
 T.execute(c,stop)
 # Bind the removed A-window maps to this completed genuine side frame.
 maps=[(i,v)for i,(p,v)in enumerate(m.joint_io_writes)if p==0x5115 and not begin<=i<end]
 values=[v for i,v in maps]
 old=code[F.off(89,0xaa93):F.off(89,0xaa93)+5]==bytes.fromhex('a9828d6c01')
 if old:
  assert values[:3]==[0xfc,0xcf,0xbe]and values[-2:]==[0xcf,saved],('Three exact old side maps',values)
  retired={maps[0][0],maps[1][0],maps[-2][0]}
 else:
  assert values[0]==0xbe and values[-1]==saved,('Retained direct side maps',values)
  retired=set()
 writes=[]
 for i,w in enumerate(m.joint_io_writes):
  if i in retired:continue
  if begin<=i<end:
   if i==begin:writes.extend(isr)
  else:writes.append(w)
 return c,writes,isr_reads,isr_ram,[(pc,code)for _,pc,code in restore_sites]


def qualify(raw,candidate=None):
 image=F.prototype(raw)if candidate is None else bytes(candidate)
 assert image==F.prototype(raw)
 for(tag,pc),encoded in RESTORES.items():
  at=F.off(tag,pc);assert raw[at-4:at+3].hex()==encoded and image[at-4:at+3].hex()==encoded
 counts=Counter();rows=[]
 with T.context():
  m=T.Q.P.start(raw,'FF FIGHTER');cap=F.Capture();T.B.main_step(m,0,cap)
  seed=cap.seeds[0];paths=[prefix_keys(seed,code)for code in(raw,image)]
  assert max(map(len,paths))<220
  start=paths[0][0][0];assert start==paths[1][0][0]
  # A retained BE map must remain on the same side of the interrupt.
  # Removed FC/CF-only phases correspond to the other prefix's entry.
  pairs=[(key,paths[1][-1 if mapped else 0][0])for key,mapped in paths[0]]
  pairs.extend((paths[0][-1 if mapped else 0][0],key)for key,mapped in paths[1][1:])
  for index,(oldkey,newkey)in enumerate(pairs):
   for kind,disable in(('irq',255),('nmi',255),('nmi',0)):
    result=[interrupted(seed,code,key,kind,disable)for code,key in zip((raw,image),(oldkey,newkey))]
    if any(v is None for v in result):
     assert all(v is None for v in result),('IRQ admission mismatch',oldkey,newkey)
     continue
    (a,aw,ar,ap,asites),(b,bw,br,bp,bsites)=result
    label=('FF prefix ISR',oldkey,newkey,kind,disable)
    assert ar==br,(label,'All ordered ISR reads')
    assert asites==bsites,(label,'Source-bound interrupted-A restore sites',asites,bsites)
    if index==0:print('FF_SIDE_ISR_RESTORE_SITES '+json.dumps(dict(vector=kind,disable=disable,sites=asites)),flush=True)
    assert aw==bw,(label,'All retained ordered hardware writes',aw,bw)
    original=a.memory.joint_io_writes,b.memory.joint_io_writes
    try:
     a.memory.joint_io_writes=aw;b.memory.joint_io_writes=bw
     F.ORIGINAL_EQUAL(a.memory,b.memory,label,[T.regs(a),T.regs(b)])
    finally:a.memory.joint_io_writes,b.memory.joint_io_writes=original
    counts[kind,disable]+=1
   if index%24==23:
    print('FF_SIDE_ISR_PROGRESS '+json.dumps(dict(cuts=index+1,total=len(pairs))),flush=True)
  rows.append(dict(name='FF FIGHTER',old_prefix_instructions=len(paths[0]),new_prefix_instructions=len(paths[1]),paired_cuts=len(pairs)))
 return dict(passed=True,rows=rows,vectors={str(k):v for k,v in counts.items()},
  every_original_and_candidate_preprovider_instruction=True,
  AXYP_PC_SP_0100_017A_live_stack_all_private_RAM_ordered_reads_writes_PPU_OAM_exact=True,
  exact_mapper_difference='Three side transport5115writes FC,CF,CF removed. Four exact native own-A restore sites (three audio PLA/STA5115, one normal-publication LDA0145/STA5115) carry their interrupted logical A selector. Every other hardware event stays ordered/exact. Retained BE mapping stays before/after the interrupt in both images.',
  own_A_restore_sites=[dict(tag=tag,pc=f'{pc:04X}',bytes=code)for(tag,pc),code in RESTORES.items()],
  no_ISR_opcode_or_data_reads_from_interrupted_A_before_first_temp_map_or_after_any_restore=True,
  footer_masks=0,page1_masks=0,nested_NMI_not_claimed=True,native_qualified=False)


def main():
 p=argparse.ArgumentParser(description=__doc__);p.parse_args()
 installed=T.ROM.read_bytes();raw=installed if F.H(installed)==F.PARENT else C2.inverse(installed,expected_parent=F.PARENT)
 result=qualify(raw)
 print('FF_SIDE_ISR '+json.dumps(dict(result=result,parent=F.H(raw),installed_at_start=F.H(installed),
  candidate=F.H(F.prototype(raw)),helper_SHA256=F.H(F.Path(__file__).read_bytes()),
  study_SHA256=F.H(F.Path(F.__file__).read_bytes()),output_files=0,Mesen=False),separators=(',',':')),flush=True)


if __name__=='__main__':main()
