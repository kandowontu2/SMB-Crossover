"""Read-only current FF authentication cost study; no candidate or writer."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import check_shared_ff_side_transport_1202 as F

T=F.T
H=lambda data:sha256(data).hexdigest()
off=lambda pc:16+62*8192+(pc&8191)


class Cost:
 def __init__(self):self.end=None;self.pending=[];self.checks=[];self.regions=Counter();self.pc=Counter()
 def run(self,c,stop):
  for _ in range(2500000):
   if(c.pc,c.sp)==stop:
    assert not self.pending,self.pending
    self.end=T.regs(c);c.memory.joint_last_Main=self.end;return
   here=T.point(c)
   for item in list(self.pending):
    if(c.pc,c.sp)==item['stop']:
     self.checks.append(dict(entry=item['entry'],cycles=c.processorCycles-item['cycle'],
      header_reads=item['reads'],expected_ROM_compares=item['compares'],loop_branches=item['branches']))
     self.pending.remove(item)
   if here in((0xbe,0xaa2d),(0xbe,0xaa2f)):
    # AA2F is the shared TXA entry after PHP/PHA. A direct AA2D call also
    # reaches it; count that call once, from its true public entry.
    if not self.pending:
     extra=2 if c.pc==0xaa2f else 0;s=c.sp;get=lambda at:list.__getitem__(c.memory,at)
     ret=get(0x101+s+extra)|get(0x102+s+extra)<<8
     self.pending.append(dict(entry=f'{c.pc:04X}',cycle=c.processorCycles,
      stop=((ret+1)&65535,s+2+extra),reads=0,compares=0,branches=0))
   if self.pending:
    item=self.pending[-1]
    if here[0]==0xbe:
     item['reads']+=c.pc in(0xaa46,0xaa4e,0xaa56,0xaa5e)
     item['compares']+=c.pc in(0xaa49,0xaa51,0xaa59,0xaa61)
     item['branches']+=c.pc==0xaa67
   before=c.processorCycles;c.step();delta=c.processorCycles-before
   if here[0]==0xbe:
    self.pc[here[1]]+=delta
    if 0xaa2d<=here[1]<0xaa7e or 0xbff5<=here[1]<0xc000:self.regions['FwCheck_native_code']+=delta
   self.regions['all_Main']+=delta
  raise AssertionError(('FF cost bound',T.point(c),c.sp))


def qualify(raw):
 # Exact live four-lane loop and immutable expected-cookie comparison order.
 loop=bytes.fromhex('a203bde0dfdd0eafd023bde4dfdd12afd01bbde8dfdd16afd013bdecdfdd1aafd00bca10dd')
 assert raw[off(0xaa44):off(0xaa44)+len(loop)]==loop
 assert raw[off(0xb42a):off(0xb42a)+3]==bytes.fromhex('4cd6b4')
 rows=[]
 with T.context():
  for name in('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF'):
   memory=T.Q.P.start(raw,name)
   for phase,pad in(('idle',0),('Right',1)):
    trace=Cost();cycles=T.B.main_step(memory,pad,trace)
    full=[x for x in trace.checks if x['header_reads']==16]
    assert all(x['header_reads']==x['expected_ROM_compares']for x in trace.checks)
    rows.append(dict(name=name,phase=phase,Main=cycles[0],NMI=cycles[1],
     completed_checks=len(trace.checks),check_cycles=dict(Counter(x['cycles']for x in trace.checks)),
     entry_counts=dict(Counter(x['entry']for x in trace.checks)),full16_checks=len(full),
     exclusive_native_check_cycles=trace.regions['FwCheck_native_code'],
     immutable_ROM_compare_cycles=sum(trace.pc[p]for p in(0xaa49,0xaa51,0xaa59,0xaa61)),
     loop_branch_cycles=trace.pc[0xaa67],
     unqualified_immediate_unroll_gross_saving=43*len(full)))
 return dict(source_CPU_only=True,Mesen=False,ROM_copies=0,output_files=0,
  input_SHA256=H(raw),BEBank_SHA256=H(raw[16+62*8192:16+63*8192]),rows=rows,
  rewrite_or_funding_qualified=False,
  proposed_math='Keep16volatile-header-readorder and X3..0/DEX evolution. Replace16immutableROM CMPabsX with CMPimm (32cycles), remove four BPLs (11cycles). Gross43/successful check; approximately81 additional bytes. No guards removed and no implementation here.')


if __name__=='__main__':
 result=qualify(T.ROM.read_bytes());result['source_SHA256']=H(Path(__file__).read_bytes())
 print('FF_AUTH_COST '+json.dumps(result,separators=(',',':')),flush=True)
