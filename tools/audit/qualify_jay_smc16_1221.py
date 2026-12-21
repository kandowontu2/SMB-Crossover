"""Fresh source gates for the16-byte span; one existing aggregate only."""
from pathlib import Path
from hashlib import sha256
from statistics import median
from unittest.mock import patch
from collections import Counter
import argparse,inspect,json
import music_source_pin_1221 as Pin
import study_jay_context_smc16_1221 as C
import qualify_jay_quota_reset_1215 as Q
import qualify_jay_context_faults_1221 as F

S=Q.S;H=lambda b:sha256(b).hexdigest()

def clock_type(L,head,counts):
    class CPU(S.Current.CPU):
        cycletime=list(S.Current.CPU.cycletime);cycletime[0xce]=6
        def step(self):
            m=self.memory;p=S.T.point(self)
            if p[0]==1 and p[1]in(L['Save'],L['Load'])and hasattr(m,'ram'):
                at=p[1]-0xb800
                if bytes(m.ram[1][p[1]&8191:(p[1]&8191)+4])==head[at:at+4]:
                    assert m[0x162]==1,(p,self.y,m[0x162])
                    assert bytes(m[0x15a:0x162])==bytes.fromhex('8d6201ad450148a9')and m[0x17a]==96
                    assert bytes(m[0x163:0x16a])==bytes.fromhex('8d45018d1551a9')
                    counts[(p[1],self.y)]+=1
            return super().step()
    return CPU

def layout(output):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(S.T,'ROM',Input):
        _,_,old=C.Parent.reference();_,_,info=C.reference();image=C.compose(raw);parent=C.Parent.compose(raw)
        assert C.inverse(image,raw)==raw and info['labels']==old['labels']
        assert info['fit']['header_used']==1272 and info['header'][-8:]==b'\xea'*8
        assert info['encoded']==old['encoded']and info['decoded']==old['decoded']
        at=info['labels']['Expected']-0xb800
        changed=[n for n,(a,b)in enumerate(zip(old['header'],info['header']))if a!=b and not at<=n<at+16]
        assert len(changed)==4,changed
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['SMC16_layout']=dict(source_only=True,Mesen=False,ROM_files=0,installable=False,candidate_SHA256=H(image),component_SHA256=H(Path(C.__file__).read_bytes()),
        parent_candidate_SHA256=H(parent),installed_input_SHA256=installed,normalized_SHA256=H(raw),inverse_exact=True,
        header_used=1272,mount_bytes=1280,packet_used=10043,spare=8,labels_literal=True,encoded_and_decoded_literal=True,
        non_cookie_header_offsets=changed,SMC_copy_half_open=[0x16a,0x17a],preserved_mutable_fields=['016A','016C','016D','0179'],
        NextBank_proof='SMC_NextBank_static_proof',additional_cycle_saving_per_roundtrip=512)
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Pin.read()[0]==raw
    print('SMC16_LAYOUT',H(image),H(Path(C.__file__).read_bytes()),changed,flush=True)

