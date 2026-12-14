"""Relocate the CV3 score interpreter into a private pair of MMC5 RAM windows."""
from pathlib import Path
from struct import pack,unpack_from
from collections import defaultdict
from py65.devices.mpu6502 import MPU
from component_direct_music_1214 import assemble
from pack_cv3_scores_1214 import ROOT,AREAS,EVENTS,reads,r,json,sha256
from trace_cv3_reader_1214 import OUT
P=pack
def word(a):return P('<H',a)
def addr(b):return unpack_from('<H',r,b)[0]
def source(pc):
    if pc>=0xe000:return pc+0x30000
    assert 0x8000<=pc<0xc000,hex(pc)
    return pc+(0x8000 if pc<0x875e else 0x28000)
def logical(b):
    if b>=0x3e000:return b-0x30000
    if b>=0x30000:return b-0x28000
    return 0x8000+(b&0x3fff)
def state(a):
    if a<0x100:return a
    if 0x100<=a<=0x19f:return 0x6f3d+a-0x100
    if 0x3c0<=a<0x400:return 0x6fdd+a-0x3c0
    if 0x6a0<=a<=0x6cf:return 0x701d+a-0x6a0
    assert 0x4000<=a<=0x4017,hex(a)
    return a
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
def get_trace():
    path=OUT/'trace.json'
    if not path.exists():path=ROOT/'docs/qa/cv3-reader-1214.json'
    trace=json.loads(path.read_bytes())
    refs=defaultdict(set)
    for key,spans in trace.items():
        b=int(key)
        pc=logical(b)
        op,mode=MPU.disassemble[r[b]]
        size=SIZES[mode]
        a=source(pc)
        assert r[a:a+size]==r[b:b+size],hex(pc)
        refs[pc].update(logical(x) for lo,hi in spans for x in range(lo,hi))
    return dict(sorted(refs.items()))

def component(ids):
    core,labels,end=compile_player()
    assert end<=0xb100
    d=reads()
    keys={a>>8 for j in (*ids,*EVENTS) for a in d[j] if 0x1075e<=a<0x20000}
    bank=bytearray(8192)
    common=(0x107,0x11b,0x11c,0x177,0x178)
    slots=sorted(keys.difference(common))
    assert len(slots)<=31
    # Each playlist carries its own two virtual page maps in the final
    # half-page of the score window. The player is identical for all three.
    all_reads=set().union(*(d[i] for i in AREAS+EVENTS))
    selected=set().union(*(d[i] for i in (*ids,*EVENTS)))
    for key in (*common,*slots):
        if key in common:
            page=0xb1+common.index(key)
            mem=core
        else:
            page=0xc0+slots.index(key)
            mem=bank
        a=(page&31)*256
        live=all_reads if mem is core else selected
        for i in range(256):
            x=key*256+i
            if x in live:mem[a+i]=r[x]
        bank[0x1f80+key-0x100]=page
    return core,bank,labels
# Tables at these PCs contain executable addresses. Frequency tables and
# virtual score pointers stay in their original coordinate systems.
DIRECT=((0x8078,0x8084),(0x8323,0x832a),(0x83d4,0x83e4),(0x8420,0x8432),
        (0x86f5,0x873d),(0x8a57,0x8a5e),(0x8b3d,0x8b45),(0x8f2c,0x8ffc))
JUMPS=(0x8024,0x83c5,0x8411,0x865b,0x8b2f)
def helper():
    # Add Y before selecting a page. Preserve X, Y, V and C across LDA.
    src='.segment "READ"\n'
    for z in (0xe0,0xe2,0xe6,0xe8):
        src+=f"""
Read{z}:
 php
 sty $d8
 stx $d9
 tya
 clc
 adc ${z:02x}
 tay
 lda ${z+1:02x}
 adc #0
 jmp Translate
"""
    src+="""
Translate:
 tax
 lda $21
 cmp #$98
 beq Common
 cmp #$88
 beq Lower
 lda $dfc0-$80,x
 jmp Mapped
Lower:
 lda $df80-$80,x
 jmp Mapped
Common:
 lda $be60-$80,x
Mapped:
 sta $db
 lda #0
 sta $da
 lda ($da),y
 ldy $d8
 ldx $d9
 plp
 ora #0
 rts
"""
    return assemble(src,{'READ':(0xa000,256)})

