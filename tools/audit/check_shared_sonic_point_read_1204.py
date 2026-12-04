"""Finite full-memory PointRead public/fast-entry source qualification.

Every fixture is an explicit detached leaf ABI, not gameplay. Genuine Main,
source-reader/admission and asynchronous vector gates remain independent.
One compact receipt, no image/case files, emulator or runtime writer.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from verify_native_relocation import NesMPU
import compose_shared_sonic_point_read_1204 as C

ROOT=C.ROOT
OUT=ROOT/'build/shared-sonic-host-study-1204/receipt.json'
H=lambda data:sha256(data).hexdigest()
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
KIL=frozenset((2,0x12,0x22,0x32,0x42,0x52,0x62,0x72,0x92,0xb2,0xd2,0xf2))
F=C.program()['old']['fields'];G=C.Point.HOST
TEMPLATE=bytes((37*i+113)&255 for i in range(65536))

class Bus(bytearray):
    def __init__(self,data):
        super().__init__(data);self.fetch=None;self.active=False;self.reads=[];self.writes=[]
    def __getitem__(self,key):
        value=super().__getitem__(key)
        if self.active and self.fetch and isinstance(key,int)and not self.fetch[0]<=key<self.fetch[1]:
            self.reads.append((key,value))
        return value
    def __setitem__(self,key,value):
        if self.active and isinstance(key,int):self.writes.append((key,value))
        return super().__setitem__(key,value)

class CPU(NesMPU):
    def step(self):
        m=self.memory;op=m[self.pc];mn,mode=self.disassemble[op]
        assert op not in KIL and mn not in('???','BRK'),('Unsupported opcode before execution',self.pc,op)
        m.fetch=self.pc,self.pc+SIZES[mode]
        try:return super().step()
        finally:m.fetch=None

def baseline():
    m=bytearray(TEMPLATE)
    values={'ColumnSets':255,'AreaParserTaskNum':0,'CurrentPageLoc':2,'CurrentColumnPos':8,
        'BlockBufferColumnPos':8,'ScreenLeftPage':1,'ScreenLeftX':128}
    for key,value in values.items():m[G[key]]=value
    for key,value in dict(WorldXLo=32,WorldXHi=2,ScreenYLo=176,ScreenYHi=0).items():m[F[key]]=value
    return m

def execute(memory,code,entry,status,a,x,y):
    m=Bus(memory);m[C.START:C.END]=code
    cpu=CPU(memory=m,pc=entry);cpu.p=status;cpu.a,cpu.x,cpu.y=a,x,y;cpu.sp=224
    cpu.stPushWord(0x5aff);m.active=True
    for _ in range(2500):
        if(cpu.pc,cpu.sp)==(0x5b00,224):break
        cpu.step()
    else:raise AssertionError(('Point leaf bound',entry,cpu.pc,cpu.sp))
    m.active=False
    return cpu,m

def equal(old,new,label,kind):
    a,m=old;z,n=new
    regs=lambda c:(c.a,c.x,c.y,c.p,c.sp,c.pc)
    assert regs(a)==regs(z),(label,kind,'Complete AXYP/SP/PC',regs(a),regs(z))
    left=bytearray(m);right=bytearray(n);right[C.START:C.END]=left[C.START:C.END]
    assert left==right,(label,kind,'Entire memory including all22 context bytes and full stack',
        [(hex(i),v,w)for i,(v,w)in enumerate(zip(left,right))if v!=w][:12])
    assert m[F['WorldXLo']:F['Tile']]==n[F['WorldXLo']:F['Tile']]
    assert all(F['Tile']<=at<F['Tile']+18 for at,value in n.writes),(label,kind,'Undeclared writer',n.writes)
    if kind=='public':
        assert m.writes==n.writes,(label,'Full public ordered output stores')
        old_table=C.program()['old']['symbols']['CommittedCurrentColumn']
        new_table=C.program()['symbols']['CommittedCurrentColumn']
        def semantic(rows,table):
            return [('phase_table',at-table,value)if table<=at<table+8 else(at,value)for at,value in rows]
        assert semantic(m.reads,old_table)==semantic(n.reads,new_table),(label,'Full public ordered field reads')
    return a.processorCycles-z.processorCycles

def finite():
    p=C.program();counts=Counter();hist={'public':Counter(),'fast':Counter()};status_counts=Counter();cases=0
    max_writes={'public':0,'fast':0}
    def one(label,changes=None,status=0x71,a=0xa5,x=0x77,y=0xcc,mutate=None):
        nonlocal cases
        memory=baseline()
        for key,value in(changes or{}).items():memory[(F|G)[key]]=value
        if mutate:mutate(memory)
        old=execute(memory,p['old']['image'],C.START,status,a,x,y)
        for kind,entry in(('public',C.START),('fast',p['fast'])):
            new=execute(memory,p['new'],entry,status,a,x,y)
            saving=equal(old,new,label,kind);hist[kind][saving]+=1
            max_writes[kind]=max(max_writes[kind],len(new[1].writes))
        code=old[1][F['Status']];status_counts[code]+=1;counts[label[0]]+=1;cases+=1
    failure=[{},dict(ScreenYHi=1),dict(ColumnSets=0),dict(AreaParserTaskNum=8),
        dict(BlockBufferColumnPos=9),dict(ScreenLeftPage=2,ScreenLeftX=128),dict(WorldXHi=5)]
    for status in range(256):
        for index,values in enumerate(failure):one(('allP_status',status,index),values,status=status)
    for register in('a','x','y'):
        for value in range(256):
            for index in(0,1,6):one(('independent_AXY',register,value,index),failure[index],**{register:value})
    for name in('ScreenYHi','ScreenYLo','ColumnSets','AreaParserTaskNum','CurrentColumnPos','BlockBufferColumnPos'):
        for value in range(256):one(('all_byte_input',name,value),{name:value})
    for page in range(256):
        for low in(0,15,16,127,128,239,240,255):
            one(('query_page_edge',page,low),dict(WorldXHi=page,WorldXLo=low))
    for page in range(256):
        for low in(0,127,128,240):one(('window_capacity_edge',page,low),dict(ScreenLeftPage=page,ScreenLeftX=low))
    for phase in range(8):
        for page in(0,1,2,15,16,127,128,254,255):
            for column in(0,1,15):
                one(('valid_ring_phase',phase,page,column),dict(AreaParserTaskNum=phase,CurrentPageLoc=page,
                    CurrentColumnPos=column,BlockBufferColumnPos=((page&1)<<4)|column))
    for tile in range(256):
        def mutate(m,tile=tile):
            m[G['BlockBuffer1']+146]=tile;m[G['MTileAttribute']+tile]=(11*tile+7)&255
        one(('all_tiles_attributes',tile),mutate=mutate)
    assert set(status_counts)==set(range(7)),status_counts
    assert min(hist['fast'])<0 and max(hist['fast'])>0
    return dict(passed=True,cases=cases,paired_leaves=2*cases,case_counts=dict(counts),original_status_counts=dict(status_counts),
        cycle_saving_histograms={k:dict(sorted(v.items()))for k,v in hist.items()},
        maximum_fast_failure_extra_cycles=-min(hist['fast']),maximum_output_store_count=max_writes,
        full_public_entry_AXYP_all18outputs_allmemory_allstack_and_ordered_field_reads_stores_exact=True,
        fast_entry_AXYP_all18outputs_allmemory_allstack_exact=True,
        fast_transient_output_store_order_is_separate_consumer_ISR_gate=True,
        semantic_read_oracle='Only the immutable8-byte phase-table addresses relocate; each actual read compares identical table index/value. Every other public data read and all public output stores remain literal.',
        source_scope='Explicit detached leaf ABI, stable native inputs, NES arithmetic/all256 inputP, all statuses0..6, independent A/X/Y, all coordinate bytes and bounded edge combinations. Not gameplay or asynchronous-vector qualification.')

def bindings():
    paths={Path(__file__).resolve()}
    paths.update(Path(m.__file__).resolve()for m in tuple(sys.modules.values())
        if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
        and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts))
    return {str(path):H(path.read_bytes())for path in sorted(paths)}

def main():
    ap=argparse.ArgumentParser();args=ap.parse_args();raw=C.ROM.read_bytes();image,layout=C.construction(raw)
    assert C.inverse(image)==raw and not OUT.exists()
    result=finite()
    data=dict(passed=False,qualification_complete=False,source_CPU_only=True,Mesen=False,ROM_files=0,output_files=1,
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,layout=layout,
        stages={'finite':result},bindings=bindings(),outstanding=['Genuine Main net cost','public/interior/table-reader ingress','Scratch-input and output ISR/consumer closure','Native testing'])
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as stream:json.dump(data,stream,separators=(',',':'));stream.write('\n')
    print('SONIC_POINT_FINITE '+json.dumps(dict(passed=True,cases=result['cases'],
        histograms=result['cycle_saving_histograms'],receipt_SHA256=H(OUT.read_bytes()),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes())),separators=(',',':')),flush=True)

if __name__=='__main__':main()
