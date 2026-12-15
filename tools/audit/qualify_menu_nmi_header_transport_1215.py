"""Scoped header admission ISR, imported E and source-funded HUD controls."""
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
import argparse,json,itertools
import qualify_menu_nmi_header_1215 as Q
import qualify_shared_ui_preview_1214 as ISR

C,R,T,N=Q.C,Q.R,Q.T,Q.N
H=lambda b:sha256(b).hexdigest()

def hud_before_update(raw,fields,packet):
    m=Q.LeafBus(raw,1,0,0xb0,0x4af)
    m[0x4af:0x4af+len(packet)]=packet
    imports=C.assembler().assemble(C.program()['original_source'],{'PRE':(C.PRE,328)})['symbols']
    for name,value in fields.items():m[imports[name]]=value
    m[0]=0xaf;m[1]=4
    c=Q.MPU(memory=m,pc=C.PRE);c.a,c.x,c.y,c.p,c.sp=0x55,0x71,0x97,0x31,0xe0
    original_live=bytes(m[0x1e1:0x200]);reached=set()
    for _ in range(20000):
        if c.pc==0xc000:break
        reached.add(c.pc);assert m[c.pc],('HUD BRK',hex(c.pc),fields);c.step()
    else:raise AssertionError(('HUD bound',hex(c.pc),fields))
    assert bytes(m[0x1e1:0x200])==original_live
    return dict(regs=(c.a,c.x,c.y,c.p,c.sp),cycles=c.processorCycles,native=bytes(m[:0x100])+bytes(m[0x200:0x8000]),io=m.events,heads=reached)

def hud(raw,image):
    rows=0;heads=set();savings=[]
    full=bytes((0x20,0x22,28))+bytes(range(28))+bytes((0x23,0xc0,8))+bytes((0xaa,)*8)+b'\x00'
    inputs=[]
    for active,control,count,screen,engine in itertools.product((0,1),(0,6,7),(41,42,43,83,84),(0,1),(7,8)):
        fields=dict(X5HudChrUpper=0x85,InvHudActive=active,VRAM_Buffer_AddrCtrl=control,
            VRAM_Buffer1_Offset=count,GameEngineSubroutine=engine,DisableScreenFlag=screen,InvHudPhysical=0)
        inputs.append((fields,full))
    for prefix_len,tail,upper in itertools.product((0,6,31),(0,20),(0,1,2,3)):
        prefix=bytes((0x21,0x80,prefix_len-3))+bytes(range(prefix_len-3))if prefix_len else b''
        packet=prefix+bytes((0x23,0xc0,8))+bytes((0xaa,)*8)
        if tail:packet+=bytes((0x23,0x46,tail))+bytes((0x24,)*tail)
        packet+=b'\x00'
        fields=dict(X5HudChrUpper=0x80|(prefix_len<<2)|upper,InvHudActive=3,VRAM_Buffer_AddrCtrl=0,
            VRAM_Buffer1_Offset=len(packet)-1,GameEngineSubroutine=8,DisableScreenFlag=0,InvHudPhysical=140)
        inputs.append((fields,packet))
    for fields,packet in inputs:
        a,b=(hud_before_update(data,fields,packet)for data in(raw,image))
        assert all(a[k]==b[k]for k in('regs','native','io')),('Owned HUD function',fields)
        savings.append(a['cycles']-b['cycles']);heads.update(b['heads']);rows+=1
    return dict(passed=True,cases=rows,source_guard_component_cases=True,cycle_saving_range=[min(savings),max(savings)],
        reached_relocated_heads=len([h for h in heads if C.PRE<=h<C.program()['helper']]),
        scope='Real full328B pre-Update function and actual generic UpdateScreen calls, structured full/attribute/prefix/cancel guards. Exact AXYP/SP/live caller words/native state/ordered PPU writes; component guard cases are not represented as natural controller histories.')

