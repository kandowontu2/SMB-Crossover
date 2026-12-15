"""All authored menu identities, actual Dpad/Select packets and NMI budgets.

No emulator or ROM files. Only an existing one-file aggregate is updated.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_character_select_nmi_budget_1214 as Probe
import compose_aligned_menu_checkpoint_1214 as Layer
import qualify_lives_portrait_isr_1214 as Fork

T,N=Probe.T,Probe.N
H=lambda b:sha256(b).hexdigest()
INPUTS=((8,'Up'),(4,'Down'),(2,'Left'),(1,'Right'),(32,'Select'))

class Bus(Probe.I.Hot.Bus64):
    def __init__(self,*args,**kw):
        self.nmi_budget=False;self.budget_io=[];self.validators=[];self.val_stop=None
        self.budget_clock=0;self.budget_point=None
        super().__init__(*args,**kw)
    def __setitem__(self,at,value):
        if self.nmi_budget and isinstance(at,int)and(at in(0x2001,0x2006,0x2007,0x4014)or 0x5120<=at<=0x5130):
            self.budget_io.append((self.budget_clock,self.budget_point,at,value))
        return super().__setitem__(at,value)

class CPU(Probe.Names.Fixture.CurrentAuditCPU):
    def step(self):
        m=self.memory;m.budget_clock=self.processorCycles;m.budget_point=T.point(self)
        if T.point(self)==(0xc2,0xbb8e):
            assert m.val_stop is None
            m.val_stop=((m[0x101+self.sp]|m[0x102+self.sp]<<8)+1,(self.sp+2)&255)
            m.val_input=T.peek(m,0x4af,0x504).hex();m.val_size=m[0x4ae]
        if m.val_stop==(self.pc,self.sp):
            m.validators.append(dict(carry=self.p&1,bytes=m.val_size,input=m.val_input));m.val_stop=None
        return super().step()

def full_menu(raw,slot):
    m=N.fresh(dict(T.W.Symbols.bundle(),raw=raw))
    N.put(m,AreaType=1);N.invoke(m,'GetAreaPalette');Probe.I.Hot.normal_nmi(m)
    N.put(m,CrossoverMenuIndex=slot,CrossoverMenuState=1,DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255)
    N.invoke(m,'CrossoverMenuInput');assert N.get(m,'BackgroundColorCtrl')==2
    m.budget_selected_name=T.Q.P.O.UI.menu_name(m)[0]
    Probe.I.Hot.normal_nmi(m)
    assert m.vram[0x3f00]==15 and list(m.vram[0x3f19:0x3f1c])==[22,48,39]
    return m

def measure(m):
    commands,end=Probe.Names.packets(T.peek(m,0x4af,0x504))
    packet=T.peek(m,0x4af,0x4af+end+1).hex()
    name=T.Q.P.O.UI.menu_name(m)[0]
    m.budget_io=[];m.nmi_budget=True
    cycles=Probe.I.Hot.normal_nmi(m);m.nmi_budget=False
    enable=[(clock,point,value)for clock,point,at,value in m.budget_io if at==0x2001 and value&24]
    assert len(enable)==1 and sum(at==0x4014 for clock,point,at,value in m.budget_io)==1
    clock,point,value=enable[0]
    return dict(target=name,target_slot=m[0x7309],selected=m[0x6002],
        queue_bytes=end,queue=packet,commands=[dict(address=a,length=n,data=bytes(d).hex())for a,n,d in commands],
        validations=m.validators,NMI_total_instruction_cycles=cycles,mask_enable_start=clock,mask_enable_point=point,
        mask_enable_worst_with_DMA=clock+4+514,
        PPU_data_writes=sum(at==0x2007 for clock,point,at,value in m.budget_io),
        CHR_register_writes=sum(0x5120<=at<=0x5130 for clock,point,at,value in m.budget_io))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--slots',nargs='*',type=int);ap.add_argument('--returns',action='store_true');ap.add_argument('--resume-cases',action='store_true');a=ap.parse_args()
    raw=Probe.I.ROM.read_bytes();image=Layer.compose(raw);assert Layer.inverse(image)==raw
    identities=Probe.I.Current.Cadence.Previous.roster(raw);groups={}
    for name,row in identities.items():groups.setdefault(row['slot'],[]).append((row['cycle'],name))
    order=[30,24,25,28]+[slot for slot in sorted(groups)if slot not in(30,24,25,28)]
    if a.slots is not None:order=a.slots
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),image_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        layer_source_SHA256=H(Path(Layer.__file__).read_bytes()),rows={},complete=False,
        scope='Actual full32 titlepalette then blankBuildScreen/Selectcycles. Every current identity receives actual4Dpad+Select with MainbusyFF, then actualnormalNMI. Mask completion adds514worstDMA+4store; native physical PPU phase/pixels are separate.')
    key='all101_menu_NMI_return_budget_1214'if a.returns else'all101_menu_NMI_budget_1214'
    if a.resume_cases:
        previous=outer[key];assert previous['image_SHA256']==H(image)and previous['actual_away_then_reverse_input']==a.returns
        q['rows']=previous['rows'];q['fixture_sources']=list(dict.fromkeys(previous.get('fixture_sources',[previous['source_SHA256']])+[q['source_SHA256']]))
    outer[key]=q
    q['actual_away_then_reverse_input']=a.returns
    def save():
        values=[dict(source=name,input=button,**row)for name,case in q['rows'].items()for button,row in case['inputs'].items()]
        q['input_cases']=len(values);q['worst']=sorted(values,key=lambda r:r['mask_enable_worst_with_DMA'],reverse=True)[:20]
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        for slot in order:
            m=full_menu(image,slot)
            for cycle,name in sorted(groups[slot]):
                if cycle:
                    N.put(m,NmiDisable=255);T.Q.P.O.UI.key(m,32)
                    m.budget_selected_name=T.Q.P.O.UI.menu_name(m)[0];Probe.I.Hot.normal_nmi(m)
                assert m.budget_selected_name==name,(slot,cycle,name,m.budget_selected_name)
                if name in q['rows']:continue
                inputs={}
                for value,label in INPUTS:
                    if a.returns and value==32:continue
                    n=Fork.clone(m);n.validators=[];N.put(n,NmiDisable=255)
                    T.Q.P.O.UI.key(n,value)
                    if a.returns:
                        Probe.I.Hot.normal_nmi(n);n.validators=[];N.put(n,NmiDisable=255)
                        T.Q.P.O.UI.key(n,{8:4,4:8,2:1,1:2}[value])
                    inputs[label]=measure(n)
                    if a.returns:
                        assert inputs[label]['target_slot']==slot,(name,label,'Actual return slot',inputs[label]['target_slot'])
                        assert inputs[label]['target']in identities
                        inputs[label]['alternate_retained_by_actual_resolver']=inputs[label]['target']==name
                q['rows'][name]=dict(slot=slot,cycle=cycle,inputs=inputs);save()
            print('ROSTER_NMI_BUDGET',slot,len(q['rows']),q['input_cases'],q['worst'][0]['mask_enable_worst_with_DMA'],q['worst'][0]['target'],flush=True)
    q['complete']=len(q['rows'])==101 and q['input_cases']==(404 if a.returns else 505);save()

if __name__=='__main__':main()
