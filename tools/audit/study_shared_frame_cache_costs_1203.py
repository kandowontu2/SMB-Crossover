"""Small current-candidate Main/NMI cost study; no runtime edits or ROM files.

Genuine separate cold/menu/Start worlds,16 ordinary idle updates, then3idle
and3Right samples. Call scopes use actual mapped targets and returnPC/SP.
Only counters correct py65's DECabs3-cycle table to hardware6; execution and
the global CPU model are untouched. This is not native lag/cadence evidence.
"""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import ctypes
import json
import os
import sys

import compose_shared_ff_frame_cache_1203 as C
import study_shared_main_calls_1203 as Existing

T=Existing.T
ROOT=C.ROOT
OUT=ROOT/'build/ff-gate-layout-source-1203/receipt.json'
H=lambda q:sha256(q).hexdigest()
COMPOSER='1afc8376d2bad04b469ea49c0db26f97406fc49cc057d5a6458b18f57c4cdaeb'
NAMES=('FF FIGHTER','MINI MARIO','ROGUE DAWN','HULK HOGAN','MARIO')
ALIASES={0xf7,0xf8,0xfd,0xff}


class Cost:
    def __init__(self,kind):
        self.kind=kind;self.active=[];self.closed=defaultdict(Counter);self.elided=defaultdict(Counter)
        self.pages=Counter();self.heads=Counter();self.tags=Counter();self.opcodes=Counter()
        self.far=Counter();self.admissions=Counter();self.fixedE_returns=Counter()
        self.minimum=255;self.begin=0;self.correction=0;self.unscoped=0;self.end=None

    def clock(self,c):return c.processorCycles+self.correction

    def retire(self,c,returned):
        f=self.active.pop();row=(self.closed if returned else self.elided)[f['target']]
        row['calls']+=1;row['inclusive']+=self.clock(c)-f['begin'];row['exclusive']+=f['exclusive']

    def settle(self,c):
        stop=(c.pc,c.sp);here=T.point(c)
        while self.active:
            found=None
            for i in range(len(self.active)-1,-1,-1):
                f=self.active[i]
                if f['stop']!=stop:continue
                if f['caller']==here[0]:found=i;break
                if c.pc>=0xe000 and f['caller']in ALIASES and here[0]in ALIASES:
                    actual=bytes(c.memory[c.pc:c.pc+3])
                    assert actual==f['return_bytes'],'Only exact current fixedE alias continuations'
                    self.fixedE_returns[f['caller'],here[0],c.pc]+=1;found=i;break
            if found is not None:
                while len(self.active)>found+1:self.retire(c,False)
                self.retire(c,True)
            elif c.sp>self.active[-1]['stop'][1]:self.retire(c,False)
            else:break

    def run(self,c,stop):
        self.begin=c.processorCycles
        for _ in range(2500000):
            self.settle(c)
            if(c.pc,c.sp)==stop:
                while self.active:self.retire(c,False)
                self.end=T.regs(c);c.memory.joint_last_Main=self.end
                self.model_cycles=c.processorCycles-self.begin
                self.cycles=self.model_cycles+self.correction
                assert sum(self.tags.values())==self.cycles
                assert sum(r['exclusive']for r in self.closed.values())+sum(r['exclusive']for r in self.elided.values())+self.unscoped==self.cycles
                return
            here=T.point(c);m=c.memory;op=m[c.pc];self.minimum=min(self.minimum,c.sp)
            assert op and c.disassemble[op][0]not in('???','BRK'),('Strict profiling opcode',here,op)
            if c.pc==0x161:
                assert op==0xa9
                self.admissions[m.rawtags[1],list.__getitem__(m,0x162),list.__getitem__(m,0x16c)|list.__getitem__(m,0x16d)<<8]+=1
            if c.pc==0x16b:
                target=m[c.pc+1]|m[c.pc+2]<<8;tag=m.rawtags[(target-0x8000)//8192]if target>=0x8000 else-1
                self.far[tag,target]+=1
            if op==0x20:
                target=m[c.pc+1]|m[c.pc+2]<<8;tag=m.rawtags[(target-0x8000)//8192]if target>=0x8000 else-1
                ret=(c.pc+3)&65535
                self.active.append(dict(target=(tag,target),caller=here[0],stop=(ret,c.sp),
                    return_bytes=bytes(m[ret:ret+3]),begin=self.clock(c),exclusive=0))
            before=c.processorCycles;c.step();n=c.processorCycles-before
            if op==0xce:
                assert c.cycletime[0xce]in(3,6)
                extra=6-c.cycletime[0xce];self.correction+=extra;n+=extra
            if self.active:self.active[-1]['exclusive']+=n
            else:self.unscoped+=n
            self.tags[here[0]]+=n;self.pages[here[0],here[1]&0xffe0]+=n;self.heads[here]+=n;self.opcodes[op]+=1
        raise AssertionError(('Cost bound',self.kind,T.point(c),c.sp))

    def result(self,limit=48):
        def calls(rows):
            return [dict(tag=tag,PC=pc,**row,inclusive_per_call=round(row['inclusive']/row['calls'],2),
                exclusive_per_call=round(row['exclusive']/row['calls'],2))
                for(tag,pc),row in sorted(rows.items(),key=lambda v:v[1]['exclusive'],reverse=True)[:limit]]
        return dict(kind=self.kind,cycles=self.cycles,model_cycles=self.model_cycles,DEC_abs_executions=self.opcodes[0xce],
            DEC_abs_correction=self.correction,minimum_SP=self.minimum,endpoint=list(self.end),
            completed_JSR_targets=calls(self.closed),elided_JSR_scopes=calls(self.elided),
            exclusive_by_tag=dict(self.tags),unscoped_cycles=self.unscoped,
            top_32B=[dict(tag=t,PC=p,cycles=v)for(t,p),v in self.pages.most_common(24)],
            top_instruction_heads=[dict(tag=t,PC=p,cycles=v)for(t,p),v in self.heads.most_common(28)],
            actual_SFC_calls=sum(self.far.values()),actual_SFC_targets=[dict(tag=t,PC=p,calls=v)for(t,p),v in self.far.most_common(32)],
            same_physical_SFC_admissions=[dict(source=a,target=b,PC=p,calls=n)for(a,b,p),n in self.admissions.items()if a>=0 and(a&127)==(b&127)],
            all_SFC_admissions=sum(self.admissions.values()),fixedE_alias_returns=[dict(old=a,new=b,PC=p,calls=n)for(a,b,p),n in self.fixedE_returns.items()],
            note='Nested inclusive costs overlap. Exclusive costs partition all instructions with unscoped root work. Elided JSR scopes include only actual work before a real tail/nonlocal unwind; no imaginary RTS is timed.')


NMI_RECORDS=None


def normal_nmi(m):
    T.N.put(m,NmiDisable=0)
    c=T.N.NesMPU(memory=m,pc=0x5b00)
    c.a,c.x,c.y,c.sp,c.p=0xad,23,61,224,0x31
    smc=T.peek(m,0x15a,0x17b);c.nmi();entry_cycles=c.processorCycles
    tr=Cost('normal_NMI');tr.run(c,(0x5b00,224))
    assert T.regs(c)==(0xad,23,61,0x31,224,0x5b00)
    assert T.peek(m,0x15a,0x17b)==smc
    row=tr.result();row['hardware_entry_cycles']=entry_cycles;row['cycles']+=entry_cycles
    row['model_cycles']+=entry_cycles
    if NMI_RECORDS is not None:NMI_RECORDS.append(row)
    m.empty_nmi=dict(end=T.regs(c),minimum=tr.minimum,calls={},cycles=c.processorCycles)
    return c.processorCycles


def characterize(raw,name,warm=16):
    global NMI_RECORDS
    image=C.compose(raw);assert H(image)==C.CANDIDATE
    with T.context(),patch.object(T.B.Profile,'normal_nmi',normal_nmi):
        m=T.Q.P.start(image,name)
        for _ in range(warm):T.B.main_step(m,0,T.Trace())
        samples=[]
        for phase,pad,count in(('idle',0,3),('Right',1,3)):
            for index in range(count):
                assert all(T.N.get(m,'Enemy_Flag',i)==0 for i in range(6)),(name,phase,index,'empty-profile domain')
                NMI_RECORDS=[];tr=Cost('Main');main,nmi=T.B.main_step(m,pad,tr)
                assert len(NMI_RECORDS)==1 and NMI_RECORDS[0]['model_cycles']==nmi
                assert tr.model_cycles==main-tr.begin
                samples.append(dict(phase=phase,index=index,Main=tr.result(),NMI=NMI_RECORDS[0],
                    position=[T.N.get(m,k)for k in('Player_X_Position','Player_PageLoc','Player_Y_Position')],
                    raw=T.N.get(m,'SelectedCharacter'),NmiDisable=T.N.get(m,'NmiDisable'),
                    ShouldSkipDrawSprites=T.N.get(m,'ShouldSkipDrawSprites')))
        NMI_RECORDS=None
    return dict(passed=True,name=name,warm_idle_updates=warm,samples=samples,
        source_Main_cycles=[s['Main']['cycles']for s in samples],source_NMI_cycles=[s['NMI']['cycles']for s in samples])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT)
    p.add_argument('--names',nargs='+',default=list(NAMES));a=p.parse_args()
    assert H(Path(C.__file__).read_bytes())==COMPOSER
    installed=C.Begin.ROM.read_bytes();subject=H(installed)
    raw=C.inverse(installed)if subject==C.CANDIDATE else installed
    assert H(raw)==C.PARENT
    if a.output.exists():
        result=json.loads(a.output.read_text())
        assert result['study_SHA256']==H(Path(__file__).read_bytes())and not result['passed']
    else:result=dict(passed=False,source_CPU_only=True,Mesen=False,input_installed_SHA256=subject,
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,study_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=COMPOSER,rows={},planned_names=list(a.names),ROM_files=0,output_files=1,
        scope='Small steady current-candidate idle/Right source cost sample. Exact existing controller/normalNMI schedule. No busy/normalNMI fabrications beyond the established logical scheduler; no asynchronousIRQ/DMA stalls/nativecadence/FPS claim. No runtime/source qualification or proposed optimization.',
        DEC_abs_hardware6_corrected_in_counters_only=True,global_CPU_sources_unchanged=True)
    for name in a.names:
        if name in result['rows']:continue
        row=characterize(raw,name);result['rows'][name]=row
        result['passed']=set(result['rows'])==set(result['planned_names'])
        paths={Path(__file__),Path(C.__file__),Path(Existing.__file__)}
        paths.update(Path(m.__file__).resolve()for m in tuple(sys.modules.values())
            if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
            and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts))
        result['bindings']={str(f.resolve().relative_to(ROOT))if f.resolve().is_relative_to(ROOT)else str(f.resolve()):H(f.read_bytes())for f in paths}
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with a.output.open('w',encoding='utf-8',newline='\n')as f:json.dump(result,f,separators=(',',':'));f.write('\n')
        print('FRAME_CACHE_COST '+json.dumps(dict(name=name,Main=row['source_Main_cycles'],NMI=row['source_NMI_cycles'],
            completed_names=list(result['rows']),receipt_SHA256=H(a.output.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    main()
