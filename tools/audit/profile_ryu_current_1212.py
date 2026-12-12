"""Paired 07a/427d source Main/NMI costs; no emulated ticks omitted."""
from bisect import bisect_right
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import json
import traceback
import compose_ryu_current_1212 as C
import check_mario_native_music_1211 as Flat

ROOT,H,T,N=C.ROOT,C.H,C.T,C.N
OUT=ROOT/'build/ryu-current-profile-1212/receipt.json'


class Heat:
    def __init__(self,p):
        self.p=p;self.s=p['symbols'];self.rs=p['ry']['symbols'];self.phase='NMI'
        labels={}
        for name,pc in self.rs.items():
            if name.startswith(('Ry','JRy'))and 0xc000<=pc<0xd000:labels.setdefault(pc,name)
        self.labels=labels;self.starts=sorted(labels);self.cycles=Counter();self.steps=Counter();self.pcs=Counter()
        self.calls=Counter();self.api=[];self.pending=None;self.wrapper=[];self.wrapping=None
    def label(self,pc):
        i=bisect_right(self.starts,pc)-1
        return self.labels[self.starts[i]]if i>=0 else ''
    def category(self,tag,pc):
        if tag==0xb7:
            if 0xcf14<=pc<0xd000:return'NG_Clear_Init_Av_wrapper'
            if 0xcee2<=pc<0xcf14:return'NG_dispatch'
            name=self.label(pc)
            if name.startswith(('RyCurrentCache','RyCache','RyCurrentPrime')):return'NG_pointer_cache'
            if name.startswith(('RyRead','RyCurrentRead','RyCurrentF6','RyCyclesRead','RyRaw')):return'NG_readers'
            if 0xcc13<=pc<0xcee2:return'NG_ten_ZP_loan_and_echo'
            if name.startswith('RyNative'):return'NG_API_setup_teardown'
            if name.startswith('RyApu'):return'NG_APU_writers'
            if name.startswith(('RyDispatch','RyVector')):return'NG_source_dispatch'
            return'NG_source_driver'
        if tag==0xe6:
            if 0xbd60<=pc<0xbe60:return'A102_status'
            if 0xbcb9<=pc<0xbd60:return'A102_ownership'
            return'A102_admission_init'
        if tag==0xee and 0xfc81<=pc<0xfcc0:return'E110_Av_status_return'
        if tag==0xee and 0xfd52<=pc<0xfd70:return'E110_NG_mux_bridge'
        if tag==0x87:return'Av_audio_bank7'
        if tag==0x9d:return'common_audio_bank29'
        if tag==0xa6 and 0xc1c2<=pc<0xcbe8:return'C38_shared_music'
        return'physical_'+format(tag,'02x')
    def before(self,c,tag,pc):
        for name,point in(('JStatus',(0xe6,self.s['JStatus'])),('JPoll',(0xe6,self.s['JPoll'])),
                ('JPre',(0xe6,self.s['JPre'])),('AvReturn',(0xee,0xfc81)),('wrapper',(0xb7,0xcf14))):
            if(tag,pc)==point:self.calls[self.phase+':'+name]+=1
        if tag==0xb7:
            for kind in('Init','Play'):
                if pc==self.rs['RyNative'+kind]:
                    assert self.pending is None;self.pending=(kind,c.processorCycles)
            if pc==self.rs['JRyCoreReturn']:
                assert self.pending is not None
                kind,start=self.pending;self.api.append((kind,c.processorCycles-start));self.pending=None
            if pc==0xcf14:self.wrapping=c.processorCycles
        if(tag,pc)==(0xee,0xfd5a)and self.wrapping is not None:
            self.wrapper.append(c.processorCycles-self.wrapping);self.wrapping=None
    def after(self,tag,pc,cycles):
        key=self.phase+':'+self.category(tag,pc);self.cycles[key]+=cycles;self.steps[key]+=1
        self.pcs[(self.phase,tag,pc)]+=cycles
    def result(self,main,nmi):
        assert self.pending is self.wrapping is None
        stat=lambda v:dict(min=min(v),mean=sum(v)/len(v),max=max(v))
        return dict(Main=stat(main),NMI=stat(nmi),sum_inclusive=stat([a+b for a,b in zip(main,nmi)]),
            cycle_categories_mean={k:v/len(main)for k,v in sorted(self.cycles.items())},
            API={kind:dict(calls=sum(k==kind for k,n in self.api),**stat([n for k,n in self.api if k==kind]))for kind in sorted({k for k,n in self.api})},
            wrapper=stat(self.wrapper)if self.wrapper else{},entries=dict(self.calls),
            top_instruction_costs=[dict(phase=phase,tag=tag,PC=pc,cycles=n)for(phase,tag,pc),n in self.pcs.most_common(24)],
            unattributed_NMI_cycles=sum(nmi)-sum(v for k,v in self.cycles.items()if k.startswith('NMI:')),
            unattributed_Main_cycles=sum(main)-sum(v for k,v in self.cycles.items()if k.startswith('Main:')))


class CPU(Flat.CurrentCPU):
    heat=None
    def step(self):
        h=type(self).heat
        if h is None:return super().step()
        tag,pc=T.point(self);clock=self.processorCycles;h.before(self,tag,pc)
        result=super().step();h.after(tag,pc,self.processorCycles-clock);return result


def profile(image,name,p):
    CPU.heat=None;m=T.Q.P.start(image,name);h=Heat(p);CPU.heat=h;main=[];nmi=[]
    original=T.normal_nmi
    def normal(memory):
        h.phase='NMI';cost=original(memory);h.phase='Main';return cost
    try:
        with patch.object(T.B.Profile,'normal_nmi',normal):
            for _ in range(64):
                a,b=T.B.main_step(m,0);main.append(a);nmi.append(b)
    finally:CPU.heat=None
    return dict(name=name,frames=64,**h.result(main,nmi))


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=0,Downloads_writes=0,rows=[])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();before=C.Transport.compose(raw);after=C.compose(raw);p=C.program()
        q.update(before_SHA256=H(before),after_SHA256=H(after));save()
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            for name in('RYU HAYABUSA','THOMAS'):
                for version,image in(('before',before),('after',after)):
                    row=profile(image,name,p);row['version']=version;q['rows'].append(row);save()
                    print(json.dumps(dict(name=name,version=version,Main=row['Main']['mean'],NMI=row['NMI']['mean'])),flush=True)
        q.update(passed=True,bindings={Path(f).relative_to(ROOT).as_posix():H(Path(f).read_bytes())for f in(__file__,C.__file__,C.Host.__file__,C.Host.Native.__file__)},
            scope='64source Main updates with actual preceding normalNMI each, idlepad0, independent cold starts. No skippedsource ticks. Modeled instruction cycles exclude DMA/PPU/busy cadence; root native lag evidence is separate.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:CPU.heat=None;q['writer_stopped']=True;save();print('RYU_CURRENT_PROFILE '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
