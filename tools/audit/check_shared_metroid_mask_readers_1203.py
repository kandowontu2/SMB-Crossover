"""Source/current-byte caller, data and IRQ domain for the62B selector."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re

from py65.devices.mpu6502 import MPU
import compose_shared_metroid_mask_selector_v2_1203 as C
import study_shared_metroid_mask_inputs_1203 as Inputs
import check_shared_tail_residency_1130 as Residency

ROOT=C.ROOT
H=lambda b:sha256(b).hexdigest()
INC=ROOT/'src/rogue_dawn_audio_reader_native_v6.inc'
DRIVER=ROOT/'src/rogue_dawn_audio_reader_v6.s'
SIZE=Inputs.T.SIZES
MEMORY={'LDA','LDX','LDY','ADC','SBC','AND','ORA','EOR','CMP','CPX','CPY','BIT','STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}


def get(raw,bank,pc,n):
    at=C.off(bank,pc);return raw[at:at+n]


def census(raw):
    assert H(raw)==C.PARENT
    text=INC.read_text();heads={};leads=[];calls=[];rel=[]
    for m in re.finditer(r'^\s*([a-z]{3})\b([^;\n]*);49:([0-9A-F]{4})\s+([0-9a-f]+)',text,re.M):
        pc=int(m[3],16)+0x2000;assert pc not in heads
        op=get(raw,97,pc,1)[0];mn,mode=MPU.disassemble[op];n=SIZE[mode]
        assert mn.lower()==m[1],('Actual source instruction head',hex(pc),mn,m[1])
        code=get(raw,97,pc,n);v=int.from_bytes(code[1:],'little')if n>1 else None
        heads[pc]=(mn,mode,v,code.hex())
        if mn in MEMORY and mode in('abs','abx','aby'):
            if v<C.END and v+(255 if mode!='abs'else 0)>=C.START:leads.append((pc,mn,mode,v,m[2].strip()))
        if mn in('JSR','JMP')and mode=='abs'and C.START<=v<C.END and not C.START<=pc<C.END:calls.append((pc,mn,v))
        if mode=='rel':
            target=pc+2+int.from_bytes(code[1:2],'little',signed=True)
            if C.START<=target<C.END and not C.START<=pc<C.END:rel.append((pc,mn,target))
    words=[]
    for m in re.finditer(r'^\s*\.word\s+(RdaN\w+)\s*; source pointer49:([0-9A-F]{4})',text,re.M):
        pc=int(m[2],16)+0x2000;v=int.from_bytes(get(raw,97,pc,2),'little')
        if C.START<=v<C.END:words.append((pc,v,m[1]))
    rawwords=[];bank=get(raw,97,0xc000,8192)
    for i in range(8191):
        value=int.from_bytes(bank[i:i+2],'little')
        if C.START<=value<C.END:rawwords.append((0xc000+i,value))
    return dict(heads=heads,indexed_data_leads=leads,external_near=calls,external_relative=rel,published_words=words,raw_word_leads=rawwords)


def qualify(raw,image=None):
    image=C.compose(raw)if image is None else bytes(image);assert C.compose(raw)==image
    q=census(raw)
    assert q['external_near']==[(0xd337,'JSR',C.START),(0xd350,'JSR',C.START),(0xdc42,'JSR',C.START)]
    assert not q['external_relative']
    assert len(q['published_words'])==15 and all(v==0xd4ee and name=='RdaNB4EE'for _,v,name in q['published_words'])
    assert get(raw,97,0xd4ee,1)==get(image,97,0xd4ee,1)==b'\x60'
    expected={(pc,v)for pc,v,_ in q['published_words']}|{(pc+1,target)for pc,mn,target in q['external_near']}|{(0xd4f9,0xd4ea),(0xd3c3,0xd4f0)}
    assert set(q['raw_word_leads'])==expected and len(expected)==20
    assert q['heads'][0xd3c3]==('BEQ','rel',0xd4,'f0d4')
    assert q['heads'][0xd3c1]==('CMP','imm',5,'c905')
    assert q['heads'][0xd4f8]==('JMP','abs',0xd4ea,'4cead4')
    assert not q['indexed_data_leads'],q['indexed_data_leads']
    irq=get(raw,126,0x8000,68)
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    assert get(image,126,0x8000,68)==irq
    irqheads=[];i=0
    while i<len(irq):
        op=irq[i];mn,mode=MPU.disassemble[op];n=SIZE[mode];v=int.from_bytes(irq[i+1:i+n],'little')if n>1 else None
        assert mn not in('???','BRK','JSR','JMP')and mode not in('inx','iny','ind','abx','aby','zpx','zpy','rel')
        if mn in MEMORY and mode in('abs','zpg'):assert v not in(*range(0xe0,0xe6),C.STATE,C.CHANNEL)
        irqheads.append((0x8000+i,mn,mode,v));i+=n
    assert irqheads[-1][1]=='RTI'
    # Exact input rows derive all function-pointer data reads. Their two-byte
    # selected handler entries stay outside this rewritten instruction span.
    descriptors=[]
    for x in range(0x89,0xb7,5):
        record=get(raw,97,0xd200+x,5);table=int.from_bytes(record[:2],'little');default=int.from_bytes(record[2:4],'little')
        assert 0xc480<=table<0xe000 and not set(range(table,table+16))&set(range(C.START,C.END))
        targets=[int.from_bytes(get(raw,97,table+2*j,2),'little')for j in range(8)]
        assert all(t in q['heads']for t in targets+[default])
        assert all(not C.START<=t<C.END or t==0xd4ee for t in targets+[default])
        descriptors.append(dict(X=x,record=record.hex(),table=table,default=default,targets=targets))
    assert len(descriptors)==10
    driver=DRIVER.read_text()
    assert '.include "rogue_dawn_audio_reader_native_v6.inc"'in driver
    assert 'All public APIs are consumer-exclusive and preserve AXYP.'in driver
    assert 'not an\n; atomic foreground/NMI publication protocol' in driver
    # Original authored data views intentionally contain instruction bytes.
    # Both descriptor sets and every physical raw page are preserved literally.
    pages=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        assert raw[bo:bo+count]==image[bo:bo+count]and raw[ho:ho+count]==image[ho:ho+count]
        for index in range(count):
            bank,high=raw[bo+index],raw[ho+index]
            assert bank&127!=97
            at=C.off(bank&127,high<<8)
            assert raw[at:at+256]==image[at:at+256]
            pages.append((kind,index,bank,high,H(raw[at:at+256])))
    assert len(pages)==224
    bindings={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in(Path(__file__).resolve(),Path(C.__file__).resolve(),Path(C.Old.__file__).resolve(),INC,DRIVER,ROOT/'src/reset.s',Path(Residency.__file__).resolve())}
    return dict(passed=True,source_heads=len(q['heads']),external_near=q['external_near'],external_relative=q['external_relative'],
        published_D4EE_words=q['published_words'],all20raw_word_leads=q['raw_word_leads'],
        D3C3='BEQ D399 is literalF0D4, not aD4F0 pointer',
        direct_or_all255_indexed_data_readers=q['indexed_data_leads'],actual10descriptors=descriptors,
        unchanged_original_RDA_pages=pages,IRQ=dict(SHA256=H(irq),heads=irqheads,no_mask_or_E0_E5_access=True,
            R0_BIT='Retained IRQ BITR0 executes withA0 and no subsequent branch; R0value cannot affect its outputs. All registers/P restored by live frame.'),
        source_domain='Existing initialized Rogue audio API/callers, consumer-exclusive/nonnested AudioUpdate. Arbitrary private interior calls, corrupt descriptors, nested audio calls and synthesized foreign C97 borrowers are excluded.',
        bindings=bindings)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inspect',action='store_true');a=p.parse_args()
    raw=C.Old.Parent.Begin.ROM.read_bytes()
    if a.inspect:
        q=census(raw);q['source_head_count']=len(q.pop('heads'));print(json.dumps(q),flush=True)
    else:print(json.dumps(qualify(raw),separators=(',',':')),flush=True)
