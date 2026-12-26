"""Strict first-read monitor on genuine initialized Browser/Start callers."""
from pathlib import Path
from unittest.mock import patch
import argparse,json,time,traceback
import qualify_bgm_cold_oam_and_colors_1225 as Q
import qualify_music_c108_foreign_contexts_1225 as F

ROOT,H=Q.ROOT,Q.H
KEY='BGM_restore_actual_SMC_first_use_1225'
OPERANDS=(0x162,0x16a,0x16c,0x16d,0x179)


def run(output):
    begin=time.monotonic();raw,binding=Q.current();p=Q.O.program(raw);image=Q.C.Base.apply(Q.O.apply(raw,p['records']),Q.C.records(raw))
    T,N,R=F.T,F.N,F.R;z=p['obj']['symbols'];allrows=[]
    class Bus(R.Bus):
        def __init__(self,*a,**kw):
            self.smc_pending={};self.smc_load=None;self.smc_rows=[];self.smc_point=None;self.smc_reads=[]
            super().__init__(*a,**kw)
        def __getitem__(self,a):
            value=super().__getitem__(a)
            if isinstance(a,int)and a in self.smc_pending:
                row=dict(point=self.smc_point,address=a,value=value,pending=self.smc_pending)
                self.smc_reads.append(row);raise AssertionError(('Retired operand read before overwrite',row))
            return value
        def __setitem__(self,a,v):
            if isinstance(a,int)and a in getattr(self,'smc_pending',{}):
                self.smc_rows.append(dict(kind='overwrite',point=self.smc_point,address=a,value=v&255))
                self.smc_pending.pop(a)
            return super().__setitem__(a,v)
    class CPU(R.CPU):
        def step(self):
            m=self.memory;tag=m.rawtags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else -1;m.smc_point=(tag&127,self.pc)
            if tag==0x8e and self.pc==z['LoadIfNeeded']:
                assert m.smc_load is None and not m.smc_pending
                target=self.a;wanted=m[z['Tags']+target]
                ret=(m[0x101+self.sp]|m[0x102+self.sp]<<8)+1
                m.smc_load=dict(target=target,cold=m.ram[4][0x1ff0]!=wanted,
                    mode=m[0x771],menu=m[0x7307],return_PC=ret,return_SP=(self.sp+2)&255,entry_SP=self.sp)
            if m.smc_load and(self.pc,self.sp)==(m.smc_load['return_PC'],m.smc_load['return_SP']):
                row=m.smc_load;m.smc_load=None;m.smc_rows.append(dict(kind='return',point=m.smc_point,**row))
                if row['cold']:
                    m.smc_pending={a:dict(target=row['target'],mode=row['mode'],menu=row['menu'])for a in OPERANDS}
            return super().step()
    path=output/'receipt.json';q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,installed=False,input_binding=binding,
        source_SHA256=H(Path(__file__).read_bytes()),candidate_SHA256=H(image),rows=allrows,
        scope='Genuine initializedsourceMenu/serialBGM and actualStart Main calls. Strict reads of allfive retired operands fail before overwrite. Actual nativeNMI/IRQ cadence is separate.')
    def save():
        with patch.object(Q.O.B.Prior.Store,'KEY',KEY):Q.O.B.Prior.Store.save(path,q)
    try:
        with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
             patch.object(R,'CPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.Q.P.E,'Cold',F.Context.Frames.Q.ISR.Prior.Long.LongCold):
            m=R.full_menu(image,0)
            def main(pad):return T.B.main_step(m,pad,F.Context.Frames.Q.ISR.Prior.Long.LongCold())
            def press(pad):main(pad);main(0)
            main(0)
            for _ in range(128):
                if N.get(m,'OperMode_Task')==3:break
                main(0)
            press(64)
            for _ in range(128):
                if(N.get(m,'OperMode'),N.get(m,'OperMode_Task'),N.get(m,'CrossoverMenuState'),N.get(m,'DisableScreenFlag'))==(0,3,0,0):break
                main(0)
            for pad in(4,16,4,4,4,128):press(pad)
            for _ in range(32):
                if N.get(m,'CrossoverMenuState')==8 and not N.get(m,'DisableScreenFlag'):break
                main(0)
            assert N.get(m,'CrossoverMenuState')==8
            for target,hero in((11,71),(10,70)):
                for _ in range(128):
                    if N.get(m,'SoundTestHero')==hero:break
                    press(8)
                assert N.get(m,'SoundTestHero')==hero
                for warm in(False,True):
                    m.smc_rows=[];press(128);assert not m.smc_pending and not m.smc_load
                    row=dict(caller='Browser',target=target,warm_expected=warm,rows=m.smc_rows,forbidden_reads=m.smc_reads)
                    returns=[r for r in row['rows']if r['kind']=='return'];assert len(returns)==1 and returns[0]['cold']==(not warm)
                    allrows.append(row);save();print('BGM_SMC_BROWSER',target,warm,len(row['rows']),flush=True)
                press(16)
            for name,target in(('JAY MCCRAY',10),('STEVE HERMANN',11)):
                m=T.Q.P.start(image,name)
                for _ in range(2):T.B.main_step(m,0,F.Context.Frames.Q.ISR.Prior.Long.LongCold())
                assert not m.smc_pending and not m.smc_load and not m.smc_reads
                returns=[r for r in m.smc_rows if r['kind']=='return']
                assert any(r['target']==target for r in returns),(name,returns)
                allrows.append(dict(caller='Game initializedStart',name=name,target=target,rows=m.smc_rows,forbidden_reads=m.smc_reads));save()
                print('BGM_SMC_START',name,len(returns),flush=True)
        q.update(passed=True,seconds=round(time.monotonic()-begin,3),actual_smc_reads_before_write=0);save()
    except BaseException as e:q.update(failure=repr(e),traceback=traceback.format_exc()[-6000:]);save();raise
    print('BGM_ACTUAL_SMC_PASS',len(allrows),q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
