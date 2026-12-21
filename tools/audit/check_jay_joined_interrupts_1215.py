"""Actual reached joined-worker interrupt boundaries; one source-only receipt.

Busy NMI is injected only where the genuine producer has NmiDisable=255.
Visible normal-NMI and nested-NMI timing are not simulated. Real IRQ is
executed at naturally I0 heads and masked at naturally I1 heads.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse, importlib, json, traceback
import check_jay_joined_failures_1215 as J
import qualify_lives_portrait_isr_1214 as Clone

F,S=J.F,J.S
H=lambda b:sha256(b).hexdigest()


def ranges(labels):
    return dict(context_prefix=(labels['Resume'],labels['Pump']),
        context_body=(labels['ColdSuspend'],labels['MountCopy']),
        mapping=(labels['DecodeDestination'],labels['BootstrapState']),
        input_mapping=(labels['MapInput'],labels['PutByte']),
        early=(labels['EarlyCheck'],labels['EarlyDone']),
        counter=(labels['Count'],labels['CountDone']+1),
        direct_failure=(labels['DirectFailure'],labels['Entry']),
        failure=(labels['Failed'],labels['ReadByte']),
        producer=(labels['Pump'],labels['PumpDone']+1))


def probe(original,base):
    m=Clone.clone(original.memory);m.joined_interrupt_arena=True
    c=base(memory=m,pc=original.pc)
    c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    before=S.T.regs(c);cycles=c.processorCycles;row=dict(minimum_SP=c.sp)
    if c.p&4:
        c.irq();assert S.T.regs(c)==before and c.processorCycles==cycles
        row['masked_IRQ']=True
    else:
        row.update(masked_IRQ=False,actual_IRQ=execute(original,base,'IRQ'))
        row['minimum_SP']=min(row['minimum_SP'],row['actual_IRQ']['minimum_SP'])
    row['busy_NMI']=m[0x139]==255 and not getattr(m,'joined_inside_normal_nmi',False)
    if row['busy_NMI']:
        row['actual_busy_NMI']=execute(original,base,'NMI')
        row['minimum_SP']=min(row['minimum_SP'],row['actual_busy_NMI']['minimum_SP'])
    return row


def execute(original,base,kind):
    m=Clone.clone(original.memory);m.joined_interrupt_arena=True
    c=base(memory=m,pc=original.pc)
    c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    before=S.T.regs(c);live=S.T.peek(m,0x101+c.sp,0x200);smc=S.T.peek(m,0x15a,0x17b)
    zp=S.T.peek(m,3,11);actor=tuple(map(bytes,m.ram[1:4]))
    maps=(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches))
    ppu=(m.ppu_addr,m.toggle,m.buffer)
    if kind=='IRQ':c.irq()
    else:c.nmi()
    minimum=c.sp
    for steps in range(200000):
        if(c.pc,c.sp)==(before[5],before[4]):break
        minimum=min(minimum,c.sp)
        assert m[c.pc],('Actual ISR BRK',kind,S.T.point(original),S.T.point(c))
        c.step()
    else:raise AssertionError(('Actual ISR bound',kind,S.T.point(original),S.T.point(c)))
    assert S.T.regs(c)==before,('Raw AXYP/SP/PC',kind,S.T.point(original),before,S.T.regs(c))
    assert S.T.peek(m,0x101+c.sp,0x200)==live,('Live stack',kind,S.T.point(original))
    assert S.T.peek(m,0x15a,0x17b)==smc,('33-byte SMC',kind,S.T.point(original))
    assert S.T.peek(m,3,11)==zp,('ZP03..0A',kind,S.T.point(original))
    assert tuple(map(bytes,m.ram[1:4]))==actor,('Actor/context/FIFO RAM',kind,S.T.point(original))
    assert (tuple(m.rawtags),m.low_bank,m.upper)==maps[:3],('Mapper',kind,S.T.point(original))
    if kind=='NMI':
        assert tuple(m.chr_latches)==maps[3],('Busy NMI CHR',S.T.point(original))
        assert(m.ppu_addr,m.toggle,m.buffer)==ppu,('PPU cursor/buffer',S.T.point(original))
        assert not any(at in(0x2006,0x2007,0x4014)for at,value in m.joint_io_writes),m.joint_io_writes
    return dict(minimum_SP=minimum,cycles=c.processorCycles,steps=steps)


def run(a):
    component=importlib.import_module(a.component)
    raw=F.ROM.read_bytes();assert H(raw)==F.PIN
    image=component.compose(raw);_,_,info=component.reference();labels=info['labels']
    assert component.inverse(image,raw)==raw
    source=H(Path(__file__).read_bytes());path=a.output/'receipt.json'
    q=json.loads(path.read_text())if path.exists()else dict(rows=[])
    if q.get('candidate_SHA256'):
        assert q['candidate_SHA256']==H(image)
        if q['rows']:assert q['source_SHA256']==source
    q.update(passed=False,source_only=True,Mesen=False,ROM_files=0,installable=False,
        candidate_SHA256=H(image),parent_SHA256=H(raw),source_SHA256=source,
        component=a.component,component_SHA256=H(Path(component.__file__).read_bytes()),
        joined_harness_SHA256=H(Path(J.__file__).read_bytes()),ranges=ranges(labels),
        passive=a.passive,full_interrupt_closure=False)
    def save():
        a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(q,indent=2)+'\n')
    save()
    original_cpu_type=J.cpu_type;original_normal=S.Profile.normal_nmi
    counts=Counter();cuts={};pvalues=Counter();public=[];selected=ranges(labels)
    watched={pc:[]for lo,hi in selected.values()for pc in range(lo,hi)}
    for group,(lo,hi)in selected.items():
        for pc in range(lo,hi):watched[pc].append(group)
    def cpu_type(info):
        base=original_cpu_type(info)
        class CPU(base):
            def step(self):
                m=self.memory
                if isinstance(m,F.Bus)and not getattr(m,'joined_interrupt_arena',False):
                    tag,pc=S.T.point(self)
                    if tag==1 and pc in watched:
                        groups=watched[pc]
                        for group in groups:
                            phase=m.ram[1][labels['ComparePass']&8191]
                            blank=m[0x139];inside=getattr(m,'joined_inside_normal_nmi',False)
                            # Native live job values and count-zero classes are
                            # part of the cut key, not fabricated test inputs.
                            key=(group,pc,phase,m.ram[1][0x1fcb],blank,inside,
                                 m.ram[1][0x1fc0]==0,self.sp>=128)
                            counts[group]+=1;pvalues[self.p&4]+=1
                            if key not in cuts:
                                cuts[key]=dict(group=group,PC=pc,phase=phase,job=key[3],
                                    NmiDisable=blank,inside_normal_NMI=inside,FIFO_empty=key[6],
                                    incoming_SP=self.sp,incoming_P=self.p,
                                    **(dict(passive=True)if a.passive else probe(self,base)))
                    if(tag,pc)==(193,0xa6ab):
                        public.append(dict(frame=m.frame,AXYP_SP=S.T.regs(self),
                            job=m.ram[1][0x1fcb],headers=F.headers(m)))
                return super().step()
        return CPU
    def normal(m):
        m.joined_inside_normal_nmi=True
        try:return original_normal(m)
        finally:m.joined_inside_normal_nmi=False
    try:
        with patch.object(J,'cpu_type',cpu_type),patch.object(S.Profile,'normal_nmi',normal),J.fixture(info):
            for name in((a.name,)if a.name else('JAY MCCRAY','STEVE HERMANN')):
                if any(row['name']==name for row in q['rows']):continue
                counts.clear();cuts.clear();pvalues.clear();public.clear()
                m=F.menu_start(image,name)
                if a.fault:
                    row,m=F.run_case(m,(1,3,0xdf1f),True,info['cookie'],True)
                else:
                    F.ready(m,info['cookie']);row=dict(clean_output_SHA256=m.joined_success_SHA256)
                summary=dict(name=name,fault=a.fault,result=row,reached_heads=len(cuts),
                    head_scope_counts=dict(counts),actual_I_values=dict(pvalues),
                    public_scene_returns=list(public),cuts=list(cuts.values()))
                q['rows'].append(summary);save()
                print('JOINED_ISR',name,'fault',a.fault,'cuts',len(cuts),
                    'busy',sum(c.get('busy_NMI',False)for c in cuts.values()),flush=True)
        q['passed']=len(q['rows'])==2
        q['scope']='Actual initialized serial menu/Start/Main and genuine saved frames. Busy NMI only at naturally reached NmiDisable255 non-NMI heads. I1 hardware IRQ is masked; I0 heads execute real IRQ/RTI. No normal/lag-NMI arbitrary-cut, nested-NMI, native timing or full interrupt closure claim.'
        q.pop('failure',None);save()
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise
    finally:assert F.ROM.read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--component',default='study_jay_quota_reset_1215')
    p.add_argument('--passive',action='store_true');p.add_argument('--fault',action='store_true')
    p.add_argument('--name',choices=('JAY MCCRAY','STEVE HERMANN'))
    run(p.parse_args())
