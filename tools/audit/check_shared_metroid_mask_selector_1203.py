"""Finite leaf semantics for the exact4163 Rogue mask-selector candidate.

All256 masks/status bytes, plus every genuine immutable descriptor row.
This proves complete final memory/AXYP/SP and literal ordered descriptor and
pointer effects. Removed private mask RMW writes are explicit; interrupt and
whole-caller reader closure remain separate gates, not a broad trace mask.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ctypes
import json
import os

import compose_shared_metroid_mask_selector_1203 as C
import study_shared_metroid_mask_inputs_1203 as Inputs

T=Inputs.T
ROOT=C.ROOT
OUT=Inputs.OUT
H=lambda b:sha256(b).hexdigest()
XS=(137,142,167,172,147,152,157,162,182,177)
STOP=(0x5b00,224)


class Bus(list):
    def __init__(self,raw):
        super().__init__((37*i+113)&255 for i in range(65536))
        self.rawtags=[0xfe,0xbe,0xe1,0xff]
        at=C.off(C.BANK,0xc000)
        list.__setitem__(self,slice(0xc000,0xe000),raw[at:at+8192])
        self.writes=[];self.reads=[];self.fetch=None
    def __getitem__(self,at):
        v=super().__getitem__(at)
        if isinstance(at,int)and self.fetch is not None and not self.fetch[0]<=at<self.fetch[1]:
            self.reads.append((at,v))
        return v
    def __setitem__(self,at,value):
        if isinstance(at,int):self.writes.append((at,value&255))
        return super().__setitem__(at,value)


class CPU(T.Strict.Strict):
    def step(self):
        m=self.memory;op=list.__getitem__(m,self.pc)
        assert op and op not in T.Strict.KIL and self.disassemble[op][0]!='???'
        m.fetch=self.pc,self.pc+T.SIZES[self.disassemble[op][1]]
        try:return super().step()
        finally:m.fetch=None


def run(c):
    for _ in range(300):
        if(c.pc,c.sp)==STOP:return
        c.step()
    raise AssertionError(('Finite selector bound',T.regs(c)))


def state_writes(mask):
    result=[mask]
    for _ in range(8):
        carry=mask&128;mask=mask<<1&255;result.append(mask)
        if carry:break
    return result


def finite(raw,image):
    assert H(raw)==C.PARENT and C.compose(raw)==image
    pair=[CPU(memory=Bus(q),pc=C.START)for q in(raw,image)]
    initial=[bytes(m.memory)for m in pair]
    hist=Counter();zero=set();mask_domain=set();status_domain=set();cases=0
    scratch=(C.STATE,C.CHANNEL,*range(0xe0,0xe6),0x1de,0x1df,0x1e0)
    def one(mask,status,x,index):
        nonlocal cases
        for c,base in zip(pair,initial):
            m=c.memory
            for at in scratch:list.__setitem__(m,at,base[at])
            c.pc,c.sp,c.a,c.x,c.y,c.p=C.START,224,mask,x,index&255,status
            c.processorCycles=0;c.stPushWord(0x5aff)
            m.writes.clear();m.reads.clear();run(c)
        a,z=pair
        assert T.regs(a)==T.regs(z),('AXYP/SP',mask,status,x,T.regs(a),T.regs(z))
        touched={at for c in pair for at,_ in c.memory.writes}
        assert touched<=set(scratch),(mask,status,x,'Unexpected store',touched-set(scratch))
        assert all(list.__getitem__(a.memory,at)==list.__getitem__(z.memory,at)for at in touched)
        aw=[v for at,v in a.memory.writes if at==C.STATE]
        zw=[v for at,v in z.memory.writes if at==C.STATE]
        assert aw==state_writes(mask)+[mask] and zw==[mask],(mask,aw,zw)
        assert [(at,v)for at,v in a.memory.writes if at!=C.STATE]==[(at,v)for at,v in z.memory.writes if at!=C.STATE]
        assert [(at,v)for at,v in a.memory.reads if at!=C.STATE]==[(at,v)for at,v in z.memory.reads if at!=C.STATE],('Ordered non-mask reads',mask,status,x)
        delta=a.processorCycles-z.processorCycles
        hist[delta]+=1
        if mask==0:zero.add((a.processorCycles,z.processorCycles))
        assert a.a==mask and a.x==x and a.y==(16 if mask==0 else 2*(8-mask.bit_length())+1)
        expected_p=(status&~0x83)|1|(0x80 if mask&128 else 0)|(2 if mask==0 else 0)
        assert a.p==expected_p,(mask,status,a.p,expected_p)
        mask_domain.add(mask);status_domain.add(status);cases+=1
    for mask in range(256):
        for status in range(256):one(mask,status,XS[status%10],status)
    for x in XS:
        for mask in range(256):one(mask,0x31,x,mask)
    assert mask_domain==status_domain==set(range(256)) and cases==68096
    # Every writable address was tracked. Equal initial bytes outside the
    # declared executable span plus exact touched endpoints prove full memory.
    at=C.START
    assert initial[0][:at]==initial[1][:at]and initial[0][C.END:]==initial[1][C.END:]
    return dict(passed=True,cases=cases,all256_masks=True,all256_inputP=True,
        all10_genuine_descriptor_offsets=list(XS),complete_final_memory_AXYP_SP=True,
        all_retired_and_live_stack_bytes_exact=True,ordered_non_mask_reads_and_writes_exact=True,
        removed_writes='Only initial mask store remains; old1..8 privateASL stores and finalsame-maskSTA are removed. Separate ISR/consumer proof required.',
        zero_cycles_without_caller_JSR=sorted(zero),cycle_saving_histogram=dict(sorted(hist.items())),
        minimum_saving=min(hist),maximum_saving=max(hist),input_Y_independent=True,
        arbitrary_uninitialized_descriptor_pointers_not_claimed=True)


def main():
    raw=C.Parent.Begin.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);result=json.loads(OUT.read_text())
    assert not result['passed']and result['parent_SHA256']==C.PARENT
    # Do not mutate historical stages or substitute their producer bindings.
    assert 'finite'not in result['stages']
    result['stages']['finite']=finite(raw,image)
    result['construction']=C.describe(raw)
    new=Inputs.bindings()
    for key,value in result['bindings'].items():assert new.get(key,value)==value,(key,'Historical binding changed')
    result['bindings'].update(new)
    for p in(Path(__file__),Path(C.__file__)):
        result['bindings'][p.resolve().relative_to(ROOT).as_posix()]=H(p.read_bytes())
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(stage='finite',result=result['stages']['finite'],candidate_SHA256=H(image),receipt_SHA256=H(OUT.read_bytes()))),flush=True)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    main()
