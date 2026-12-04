"""Compact staged source proof for FF's empty-contact prototype.

One aggregate, private in-memory fixtures, no ROM/emulator writer. The
primary aggregate stays unqualified until actual continuation/ISR gates pass.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path

from py65.devices.mpu6502 import MPU
import compose_shared_ff_empty_contact_1204 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT=C.ROOT;OUT=ROOT/'build/shared-ff-empty-contact-source-1204/receipt.json'
H=lambda b:sha256(b).hexdigest()
READS={'LDA','LDX','LDY','ADC','SBC','AND','ORA','EOR','CMP','CPX','CPY','BIT','ASL','LSR','ROL','ROR','INC','DEC'}


def ownership(raw):
    assert H(raw)==C.PARENT
    k=C.kernel(raw);assert H(k)==C.KERNEL_SHA
    near=[];words=[];relative=[];readers=[];far=[]
    for i in range(8191):
        if i<8190:
            v=int.from_bytes(k[i+1:i+3],'little');mn,mode=MPU.disassemble[k[i]]
            if k[i]in(0x20,0x4c,0x6c)and 0xb700<=v<0xb7ac and not 0x1700<=i<0x17ac:near.append((0xa000+i,k[i],v))
            if mn in READS and mode in('abs','abx','aby','ind'):
                overlap=(0xb700<=v<0xb7ac)if mode=='abs'else max(v,0xb700)<min(v+256,0xb7ac)
                if overlap:readers.append((0xa000+i,mn,mode,v))
        if not 0x1700<=i<0x17ac and 0xb700<=int.from_bytes(k[i:i+2],'little')<0xb7ac:words.append((0xa000+i,int.from_bytes(k[i:i+2],'little')))
        if k[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            dst=0xa000+i+2+int.from_bytes(k[i+1:i+2],'little',signed=True)
            if 0xb700<=dst<0xb7ac and not 0x1700<=i<0x17ac:relative.append((0xa000+i,dst))
    assert near==[(0xb85e,0x20,0xb700)]and words==[(0xb85f,0xb700)]and not relative and not readers
    for bank in range(128):
        page=raw[16+8192*bank:16+8192*(bank+1)]
        for i in range(8174):
            if page[i]==page[i+5]==page[i+10]==0xa9 and page[i+2:i+5]==bytes.fromhex('8d6c01')and page[i+7:i+10]==bytes.fromhex('8d6d01')and page[i+11]==3:
                target=page[i+1]|page[i+6]<<8
                if 0xb700<=target<0xb7ac:far.append((bank,0xa000+i,target))
    assert not far
    public=raw[16+79*8192:16+80*8192];pub=[]
    for row in range(144):
        index=public[0x1975+row];tag=public[0x1a33+index]
        pc=public[0x18e5+row]|public[0x1a05+index]<<8
        if tag==3 and 0xb700<=pc<0xb7ac:pub.append((row,pc))
    rda=[]
    for kind,n,bo,ho in T.Residency.RDA_TABLES:
        for i in range(n):
            if raw[bo+i]==3 and raw[ho+i]==0xb7:rda.append((kind,i))
    assert not pub and not rda
    assert k[0x17ac:0x17ae]==bytes.fromhex('1860')
    assert k[0x18a0:0x18bd]==bytes.fromhex('2030b0a205a9ff205db8a900205db8a90c205db8a918205db8ca10e960')
    source=ROOT/'tools/reference/final_fantasy_host_combat_v1.s'
    text=source.read_text();assert text.count('jsr FfHostTarget')==1 and 'FfHostContact:\n pha\n jsr FfHostTarget\n pla'in text
    return dict(passed=True,exact_source_packet_SHA256=H(k),near=near,words=words,
        external_relative=relative,absolute_or_indexed_readers=readers,canonical_native_RAM3_far_entries=far,
        public144=pub,RDA224=rda,fixed_failure_B7AC_preserved=True,
        scope='Initialized registered FF packet/callers; music ROM-tag pointers and other private-owner code are separate physical domains. Not arbitrary synthesized indirect entries.',
        complete_cross_owner_indirect_source_review_pending=True,
        source_SHA256={source.relative_to(ROOT).as_posix():H(source.read_bytes())})


class Arena(list):
    def __init__(self,raw,changed):
        super().__init__([0]*65536);self.rawtags=[0xfe,3,0xdd,0xff]
        self[0xa000:0xc000]=C.kernel(raw)
        self[0xe000:]=raw[16+127*8192:16+128*8192]
        if changed:self[0xb700:0xb7ac]=C.program()['new']
        self.writes=[]
    def __setitem__(self,k,v):
        if hasattr(self,'writes')and isinstance(k,int):self.writes.append((k,v))
        return super().__setitem__(k,v)


def target_finite(raw):
    pair=[T.Strict.Strict(memory=Arena(raw,z),pc=0xb700)for z in(False,True)]
    cases=[]
    for flag in(0,1,0x80,0xff):cases.append(dict(flag=flag))
    for state in(0,1,2,0x20,0xff):cases.append(dict(flag=1,state=state))
    for identity in(0,6,0x14,0x15,0x2d,0x33,0xff):cases.append(dict(flag=1,identity=identity))
    for box in(0,1,20,21,255):cases.append(dict(flag=1,box=box))
    for page in(0,1,2,255):cases.append(dict(flag=1,page=page))
    for ypos in(0,1,239,255):cases.append(dict(flag=1,ypos=ypos))
    cases.extend((dict(selected=0),dict(selected=43),dict(slot=6),dict(slot=255)))
    count=0;hist=Counter()
    with T.J.strict_context():
        for case in cases:
            for flags in range(256):
                ends=[];costs=[]
                for c in pair:
                    m=c.memory;slot=case.get('slot',2)
                    list.__setitem__(m,slice(0,0x8000),[0]*0x8000)
                    m[0x6002]=case.get('selected',22)
                    if slot<6:
                        m[0x10+slot]=case.get('flag',1);m[0x17+slot]=case.get('identity',6)
                        m[0x1f+slot]=case.get('state',0);m[0xa5+slot]=case.get('page',1)
                        m[0x646+slot]=case.get('box',0);m[0xbe+slot]=case.get('ypos',120)
                        m[0x76+slot]=240;m[0x5d+slot]=3
                    c.pc,c.sp,c.a,c.x,c.y,c.p=0xb700,0xcf,0x87,slot,0xa5,flags
                    c.stPushWord(0x5aff);m.writes.clear();c.processorCycles=0
                    for _ in range(150):
                        if(c.pc,c.sp)==(0x5b00,0xcf):break
                        c.step()
                    else:raise AssertionError(('Target bound',case,flags,hex(c.pc)))
                    ends.append(T.regs(c));costs.append(c.processorCycles)
                assert ends[0]==ends[1],('Public Target AXYP/SP/PC',case,flags,ends)
                assert pair[0].memory[:0x8000]==pair[1].memory[:0x8000],('All nativeRAM/MMIO/stack',case,flags)
                assert pair[0].memory.writes==pair[1].memory.writes,('All ordered source stores',case,flags)
                hist[costs[0]-costs[1]]+=1;count+=1
    return dict(passed=True,cases=count,inputP=256,typed_cases=len(cases),
        first_LDA_Selected_dominates_all_incoming_A=True,
        all_native_RAM_SMC_fullpage1_live_stack_and_ordered_writes_exact=True,
        cycle_saving_histogram=dict(sorted(hist.items())))


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--stage',choices=['finite'],default='finite');ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    raw=C.ROOT.parent.parent.parent.parent/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.PARENT
    q=json.loads(args.output.read_bytes())if args.output.exists()else dict(passed=False,source_qualified=False,stages={})
    q.update(parent_SHA256=C.PARENT,source_only=True,ROM_files=0,Mesen=False,
        source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in(Path(__file__),Path(C.__file__),Path(T.__file__))})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    q['stages']['ownership']=ownership(raw);save()
    try:q['stages']['target_finite']=target_finite(raw);save()
    except Exception as error:q['failure']=dict(type=type(error).__name__,message=str(error));save();raise
    print('FF_EMPTY_CONTACT '+json.dumps(dict(stage='target_finite',result=q['stages']['target_finite'],
        receipt_SHA256=H(args.output.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
