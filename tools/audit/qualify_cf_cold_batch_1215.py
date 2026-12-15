"""Raw-leaf and full-kernel proofs for the private CF476B history batch.

Memory fixtures and one aggregate only. No emulator, codec rewrite,
production composer, ROM or extra resource allocation.
"""
from pathlib import Path
from collections import Counter
import argparse,json

import study_cf_cold_batch_1215 as Change

Base,Stream,T,N,W=Change.Base,Change.Stream,Change.T,Change.N,Change.W
H=Change.H


def infos(raw):
    old_labels,_,_=Change.baseline(raw);image,new_labels,meta=Change.program(raw,True)
    assert meta['candidate_code_bytes']==476 and image is not None
    values=[]
    for code,labels,size in((raw,old_labels,440),(image,new_labels,476)):
        archive=code[Base.AT:Base.AT+15360]
        values.append(dict(prefix=archive[:512],archive=archive,labels=labels,kernel_bytes=size))
    return values,image,meta


class LeafMemory:
    def __init__(self,data):self.data=bytearray(data);self.events=[];self.active=False
    def __getitem__(self,at):
        value=self.data[at]
        if self.active and isinstance(at,int)and 0xc000<=at<0xe000:self.events.append(('read',at,value))
        return value
    def __setitem__(self,at,value):
        self.data[at]=value
        if self.active and isinstance(at,int)and 0xc000<=at<0xe000:self.events.append(('write',at,value))


def leaf(info,count,mode,flags,low,distance,fault=None):
    data=bytearray((i*37+(i>>5)*13+7)&255 for i in range(65536))
    data[0xa000:0xa200]=info['prefix'];dst=0xd100+low;src=dst-distance;n=count or 256
    assert 0xc000<=src<dst and dst+n<=0xe000
    expected=bytearray(data)
    for i in range(n):expected[dst+i]=expected[src+i]
    if mode:
        data[dst:dst+n]=expected[dst:dst+n]
        if fault is not None:data[dst+fault]^=1
    data[0x80:0x8a]=bytes((0x23,0x05,0xa5,dst&255,dst>>8,0x47,0x0d,src&255,src>>8,0x69))
    data[Stream.MODE]=mode
    m=LeafMemory(data);c=Stream.Z.Base.NesMPU(memory=m,pc=info['labels']['PutByte'])
    c.a,c.x,c.y,c.p,c.sp=0x53,0,count,flags,0xe0
    c.stPushWord(0x5aff);c.stPushWord(0x5bff);m.active=True;minimum=c.sp
    for steps in range(30000):
        if c.pc in(0x5b00,0x5c00):break
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('History leaf bound',count,mode,flags,low,distance,fault,hex(c.pc)))
    m.active=False;failed=fault is not None
    assert(c.pc,c.sp)==((0x5b00,0xe0)if failed else(0x5c00,0xde))
    progress=fault if failed else n
    assert(m.data[0x83]|m.data[0x84]<<8)==dst+progress
    assert(m.data[0x87]|m.data[0x88]<<8)==src+progress+(1 if failed else 0)
    if failed:assert c.y==((count-progress)&255)and c.x==254 and not c.p&1
    else:assert c.a==expected[dst+n-1]and c.x==254 and c.y==0
    assert m.data[0x89]==0x69
    normalized=bytearray(m.data);normalized[0xa000:0xa1e0]=bytes(480)
    normalized[0x100:0x101+c.sp]=bytes(c.sp+1)
    return (c.a,c.x,c.y,c.p,c.sp,c.pc,bytes(normalized),tuple(m.events)),dict(cycles=c.processorCycles,minimum_SP=minimum)


