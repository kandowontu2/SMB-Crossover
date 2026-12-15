"""Finite generic decoder and genuine initialized menu/NMI comparisons."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
from py65.devices.mpu6502 import MPU
import compose_menu_nmi_header_1215 as C
import audit_menu_roster_nmi_budget_1214 as R
import qualify_menu_palette_budget_1214 as Compare
import check_shared_tail_residency_1130 as Residency

H=lambda b:sha256(b).hexdigest()
T,N=R.T,R.N

class LeafBus(list):
    def __init__(self,raw,control,reload,mirror,pointer):
        super().__init__([0]*65536);self.events=[]
        for bank,pc in ((126,0x8000),(116,0xc000)):
            list.__setitem__(self,slice(pc,pc+8192),raw[C.off(bank,pc):C.off(bank,pc)+8192])
        self[0]=pointer&255;self[1]=pointer>>8;self[0x146]=reload;self[0x779]=mirror
        count=control&63;count=count or 256;data_count=1 if control&64 else count
        data=bytes((i*29+7)&255 for i in range(data_count))
        self[pointer:pointer+3+data_count+1]=bytes((0x23,0xb0,control))+data+b'\x00'
        self.events=[]
    def __getitem__(self,at):
        if at==0x2002:return 0x80
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if isinstance(at,int)and at in(0x2000,0x2005,0x2006,0x2007):self.events.append((at,value))
        super().__setitem__(at,value)

def leaf(raw,control,reload,mirror,pointer):
    m=LeafBus(raw,control,reload,mirror,pointer);c=MPU(memory=m,pc=0x8082)
    c.sp=0xe0;c.a=0x55;c.x=0x17;c.y=0x38;c.p=0x75;c.stPushWord(0x7aff)
    heads=set()
    for _ in range(20000):
        if c.pc==0x7b00:break
        heads.add(c.pc);assert m[c.pc],('Leaf BRK',hex(c.pc));c.step()
    else:raise AssertionError(('Leaf bound',hex(c.pc),control))
    return dict(AXYPS=(c.a,c.x,c.y,c.p,c.sp),pointer=(m[0],m[1]),mirror=m[0x779],
        io=[(at,v)for at,v in m.events if at!=0x2000],ctrl=[v for at,v in m.events if at==0x2000],
        cycles=c.processorCycles,heads=sorted(heads))

def generic(raw,image):
    rows=0;maximum=-100000;heads=set()
    for control in range(256):
        for reload,mirror,pointer in ((0,0x90,0x4af),(1,0x95,0x4fa),(2,0xb4,0x4af),(0x82,0x91,0x4fa)):
            a,b=(leaf(data,control,reload,mirror,pointer)for data in(raw,image))
            assert all(a[k]==b[k]for k in('AXYPS','pointer','mirror','io','ctrl')),(control,reload,mirror,a,b)
            maximum=max(maximum,b['cycles']-a['cycles']);heads.update(b['heads']);rows+=1
    fast=[]
    for control in range(1,64):
        for mirror in(0x80,0x82,0x90,0x92,0xb0,0xb2):
            a,b=(leaf(data,control,0x81,mirror,0x4af)for data in(raw,image))
            assert all(a[k]==b[k]for k in('AXYPS','pointer','mirror','io')),(control,mirror,a,b)
            assert a['ctrl']==[mirror]and not b['ctrl']
            fast.append(a['cycles']-b['cycles']);heads.update(b['heads'])
    return dict(generic_cases=rows,literal_cases=len(fast),generic_maximum_added_cycles=maximum,
        literal_cycle_saving_range=[min(fast),max(fast)],helper_heads=sorted(h for h in heads if C.program()['helper']<=h<C.PRE_END),
        exact='Public AXYP/SP, complete pointer/Y wrap, mirror and ordered address/data/scroll writes. Fast literal path omits only an identical-value2000 store under its typed mirror/admission contract.')

def swap(m,raw):
    m.bundle=dict(m.bundle,raw=raw)
    # The established source Bus caches fixed low126 in its list storage;
    # dynamic A/C/E ROM reads resolve through bundle raw. Refresh both views.
    tag=m.rawtags[0];assert tag&128
    at=C.off(tag&127,0x8000)
    list.__setitem__(m,slice(0x8000,0xa000),raw[at:at+8192])
    assert bytes(m[0x804e:0x8051])==raw[C.off(tag&127,0x804e):C.off(tag&127,0x8051)]
    return m

def cases(raw,image,save):
    identities=R.Probe.I.Current.Cadence.Previous.roster(raw)
    wanted=[('HULK HOGAN',8),('RASH',1),('MINI MARIO',8),('MINI MARIO',4),('MINI MARIO',2),('MINI MARIO',1),('MARIO',8)]
    rows={}
    with T.context(),patch.object(T.W,'ControllerBus',R.Bus),patch.object(N,'Bus',R.Bus),\
         patch.object(N,'NesMPU',R.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',R.CPU):
        for name,button in wanted:
            identity=identities[name];machines=[]
            for data in(raw,image):
                m=R.full_menu(data,identity['slot'])
                for _ in range(identity['cycle']):
                    N.put(m,NmiDisable=255);T.Q.P.O.UI.key(m,32)
                    m.budget_selected_name=T.Q.P.O.UI.menu_name(m)[0];R.Probe.I.Hot.normal_nmi(m)
                assert m.budget_selected_name==name,(name,identity,m.budget_selected_name)
                N.put(m,NmiDisable=255);public=T.Q.P.O.UI.key(m,button)
                machines.append((m,public,m[0x146]))
            a,b=machines
            assert all(a[1][k]==b[1][k]for k in('A','X','Y','P')),(name,'Menu public AXYP',a[1],b[1])
            old=R.measure(a[0]);new=R.measure(b[0]);Compare.compare(a[0],b[0])
            row=dict(target=new['target'],input=button,prior_reload=[a[2],b[2]],old=old,new=new,
                saved=old['mask_enable_worst_with_DMA']-new['mask_enable_worst_with_DMA'],
                exact='Public menuAXYP; full finalVRAM/palette/OAM/CHR/8WRAM/maps/persistentnative')
            assert old['queue']==new['queue'],'No queue/name side-effect ordering change'
            rows[f'{name}:{button}']=row;save(rows)
            print('NMI_HEADER_CASE',name,button,row['target'],old['mask_enable_worst_with_DMA'],new['mask_enable_worst_with_DMA'],a[2],b[2],flush=True)
    return rows

def closure(raw,image):
    p=C.program();compiler=C.assembler()
    before=compiler.assemble(p['original_source'],{'PRE':(C.PRE,328)})
    after=compiler.assemble(p['source'],{'PRE':(C.PRE,328)})
    old_heads={r['pc']:r for r in before['instructions']};new_heads={r['pc']:r for r in after['instructions']}
    address_map={v:after['symbols'][k]for k,v in before['symbols'].items()if k.startswith('Source')or k in('Pre','Native','Pending','FullControl','FullGeneral','AttrControl','DeferFull','Attr','ExtentChecked','DeferAttr','AfterPrefix','Cancel','PreEnd')}
    _,branches=C.pre_source();long={i:(mn,target)for i,mn,target in branches};checks=0;relaxed=[]
    for label,pc in before['symbols'].items():
        if not label.startswith('Source'):continue
        i=int(label[6:]);a=old_heads[pc];b=new_heads[after['symbols'][label]]
        if i in long:
            mn,target=long[i];dest=after['symbols'][target]
            if a['op']==C.INVERSE[mn].upper():
                assert old_heads[pc+2]['op']=='JMP'and old_heads[pc+2]['operand']==before['symbols'][target]
                if b['op']=='B'+mn[1:].upper():
                    assert b['operand']==dest;relaxed.append(i)
                else:
                    assert b['op']==a['op']and new_heads[b['pc']+2]['op']=='JMP'and new_heads[b['pc']+2]['operand']==dest
            else:
                assert a['op']==b['op']=='B'+mn[1:].upper()and b['operand']==dest
        else:
            assert(a['op'],a['mode'])==(b['op'],b['mode'])
            expected=address_map.get(a['operand'],a['operand'])if a['op']in('JMP','JSR')or a['mode']=='rel'else a['operand']
            assert b['operand']==expected,(label,a,b,expected)
        checks+=1
    assert len(relaxed)==7 and 328-len(p['code'])==3*len(relaxed)
    # All direct operand leads outside this source-owned function are absent
    # in its whole actual C116 bank. Internal jumps are the proven CFG above.
    external=[]
    for at in range(C.off(116,0xc000),C.off(116,0xc000)+8192-2):
        pc=0xc000+(at-16)%8192;v=int.from_bytes(raw[at+1:at+3],'little')
        if not C.PRE<=pc<C.PRE_END and raw[at]in(0x20,0x4c,0xad,0xbd,0xb9,0xae,0xbe,0xac,0xbc)and C.PRE<v<C.PRE_END:external.append((pc,raw[at],v))
    assert not external,external
    # The corrected parent DROP/MERGE has removed the sole old BB30 edge.
    bb_refs=[]
    for at in range(C.off(66,0xa000),C.off(66,0xa000)+8192-2):
        pc=0xa000+(at-16)%8192;v=int.from_bytes(raw[at+1:at+3],'little')
        if not 0xbb30<=pc<0xbb50 and raw[at]in(0x20,0x4c,0xad,0xbd,0xb9,0xae,0xbe,0xac,0xbc)and 0xbb30<=v<0xbb50:bb_refs.append((pc,raw[at],v))
    assert not bb_refs,bb_refs
    public=[];b=raw[C.off(79,0xa000):C.off(79,0xa000)+8192]
    for i in range(144):
        ix=b[0x1975+i];tag=b[0x1a33+ix];pc=b[0x18e5+i]|b[0x1a05+ix]<<8
        if(tag&127==66 and 0xbb30<=pc<0xbb50)or(tag&127==116 and 0xad28<=pc<0xae70):public.append((i,tag,pc))
    rda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            tag,hi=raw[bo+i]&127,raw[ho+i]
            if(tag==66 and hi==0xbb)or(tag==116 and 0xad<=hi<=0xae):rda.append((kind,i,tag,hi))
    assert not public and not rda,(public,rda)
    # Expanded source carries no executable reader of the private labels.
    refs=[]
    for file in(C.ROOT/'src').glob('*.s'):
        for number,line in enumerate(file.read_text().splitlines(),1):
            if 'PnHudPreUpdateScreen'in line:refs.append((file.name,number,line.strip()))
    assert len(refs)==2 and any(n=='samus_freeze_render.s'for n,_,_ in refs),refs
    assert not any('PnHudPreUpdateScreen::'in line for _,_,line in refs)
    # Imported E residency cannot unmap this helper: C116 is mapped by the
    # actual retained C93 NMI gateway, followed by JMP to the unchanged entry.
    # Current one-shot palette wrapper uses the genuine C tail setter:
    # push CD27, A=F4, JMP80C5; setter RTS enters unchanged CD28.
    gateway=bytes.fromhex('a9cd48a92748a9f44cc580')
    loc=raw.find(gateway,C.off(93,0xc000),C.off(93,0xc000)+8192);assert loc>=0
    assert raw[C.off(126,0x80c5):C.off(126,0x80c5)+4]==bytes.fromhex('8d165160')
    for e in(109,110,127):
        assert raw[C.off(e,0xe000):C.off(e,0xe000)+3]==raw[C.off(127,0xe000):C.off(127,0xe000)+3]
    return dict(passed=True,source_instruction_equivalence_checks=checks,relaxed_forward_conditions=relaxed,
        exact_original_C116_pre_SHA256=H(p['before']),new_helper=[p['helper'],p['helper']+19],padding=[p['helper']+19,C.PRE_END],
        public_entry=C.PRE,following_entry=C.PRE_END,C116_external_body_operand_leads=external,old_BB30_external_operand_leads=bb_refs,
        common144_or_RDA224_targets=[public,rda],source_callers=refs,current_C93_gateway_file=loc,
        scope='Full actual328B machine-source binding and instruction CFG bisimulation, including seven inverse-branch/JMP to native-branch equivalences. No data in this procedure; remaining operands/imports identical. Normal initialized source-owned NMI/public/RDA ingress; arbitrary synthesized pointers/old savestates excluded.')

def matrix(raw,image,baseline,save):
    identities=R.Probe.I.Current.Cadence.Previous.roster(raw);groups={}
    for name,row in identities.items():groups.setdefault(row['slot'],[]).append((row['cycle'],name))
    rows={}
    with T.context(),patch.object(T.W,'ControllerBus',R.Bus),patch.object(N,'Bus',R.Bus),\
         patch.object(N,'NesMPU',R.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',R.CPU):
        for slot in[28,20,24,25,0]+[s for s in sorted(groups)if s not in(28,20,24,25,0)]:
            m=R.full_menu(raw,slot)
            for cycle,name in sorted(groups[slot]):
                if cycle:
                    N.put(m,NmiDisable=255);T.Q.P.O.UI.key(m,32)
                    m.budget_selected_name=T.Q.P.O.UI.menu_name(m)[0];R.Probe.I.Hot.normal_nmi(m)
                assert m.budget_selected_name==name,(name,m.budget_selected_name)
                inputs={}
                for value,label in R.INPUTS:
                    a,b=R.Fork.clone(m),R.Fork.clone(m);swap(b,image)
                    pub=[]
                    for n in(a,b):N.put(n,NmiDisable=255);pub.append(T.Q.P.O.UI.key(n,value))
                    assert all(pub[0][k]==pub[1][k]for k in('A','X','Y','P')),(name,label,'Foreground publicAXYP',pub)
                    prior=[a[0x146],b[0x146]]
                    old,new=R.measure(a),R.measure(b);Compare.compare(a,b)
                    assert old['queue']==new['queue']and old['target']==new['target']
                    assert old['mask_enable_worst_with_DMA']==baseline['rows'][name]['inputs'][label]['mask_enable_worst_with_DMA'],(name,label,'Current baseline binding')
                    inputs[label]=dict(target=new['target'],reload=prior,old=old['mask_enable_worst_with_DMA'],new=new['mask_enable_worst_with_DMA'],
                        commands=len(new['commands']),queue=new['queue'],saved=old['mask_enable_worst_with_DMA']-new['mask_enable_worst_with_DMA'])
                rows[name]=dict(slot=slot,cycle=cycle,inputs=inputs);save(rows)
            print('NMI_HEADER_MATRIX',slot,len(rows),max(v['new']for r in rows.values()for v in r['inputs'].values()),flush=True)
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--cases',action='store_true');ap.add_argument('--closure',action='store_true');ap.add_argument('--matrix',action='store_true');a=ap.parse_args()
    raw=R.Probe.I.ROM.read_bytes();parent=R.Layer.compose(raw);p=C.program()
    image=C.compose(parent,grant=True);assert C.inverse(image,grant=True)==parent and C.compose(image,grant=True)==image
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    key='menu_NMI_header_closure_1215'if a.closure else'menu_NMI_header_all101_1215'if a.matrix else'menu_NMI_header_actual_cases_1215'if a.cases else'menu_NMI_header_decoder_1215'
    q=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),rows={})
    if a.matrix and key in outer:
        previous=outer[key]
        if previous.get('source_SHA256')!=q['source_SHA256']:
            outer['menu_NMI_header_matrix_stale_low_fixture_1215']=dict(
                invalid_fixture=True,reason='First matrix swap refreshed bundle dynamic C116 but omitted cached fixed126 low window; only SEC removal ran. No candidate regression/admission claim.',
                source_SHA256=previous.get('source_SHA256'),candidate_SHA256=previous.get('candidate_SHA256'),cases=sum(len(v['inputs'])for v in previous.get('rows',{}).values()))
    outer[key]=q
    def save(rows):q['rows']=rows;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save({})
    if a.closure:q['rows']=closure(parent,image)
    elif a.matrix:q['rows']=matrix(parent,image,outer['all101_menu_NMI_budget_1214'],save)
    elif a.cases:q['rows']=cases(parent,image,save)
    else:q['rows']=generic(parent,image)
    q['passed']=True;save(q['rows']);print('NMI_HEADER_PASS',key,H(image),flush=True)

if __name__=='__main__':main()
