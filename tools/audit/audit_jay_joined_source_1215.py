"""Actual initialized source constructors with the joined returning NMI pump.

This is a source-machine control, separate from physical Mesen timing. No
logical producer callback is supplied; only the normal native NMI refills.
"""
from pathlib import Path
from hashlib import sha256
import argparse,importlib,json
from unittest.mock import patch
import study_jay_kernel_space_1215 as K

H=lambda b:sha256(b).hexdigest()


def run(out,component,names):
    S=K.P.Inputs.S;raw=S.T.ROM.read_bytes();image=component.compose(raw)
    _,_,info=component.reference()
    assert component.inverse(image,raw)==raw
    original_bus,original_cpu=S.Bus,S.Current.CPU
    original_normal=S.Profile.normal_nmi
    class Bus(original_bus):
        def __init__(self,*a,**kw):
            self.joined_pump_calls=0;self.joined_nmi_pump_calls=0
            self.joined_publish_calls=0;self.joined_nmi=False
            super().__init__(*a,**kw)
    class CPU(original_cpu):
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                tag,pc=S.T.point(self)
                if tag==1 and pc==info['labels']['Pump']:
                    m.joined_pump_calls+=1
                    m.joined_nmi_pump_calls+=int(m.joined_nmi)
                if tag==1 and pc==info['labels']['PublishCount']:m.joined_publish_calls+=1
            return super().step()
    def normal(machine):
        machine.joined_nmi=True
        try:return original_normal(machine)
        finally:machine.joined_nmi=False
    q=dict(passed=False,source_only=True,Mesen=False,installable=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        component_SHA256=H(Path(component.__file__).read_bytes()),inverse_exact=True,
        logical_service_callback=False,rows=[],scope='Actual source normal NMI and Main, no synthetic Pump service. Physical timing/PPU visibility remains separately measured.')
    out.mkdir(parents=True,exist_ok=True)
    def save():(out/'receipt.json').write_text(json.dumps(q,indent=2)+'\n')
    save()
    for name in names:
        with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU),patch.object(S.Profile,'normal_nmi',normal):
            memory,result=K.source_run(image,info['labels'],name,header=info['header'])
        assert result['output_SHA256']==H(info['decoded'])
        assert memory.joined_pump_calls>0 and memory.joined_publish_calls>0
        assert memory.joined_pump_calls==memory.joined_nmi_pump_calls
        assert memory.ram[1][0x1fcb]==128
        for bank in(1,2,3):assert bytes(memory.ram[bank][0x1fe0:0x1ff0])==info['cookie']
        q['rows'].append(dict(name=name,result=result,pump_calls=memory.joined_pump_calls,
            nonempty_pump_calls=memory.joined_publish_calls,normal_NMI_only_service=True,
            complete_exact_decoded_payload=True,three_headers_committed=True,job_complete=128))
        save();print('JOINED_JAY_SOURCE',name,result['quanta'],memory.joined_pump_calls,flush=True)
    q['passed']=True;save();return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',default='study_jay_fifo32_current_1215');p.add_argument('--name',action='append')
    a=p.parse_args();run(a.output,importlib.import_module(a.component),a.name or ['JAY MCCRAY','STEVE HERMANN'])