def constructor(output,case):
    raw,installed=Pin.read();name='JAY MCCRAY'if case.endswith('jay')else'STEVE HERMANN'
    variant=({0x76e:1}if name=='JAY MCCRAY'else{0x757:1})if case.startswith('skip')else None
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(S.T,'ROM',Input):
        _,_,old=C.Parent.reference();_,_,info=C.reference();L=info['labels']
        counts=Counter();Clock=clock_type(L,info['header'],counts)
        with patch.object(S.Current,'CPU',Clock):parent,prior=Q.source(C.Parent,name,variant)
        counts.clear();BaseBus=S.Bus;frames=[];original_main=S.T.B.main_step
        class Bus(BaseBus):
            def __init__(self,*a,**kw):super().__init__(*a,**kw);self.retired_context_reads=0
            def __getitem__(self,at):
                value=super().__getitem__(at)
                if hasattr(self,'retired_context_reads')and isinstance(at,int)and 0x8000<=at<0x10000 and self.rawtags[(at-0x8000)//8192]==1:
                    pos=at&8191
                    if 0x1f1a<=pos<0x1f2b or 0x1f7a<=pos<0x1f8b:self.retired_context_reads+=1
                return value
        def main(m,*a,**kw):
            before=(m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775]);result=original_main(m,*a,**kw)
            if isinstance(m,Bus):frames.append((*before,*result))
            return result
        with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',Clock),patch.object(S.T.B,'main_step',main):m,row=Q.source(C,name,variant)
        equal=Q.compare_sync((parent,prior),(m,row),old,info)
        assert m.retired_context_reads==0
    def summarize(rows):
        values=[r[4]+r[5]+514+120 for r in rows]
        return dict(count=len(values),median=median(values),maximum=max(values),margin=29780-max(values),DMA=514,actual_IRQ=120)if values else dict(count=0)
    pending=[r for r in frames if r[:3]==(1,7,1)];visible=[r for r in pending if r[3]==0]
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.setdefault('SMC16_constructors',dict(rows=[]))
    q.update(source_only=True,Mesen=False,ROM_files=0,installable=False,component_SHA256=H(Path(C.__file__).read_bytes()),harness_SHA256=H(Path(__file__).read_bytes()),installed_input_SHA256=installed)
    q['rows'].append(dict(case=case,name=name,variant=variant,parent=prior,child=row,comparison=equal,NextBank1_and_constant_SMC_entry_checks=sum(counts.values()),
        context_entries=[dict(PC=k[0],base=k[1],count=v)for k,v in counts.items()],retired_context_reads=m.retired_context_reads,
        CPU_saved=prior['result']['CPU']-row['result']['CPU'],pending_joint=summarize(pending),visible_joint=summarize(visible)))
    q['complete']=len(q['rows'])==4;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Pin.read()[0]==raw
    print('SMC16_CONSTRUCTOR',case,'CPU_saved',prior['result']['CPU']-row['result']['CPU'],'contexts',sum(counts.values()),'pending',summarize(pending),'visible',summarize(visible),flush=True)

def faults(output,stage,name,spec,limit):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(S.T,'ROM',Input):_,_,info=C.reference()
    counts=Counter();Clock=clock_type(info['labels'],info['header'],counts)
    text=inspect.getsource(F.run).replace('SMC_quota92','SMC16')
    assert text.count('assert H(D.ROM.read_bytes())==installed')==1
    text=text.replace('assert H(D.ROM.read_bytes())==installed','assert Pin.read()[0]==raw')
    scope=dict(F.run.__globals__);scope.update(C=C,__file__=__file__)
    exec(compile(text,__file__+'::faults','exec'),scope)
    with patch.object(S.Current,'CPU',Clock):scope['run'](output,stage,name,spec,limit)
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.setdefault('SMC16_fixture_bindings',dict(runs=[]))
    q.update(harness_SHA256=H(Path(__file__).read_bytes()),frozen_parent_fixture_SHA256=H(Path(F.__file__).read_bytes()),component_SHA256=H(Path(C.__file__).read_bytes()),installed_input_SHA256=installed)
    q['runs'].append(dict(stage=stage,name=name,spec=spec,NextBank1_and_constant_SMC_entry_checks=sum(counts.values())))
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Pin.read()[0]==raw

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--stage',required=True,choices=('layout','constructor','mount','decode','lifecycle','isr'))
    p.add_argument('--case',choices=('pending-jay','pending-steve','skip-jay','skip-steve'));p.add_argument('--name',choices=('JAY MCCRAY','STEVE HERMANN'));p.add_argument('--spec',default='fifth-store',choices=('initial','fifth-store','fifth-reread'));p.add_argument('--limit',type=int,default=0)
    a=p.parse_args()
    if a.stage=='layout':layout(a.output)
    elif a.stage=='constructor':constructor(a.output,a.case)
    else:faults(a.output,a.stage,a.name,a.spec,a.limit)
