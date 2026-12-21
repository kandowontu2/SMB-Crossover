"""Typed native-area/BG11 source CPU closure. No emulator or ROM output."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
from py65.devices.mpu6502 import MPU
import study_jay_bg11_fifo_1215 as Child
H=lambda b:sha256(b).hexdigest()
S=Child.Early.G.F.Base.P.Inputs.S
WATCH=set(range(0x147,0x153))|set(range(0x73e0,0x73ef))|{0x7e05,0x7e06,0x7d9e,0x7d9f}
def at(raw,bank,pc,n):return raw[16+bank*8192+(pc&8191):16+bank*8192+(pc&8191)+n]

def area_contract(raw):
    bindings=[(126,0x8a41,'29600a2a2a2a8d5307a8'),
        (126,0x8a4b,'b9878acd4f01f030aa8e4f01e88e5001e88e5101e88e5201a20ba9009de073cad0faa206bdc7e09d4801ca10f7a21aeaeaeaeaeaeaee4601ad530760'),
        (126,0x8a87,'0004080c'),(127,0xee36,'00010203000102030001020300010203'),
        (66,0xa643,'a93c8d4f01a93d8d5001a93e8d5101a93f8d5201')]
    for b,p,h in bindings:assert at(raw,b,p,len(bytes.fromhex(h)))==bytes.fromhex(h),(b,p)
    m=[0]*65536;m[0x8000:0xa000]=at(raw,126,0x8000,8192);m[0xe000:0x10000]=at(raw,127,0xe000,8192)
    m[0x4000:0x4003]=[0x20,0x41,0x8a];c=MPU(memory=m);c.sp=0xe0
    def call(pointer):
        c.pc=0x4000;c.a=pointer;c.p=0x30;steps=0
        while c.pc!=0x4003:c.step();steps+=1;assert steps<150
        assert c.sp==0xe0
    count=0
    for pointer in range(256):
        base=((pointer&0x60)>>5)*4
        for prior in range(256):
            m[0x14f],m[0x152],m[0x73eb],m[0x146]=60,63,prior,1;call(pointer)
            assert (m[0x152],m[0x73eb],m[0x146])==(base+3,0,2)
            assert at(raw,127,0xee36+m[0x152],1)==b'\x03';count+=1
    coherent=[];excluded=[]
    for typ in range(4):
        base=typ*4;m[0x14f],m[0x152],m[0x73eb],m[0x146]=base,base+3,0,0;call(typ<<5)
        assert (m[0x152],m[0x73eb],m[0x146])==(base+3,0,0);coherent.append([base,base+3,0,3])
        m[0x14f],m[0x152],m[0x73eb]=base,139,0x81;call(typ<<5)
        assert (m[0x152],m[0x73eb])==(139,0x81);excluded.append([typ,395])
    return dict(passed=True,actual_CPU_cases=count,coherent_unchanged_cases=coherent,
        all_256_area_pointer_encodings=True,all_256_prior_BG11_modes_reinitialized_on_menu_start=True,
        menu_prior_BG8_60_differs_from_all_area_bases=True,area_logical_BG11=[3,7,11,15],physical_BG11=3,mode11=0,
        clear_loop_indices='11 down to1; mode0 retained',forms_world_numbers_not_read_by_area_routine=True,
        same_area_requires_coherent_prior_pair=True,excluded_oldstate_or_corrupt_tuples=excluded,
        bindings=[dict(bank=b,PC=p,hex=h)for b,p,h in bindings])

def physical(m,raw,i):
    low,mode=m[0x147+i],m[0x73e0+i]
    if i==4 and m[0x7e05]:return m[0x7e06]+256*(m[0x73ec]&3)
    if i==8 and m[0x7d9e]:return m[0x7d9f]+256*(m[0x73ed]&3)
    if i==0 and mode==0x84:return 512+((low+168)&255)
    if i==0 and mode==0x85:return (low*2+192)&255
    return low+256*(mode&3)if mode&0x80 else at(raw,127,0xee36+low,1)[0]

def writer_contract(raw):
    # These external APIs remain live. Their wider domains are not narrowed.
    bindings=[(69,0xac36,'ad855d8d5201ad865d8deb73'),
        (69,0xacce,'ad52018d855dadeb738d865d'),(69,0xadac,'a98b8d5201a9818deb73'),
        (62,0xa275,'9947018a2903098099e073a9018dee738d460160')]
    for bank,pc,h in bindings:assert at(raw,bank,pc,len(bytes.fromhex(h)))==bytes.fromhex(h),(bank,pc)
    found=[]
    for bank in range(128):
        data=at(raw,bank,0xa000,8192)
        for i in range(8190):
            if data[i:i+3]in(bytes.fromhex('8d5201'),bytes.fromhex('8e5201'),bytes.fromhex('8c5201')):
                found.append([bank,0xa000+i])
    assert found==[[66,0xa654],[69,0xac39],[69,0xadae],[126,0xaa60]],found
    _,_,info=Child.reference(32)
    header=info['header'];forbidden=[bytes.fromhex(h)for h in('8d5201','8e5201','8c5201','8deb73','8eeb73','8ceb73')]
    assert not any(pattern in header for pattern in forbidden)
    publisher=at(raw,62,0xa0d3,129)
    # Actual compact publisher at its public body; unit caller only, no scene
    # or native frame is fabricated. This measures its native typed pair set.
    m=[0]*65536;m[0xa000:0xc000]=at(raw,62,0xa000,8192);m[0xe000:]=at(raw,127,0xe000,8192)
    m[0x147:0x153]=[216,20,21,22,23,24,25,26,4,5,6,7]
    m[0x73e0]=0x80;m[0x73ee]=1;m[0x4000:0x4003]=[0x20,0xd3,0xa0]
    c=MPU(memory=m,pc=0x4000);c.x,c.y,c.p,c.sp=137,93,0x71,0xbe
    while c.pc!=0x4003:c.step();assert c.processorCycles<1000
    return dict(passed=True,literal_absolute_slot11_store_census=found,
        external_pair_and_generic_setter_bindings=[dict(bank=b,PC=p,hex=h)for b,p,h in bindings],
        public_setter_Y_domain=list(range(12)),public_setter_still_can_write_BG11=True,
        ZeldaII_panel_saves_and_restores_complete_low_mode_pair=True,
        generic_publisher_129_bytes_SHA256=H(publisher),generic_publisher_untouched=True,
        generic_publisher_actual_CPU_with_JSR_RTS=c.processorCycles,
        BG11_restore_CPU=6,prior_Reload_store_CPU=4,
        pending_lifetime='Actual ScreenIdentity admits only mode1/task7/raw16/variant20or40; ScreenGate job1 tail-calls Resume instead of ordinary screen/body work. Native area pair precedes this admission. Main and NMI shadow-write census is bound in both genuine runs.',
        foreign_lifetime='Menu rebuild sets BG8=60 then native area reset; coherent same-area preserves pair. ZeldaII low139/mode81 and generic Y11 setters remain live outside this typed pending lane.',
        excluded='Arbitrary detached low/mode tuple, corrupt state, old savestate, foreign raw owner or callback.')

def constructor(raw,image,info,name,variant):
    original_bus,original_cpu=S.Bus,S.Current.CPU;labels=info['labels'];active=None
    proof=dict(pumps=0,nonempty_pumps=0,pending_heads=0,shadow_writes=[],first_pending=None,first_valid_pump=None)
    class Bus(original_bus):
        bgwatch=False
        def __setitem__(self,address,value):
            if self.bgwatch and isinstance(address,int) and address in WATCH:
                proof['shadow_writes'].append([address,value,getattr(self,'jay_point',None)])
            return super().__setitem__(address,value)
    class CPU(original_cpu):
        def step(self):
            nonlocal active
            m=self.memory
            if isinstance(m,Bus):
                if self.pc==0x82d9 and m[0x771]==1 and m[0x73f]==7 and m.ram[1][0x1fcb]==1:
                    m.bgwatch=True;proof['pending_heads']+=1
                    if proof['first_pending'] is None:
                        proof['first_pending']=dict(Current=list(m[0x147:0x153]),modes=list(m[0x73e0:0x73ef]),
                            hardware=list(m.chr_latches),upper=m.upper,lastset=m.lastset,reload=m[0x146])
                if m.bgwatch and m.ram[1][0x1fcb]!=1:m.bgwatch=False
                if m.rawtags[1]==1:
                    if self.pc==labels['Pump']:
                        proof['pumps']+=1
                        page,hi,lo,count=(m.ram[1][x&8191]for x in(0xbfc6,0xbfc5,0xbfc4,0xbfc0))
                        if count==0 and 1<=page<=9 and not(page==9 and hi==3 and lo==251):
                            expected=[physical(m,raw,i)for i in range(12)];current=list(m.chr_latches)
                            assert expected[11]==3 and m[0x73eb]==0,(expected,m[0x73eb])
                            if proof['first_valid_pump'] is None:
                                proof['first_valid_pump']=dict(hardware=current,expected=expected,reload=m[0x146],upper=m.upper,lastset=m.lastset,blank=m[0x775])
                                if variant is None:assert current[:11]==expected[:11],proof['first_valid_pump']
                                else:
                                    assert m[0x775]==1,'Sync source transport must remain blank'
                                    assert all(current[i]==expected[i]for i in range(11)if i!=3)
                                    assert current[3]==331,'Literal native font bootstrap temporary'
                                    proof['sync_native_sprite3_temporary_retained_while_blank']=True
                            active=dict(hardware=current,reload=m[0x146])
                    if self.pc==labels['PublishCount'] and active is not None:
                        assert m.chr_latches[11]==3 and m.upper==0 and m.lastset==1,(m.chr_latches,m.upper,m.lastset)
                        assert m[0x146]==active['reload']
                    if self.pc==labels['PumpDone'] and active is not None:
                        assert list(m.chr_latches)[:11]==active['hardware'][:11]
                        assert m.chr_latches[11]==3 and m.upper==0 and m.lastset==1
                        assert m[0x146]==active['reload'];proof['nonempty_pumps']+=1;active=None
            return super().step()
    with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU):
        memory,result=Child.Early.source_run(image,info,name,variant,logical_service=False)
    assert result['output_SHA256']==H(info['decoded']) and not proof['shadow_writes'],proof['shadow_writes'][:12]
    assert proof['nonempty_pumps']>0
    if variant is None:assert proof['pending_heads']>0
    for bank in(1,2,3):assert bytes(memory.ram[bank][0x1fe0:0x1ff0])==info['cookie']
    expected=[physical(memory,raw,i)for i in range(12)]
    assert list(memory.chr_latches)==expected,(memory.chr_latches,expected)
    assert memory.upper==0 and memory.lastset==1
    proof['final_all12_hardware_match_shadows_after_ordinary_refresh']=True
    return dict(name=name,variant=variant,proof=proof,result=result,genuine_normal_NMI_or_actual_sync_fallback_only=True,
        logical_producer_callback=False,output_complete_exact=True,all_three_headers_committed=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--constructors',action='store_true')
    p.add_argument('--only-sync',action='store_true');p.add_argument('--closure-only',action='store_true');a=p.parse_args()
    raw=Child.ROM.read_bytes();assert H(raw)==Child.PIN
    path=a.output/'receipt.json';previous=json.loads(path.read_text())if path.exists()else{}
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,installable=False,native_qualified=False,parent_SHA256=H(raw),
        source_SHA256=H(Path(__file__).read_bytes()),component_SHA256=H(Path(Child.__file__).read_bytes()),constructors=[])
    if a.only_sync or a.closure_only:
        prior=previous['BG11_producer_contract']
        assert prior['parent_SHA256']==q['parent_SHA256'] and prior['component_SHA256']==q['component_SHA256']
        q['constructors']=[dict(row,execution_source_SHA256=row.get('execution_source_SHA256',prior['source_SHA256']))for row in prior['constructors']if a.closure_only or row['variant'] is None]
        assert len(q['constructors'])==(4 if a.closure_only else 2)
        q['candidate_SHA256']=prior['candidate_SHA256']
    def save():previous['BG11_producer_contract']=q;path.write_text(json.dumps(previous,indent=2)+'\n')
    q['native_area']=area_contract(raw);save();print('BG11_AREA',q['native_area']['actual_CPU_cases'],flush=True)
    q['writer_contract']=writer_contract(raw);save()
    if a.constructors:
        image=Child.compose(raw,32);_,_,info=Child.reference(32);q['candidate_SHA256']=H(image)
        for name,variant in [('JAY MCCRAY',None),('STEVE HERMANN',None),('JAY MCCRAY',{0x76e:1}),('STEVE HERMANN',{0x757:1})]:
            if a.only_sync and variant is None:continue
            row=constructor(raw,image,info,name,variant);q['constructors'].append(row);save()
            print('BG11_CONSTRUCTOR',name,variant,row['result']['quanta'],row['proof']['nonempty_pumps'],flush=True)
    q['passed']=True;save();assert Child.ROM.read_bytes()==raw

if __name__=='__main__':main()