def compile_player():
    refs=get_trace()
    helper_code=helper()
    image=bytearray(8192)
    code=helper_code['images']['READ']
    image[:len(code)]=code
    # Start with long branches. Shortening any intervening instruction
    # can only bring a previously reachable target closer.
    sizes={}
    targets={}
    short=set()
    for pc in refs:
        b=source(pc)
        op,mode=MPU.disassemble[r[b]]
        sizes[pc]=3 if mode=='iny' else SIZES[mode]
        if mode=='rel':
            targets[pc]=pc+2+int.from_bytes(r[b+1:b+2],'little',signed=True)
            sizes[pc]=5
    while True:
        cursor=0xa000+len(code)
        addresses={}
        for pc,size in sizes.items():
            addresses[pc]=cursor
            cursor+=size
            # Guard unseen fallthroughs instead of executing unrelated code.
            if pc in targets and pc+2 not in refs:cursor+=1
        changed=False
        for pc,target in targets.items():
            if pc in short or target not in addresses:continue
            offset=addresses[target]-addresses[pc]-2
            if -128<=offset<=127:
                sizes[pc]=2
                short.add(pc)
                changed=True
        if not changed:break
    trap=cursor
    cursor+=1
    tables={}
    for a,b in DIRECT:
        for x in range(a,b):
            tables[x]=cursor
            image[cursor-0xa000]=r[source(x)]
            cursor+=1
    assert cursor<=0xb600,hex(cursor)
    for pc in JUMPS:
        for x in refs[pc]:
            t=addr(source(x))
            pos=tables[x]-0xa000
            image[pos:pos+2]=word(addresses[t])
    for pc,where in addresses.items():
        b=source(pc)
        opcode=r[b]
        op,mode=MPU.disassemble[opcode]
        body=r[b:b+SIZES[mode]]
        if mode=='rel':
            target=targets[pc]
            if pc in short:
                offset=addresses[target]-where-2
                body=bytes([opcode])+offset.to_bytes(1,'little',signed=True)
            else:
                body=bytes([opcode^32,3,0x4c])+word(addresses.get(target,trap))
        elif mode=='iny':
            assert op=='LDA'
            body=b'\x20'+word(helper_code['symbols']['Read'+str(body[1])])
        elif mode in ('abs','abx','aby'):
            a=addr(b+1)
            if op in ('JMP','JSR'):v=addresses[a]
            elif a==0x5115:
                assert pc==0xe2e8
                body=b'\xea'*3
                v=None
            elif a>=0x8000:
                if a>=0x9e00:v=0xba00+a-0x9e00
                else:v=tables[a]
                assert all(v+x-a==(tables[x] if x<0x9e00 else 0xba00+x-0x9e00)for x in refs[pc])
            else:v=state(a)
            if v is not None:body=bytes([opcode])+word(v)
        if op not in ('JMP','RTS','RTI') and pc+SIZES[mode] not in addresses:
            assert mode=='rel',(hex(pc),op)
        image[where-0xa000:where-0xa000+len(body)]=body
    for j,key in enumerate((0x310,0x312,0x313,0x314,0x31e,0x31f,0x320,0x321)):
        dest=0x1600+256*j
        image[dest:dest+256]=r[key*256:key*256+256]
        image[0x1e60+key-0x300]=0xb6+j
    return image,addresses,cursor

if __name__=='__main__':
    image,addresses,cursor=compile_player()
    print(len(addresses),hex(cursor))
