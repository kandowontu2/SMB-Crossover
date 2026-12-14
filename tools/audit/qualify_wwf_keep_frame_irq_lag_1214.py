"""Actual current WWF keep-frame IRQ/busy-NMI stack and reader supplement.

Append one aggregate only. No emulator, ROM file, copied tree or captures.
The21-byte retired context is excluded only by its explicit source ownership;
native registers, live hardware frame and all33 SMC bytes stay exact.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,inspect

import compose_wwf_keep_frame_lag_1214 as C
import compose_karnov_result_copy_1214 as K
import check_kirby_joint_irq_1211 as IRQ

T=C.T;N=T.N;H=lambda b:sha256(b).hexdigest()
SOURCE=inspect.getsource(IRQ.vector).replace('def vector(', 'def main_vector(')
SOURCE=SOURCE.replace('T.execute(c,(0x5b00,224),bound=500000)',
                      'T.execute(c,(reference.pc,reference.sp),bound=500000)')
SOURCE=SOURCE.replace('0x17b<=a<0x1e1','0x17b<=a<0x101+reference.sp')
SOURCE=SOURCE.replace('T.peek(m,0x1e1,0x200)==T.peek(ref,0x1e1,0x200)',
                      'T.peek(m,0x101+reference.sp,0x200)==T.peek(ref,0x101+reference.sp,0x200)')
_namespace=dict(vars(IRQ));exec(SOURCE,_namespace);main_vector=_namespace['main_vector']


def pair(installed):
    raw=C.inverse(installed,C.PARENT);image=C.compose(raw,C.PARENT)
    assert H(image)==C.CANDIDATE
    assert C.compose(image)==image and C.inverse(raw)==raw
    assert C.inverse(image,C.PARENT)==raw
    assert K.transform(C.transform(K.inverse(raw)))==image
    assert K.transform(C.transform(K.inverse(image),True))==raw
    assert C.transform(C.transform(K.inverse(raw)),True)==K.inverse(raw)
    # A mixed journal is neither a complete old nor a complete new layer.
    mixed=bytearray(raw);pc,old,new=C.program()[0]
    mixed[C.off(pc):C.off(pc)+len(new)]=new
    for operation in(C.compose,C.inverse):
        try:operation(mixed)
        except AssertionError:pass
        else:raise AssertionError('Partial WWF journal accepted')
    return raw,image


class Trace:
    def __init__(self,watch=None):self.watch=watch;self.end=None;self.cpu=None;self.minimum=255;self.minimum_key=None
    def run(self,c,stop):
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:
                self.end=T.regs(c);self.cpu=c;c.memory.joint_last_Main=self.end;return
            if c.sp<self.minimum:self.minimum=c.sp;self.minimum_key=(T.point(c),c.sp)
            if self.watch:self.watch(c)
            c.step()
        raise AssertionError('Current WWF Main bound')


class RetiredBus(T.AuditBus):
    def retired(self,address):
        return (getattr(self,'keep_frame_guard',False) and isinstance(address,int)
                and 0x8000<=address<=0xffff
                and self.rawtags[(address-0x8000)//8192]==2
                and 0x1fc5<=address&8191<0x1fda)
    def __getitem__(self,address):
        assert not self.retired(address),('Retired physicalRAM2 context read',address)
        return super().__getitem__(address)
    def __setitem__(self,address,value):
        assert not self.retired(address),('Retired physicalRAM2 context write',address,value)
        return super().__setitem__(address,value)


def closure(raw,image):
    b=raw[C.off(0xa000):C.off(0xa000)+8192]
    new=image[C.off(0xa000):C.off(0xa000)+8192]
    # Exact resident call/return source roots. The rewritten helper stays at
    # its one original entry; the two old detached exits become unreachable.
    near=lambda data,start,end:[(0xa000+i,int.from_bytes(data[i+1:i+3],'little'))
       for i in range(8190)if data[i]in(0x20,0x4c)and start<=int.from_bytes(data[i+1:i+3],'little')<end]
    assert near(b,0xb9b3,0xb9b4)==near(new,0xb9b3,0xb9b4)==[(0xb31a,0xb9b3),(0xb425,0xb9b3),(0xb57b,0xb9b3)]
    assert near(b,0xb9d2,0xb9e8)==[(0xb3ee,0xb9dc),(0xb43b,0xb9d2),(0xb621,0xb9d2)]
    assert not near(new,0xb9d2,0xb9e8)
    descriptors=[]
    for row in range(36):
        at=0x17dc+3*row;pc=int.from_bytes(b[at:at+2],'little');bank=b[at+2]
        assert not(bank==0xe0 and 0xb9b3<=pc<0xb9e8)
        descriptors.append((pc,bank))
    src=(C.ROOT/'tools/reference/wwf_hogan_runtime_v13.s').read_text()
    declaration=src.index('WfDetachedFrame:.res 21')
    active=src[src.index('WfDetachRuntime:'):]
    assert src.count('jsr WfDetachRuntime')==3
    assert src.count('jmp WfDetachedReturnPending')==2 and src.count('jmp WfDetachedReturnC')==1
    assert 'WfDetachedFrame'not in src[:declaration].replace('.export WfDetachedFrame,WfDetachedFrameEnd','')
    assert active.count('WfDetachedFrame')==6
    # Source-symbol consumers outside this declaring module are tooling,
    # not another authored game source. Numeric mapped aliases remain a
    # separate initialized-pointer ownership condition.
    outside=[]
    for path in(C.ROOT/'src').rglob('*'):
        if path.suffix.lower()not in('.s','.inc'):continue
        if 'WfDetachedFrame'in path.read_text(errors='replace'):outside.append(str(path.relative_to(C.ROOT)))
    assert not outside
    return dict(passed=True,near_helper_callers=near(new,0xb9b3,0xb9b4),
                orphan_detached_return_callers=[],registered_service_descriptors=descriptors,
                authored_external_symbol_consumers=outside,
                only_context_consumers='Old31-byte detach and two old detached exits; all3 live exits now use the original hardware-frame restore leaves.',
                scope='Initialized typed WWF source frame APIs; raw interior calls or arbitrary C2 data pointers are excluded. Current music streams physically use RAM1 and C500..C5BF audio state; no new context allocation.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    path=args.output/'receipt.json';aggregate=json.loads(path.read_bytes());trial=aggregate['WWF_keep_frame_trial']
    assert trial['passed'] and len(trial['families'])==6
    raw,image=pair(T.ROM.read_bytes())
    assert trial['parent_SHA256']==C.PARENT and trial['candidate_SHA256']==C.CANDIDATE
    assert trial['journal']==[dict(PC=pc,before=a.hex(),after=b.hex())for pc,a,b in C.program()]
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
           source_only=True,Mesen=False,ROM_files=0,rows=[],
           recipe=dict(current_parent_PIN=C.PARENT,exact_candidate_PIN=C.CANDIDATE,
                       forward_and_inverse_idempotent=True,post_install_parent_reconstruction_exact=True,
                       disjoint_Karnov_layer_commutes=True,partial_WWF_journal_rejected=True,
                       installed_parent_file_dependency=False),
           bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,C.__file__,K.__file__,IRQ.__file__)},
           real_Main_IRQ_observer_SHA256=H(SOURCE.encode()))
    q['retired_context_closure']=closure(raw,image)
    aggregate['WWF_keep_frame_interrupts']=q
    def save():path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    save();print('WWF_KEEP_FRAME_CLOSURE_PASS',q['candidate_SHA256'],flush=True)
    with T.context(),patch.object(T.W,'ControllerBus',RetiredBus):
        for name in('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT'):
            m=T.Q.P.start(image,name)
            assert isinstance(m,RetiredBus)
            m.ram[2][0x1fc5:0x1fda]=bytes((73+29*i)&255 for i in range(21))
            m.keep_frame_guard=True
            for _ in range(4):T.B.main_step(m,0,Trace())
            seed=N.fork(m);reference=Trace();T.B.main_step(m,0xc0,reference)
            seen=set();cuts=[];busy=[]
            def watch(c):
                point=T.point(c)
                helper=point[0]==0xe0 and(0xb9b3<=c.pc<0xb9ce or c.pc in(0xb934,0xb624))
                deepest=(point,c.sp)==reference.minimum_key
                if not(helper or deepest):return
                kind='deepest'if deepest else'helper'
                key=point[0],c.pc,bool(c.p&4),kind
                if key in seen:return
                seen.add(key)
                if not c.p&4:
                    for pending in(0,128):
                        cost,_=main_vector(c,pending,reference.cpu);assert cost==120
                    cuts.append(dict(kind=kind,PC=c.pc,tag=point[0],SP=c.sp,P=c.p))
                # One genuinely deepest busy NMI per class. Validate the
                # interruption's own frame rather than equating its audio
                # advancement to an uninterrupted NMI count.
                if deepest and not busy:
                    d=IRQ.clone(c);dm=d.memory;before=T.regs(d)
                    live=T.peek(dm,0x101+d.sp,0x200);smc=T.peek(dm,0x15a,0x17b)
                    assert N.get(dm,'NmiDisable')&128
                    resume=d.pc,d.sp;minimum=d.sp;clock=d.processorCycles;d.nmi()
                    for _ in range(500000):
                        if(d.pc,d.sp)==resume:break
                        minimum=min(minimum,d.sp);d.step()
                    else:raise AssertionError('Actual deepest busy NMI bound')
                    assert T.regs(d)==before and T.peek(dm,0x101+d.sp,0x200)==live
                    assert T.peek(dm,0x15a,0x17b)==smc and not dm.blocked
                    assert minimum>=0x7b,('NMI stack entered native globals',name,minimum)
                    T.execute(d,(reference.cpu.pc,reference.cpu.sp),bound=500000)
                    assert d.sp==reference.cpu.sp and not dm.blocked
                    busy.append(dict(point=point,entry_SP=resume[1],minimum_busy_NMI_SP=minimum,
                                     cycles=d.processorCycles-clock,raw_interrupted_AXYP_PC_SP_and_live_frame_exact=True,
                                     all33_SMC_exact=True,resumed_real_Main_return=True))
            replay=Trace(watch);T.B.main_step(seed,0xc0,replay)
            assert replay.end==reference.end and T.J.state(seed)==T.J.state(m)
            assert busy and cuts
            q['rows'].append(dict(name=name,minimum_Main_SP=reference.minimum,
                                  IRQ_vectors=2*len(cuts),IRQ_cuts=cuts,busy_NMI=busy[0],
                                  retired_context_poisoned21=True,
                                  actual_retired_context_reads_or_writes=0))
            save();print('WWF_KEEP_FRAME_INTERRUPTS',name,2*len(cuts),reference.minimum,busy[0]['minimum_busy_NMI_SP'],flush=True)
    q['passed']=True
    q['scope']='Actual current6-family changed-helper/restore/deepest Main IRQs and one real deepest B+A busy NMI per class. Interrupted registers/live hardware context/SMC restored exactly; NMI score advancement intentionally retained. Retired context typed-source ownership closed; arbitrary stale interior calls/pointers/old states remain excluded.'
    save();print('WWF_KEEP_FRAME_INTERRUPTS_COMPLETE',flush=True)


if __name__=='__main__':main()
