"""Observe frozen C16 DMA/carry funding routes; no candidate code or state patch.

The proposed controller loop is represented only by an analytical cycle table.
No executable replacement, ROM output, new allocation or DMA skip is made.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter, deque
from unittest.mock import patch
import argparse, json
import music_source_pin_1221 as Pin
import study_jay_context_smc16_1221 as C
import qualify_jay_quota_reset_1215 as Q

S=Q.S
H=lambda b:sha256(b).hexdigest()


def run(output,case):
    raw,installed=Pin.read()
    name='JAY MCCRAY' if case.endswith('jay') else 'STEVE HERMANN'
    variant=({0x76e:1} if name=='JAY MCCRAY' else {0x757:1}) if case.startswith('skip') else None
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(S.T,'ROM',Input):
        image=C.compose(raw);_,_,info=C.reference();L=info['labels']
    BaseBus,BaseCPU=S.Bus,S.Current.CPU
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            self.tp=None;self.clock=0;self.total_clock=0;self.oamaddr=None;self.mask=None
            self.last4015=None;self.last4010=None;self.events=deque(maxlen=12)
            self.dma_early_observations=[];self.dma=[];self.apu=Counter();self.gates=[]
            self.cgate=None;self.cafter=None;self.route=[]
            super().__init__(*a,**kw)
        def state(self):
            return (list.__getitem__(self,0x771),list.__getitem__(self,0x73f),
                    self.ram[1][0x1fcb],list.__getitem__(self,0x775))
        def __setitem__(self,at,value):
            if getattr(self,'tp',None) is not None and isinstance(at,int):
                value&=255
                if at in(0x2001,0x2003,0x2004,0x4014,0x4010,0x4015):
                    self.events.append(dict(point=self.tp,at=at,value=value,clock=self.clock,state=self.state()))
                if at==0x2001:self.mask=value
                if at==0x2003:self.oamaddr=value
                if at==0x2004 and self.oamaddr is not None:self.oamaddr=(self.oamaddr+1)&255
                if at==0x4015:self.last4015=dict(value=value,point=self.tp,clock=self.clock)
                if at==0x4010:self.last4010=dict(value=value,point=self.tp,clock=self.clock)
                if at in(0x4010,0x4015):self.apu[(self.state(),at,value)]+=1
                if at==0x4014:
                    data=bytes(self[value*256:value*256+256])
                    self.dma.append(dict(point=self.tp,state=self.state(),clock=self.clock,
                        OAMADDR=self.oamaddr,mask=self.mask,hidden=all(y>=240 for y in data[::4]),
                        OAM_SHA256=H(data),DMC_last_enable=self.last4015))
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        cycletime=list(BaseCPU.cycletime);cycletime[0xce]=6
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            point=S.T.point(self);m.tp=point;m.clock=m.total_clock
            if point==(1,L['EarlyEnable']):
                data=bytes(m[0x200:0x300])
                m.dma_early_observations.append(dict(point=point,AXYP_SP=list(S.T.regs(self)),state=m.state(),
                    OAMADDR=m.oamaddr,mask=m.mask,hidden=all(y>=240 for y in data[::4]),
                    OAM_SHA256=H(data),prior_events=list(m.events),last4015=m.last4015,last4010=m.last4010,
                    modeled_cycles_since_last4015=None if m.last4015 is None else m.clock-m.last4015['clock']))
            if point==(254,0x8092):
                assert m.cgate is None
                ret=(m[0x101+self.sp]+256*m[0x102+self.sp]+1)&65535
                m.cgate=dict(caller_return=ret,return_SP=(self.sp+2)&255,state=m.state(),
                    reload=m[0x146],entry_C=self.p&1,route=[])
            gate=m.cgate
            if gate is not None:
                if (self.pc,self.sp)==(gate['caller_return'],gate['return_SP']):
                    gate['exit_C']=self.p&1;gate['public_return']=list(S.T.regs(self))
                    m.gates.append(gate);m.cgate=None
                    m.cafter=dict(return_PC=self.pc,state=m.state(),trace=[],steps=0)
                elif point[0]==254 or point in((190,0xa03d),(190,0xa042),(190,0xa045),(190,0xa0d3)):
                    if len(gate['route'])<16:gate['route'].append([*point,self.p&1])
            if m.cafter is not None:
                # Decode directly from the MPU table to avoid extra peripheral reads.
                from py65.disassembler import Disassembler
                _,instruction=Disassembler(self).instruction_at(self.pc)
                op=instruction.split()[0]
                m.cafter['trace'].append([*point,instruction,self.p&1])
                m.cafter['steps']+=1
                reads=op in('ADC','SBC','ROL','ROR','BCC','BCS','PHP')
                writes=op in('ADC','SBC','ASL','LSR','ROL','ROR','CMP','CPX','CPY','CLC','SEC','PLP','RTI')
                if reads or writes:
                    m.gates[-1]['first_C_use_after_return']=m.cafter
                    m.gates[-1]['first_C_read_before_write']=reads
                    m.cafter=None
                else:assert m.cafter['steps']<100,('C lifetime bound',m.cafter)
            before=self.processorCycles;result=super().step()
            m.total_clock+=self.processorCycles-before
            return result
    with patch.object(S.T,'ROM',Input),patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU):
        m,result=Q.source(C,name,variant)
    assert m.cgate is None and m.cafter is None
    assert not m.dma_early_observations if variant else m.dma_early_observations
    for i,e in enumerate(m.dma_early_observations):
        assert e['OAMADDR']==0 and e['hidden'],e
        if i==0:assert e['state']==(1,7,1,1) and not e['mask']&24,e
        # Source register evidence, not an emulation of active DMC bytes/DMA.
        assert e['last4015'] is not None and not e['last4015']['value']&16,e
    visible=[d for d in m.dma if d['state']==(1,7,1,0)]
    if visible:
        assert visible[0]['hidden'] and visible[0]['OAM_SHA256']==m.dma_early_observations[0]['OAM_SHA256']
    groups=Counter((tuple(g['state']),g['reload'],g['entry_C'],g['exit_C'],g['caller_return'],g['first_C_read_before_write'])for g in m.gates)
    routes={str(k):next(g for g in m.gates if (tuple(g['state']),g['reload'],g['entry_C'],g['exit_C'],g['caller_return'],g['first_C_read_before_write'])==k)for k in groups}
    row=dict(case=case,name=name,variant=variant,result=result,EarlyEnable=m.dma_early_observations,
        total_DMA=len(m.dma),visible_DMA=len(visible),visible_first=visible[:1],
        gate_groups=[dict(state=k[0],reload=k[1],entry_C=k[2],exit_C=k[3],caller_return=k[4],first_C_read_before_write=k[5],count=v)for k,v in groups.items()],
        representative_gate_routes=routes,
        APU_writes=[dict(state=k[0],address=k[1],value=k[2],count=v)for k,v in m.apu.items()])
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=outer.setdefault('DMA_funding_readonly_reached_1221',dict(rows=[]))
    q.update(source_only=True,no_patch=True,ROM_files=0,Mesen=False,installable=False,
        candidate_SHA256=H(image),harness_SHA256=H(Path(__file__).read_bytes()),installed_input_SHA256=installed,
        scope='Frozen C16 only. OAMADDR tracks observed software writes and modulo256 DMA; physical PPU mutation/decay and DMC engine are not modeled. No controller/DMA replacement executed.')
    q['rows'].append(row);q['complete']=len(q['rows'])==4
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Pin.read()[0]==raw
    print('DMA_FUNDING',case,'early',len(m.dma_early_observations),'DMAs',len(visible),'gates',groups,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--case',required=True,choices=('pending-jay','pending-steve','skip-jay','skip-steve'))
    a=p.parse_args();run(a.output,a.case)
