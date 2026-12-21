"""Reached Main+NMI budgets on normalized current source; one aggregate receipt.

No native elapsed-time claim. CE6 is a private timing-table correction. Skip
constructors retain their synchronous contract; they are not frame bounded.
"""
from pathlib import Path
from hashlib import sha256
from statistics import median
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_context_quota92_1221 as C
import study_jay_menu_deadline_1215 as D
import qualify_jay_quota_reset_1215 as Q

S=Q.S;H=lambda b:sha256(b).hexdigest()


def run(output,which):
    raw,installed=Pin.read();name='JAY MCCRAY'if which.endswith('jay')else'STEVE HERMANN'
    variant=({0x76e:1}if name=='JAY MCCRAY'else{0x757:1})if which.startswith('skip')else None
    class Input:
        @staticmethod
        def read_bytes():return raw
    BaseBus,BaseCPU=S.Bus,S.Current.CPU;main_original=S.T.B.main_step
    frames=[]
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw);self.retired_reads=0;self.context_entries=0;self.reader_entries=0;self.context_point=None
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if hasattr(self,'retired_reads')and isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==1:
                p=at&8191
                if 0x1f22<=p<0x1f2b or 0x1f82<=p<0x1f8b:self.retired_reads+=1
            return value
    class Clock(BaseCPU):
        cycletime=list(BaseCPU.cycletime)
        cycletime[0xce]=6
    class CPU(Clock):
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                point=S.T.point(self);m.context_point=point
                if point in((1,L['Save']),(1,L['Load'])):
                    assert bytes(m[0x15a:0x162])==bytes.fromhex('8d6201ad450148a9')and m[0x17a]==96
                    m.context_entries+=1
                if point==(1,L['ReadByte']):assert self.y==0;m.reader_entries+=1
            return super().step()
    def main(m,*a,**kw):
        before=(m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775])
        result=main_original(m,*a,**kw)
        if isinstance(m,Bus):frames.append((*before,result[0],result[1]))
        return result
    with patch.object(S.T,'ROM',Input):
        _,_,info=C.reference();L=info['labels'];image=C.compose(raw);assert C.inverse(image,raw)==raw
        with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU),patch.object(S.T.B,'main_step',main):m,row=Q.source(C,name,variant)
        assert m.retired_reads==0
        comparison=None
        if variant:
            with patch.object(S.Current,'CPU',Clock):parent,prior=Q.source(D,name,variant)
            _,_,old=D.reference();comparison=Q.compare_sync((parent,prior),(m,row),old,info)
    pending=[r for r in frames if r[:3]==(1,7,1)];visible=[r for r in pending if r[3]==0]
    def summary(rows):
        values=[r[4]+r[5]+514+120 for r in rows]
        return dict(count=len(values),median=median(values),maximum=max(values),NTSC_frame_budget=29780,
            margin=29780-max(values),DMA_added=514,one_actual_IRQ_added=120,
            worst_rows=sorted(rows,key=lambda r:r[4]+r[5],reverse=True)[:3])if values else dict(count=0)
    key='SMC_quota92_reached_budgets';path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=outer.setdefault(key,dict(source_only=True,Mesen=False,ROM_files=0,installable=False,rows=[]))
    q['candidate_SHA256']=H(image);q['component_SHA256']=H(Path(C.__file__).read_bytes());q['harness_SHA256']=H(Path(__file__).read_bytes());q['installed_SHA256']=installed
    q['rows'].append(dict(case=which,name=name,variant=variant,result=row,strict_skip_comparison=comparison,
        pending_joint=summary(pending),visible_joint=summary(visible),reader_Y0_entries=m.reader_entries,
        context_invariants=m.context_entries,inactive_context_tail_reads=m.retired_reads,
        native_FrameCounter=S.N.get(m,'FrameCounter'),actor_epoch=m.ram[2][0x34],actor_tick=m.ram[2][0xd1]))
    q['scope']='Actual source Main and preceding normal NMI in each real update; CE6, plus514 DMA and120 actual measuredIRQ. DMC steals and physical PPU alignment are not modelled. Pending direct/font quanta may exceed a strict whole-frame total; visible joined budget is separately recorded. No native timing or elapsed-frame claim.'
    q['complete']=len(q['rows'])==4
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CONTEXT_BUDGET',which,'pending',summary(pending),'visible',summary(visible),flush=True)
    assert H(D.ROM.read_bytes())==installed


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--case',required=True,choices=('pending-jay','pending-steve','skip-jay','skip-steve'))
    a=p.parse_args();run(a.output,a.case)
