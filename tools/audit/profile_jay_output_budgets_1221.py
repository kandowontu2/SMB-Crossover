"""Four initialized constructors per trial; no broad/native equivalence claim."""
from pathlib import Path
from hashlib import sha256
from statistics import median
from collections import Counter
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_smc16_output_budget_1221 as Trial
import qualify_jay_smc16_1221 as Fixed
import qualify_jay_quota_reset_1215 as Q
S=Q.S;H=lambda b:sha256(b).hexdigest()

def run(output,budget,case):
    raw,installed=Pin.read();C=Trial.for_budget(budget)
    name='JAY MCCRAY'if case.endswith('jay')else'STEVE HERMANN'
    variant=({0x76e:1}if name=='JAY MCCRAY'else{0x757:1})if case.startswith('skip')else None
    class Input:
        @staticmethod
        def read_bytes():return raw
    frames=[];original=S.T.B.main_step;counts=Counter()
    def main(m,*a,**kw):
        before=(m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775]);result=original(m,*a,**kw)
        frames.append((*before,*result));return result
    with patch.object(S.T,'ROM',Input):
        _,_,old=Trial.Parent.reference();_,_,info=C.reference();L=info['labels'];image=C.compose(raw)
        assert C.inverse(image,raw)==raw and L==old['labels']and info['encoded']==old['encoded']and info['decoded']==old['decoded']
        assert info['fit']['header_used']==1272 and info['header'][-8:]==b'\xea'*8
        Clock=Fixed.clock_type(L,info['header'],counts)
        with patch.object(S.Current,'CPU',Clock),patch.object(S.T.B,'main_step',main):m,row=Q.source(C,name,variant)
        assert all(bytes(m.ram[b][0x1fe0:0x1ff0])==info['cookie']for b in(1,2,3))
        strict=None
        if variant:
            with patch.object(S.Current,'CPU',Clock):parent,prior=Q.source(Trial.Parent,name,variant)
            strict=Q.compare_sync((parent,prior),(m,row),old,info)
    path=output/'receipt.json';outer=json.loads(path.read_bytes());base=next(r for r in outer['SMC16_constructors']['rows']if r['case']==case)
    assert row['result']['output_SHA256']==base['child']['result']['output_SHA256']==H(info['decoded'])
    same_return=[tuple(r['AXYP_SP'][:5])for r in row['result']['public_return']]==[tuple(r['AXYP_SP'][:5])for r in base['child']['result']['public_return']]
    delta=row['result']['quanta']-base['child']['result']['quanta']
    def summary(rows):
        values=[r[4]+r[5]+514+120 for r in rows]
        return dict(count=len(values),minimum=min(values),median=median(values),maximum=max(values),margin=29780-max(values),DMA=514,actual_IRQ=120,
            worst_rows=sorted(rows,key=lambda r:r[4]+r[5],reverse=True)[:3])if values else dict(count=0)
    pending=[r for r in frames if r[:3]==(1,7,1)];visible=[r for r in pending if r[3]==0]
    q=outer.setdefault(f'SMC16_output{budget}_constructors',dict(rows=[],source_only=True,Mesen=False,ROM_files=0,installable=False))
    q.update(candidate_SHA256=H(image),component_SHA256=H(Path(Trial.__file__).read_bytes()),budget=budget,input_quantum=64,first_hidden_DMA_preserved=True,
        harness_SHA256=H(Path(__file__).read_bytes()),installed_input_SHA256=installed,normalized_SHA256=H(raw))
    q['rows'].append(dict(case=case,name=name,variant=variant,result=row,strict_skip_comparison=strict,execution_harness_SHA256=H(Path(__file__).read_bytes()),
        observed_kernel_AXYP_SP_matches_92=same_return,base_kernel_return=base['child']['result']['public_return'],
        decoded_two_passes_and_three_headers_exact=True,context_entry_checks=sum(counts.values()),
        source_Pumps=row['proof']['pump_calls'],parent_Pumps=base['child']['proof']['pump_calls'],quanta_delta=delta,
        CPU_delta=row['result']['CPU']-base['child']['result']['CPU'],native_FrameCounter=S.N.get(m,'FrameCounter'),Jay_epoch=m.ram[2][0x34],Jay_tick=m.ram[2][0xd1],
        pending_joint=summary(pending),visible_joint=summary(visible)))
    q['complete']=len(q['rows'])==4
    q['scope']='Diagnostic only before broader gates. Both exact decoded passes/current headers verified; observed kernel-return differences are recorded without normalization and need actual public caller causality before equivalence. Skips get strict full initialized-state comparison. Pending whole-state temporal equivalence not claimed. CE6 +actual normalNMI +514 DMA +120 measuredIRQ; DMC steals/physical PPU alignment remain native work. No DMA/E000 patch or input quantum change.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Pin.read()[0]==raw
    print('OUTPUT_BUDGET',budget,case,'Pumps',row['proof']['pump_calls'],'delta_quanta',delta,'kernel_return_equal',same_return,'return',row['result']['public_return'],'base',base['child']['result']['public_return'],'joint',summary(pending),'visible',summary(visible),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--budget',required=True,type=int,choices=(95,96));p.add_argument('--case',required=True,choices=('pending-jay','pending-steve','skip-jay','skip-steve'))
    a=p.parse_args();run(a.output,a.budget,a.case)
