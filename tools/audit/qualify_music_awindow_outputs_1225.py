"""Direct32 comparison of frozen A-window music outputs; no interrupts added.

Only the declared output-map writes and 19 additional SPLIT-source reads may
differ. Static mounted bytes are checked before projecting code storage.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json,time,traceback,inspect
import study_music_awindow_outputs_1225 as C
import verify_native_relocation as NES

ROOT=C.ROOT;R,T=C.Parent.R,C.Parent.T
H=lambda b:sha256(b).hexdigest()
J=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
KEY='Music_Awindow_outputs_positive_1225'
LAYOUT_SHA='1b783bc0e9a790366159dba2d30f31573ee6122e6b39fa3fbc7ca9ad4086573a'
CHILD='e6dbcbaef12aa0a87b35cf16bc5252a569558af35a276e0bc75d0e66118e6db4'
ZP=bytes((0x37,0x49,0x63,0x85,0xa7,0xc9,0xeb,0x0d))


class Bus(R.Bus):
    def __init__(self,*args,**kwargs):
        self.observe=False;self.point=None;self.io=[];self.source_reads=[];self.wram_maps=[]
        super().__init__(*args,**kwargs)
    def __getitem__(self,at):
        before=self.ppu_addr if self.observe and at==0x2007 else None
        value=super().__getitem__(at)
        if before is not None:
            self.source_reads.append((self.point,before,value,self.upper,tuple(self.chr_latches)))
        return value
    def __setitem__(self,at,value):
        if self.observe and isinstance(at,int)and 0x2000<=at<0x6000:
            row=dict(point=self.point,address=at,value=value&255)
            if at in(0x5113,0x5115):
                row.update(A_before=self.rawtags[1],low_before=self.low_bank,CurrentBank=self[0x145])
            self.io.append(row)
        return super().__setitem__(at,value)


def bus_contract(raw):
    m=Bus(dict(T.W.Symbols.bundle(),raw=raw));prior=m[0x6123]
    m[0x5113]=0;m[0x5115]=5;m[0xa123]=0xa6
    assert m.rawtags[1]==5 and m[0xa123]==m.ram[5][0x123]==0xa6
    assert m.low_bank==0 and m[0x6123]==prior and not m.blocked
    m[0x5115]=0x8e
    assert m.rawtags[1]==0x8e
    return dict(passed=True,A5_write_read_hits_physical_RAM5=True,low_RAM0_unchanged=True,
        source_bus=R.Bus.__module__,scope='Separate in-memory bus fixture; not a game-state edit.')


def mount_sites(obj):
    z=obj['symbols'];sites={z['PageOne']:'EXT_first',z['PageTwo']:'EXT_second',z['PageMeta']:'metadata'}
    dummy=[r['pc']for r in obj['instructions']if r['op']=='LDA'and r.get('operand')==0x2007
        and z['More']<=r['pc']<z['PageOne']]
    assert len(dummy)==1;sites[dummy[0]]='dummy'
    return sites


def static_mount(m,obj,new,initial_split):
    z=obj['symbols'];actual=bytes(m.ram[4][0x1a2c:0x1bfe]);expected=obj['images']['EXT'].ljust(466,b'\0')
    assert len(actual)==len(expected)==466
    mutable=set(range(z['Lower']-0xda2c,z['Lower']-0xda2c+24))
    mutable.update((z['Index']+1-0xda2c,z['RefillCall']+1-0xda2c,z['RefillCall']+2-0xda2c))
    failures=[(i,a,b)for i,(a,b)in enumerate(zip(actual,expected))if a!=b and i not in mutable]
    assert not failures,('Unexpected EXT static-byte mutation',failures[:20])
    aux=bytes(m.ram[4][0x1767:0x1780]);assert len(aux)==25 and aux[-1]==0
    split=bytes(m.ram[4][0x1943:0x1956])
    if new:assert split==obj['images']['SPLIT'],'All19 SPLIT bytes must match the emitted source'
    else:assert split==initial_split,'Parent does not write the nested SPLIT range'
    callback=m[z['RefillCall']+1]|m[z['RefillCall']+2]<<8
    assert callback in(0xd9e1,z['Refill'])
    for i in(0,2,3):
        at=z[f'ReadSite{i}'];assert bytes(m[at+j]for j in range(3))==b'\x20'+z['Fetch'].to_bytes(2,'little')
    logical=dict(index=m[z['Index']+1],lower=bytes(m[z['Lower']+i]for i in range(24)).hex(),
        meta=aux[:24].hex(),reader='extended'if callback==z['Refill']else'native')
    return logical,dict(passed=True,EXT_bytes=466,static_EXT_bytes=466-len(mutable),
        declared_EXT_mutable_offsets=sorted(mutable),AUX_pad_verified=True,
        SPLIT19_verified_against='emitted child bytes'if new else'initial parent RAM4 bytes')


def execute(raw,obj,target,warm,new,packet):
    z=obj['symbols'];m=Bus(dict(T.W.Symbols.bundle(),raw=raw))
    m[0x5115]=0x8e;m[0x145]=0x8e;m[0x5116]=4;m[0x7da1]=4;m[0x5113]=0
    m[0x779]=0xa8;m[0x77a]=30;m[0x146]=0
    tag=m[z['Tags']+target];m.ram[4][0x1ff0]=tag if warm else 0
    for at,value in enumerate(ZP):m[at]=value
    initial_split=bytes(m.ram[4][0x1943:0x1956]);sites=mount_sites(obj)
    maps=[];minimum=255;heads=set();restore_sites=set()
    output_site=z['OldDecode']+3 if new else z['OldDecode']
    if new:
        restores=[r['pc']for r in obj['instructions']if r['op']=='STA'and r.get('operand')==0x5115
            and z['OldDecode']<r['pc']<0xdbfe]
        assert len(restores)==2 and output_site in restores
        restore_sites=set(restores)-{output_site};assert len(restore_sites)==1
    class CPU(R.CPU):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def step(self):
            nonlocal minimum
            pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1
            m.point=(tag,pc);minimum=min(minimum,self.sp)
            if tag==4 and 0xda2c<=pc<0xdbfe:
                assert not(m.ppuctrl&128)and self.p&4,('Private decode must retain actual NMIoff/I1',target,pc)
                heads.add((pc,self.sp,m.low_bank,m.rawtags[1]))
                if new:assert m.low_bank==0
                if pc==z['Loaded']and new:assert m.rawtags[1]==m[0x145]==0x8e
            return super().step()
    c=CPU(memory=m,pc=z['LoadIfNeeded']);c.a,c.x,c.y,c.p,c.sp=target,0x39,0x67,0x71,0xd7
    c.stPushWord(0x5aff);m.observe=True;m.io=[];m.source_reads=[]
    for steps in range(4000000):
        if(c.pc,c.sp)==(0x5b00,0xd7):break
        assert m[c.pc],('Actual LoadIfNeeded BRK',target,warm,new,m.point,hex(c.pc));c.step()
    else:raise AssertionError(('Actual LoadIfNeeded bound',target,warm,new,hex(c.pc)))
    m.observe=False;assert not m.blocked
    assert bytes(m[i]for i in range(8))==ZP,'All8 borrowed caller zero-page bytes restored'
    loaded=not warm and target!=0
    logical=validation=None
    if loaded:logical,validation=static_mount(m,obj,new,initial_split)
    normalized=[];admitted=[]
    for row in m.io:
        point=tuple(row['point']);at,value=row['address'],row['value']
        if loaded and point==(4,output_site)and at==(0x5115 if new else 0x5113):
            assert value in(5,6)
            if new:assert row['CurrentBank']==value and row['low_before']==0
            else:assert row['A_before']==0x8e
            normalized.append(('output-map',value));admitted.append(dict(row,meaning='matching physical output bank'))
        elif loaded and new and point[0]==4 and point[1]in restore_sites and at==0x5115:
            assert value==row['CurrentBank']==0x8e and row['low_before']==0
            admitted.append(dict(row,meaning='child-only A14 restoration after one decoded bank'))
        else:normalized.append((at,value))
    if loaded:
        outputs=[r for r in admitted if r['meaning']=='matching physical output bank']
        restores=[r for r in admitted if r['meaning'].startswith('child-only')]
        assert outputs and len(restores)==(len(outputs)if new else 0)
    else:assert not admitted
    mount=[];remaining=[]
    for point,address,value,upper,chrstate in m.source_reads:
        if point[0]==0x8e and point[1]in sites:mount.append((sites[point[1]],address,value,upper,chrstate))
        else:remaining.append((address,value,upper,chrstate))
    if loaded:
        count=510 if new else 491
        assert len(mount)==count+1 and mount[0][0]=='dummy'
        assert bytes(r[2]for r in mount[1:])==packet[:count],'Mounted worker source read values equal exact packet'
        assert [r[1]for r in mount]==list(range(0x1e00,0x1e00+count+1)),'Exact continuous source read-address order'
        assert len({(r[3],r[4])for r in mount})==1,'Stable source CHR mapping throughout packet copy'
    else:assert not mount
    hashes=[]
    for bank,source in enumerate(m.ram):
        data=bytearray(source)
        if bank==4 and loaded:
            data[0x1a2c:0x1bfe]=bytes(466);data[0x1767:0x1780]=bytes(25)
            data[0x1943:0x1956]=bytes(19)
        hashes.append(H(data))
    native=T.peek(m,0,0x17b)+T.peek(m,0x1d8,0x8000)
    state=dict(regs=[c.a,c.x,c.y,c.p,c.sp,c.pc],native_SHA256=H(native),all8RAM_SHA256=hashes,
        logical_reader=logical,maps=list(m.rawtags),lowbank=m.low_bank,banks=list(m.banks),
        PPU=[m.ppuctrl,m.ppu_addr,m.toggle,m.buffer],CHR=list(m.chr_latches),upper=m.upper,
        VRAM_SHA256=H(bytes(m.vram)),IO=normalized,remaining_PPU_reads=remaining)
    summary=dict(cycles=c.processorCycles,minimum_SP=minimum,steps=steps,private_head_contexts=len(heads),
        static_mount=validation,declared_mapper_differences=admitted,total_PPU_reads=len(m.source_reads),
        worker_packet_reads=len(mount),remaining_PPU_reads=len(remaining),
        remaining_PPU_read_order_SHA256=H(J(remaining)),normalized_ordered_IO_SHA256=H(J(normalized)),
        state_summary={k:v for k,v in state.items()if k not in('IO','remaining_PPU_reads')})
    return state,summary


def run(output):
    started=time.monotonic();source=Path(__file__);assert H(Path(C.__file__).read_bytes())==LAYOUT_SHA
    model_files={str(Path(inspect.getfile(cls)).resolve())for cls in R.CPU.__mro__ if cls is not object}
    model_files.add(str(Path(NES.__file__).resolve()))
    model_hashes={name:H(Path(name).read_bytes())for name in sorted(model_files)}
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=installed.read_bytes();assert H(raw)==C.PIN
    p=C.program();image=C.compose(raw,p);assert H(image)==CHILD
    doc=ROOT/'docs/qa/music-awindow-layout-1225.json';doc_hash=H(doc.read_bytes())
    path=output/'receipt.json';outer=json.loads(path.read_bytes());frozen={k:H(J(v))for k,v in outer.items()if k!=KEY}
    prior=outer.get(KEY,{})
    history=prior.get('failed_histories',[])
    if prior.get('failure'):history=history+[dict(source_SHA256=prior.get('source_SHA256'),error=prior['failure'],completed_cases=len(prior.get('rows',[])))]
    q=dict(source_only=True,positive_only=True,source_qualified=False,native_qualified=False,installed=False,
        NMI_enabled=False,Mesen=False,ROM_files=0,passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(source.read_bytes()),frozen_layout_SHA256=LAYOUT_SHA,layout_doc_SHA256=doc_hash,
        rows=[],failed_histories=history,frozen_other_key_count=len(frozen),sizes=p['sizes'],CPU_model_files_before=model_hashes)
    def save():
        current=json.loads(path.read_bytes());assert {k:H(J(v))for k,v in current.items()if k!=KEY}==frozen
        current[KEY]=q;temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(current,separators=(',',':'))+'\n');temporary.replace(path)
    try:
        with T.context():
            q['bus_contract']=bus_contract(raw);save()
            _,old_packet,new_packet=p['record']
            for target in range(16):
                for warm in(False,True):
                    a,left=execute(raw,p['before'],target,warm,False,old_packet)
                    b,right=execute(image,p['after'],target,warm,True,new_packet)
                    differences=[key for key in a if a[key]!=b[key]]
                    assert not differences,('A-window direct32 public state',target,warm,differences,
                        {key:[a[key],b[key]]for key in differences if key not in('IO','remaining_PPU_reads')})
                    q['rows'].append(dict(target=target,warm=warm,parent=left,child=right,
                        child_minus_parent_cycles=right['cycles']-left['cycles'],
                        additional_worker_packet_reads=right['worker_packet_reads']-left['worker_packet_reads']))
                    save();print('AWINDOW_DIRECT',target,warm,q['rows'][-1]['child_minus_parent_cycles'],flush=True)
        model_after={name:H(Path(name).read_bytes())for name in sorted(model_files)}
        assert model_after==model_hashes,'Underlying CPU model files changed'
        q.update(passed=True,cases=32,seconds=round(time.monotonic()-started,3),CPU_model_files_after=model_after,CPU_model_files_literal=True,
            public_AXYP_SP_PC_native_live_SMC_stack_all8RAM_maps_PPU_CHR_exact=True,
            all8_borrowed_caller_ZP_exact=True,every_static_EXT_and_SPLIT_byte_verified_before_projection=True,
            logical_Index_Lower_Meta_reader_exact=True,remaining_PPU_read_values_addresses_order_exact=True,
            IO_scope='Only old OldDecode STA5113(5/6) versus child OldDecode STA5115(5/6), and exactly one child A14 restore per decoded bank, are normalized at their verified actual PCs. Every other ordered IO write remains exact.',
            PPU_source_scope='Each mounted worker is validated against its exact emitted packet and continuous 1E00-up read addresses. Child adds exactly19 SPLIT data reads on cold nonzero targets. Every remaining PPU read address/value/CHR upper/latches is compared exactly.',
            pending='Direct32 component calls only. No actual Start/frame, arbitrary-input/fault/interrupt/native qualification, NMI enabling, production composition or installation claim.')
        save()
    except BaseException as error:
        q.update(failure=repr(error)[:6000],traceback=traceback.format_exc()[-8000:],seconds=round(time.monotonic()-started,3),
            CPU_model_files_after={name:H(Path(name).read_bytes())for name in sorted(model_files)})
        q['CPU_model_files_literal']=q['CPU_model_files_after']==model_hashes;save();raise
    assert H(source.read_bytes())==q['source_SHA256']and H(Path(C.__file__).read_bytes())==LAYOUT_SHA
    assert H(doc.read_bytes())==doc_hash and installed.read_bytes()==raw
    print('AWINDOW_DIRECT_COMPLETE',CHILD,q['seconds'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);run(parser.parse_args().output)