def busy_and_imported(raw,image):
    rows={};counts={'IRQ':0,'NMI':0,'IRQ_masked':0};reached=set();minimum=255;normal_heads=set();normal_I=set();checking=False
    class Bus(R.Bus):
        def __init__(self,*args,**kwargs):
            self.header_t_pending=False;self.header_t_resets=[];super().__init__(*args,**kwargs)
        def __getitem__(self,at):
            if isinstance(at,int)and at==0x2007:assert not self.header_t_pending,'No intervening PPUDATA read before native t restoration'
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if isinstance(at,int)and at==0x2000 and self.header_t_pending:
                tag,pc=self.budget_point;pattern=self.bundle['raw'][C.off(tag&127,pc-8):C.off(tag&127,pc)+3]
                assert pattern==bytes.fromhex('ad79078d380129fc8d0020'),('Exact native post-Update t restoration',tag,pc,pattern.hex())
                assert value==self[0x779]&0xfc
                self.header_t_resets.append((tag,pc,self.budget_clock,value));self.header_t_pending=False
            return super().__setitem__(at,value)
    class CPU(R.CPU):
        def step(self):
            nonlocal minimum
            tag,pc=T.point(self)
            if checking and tag==0xc2 and 0xbb30<=pc<0xbb4c and pc not in reached:
                reached.add(pc)
                assert N.get(self.memory,'NmiDisable')==255
                for kind in('IRQ','NMI'):
                    r=ISR.interrupt_pair(self,kind,raw)
                    counts[kind+'_masked'if r['masked']else kind]+=1
                    minimum=min(minimum,r['minimum_SP'])
                    if kind=='NMI':assert r['reload_before_after'][0]==r['reload_before_after'][1],('Busy Atomic retains complete queued reload',pc,r)
            if tag==0xf4 and C.program()['helper']<=pc<C.program()['helper']+19:
                normal_heads.add(pc);normal_I.add(bool(self.p&4))
                if pc==C.program()['helper']and self.memory[0x146]==0x81:self.memory.header_t_pending=True
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        identities=R.Probe.I.Current.Cadence.Previous.roster(raw)
        for name,button in(('HULK HOGAN',8),('RASH',1)):
            slot=identities[name]['slot']
            m=R.full_menu(image,slot)
            if m.budget_selected_name!=name:
                for _ in range(8):
                    N.put(m,NmiDisable=255);T.Q.P.O.UI.key(m,32)
                    current=T.Q.P.O.UI.menu_name(m)[0];R.Probe.I.Hot.normal_nmi(m)
                    if current==name:break
                else:raise AssertionError(('Actual source slot identity',name))
            N.put(m,NmiDisable=255);checking=True
            T.Q.P.O.UI.key(m,button);checking=False
            assert m[0x146]==0x81
            for e in(109,110,127):
                a,b=R.Fork.clone(m),R.Fork.clone(m);Q.swap(a,raw);Q.swap(b,image)
                a.header_t_resets=[];b.header_t_resets=[]
                a[0x5117]=0x80|e;b[0x5117]=0x80|e
                assert a.rawtags[3]==b.rawtags[3]==(0x80|e)
                before=(tuple(a.chr_latches),a[0x146])
                old,new=R.measure(a),R.measure(b);Q.Compare.compare(a,b)
                assert not b.header_t_pending and len(b.header_t_resets)==1
                assert b.header_t_resets[0][2]<next(clock for clock,point,at,value in b.budget_io if at==0x4014)
                rows[f'{name}:E{e}']=dict(old=old['mask_enable_worst_with_DMA'],new=new['mask_enable_worst_with_DMA'],
                    prior_CHR=list(before[0]),prior_reload=before[1],terminal_E=[a.rawtags[3],b.rawtags[3]],
                    native_t_restoration_before_DMA=b.header_t_resets,
                    exact='Full initialized native/8WRAM/PPU/OAM/CHR/maps; legal imported E mapping before real normal-NMI vector')
    assert counts['IRQ']and counts['NMI']and normal_heads and normal_I=={True}
    return dict(passed=True,reached_admission_heads=len(reached),ISR_counts=counts,minimum_SP=minimum,
        normal_header_heads=sorted(normal_heads),all_normal_header_heads_IRQ_masked=True,imported_rows=rows,
        scope='Actual constructed menu states, native and foreignSelected targets, actual full current IRQ/busyNMI at all reached admission heads. Standard reference effect preserves queued marker including native0 Atomic branch. Normal helper is reached under I=1; imported E109/E110/E127 real NMI vectors are executed without E127 helper assumptions.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    base=R.Probe.I.ROM.read_bytes();raw=R.Layer.compose(base);image=C.compose(raw,grant=True)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()))
    outer['menu_NMI_header_transport_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    class InitializedLeaf(Q.LeafBus):
        def __init__(self,raw,control,reload,mirror,pointer):
            super().__init__(raw,control,reload,mirror,pointer)
            # Typed normal-NMI fast path enters with actual hardware CTRL
            # equal to its admitted mirror. The abstract leaf logs only writes.
            list.__setitem__(self,0x2000,mirror)
    save()
    with patch.object(Q,'LeafBus',InitializedLeaf):q['generic_decoder']=Q.generic(raw,image)
    q['generic_decoder']['fast_hardware_CTRL_initialized_to_admitted_mirror']=True
    q['generic_decoder']['fast_t_projection']='The fast literal leaf preserves CPU/output/write order but temporarily differs in t nametable bits after omitted2000 stores. Only its real normal-NMI caller is admitted; exact retained AND#FC/STA2000 restores t before DMA, with I=1 and no intervening2007 reads. Generic fallback retains every original2000 write.'
    save()
    print('NMI_HEADER_CURRENT_GENERIC_PASS',flush=True)
    q['HUD_funding']=hud(raw,image);save();print('NMI_HEADER_HUD_PASS',q['HUD_funding']['cases'],flush=True)
    q['actual_ISR']=busy_and_imported(raw,image);q['passed']=True;save();print('NMI_HEADER_TRANSPORT_PASS',H(image),q['actual_ISR']['ISR_counts'],flush=True)

if __name__=='__main__':main()
