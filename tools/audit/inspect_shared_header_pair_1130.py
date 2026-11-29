"""Zero-output, exact069a shared header pairing recommendation and CPU proof.

No ROM, receipt, shared slot or capture is written. This is not a delivery
recipe: native/cold/interrupt qualification remains required. The proposal
uses only the existing68-byte internal helper/header envelope.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import check_prince_wall_sweep_1110_v6 as Asm
from verify_native_relocation import NesMPU

BASE=Path('build/prince-ground-bank-grab-1129/candidate.nes')
PIN='069ad4c8d62a5bfde68502ff73f0cee21a8eedefca9b40c8ccf1128e62263e77'
CURRENT='5aadace0dbbd7a851501ed71d849c8ceab22324cdc77bad851e2c0f188e51fc2'
START,END=0xAF0B,0xAF4F
OLD=bytes.fromhex('2019afbd91ab8506bd98ab850760bdafab8508bdb7ab850938601860ada17d48a2038ea17d8e1651a00fb9e0dfd108d00a8810f6cae001d0e9b00118688da17d8d165160')
SOURCE='''
SelectIndex:
 lda $ab91,x
 sta $06
 lda $ab98,x
 sta $07
CookieIndex:
 lda $abaf,x
 sta $08
 lda $abb7,x
 sta $09
 sec
 rts
No:
 clc
 rts
Headers:
 lda $7da1
 pha
 ldx #3
Bank:
 stx $7da1
 stx $5116
 ldy #15
BytePair:
 lda $dfe0,y
 cmp ($08),y
 bne Reject
 dey
 lda $dfe0,y
 cmp ($08),y
 bne Reject
 dey
 bpl BytePair
 dex
 cpx #1
 bne Bank
 bcs Restore
Reject:
 clc
Restore:
 pla
 jmp $80c2
'''


def off(bank,pc):return 16+bank*8192+(pc&8191)


def changes():
    code,labels=Asm.assemble(SOURCE,START)
    assert len(OLD)==len(code)==END-START==68
    assert labels['CookieIndex']==0xAF15 and labels['No']==0xAF21 and labels['Headers']==0xAF23
    rows=[(START,OLD,code,'Existing internal descriptor/cookie/header envelope')]
    for pc,before,after,role in(
        (0xAEEA,'b039','b035','CoCheckCode local rejection'),
        (0xAF08,'b01b','b017','CoSelectCookie local rejection'),
        (0xAEF3,'2019af','2015af','CoCheckCode cookie helper'),
        (0xAE64,'2027af','2023af','CoCold full header'),
        (0xAEF6,'2027af','2023af','CoCheckCode full header'),
        (0xAF56,'2027af','2023af','CoRetireOwners full header')):
        rows.append((pc,bytes.fromhex(before),bytes.fromhex(after),role))
    return rows,labels


def proposal(raw):
    assert sha256(raw).hexdigest()in(PIN,CURRENT)
    assert raw[off(126,0x80C2):off(126,0x80C9)]==bytes.fromhex('8da17d8d165160')
    rows,labels=changes()
    image=bytearray(raw);proof=[]
    for pc,before,after,role in rows:
        at=off(65,pc)
        assert len(before)==len(after)and raw[at:at+len(before)]==before,(hex(pc),role)
        image[at:at+len(after)]=after
        proof.append(dict(PRG=65,CPU=pc,file=at,bytes=len(before),before=before.hex(),after=after.hex(),role=role))
    # Exact real callers consume only C and descriptor/cookie scratch before
    # overwriting the private SelectIndex result A. Public entry behavior is
    # separately compared below. AF03 remains live and unchanged for Jay.
    callers={0xAE40:'2000af90f8ad7107',0xAE78:'2000afad0260',0xAF53:'200baf2027af'}
    for pc,text in callers.items():assert raw[off(65,pc):off(65,pc)+len(bytes.fromhex(text))]==bytes.fromhex(text)
    return bytes(image),dict(labels=labels,patches=proof,
        unchanged_Jay_fallback_AF03=raw[off(65,0xAF03):off(65,0xAF0B)].hex(),
        actual_private_SelectIndex_callers={hex(pc):text for pc,text in callers.items()},
        private_SelectIndex_A_volatile_at_actual_callers=True,
        public_header_bytes_compared=32,new_RAM_PRG_CHR_bytes=0)


class Memory(bytearray):
    def __init__(self,raw):
        super().__init__(65536)
        self[0x8000:0xA000]=raw[off(126,0x8000):off(126,0x8000)+8192]
        self[0xA000:0xC000]=raw[off(65,0xA000):off(65,0xA000)+8192]
        self.banks={2:bytearray(8192),3:bytearray(8192)};self.tag=2;self.writes=[];self.watch=False
    def __getitem__(self,key):
        if isinstance(key,int)and 0xC000<=key<0xE000 and self.tag in self.banks:
            return self.banks[self.tag][key-0xC000]
        return super().__getitem__(key)
    def __setitem__(self,key,value):
        if isinstance(key,int):
            if getattr(self,'watch',False):self.writes.append((key,value))
            if key==0x5116:self.tag=value
            if 0xC000<=key<0xE000 and getattr(self,'tag',None)in getattr(self,'banks',{}):
                self.banks[self.tag][key-0xC000]=value;return
        super().__setitem__(key,value)


def call(raw,*,entry=0xAF27,owner=37,flags=0x31,stack=224,mapper=2,poison=None,index=0):
    m=Memory(raw)
    m[3:16]=bytes(range(0x53,0x60));m[0x6002]=owner;m[0x7DA1]=mapper;m.tag=mapper
    slot=max(0,min(6,owner-37)) if entry==0xAEE2 else index
    pointer=m[0xABAF+slot]+256*m[0xABB7+slot]
    cookie=bytes(m[pointer+i]for i in range(16))
    for bank in(2,3):m.banks[bank][0x1FE0:0x1FF0]=cookie
    if entry!=0xAEE2:m[8],m[9]=pointer&255,pointer>>8
    if poison:
        bank,at,value=poison;m.banks[bank][0x1FE0+at]=value
    c=NesMPU(memory=m,pc=entry)
    c.a,c.x,c.y,c.p,c.sp=83,index,109,flags,stack;c.stPushWord(0x5AFF)
    m.writes=[];m.watch=True
    for steps in range(1000):
        if c.pc==0x5B00:break
        assert m[c.pc],('Actual header BRK',hex(c.pc))
        c.step()
    else:raise AssertionError(('Shared header bound',hex(c.pc)))
    assert c.sp==stack and m.tag==mapper and m[0x7DA1]==mapper
    return dict(regs=(c.a,c.x,c.y,c.p,c.sp),scratch=bytes(m[3:16]),
        writes=[(a,v)for a,v in m.writes if not 0x100<=a<0x200],
        banks=tuple(bytes(m.banks[k])for k in(2,3)),cycles=c.processorCycles)


def check(raw,image,labels):
    counts=Counter();cycles=Counter()
    def pair(group,**options):
        old=options.get('entry',0xAF27)
        new=labels['Headers']if old==0xAF27 else old
        a=call(raw,**options);b=call(image,**dict(options,entry=new))
        for field in('regs','scratch','writes','banks'):assert a[field]==b[field],(group,options,field,a[field],b[field])
        counts[group]+=1;cycles[group,a['cycles'],b['cycles']]+=1
    for flags in range(256):
        for mapper in(2,3,160,216):pair('all_flags_and_original_C_mappings',flags=flags,mapper=mapper)
    for owner in range(256):
        for flags in(0x30,0x71,0xEC,0xFF):pair('public_CoCheckCode_all_owners',entry=0xAEE2,owner=owner,flags=flags)
    seed=Memory(raw);ptr=seed[0xABAF]+256*seed[0xABB7]
    cookie=bytes(seed[ptr+i]for i in range(16))
    for bank in(2,3):
        for at in range(16):
            for value in range(256):
                if value!=cookie[at]:pair('all_single_byte_header_corruptions',poison=(bank,at,value))
    return dict(passed=True,cases=dict(counts),total_cases=sum(counts.values()),
        cycle_pairs={group:[dict(old=a,new=b,saved=a-b,cases=n)for(g,a,b),n in sorted(cycles.items())if g==group]for group in counts},
        full_header_and_public_CoCheckCode_AXYP_SP_scratch_ordered_mapper_writes_exact=True,
        unit_test_scope_excludes=['Complete cold/copy/retirement execution','Actual IRQ and busy-NMI continuations',
            'Final external helper-ingress closure','Physical native cadence and gameplay'],
        outputs_written=0,Mesen=False)


if __name__=='__main__':
    raw=BASE.read_bytes();image,proof=proposal(raw)
    proof['CPU']=check(raw,image,proof['labels'])
    proof.update(base_SHA256=PIN,proposal_memory_SHA256=sha256(image).hexdigest(),
        source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),outputs_written=0)
    print('SHARED_HEADER_RECOMMENDATION '+json.dumps(proof,separators=(',',':')),flush=True)