def leaves(values,save):
    cases=0;minimum=255;counts=Counter();savings=0
    def pair(count,mode,flags,low,distance,fault=None,kind='counts'):
        nonlocal cases,minimum,savings
        left,right=[leaf(info,count,mode,flags,low,distance,fault)for info in values]
        assert left[0]==right[0],('Raw PutByte return/memory/events',count,mode,flags,low,distance,fault,
            [(i,str(a)[:100],str(b)[:100])for i,(a,b)in enumerate(zip(left[0],right[0]))if a!=b])
        cases+=1;counts[kind]+=1;minimum=min(minimum,left[1]['minimum_SP'],right[1]['minimum_SP']);savings+=left[1]['cycles']-right[1]['cycles']
    for count in range(256):
        for mode in(0,128):
            for low,distance in((0,1),(1,2),(127,3),(240,7),(255,17),(0,255),(255,256),(127,4095)):
                pair(count,mode,(count*29+low)&255,low,distance)
    save(dict(passed=False,cases=cases,stage='all256counts_complete'))
    for flags in range(256):
        for count in(0,1,3,255):
            for mode in(0,128):pair(count,mode,flags,255,1,kind='raw_flags')
    save(dict(passed=False,cases=cases,stage='all256flags_complete'))
    for count in(0,1,2,3,4,7,16,127,128,255):
        n=count or 256
        for fault in sorted({0,n//2,n-1}):
            for low,distance in((0,1),(255,2),(127,255),(240,4095)):
                for flags in(0,0xff,0x31,0x64):pair(count,128,flags,low,distance,fault,kind='partial_failures')
    return dict(passed=True,cases=cases,case_counts=dict(counts),minimum_SP=minimum,
        aggregate_leaf_saved_cycles=savings,all_count_bytes_including0_as256=True,all256_raw_P_values=True,
        overlap_distances=[1,2,3,7,17,255,256,4095],source_destination_page_crossings=True,
        exact='Raw AXYP/SP/PC, live stack, every ZP/private cursor, unchanged89, ordered source/destination reads and stores; mismatch catches up Dst by passedY andSrc byY+1 before identical twoPLA/CLC unwind.',
        scope='Typed history PutByte inputs/counts and readback faults. Literal loops unchanged except label relocation; whole-kernel tests separately bind actual source/wrap behavior.')


def kernel(info,fault,status):
    m=Stream.KernelMemory(info,fault,status)
    class Sink:
        def append(self,value):pass
    m.writes=Sink();zp=bytes((i*29+17)&255 for i in range(10));m.data[0x80:0x8a]=zp
    c=Stream.Z.Base.NesMPU(memory=m,pc=Stream.ORIGIN);c.a,c.x,c.y,c.p,c.sp=83,71,109,0x31,224;c.stPushWord(0x5aff)
    memory=[0]*65536;memory[0xa000:0xa200]=info['prefix']
    from py65.disassembler import Disassembler
    d=Disassembler(Stream.Z.Base.NesMPU(memory=memory));pc=info['labels']['PutByte'];compare={}
    while pc<0xa000+info['kernel_bytes']:
        size,text=d.instruction_at(pc)
        if text in('CMP ($85,X)','CMP ($83),Y'):compare[pc]=text
        pc+=size
    compared=[];minimum=c.sp;getbyte_X=set()
    for steps in range(16000000):
        if(c.pc,c.sp)==(0x5b00,224):break
        if c.pc==info['labels']['GetByte']:getbyte_X.add(c.x)
        if c.pc in compare:
            target=m.data[0x83]|m.data[0x84]<<8
            if compare[c.pc]=='CMP ($83),Y':target+=c.y
            compared.append((m.cbank,target&8191))
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Full kernel bound',fault,status))
    assert bytes(m.data[0x80:0x8a])==zp and m.cbank==m[0x7da1]==0xce and c.sp==224
    assert bytes(m.ram[2][:480])==info['prefix'][:480]
    assert getbyte_X<={254,255},('Source-only GetByte typedX',getbyte_X)
    physical=list(map(bytes,m.ram));physical[2]=bytes(480)+physical[2][480:]
    data=bytearray(m.data);data[0x100:0x101+224]=bytes(225)
    state=(bytes(data),tuple(physical),m.high,m.low,m.address,m.latch,m.buffer,m.cbank,
        tuple(m.output_writes),tuple(compared),tuple(m.maps))
    row=dict(fault=fault,PPU_status=status,accepted=bool(c.p&1),AXYP_SP=T.regs(c),cycles=c.processorCycles,
        minimum_SP=minimum,PPUDATA_reads=m.ppu_reads,stores=len(m.output_writes),compares=len(compared),maps=m.maps,
        actual_GetByte_X=sorted(getbyte_X))
    return state,row


def kernels(values,save):
    cases=[(None,s)for s in(0,64,128,192)]+[(f,64)for f in((1,0),(1,1023),(1,8191),(2,1280),(2,4096),(2,8160),(2,8191),(3,0),(3,8191))]
    rows=[]
    for fault,status in cases:
        a,b=[kernel(v,fault,status)for v in values]
        assert a[0]==b[0],('Whole kernel state/source/write/compare order',fault,status,[i for i,(x,y)in enumerate(zip(a[0],b[0]))if x!=y])
        assert all(a[1][k]==b[1][k]for k in('accepted','AXYP_SP','PPUDATA_reads','stores','compares','maps'))
        assert bool(a[1]['accepted'])==(fault is None)
        rows.append(dict(parent=a[1],candidate=b[1],saved_cycles=a[1]['cycles']-b[1]['cycles']))
        save(dict(passed=False,rows=rows));print('CF_BATCH_KERNEL',fault,status,rows[-1]['saved_cycles'],flush=True)
    return dict(passed=True,rows=rows,persistent_readback_faults=9,PPU_status_values=[0,64,128,192],
        full8WRAM_ZP_maps_PPU_buffers_hardware_and_partial_failure_states_exact=True,
        all23296_stores_and_independent_readbacks_retained=True,retired_GetByte_history_unreached=True)


def run(output,stage):
    raw=T.ROM.read_bytes();assert H(raw)==Change.PIN
    values,image,meta=infos(raw);path=output/'receipt.json';outer=json.loads(path.read_bytes())
    key='CF_cold_batch_qualification_1215';q=outer.get(key,{})
    if q.get('candidate_SHA256')!=H(image):q={}
    q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),prototype_source_SHA256=H(Path(Change.__file__).read_bytes()),
        source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
    outer[key]=q
    def save(row):q[stage]=row;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save(dict(passed=False));save(leaves(values,save)if stage=='leaf'else kernels(values,save))
    assert T.ROM.read_bytes()==raw
    print('CF_BATCH_QUALIFIED_STAGE',stage,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',required=True,choices=('leaf','kernel'));a=ap.parse_args();run(a.output,a.stage)
