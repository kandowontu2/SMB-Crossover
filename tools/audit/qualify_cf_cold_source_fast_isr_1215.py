"""Genuine changed CF480 source/failure heads, current music-active NMI.

Reuse the frozen current ISR/borrowed-workspace checker; watch only the two
inlined readers, their shared wrap, and the moved failure tails. No emulator.
"""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,json
import compose_cf_cold_source_fast_1215 as C
import qualify_cf_cold_put_isr_1215 as Prior

T,N,W,Base,Long=Prior.T,Prior.N,Prior.W,Prior.Base,Prior.Long
H=Prior.H


class FailureReached(Exception):pass


def one(image,name,failure=None):
    _,layouts=C.program();labels=layouts[1]['labels']
    source_ranges=[(labels[f'SourceInline{i}']-10,labels[f'SourceInline{i}'])for i in(0,1)]
    reached=set();counts=Counter();minimum=255;failheads=set()
    class Bus(Prior.Bus):
        cf_history_fault_used=False
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if failure=='history'and not self.cf_isr and not self.cf_history_fault_used and getattr(self,'cf_point',None)==(2,labels['HistoryCompare']+2):
                if isinstance(at,int)and 0xc000<=at<0xe000 and self.rawtags[2]==1 and self.ram[2][Prior.Stream.MODE-Prior.Stream.ORIGIN]==128:
                    self.cf_history_fault_used=True;return value^1
            return value
    class CPU(Prior.CPU):
        def step(self):
            nonlocal minimum
            m=self.memory
            if isinstance(m,Bus)and not m.cf_isr:
                m.cf_point=T.point(self);m.cf_source_fault=failure=='literal'
                if m.rawtags[1]==2:
                    inline=any(lo<=self.pc<=hi for lo,hi in source_ranges)
                    wrap=labels['StreamWrap']<=self.pc<=labels['GetExit']
                    failed=labels['HistoryBad']<=self.pc<labels['VerifyFailure']+5
                    if inline or wrap or failed:
                        bank=m.ram[2][Prior.Stream.BANK-Prior.Stream.ORIGIN]+1
                        mode=bool(m.ram[2][Prior.Stream.MODE-Prior.Stream.ORIGIN]&128)
                        ret=m[0x101+self.sp]|m[0x102+self.sp]<<8
                        lo=list.__getitem__(m,0x85);hi=list.__getitem__(m,0x86)
                        key=(bank,mode,self.pc,ret,lo in(0,255),hi&3==0)
                        if key not in reached:
                            reached.add(key);reference=None
                            for variant in('actual','V','AXC'):
                                state,row=Prior.probe(self,variant)
                                if reference is None:reference=state
                                else:assert state==reference,('Current NMI foreground transient independence',name,key,variant)
                                minimum=min(minimum,row['minimum_SP']);counts[variant]+=1
                            counts[f'stage_{bank}_{int(mode)}']+=1
                        if failed:failheads.add(self.pc)
                        if failure and self.pc==labels['VerifyFailure']+4:raise FailureReached
            return super().step()
    caught=False
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi),\
         patch.object(T.Q.P.E,'Cold',Long.LongCold):
        try:T.Q.P.start(image,name)
        except FailureReached:caught=True
    if failure:
        assert caught and {labels['VerifyFailure']+i for i in range(5)}<=failheads
        if failure=='history':assert labels['HistoryFailed']in failheads
    else:
        assert all(counts[f'stage_{b}_{v}']for b in(1,2,3)for v in(0,1))
        assert {lo for lo,_ in source_ranges}|{labels['StreamWrap'],labels['GetExit']}<={v[2]for v in reached}
    return dict(passed=True,name=name,failure=failure,reached_cuts=len(reached),busy_NMIs=3*len(reached),masked_IRQ_checks=3*len(reached),
        minimum_SP=minimum,counts=dict(counts),failure_heads=sorted(failheads),
        reached_SHA256=H(json.dumps(sorted(reached,key=str),separators=(',',':')).encode()),
        scope='Actual initialized owner/menu/Start with current8bank music; source fast/nonwrap/256B/1KiBwrap/parentreturn variants and movedhistory/literalfailuretails. RawAXYP/SP/PC/live33SMC+stack/ZP and1280Bworkspace/maps/PPU/APUbehavior preserved; decodercells/ZP not consumed by NMI. ActualI=1 IRQmasked, no unmaskedIRQclaim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=T.ROM.read_bytes();image=C.compose(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=H(Path(C.__file__).read_bytes()),prototype_SHA256=C.PROTOTYPE_SHA,
        unchanged_ISR_checker_SHA256=H(Path(Prior.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,rows=[],failures=[])
    outer['CF_cold_source_fast_ISR_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    for name in('BURNS','SMITH','IRON','BEANS'):
        q['rows'].append(one(image,name));save();print('CF_SOURCE_FAST_ISR',name,q['rows'][-1]['reached_cuts'],q['rows'][-1]['minimum_SP'],flush=True)
    for kind in('literal','history'):
        q['failures'].append(one(image,'BURNS',kind));save();print('CF_SOURCE_FAST_ISR_FAILURE',kind,q['failures'][-1]['reached_cuts'],flush=True)
    q['passed']=True;save();print('CF_SOURCE_FAST_ISR_PASSED',sum(r['reached_cuts']for r in q['rows']+q['failures']),flush=True)


if __name__=='__main__':main()
