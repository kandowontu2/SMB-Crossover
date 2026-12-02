"""Source-only near/far funding ISR proof at matched transport states.

Real Mario/Hogan cold/menu/Main worlds supply audio/header state. The tail
frames are explicit public ABI fixtures; NmiDisable0 is a conservative extra
case, not a claim of normal-ready Main reachability. No artifact writer.
"""
from collections import Counter

import compose_shared_ff_side_transport_1202 as C
import check_shared_ff_side_transport_1202 as F

T=F.T


def signature(c):
 m=c.memory
 return(T.regs(c)[:-1],T.J.state(m),F.peek(m,0x100,0x140),F.peek(m,0x101+c.sp,0x200))


def entry(base,code,pc,shape):
 m=T.N.fork(base);m.bundle=dict(m.bundle,raw=code)
 T.N.put(m,CurrentBank=0xd9)
 m[0x5115]=0xd9;m[0x16a]=0x55
 c=T.N.NesMPU(memory=m,pc=pc)
 c.a,c.x,c.y,c.p,c.sp=0x37,7,14,0x69,224;c.stPushWord(0x5aff)
 if shape=='far':c.stPush(129);c.stPushWord(0x16d)
 T.clear(m);return c


def owning(c,target,watch=None):
 for _ in range(1000):
  if T.point(c)==target:return
  if watch:watch(c)
  c.step()
 raise AssertionError(('Funding owner bound',T.point(c),target))


def qualify(raw,candidate=None):
 image=C.compose(raw)if candidate is None else bytes(candidate)
 assert C.inverse(image,raw)==raw
 counts=Counter();rows=[];minimum=255
 with T.context():
  for name in('MARIO','HULK HOGAN'):
   base=T.Q.P.start(raw,name);total=0
   for pc,low in F.TAILS:
    for shape in('near','far'):
     paths=[]
     for code in(raw,image):
      c=entry(base,code,pc,shape);path=[]
      owning(c,(0xcf,0xa800+low),lambda q:path.append(F.Clone.clone(q))if T.point(q)[0]==0xd9 else None)
      paths.append(path)
     for cut in paths[1]:
      matches=[old for old in paths[0]if signature(old)==signature(cut)]
      assert matches,('Old funding state match',name,pc,shape,T.point(cut))
      for kind,disable in(('irq',255),('nmi',255),('nmi',0)):
       pair=[F.Clone.clone(matches[0],raw),F.Clone.clone(cut,image)]
       for c in pair:
        T.N.put(c.memory,NmiDisable=disable);c.p&=~4;T.clear(c.memory)
        before=T.regs(c);live=F.peek(c.memory,0x101+c.sp,0x200);smc=F.peek(c.memory,0x15a,0x17b)
        resume=c.pc,c.sp;getattr(c,kind)()
        def depth(q):
         nonlocal minimum
         minimum=min(minimum,q.sp)
        T.execute(c,resume,depth)
        after=T.regs(c)
        regs=lambda r:tuple(v&0xef if i==3 else v for i,v in enumerate(r))
        assert regs(before)==regs(after)and F.peek(c.memory,0x101+c.sp,0x200)==live
        # Native0140..0159 includes ReloadCHRBank0146. A normal NMI may
        # legitimately clear it; the complete paired boundary compares all
        # these bytes. Only copied SFC015A..017A is individually invariant.
        assert F.peek(c.memory,0x15a,0x17b)==smc
        owning(c,(0xcf,0xa800+low))
       F.ORIGINAL_EQUAL(pair[0].memory,pair[1].memory,(name,pc,shape,T.point(cut),kind,disable),[T.regs(q)for q in pair])
       counts[kind,disable]+=1;total+=1
   rows.append(dict(name=name,vectors=total))
 return dict(passed=True,rows=rows,vectors={str(k):v for k,v in counts.items()},
  matched_old_transport_state_before_every_new_D9_instruction=True,near_far=True,
  AXYP_PC_SP_0100_017A_live_stack_all_private_RAM_and_all_ordered_hardware_writes_exact=True,
  minimum_ISR_SP=minimum,footer_masks=0,page1_masks=0,
  scope='Public near/far tail frames in real post-Main Mario/Hogan worlds. Busy255/normal0 are explicit ISR ABI fixtures; no normal-ready Main or nested-NMI reachability claim.')
