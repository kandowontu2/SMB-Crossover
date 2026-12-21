"""Bound real callers and source scheduling of the frozen zero-byte child."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import study_jay_quota_reset_1215 as C

H=lambda b:sha256(b).hexdigest()
S=C.K.P.Inputs.S
PIN='aa05e7e4dc4561684e6f57fc1e3015b9b6678f6f6ae6bf62acd0de3c90c958e5'

def source(component,name,variant=None):
    raw=S.T.ROM.read_bytes();image=component.compose(raw);_,_,info=component.reference()
    labels=info['labels'];base_bus,base_cpu=S.Bus,S.Current.CPU
    original_main,original_nmi=S.T.B.main_step,S.Profile.normal_nmi
    class Bus(base_bus):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.proof=dict(quota_calls=0,quota_returns=0,quota_yields=0,A_first_overwrites=Counter(),
                returned_NZ_from_count_DEC=0,early_checks=[],visible_instructions=0,visible_normal_NMIs=0,
                visible_31_arms=0,visible_flag_values=Counter(),Main=[],normal_NMI=[],pump_calls=0)
            self.qactive=None;self.Awatch=None;self.proof_point=None;self.early=False;self.in_nmi=False
        def __setitem__(self,at,value):
            if getattr(self,'early',False) and self.ram[1][0x1fcb]==1 and list.__getitem__(self,0x775)==0:
                if at==0x722:assert value==0,('Loading sprite flag write',self.proof_point,value)
                if (at==0x5203 and value==31)or(at==0x5204 and value&128):
                    self.proof['visible_31_arms']+=1
                    raise AssertionError(('Typed visible IRQ armed',self.proof_point,at,value))
            return super().__setitem__(at,value)
    class CPU(base_cpu):
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            point=S.T.point(self);m.proof_point=point;tag,pc=point
            if m.early and m.ram[1][0x1fcb]==1 and m[0x775]==0:
                flag=m[0x722];assert flag==0,('Typed loading flag',point,flag)
                m.proof['visible_instructions']+=1;m.proof['visible_flag_values'][flag]+=1
            if m.Awatch:
                from py65.disassembler import Disassembler
                _,instruction=Disassembler(self).instruction_at(pc)
                mnemonic=instruction.split()[0]
                if mnemonic in('LDA','TXA','TYA','PLA'):
                    key=str([m.Awatch,tag,pc,instruction]);m.proof['A_first_overwrites'][key]+=1;m.Awatch=None
                else:
                    reads=mnemonic in('ADC','AND','BIT','CMP','EOR','ORA','PHA','SBC','STA','TAX','TAY')or instruction in('ASL A','LSR A','ROL A','ROR A')
                    assert not reads,('Quota A read before overwrite',m.Awatch,point,instruction)
            if tag==1:
                if pc==labels['Quota']:
                    assert m.qactive is None
                    ret=(m[0x101+self.sp]+256*m[0x102+self.sp]+1)&65535
                    m.qactive=dict(sp=self.sp,return_PC=ret,yielded=False,last_DEC=None)
                    m.proof['quota_calls']+=1
                if pc==labels['ColdSuspend'] and m.qactive:
                    m.qactive['yielded']=True;m.proof['quota_yields']+=1
                if m.qactive and pc in(labels['Count'],labels['Count']+4):
                    operand=5 if pc==labels['Count']else 6
                    assert bytes(m[pc:pc+2])==bytes((0xc6,operand))
                    m.qactive['last_DEC']=(m[operand]-1)&255
                if pc==labels['CountDone'] and m.qactive and self.sp==m.qactive['sp']:
                    active=m.qactive;value=active['last_DEC'];assert value is not None
                    assert self.p&130==(value&128)|(2 if value==0 else 0)
                    m.proof['returned_NZ_from_count_DEC']+=1;m.proof['quota_returns']+=1
                    if active['yielded']:m.Awatch=active['return_PC']
                    m.qactive=None
                if pc==labels['EarlyCheck']:
                    m.proof['early_checks'].append(dict(phase=m.ram[1][labels['ComparePass']&8191],job=m.ram[1][0x1fcb],
                        disable=m[0x775],flag=m[0x722],admitted=False))
                if pc==labels['EarlyEnable']:
                    m.early=True;m.proof['early_checks'][-1]['admitted']=True
                    assert m.ram[1][0x1fcb]==1 and m[0x722]==0
                if pc==labels['Pump']:m.proof['pump_calls']+=1
            return super().step()
    def main(m,*args,**kwargs):
        before=(m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775])
        result=original_main(m,*args,**kwargs)
        if isinstance(m,Bus):m.proof['Main'].append([*before,*result])
        return result
    def normal(m):
        visible=isinstance(m,Bus)and m.early and m.ram[1][0x1fcb]==1 and m[0x775]==0
        if visible:
            assert m[0x722]==0;m.proof['visible_normal_NMIs']+=1
        if isinstance(m,Bus):m.in_nmi=True
        try:result=original_nmi(m)
        finally:
            if isinstance(m,Bus):m.in_nmi=False
        if isinstance(m,Bus):m.proof['normal_NMI'].append(result)
        return result
    with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU),patch.object(S.T.B,'main_step',main),patch.object(S.Profile,'normal_nmi',normal):
        memory,result=C.K.source_run(image,labels,name,variant,info['header'])
    p=memory.proof
    assert p['quota_calls']==p['quota_returns'] and memory.Awatch is None and memory.qactive is None
    assert [r['phase']for r in p['early_checks']]==[0,1]
    if variant is None:assert p['visible_instructions']>0 and p['visible_normal_NMIs']>0
    else:assert p['quota_yields']==p['visible_instructions']==0 and not any(r['admitted']for r in p['early_checks'])
    active=[r for r in p['Main']if r[0:2]==[1,7]and r[2]==1]
    visible=[r for r in active if r[3]==0]
    p['Main_summary']=dict(all_updates=len(p['Main']),pending_Task7_updates=len(active),
        pending_Main_max=max((r[4]for r in active),default=0),visible_updates=len(visible),
        visible_Main_max=max((r[4]for r in visible),default=0),normal_NMI_max=max(p['normal_NMI']))
    p.pop('Main');p.pop('normal_NMI')
    p['A_first_overwrites']=dict(p['A_first_overwrites']);p['visible_flag_values']=dict(p['visible_flag_values'])
    return memory,dict(result=result,proof=p)

def compare_sync(parent,child,parent_info,child_info):
    a,ra=parent;b,rb=child
    for m,i in((a,parent_info),(b,child_info)):
        assert all(bytes(m.ram[bank][0x1fe0:0x1ff0])==i['cookie']for bank in(1,2,3))
    differences=[(bank,at,x,y)for bank in range(8)for at,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))
        if x!=y and not(bank==1 and 0x1800<=at<0x1fe0)and not(bank in(1,2,3)and 0x1fe0<=at<0x1ff0)]
    assert not differences,differences[:16]
    native=[(at,list.__getitem__(a,at),list.__getitem__(b,at))for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))
        for at in range(lo,hi)if list.__getitem__(a,at)!=list.__getitem__(b,at)]
    assert not native,native[:16]
    assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
    assert [r['AXYP_SP'][:5]for r in ra['result']['public_return']]==[r['AXYP_SP'][:5]for r in rb['result']['public_return']]
    assert ra['result']['output_SHA256']==rb['result']['output_SHA256']==H(child_info['decoded'])
    return dict(initialized_native_8WRAM_PPU_CHR_maps_equal=True,public_AXYP_SP_equal=True,
        permitted_differences='Owned retired B800..<BFE0 and checked candidate-specific16-byte headers only; no native normalization.')

def run(output,stage):
    assert H(Path(C.__file__).read_bytes())==PIN
    raw=S.T.ROM.read_bytes();image=C.compose(raw);_,_,info=C.reference()
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=outer.setdefault('BG64_quota_reset_qualification',dict(source_only=True,Mesen=False,ROM_files=0,rows=[]))
    q.update(candidate_SHA256=H(image),component_SHA256=PIN,source_SHA256=H(Path(__file__).read_bytes()))
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if stage=='pending':
        _,row=source(C,'JAY MCCRAY');q['pending']=row;save()
        print('QUOTA_RESET_PENDING',row['proof']['Main_summary'],row['proof']['A_first_overwrites'],flush=True)
    else:
        name,variant=('JAY MCCRAY',{0x76e:1})if stage=='sync-jay'else('STEVE HERMANN',{0x757:1})
        parent=source(C.Parent,name,variant);child=source(C,name,variant)
        _,_,parent_info=C.Parent.reference()
        equal=compare_sync(parent,child,parent_info,info)
        q['rows'].append(dict(name=name,variant=variant,parent=parent[1],child=child[1],comparison=equal));save()
        print('QUOTA_RESET_SYNC',name,child[1]['result']['public_return'],flush=True)
    q['quota_lifetime_scope']='Only Quota A differs: actual first overwrites are recorded. Return N/Z are exactly the final DEC05/06 result, not normalized or assumed dead. C/V retain the existing saved-context protocol.'
    q['IRQ_scope']='Actual normal native NMI tested only; source fixture deliberately sets NmiDisable0. Lag NMI can arm31 with DisableScreenFlag0 and remains a native timing obligation; IRQ handler is not a no-op.'
    q['complete']=bool(q.get('pending'))and len(q['rows'])==2;save()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--stage',required=True,choices=('pending','sync-jay','sync-steve'))
    a=p.parse_args();run(a.output,a.stage)
