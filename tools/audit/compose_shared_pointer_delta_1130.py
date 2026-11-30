"""Lossless shared pointer-table funding on installed61357.

Right=Left+one unsigned byte for every252 admitted metasprite IDs. The old
RightHi slab retains immutable pointer bytes for the three typed readers;
the generic reader uses the delta table. This funds a169-byte contiguous
FF lease without adding work to Mini, floating numbers or death particles.
The overlapping PlayerBankTable sentinel atB7CD remains byte-exact.
No descriptor, CHR stream, actor loop, pixel or native clear is changed.
"""
from hashlib import sha256
from functools import lru_cache
from py65.disassembler import Disassembler
from verify_native_relocation import NesMPU
import check_prince_wall_sweep_1110_v6 as Asm
import compose_shared_metasprite_positive_1129 as Existing

PARENT='61357f1e5ba59f6ec2fe34ebb1e4d0e59d774bd4966971826104bd562a6d9dab'
CANDIDATE='4c75f55eb3353a4b5f377b14734a7578f5c2a57d0ee58fcf23784ef1303830f1'
FAST_CANDIDATE='cd9b01c391b3232a799bc79dc80fb4688ccf98d59e1c02bcba37e68b2785cce2'
H=lambda data:sha256(data).hexdigest()
START,END=0xA3F1,0xA5BA
LEFT_LO,LEFT_HI,DELTA=0xB3DE,0xB4DA,0xB5D6
CARRIER,CARRIER_END=0xB6D2,0xB7CD
MINI_CACHE=0xB700
FLOAT_LOW,FLOAT_HIGH=0xB704,0xB710
DEATH_LOW,DEATH_HIGH=0xB71C,0xB720
PARTICLE_BASE=0xE5
LEASE=0xB724
OLD_DRAW=bytes.fromhex('b93e054ad00cbdd6b58503bdd2b68504d00abddeb38503bddab48504c007b011b9c173f00c8504b9ba7385034c5abfeaeab9750038ed1f078507b95c00ed1d078508b9a400850aa900850cc007b022b9fa061002850c293fc920900c09c01879bd00b010c60a900c79bd009007e60ab003b9bd008509a50cf003a9802ca9001987058506c0019052c007b04ead0260c904f0044cc3a2ea9848b91600c92dd01bb90f001016297fc906b02da8b91700c92dd025b91000f020301ec8b94a60f018a91838f94a604a1869012903a8a50629fc19eda30908850668a8c000d01fadb87ef01aae0260202aedf0128d6a01a9148d6c01a9be8d6d01a98a205a012079a2b0034cb9a5a5062908f0298a48a000b10385058a38e505aaa405bd0202450629fc450629f39d0202e8e8e8e888888888d0e868aaa50cd0034cb9a5a000b103c909b0034cb9a5c90cf04a8a38e904a8b90102489838e904a8b90102489838e904a8b90102489838e904a8b9010285056885066899010298186904a86899010298186904a8a50599010298186904a8a506990102608a38e904a8b90002489838e908a8b90002850598186904a8a50599000298186904a8a5059900026885059838e908a8a50599000260')
OLD_LOW=bytes.fromhex('00bcde0022446688aaccee103254767698badcfe20426486a8caec0e304a5c6e8092a4b6c8daecfeda183a5c7ea0c2e406284a6c288698aa4ac4bc76e67608223c4d56646e7c8ea0aeb8c2ccdaecfe0c1a344e60293a4b647d8e9fb8728496a8baccdef0021426384a5c7698b2c4de0022445e708294a6b8cae4fe0c1a3456789abcd6e8fa0c1e3852647a94b2d4d1f618256fb5f73983d11b65aff94391cbf12b6dabe51b518bcd0f5193d517598baddf1d5b95cb013b7dbf014385c7093b5d8fd51f65a7e93381cb155fa9f3417ba1db2567a1e3112b4d6779abed173953657799cbfd2f48515a632d06101a2406101a243232404a586a7c8eb8b8')
OLD_HIGH=bytes.fromhex('00a6a6a7a7a7a7a7a7a7a7a8a8a8a8a8a8a8a8a8a9a9a9a9a9a9a9aaaaaaaaaaaaaaaaaaaaaaaaaaaaabababababababacacacacacacacacaaaca6a8aca8adadadadadadadadadadadadadadadadadaeaeaeaeaeb3b3b3b3b3b3b3b3aeaeaeaeaeaeaeaeafafafafafafafafafafafb0b0b0b0b0b0b0b0b0b0b0b0b1b1b1b1b1b1b1b1b1b1b2b2b2b2b2b2b2b2b2b3b2b3c0c0c0c0c1c1c1c2c2c2c2c3c3c3c3c4c4c4c4c5c5c5c5c6c6c6c6c7c7c7c7c7c8c8c8c8c9c9c9c9cacacacacbcbcbcbcbcccccccccdcdcdcececececfcfcfcfd0d0d0d0d1d1d1d1d1d1d1d2d2d2d2d2d2d2d2d3d3d3d3d3c0d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4')
LEFT_SHA='056b96048191b6b28376af35bb9e559330d61c92bdc32f8ab6f1f670411c0f53'
CUTS=((0xA544,False),(0xA54D,False),(0xA556,False),
      (0xA567,True),(0xA570,True),(0xA598,True))
EXTERNAL=(0xA0EE,0xA184,0xA1B2,0xA22F,0xA2ED,0xA2F0,0xBF77)

def off(pc,bank=4):return 16+bank*8192+(pc&8191)

def instructions(code,origin,seeds):
    memory=bytearray(65536);memory[origin:origin+len(code)]=code
    dis=Disassembler(NesMPU(memory=memory));todo=list(seeds);seen={}
    while todo:
        pc=todo.pop()
        if not origin<=pc<origin+len(code) or pc in seen:continue
        size,text=dis.instruction_at(pc);assert text!='???',(hex(pc),text)
        op=memory[pc];seen[pc]=(size,op,bytes(memory[pc:pc+size]))
        if op in(0x60,0x40,0x00):continue
        if op==0x4C:todo.append(memory[pc+1]|memory[pc+2]<<8);continue
        if op in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            todo.append(pc+2+int.from_bytes(memory[pc+1:pc+2],'little',signed=True))
        todo.append(pc+size)
    return seen

@lru_cache(maxsize=1)
def draw():
    prefix='''lda $053e,y
 cmp #2
 bcs FacingLeft
 lda $b3de,x
 adc $b5d6,x
 sta $03
 lda $b4da,x
 adc #0
 sta $04
 bne Done
FacingLeft:
 lda $b3de,x
 sta $03
 lda $b4da,x
 sta $04
Done:
'''
    new_prefix,labels=Asm.assemble(prefix,START)
    assert len(new_prefix)==34 and labels['Done']==0xA413
    changes=[(START,0xA40D,new_prefix)]
    for pc,up in CUTS:
        before=bytes.fromhex('98186904a8' if up else '9838e904a8')
        assert OLD_DRAW[pc-START:pc-START+5]==before
        changes.append((pc,pc+5,bytes((0xC8 if up else 0x88,))*4))
    def moved(pc):
        if not START<=pc<=END:return pc
        for lo,hi,new in changes:
            assert not lo<pc<hi,('interior target',hex(pc))
        return pc+sum(len(new)-(hi-lo)for lo,hi,new in changes if hi<=pc)
    result=bytearray();previous=START
    for lo,hi,new in changes:
        result+=OLD_DRAW[previous-START:lo-START]+new;previous=hi
    result+=OLD_DRAW[previous-START:]
    assert len(result)==len(OLD_DRAW)
    rows=instructions(OLD_DRAW,START,[START,0xA422,0xA488,0xA4CB])
    for pc,(size,op,data)in rows.items():
        if any(lo<=pc<hi for lo,hi,new in changes):continue
        at=moved(pc)-START
        if op in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            target=pc+2+int.from_bytes(data[1:2],'little',signed=True)
            target=moved(target);distance=target-(moved(pc)+2)
            assert -128<=distance<=127
            result[at+1]=distance&255
        elif op in(0x20,0x4C):
            target=data[1]|data[2]<<8
            result[at+1:at+3]=moved(target).to_bytes(2,'little')
    return bytes(result),moved,dict(prefix_source=prefix,old_SHA256=H(OLD_DRAW),
        new_SHA256=H(result),reflow=[dict(old=lo,end=hi,new=new.hex())for lo,hi,new in changes],
        CFG_instructions=len(rows),same_extent=True,
        final_flip_CV_arithmetic_retained=True)

@lru_cache(maxsize=1)
def carrier():
    result=bytearray(b'\xff'*(CARRIER_END-CARRIER));labels={}
    for name,address,values in(
        ('Mini',MINI_CACHE,OLD_LOW[0x67:0x69]),
        ('FloatLow',FLOAT_LOW,OLD_LOW[0x5C:0x67]),('FloatHigh',FLOAT_HIGH,OLD_HIGH[0x5C:0x67]),
        ('DeathLow',DEATH_LOW,OLD_LOW[PARTICLE_BASE:PARTICLE_BASE+4]),
        ('DeathHigh',DEATH_HIGH,OLD_HIGH[PARTICLE_BASE:PARTICLE_BASE+4])):
        result[address-CARRIER:address-CARRIER+len(values)]=values;labels[name]=address
    assert all(b==255 for b in result[LEASE-CARRIER:])
    return bytes(result),labels

def tables(raw):
    left=raw[off(LEFT_LO):off(DELTA)]
    assert H(left)==LEFT_SHA
    return [left[i]|left[252+i]<<8 for i in range(252)]

def right_pointers(raw):
    """Read logical right pointers from either old or funded table storage."""
    low=raw[off(DELTA):off(DELTA)+252]
    if low==OLD_LOW:
        high=raw[off(CARRIER):off(CARRIER)+252]
        assert high==OLD_HIGH
        return [lo|hi<<8 for lo,hi in zip(low,high)]
    left=tables(raw);right=[l+d for l,d in zip(left,low)]
    assert right==[lo|hi<<8 for lo,hi in zip(OLD_LOW,OLD_HIGH)]
    return right

def edits(raw,reverse=False):
    for pc,text in((0xA09E,'e067f004e068d048c007b044'),
                   (0xA6A0,'5c5d5e5f60616263646566'),
                   (0xB8BF,'ad09604a29031869e520e4b8'),(0xB8E4,'8d1160')):
        expected=bytes.fromhex(text)
        assert raw[off(pc):off(pc)+len(expected)]==expected,(hex(pc),'typed reader producer')
    left=tables(raw)
    right=[OLD_LOW[i]|OLD_HIGH[i]<<8 for i in range(252)]
    delta=bytes(r-l for r,l in zip(right,left))
    assert all(l+d==r for l,d,r in zip(left,delta,right))
    assert [(left[i],right[i],delta[i])for i in(0x67,0x68)]==[(0xAF2F,0xAF38,9),(0xAF41,0xAF4A,9)]
    assert not any(CARRIER<=p<CARRIER_END for p in left+right)
    new_draw,moved,proof=draw();code,labels=carrier()
    assert raw[off(0xB7CD)]==OLD_HIGH[-1]
    result=[(off(START),OLD_DRAW,new_draw),(off(DELTA),OLD_LOW,delta),(off(CARRIER),OLD_HIGH[:-1],code)]
    for pc,target in ((0xA2ED,0xA4CB),(0xA2F0,0xA488),(0xBF77,0xA422)):
        result.append((off(pc),bytes((0x4C,target&255,target>>8)),bytes((0x4C,moved(target)&255,moved(target)>>8))))
    for pc,index,low,high,base in((0xA693,'X',FLOAT_LOW,FLOAT_HIGH,0x5C),
                                (0xB957,'Y',DEATH_LOW,DEATH_HIGH,PARTICLE_BASE)):
        opcode=0xBD if index=='X' else 0xB9
        before=bytes((opcode,0xD6,0xB5,0x85,3,opcode,0xD2,0xB6,0x85,4))
        lo,hi=low-base,high-base
        after=bytes((opcode,lo&255,lo>>8,0x85,3,opcode,hi&255,hi>>8,0x85,4))
        result.append((off(pc),before,after))
    # Keep Mini's original right-low/subtract9 arithmetic and exact timings.
    # Its existing CPX67/CPX68 guard admits only these two immutable bytes.
    # B699+67/68 crosses the page exactly as old B5D6+67/68 did.
    result.append((off(0xA0D9),bytes.fromhex('b93e05c902bdd6b59002e9098503'),
                   bytes.fromhex('b93e05c902bd99b69002e9098503')))
    return result

def transform(raw,reverse=False):
    result=bytearray(raw)
    for at,old,new in edits(raw,reverse):
        before,after=(new,old)if reverse else(old,new)
        assert len(before)==len(after) and raw[at:at+len(before)]==before,hex(at)
        result[at:at+len(after)]=after
    return bytes(result)

FAST_START=0xB728
COLD_START=0xB780
TAIL_JUMPS=(0xBA16,0xBB70,0xBF29)

@lru_cache(maxsize=1)
def fast_generic():
    original,old_labels,old_proof=Existing.worker();source=old_proof['source']
    old='RotationReady:\n tya\n bmi Skip4\nRenderLoop:'
    new=f'RotationReady:\n cpy #8\n bcc RenderLoop\n jmp ${FAST_START:04x}\nRenderLoop:'
    assert source.count(old)==1;source=source.replace(old,new)
    old='''Skip4:
 dey
Skip3:
 dey
 dey
 lda #$f8
 sta $0200,x
 inx
 inx
 inx
 inx
 dey
 beq LoopEnded
 jmp RenderLoop
'''
    assert source.count(old)==1
    source=source.replace(old,'''Skip4:
 dey
Skip3:
 dey
 dey
 lda #$f8
 sta $0200,x
 jmp Advance
''')
    assert source.count(' sta $0201,x\n inx\n')==1
    source=source.replace(' sta $0201,x\n inx\n',' sta $0201,x\nAdvance:\n inx\n')
    code,labels=Asm.assemble(source,Existing.Base.START,{'PaletteMask':Existing.Base.END-1})
    assert labels['LoopEnded']==0xA648 and len(code)<=len(original)-1
    code+=b'\xea'*(len(original)-1-len(code))+b'\x20'
    assert len(code)==len(original)
    for branch,target in((labels['RenderLoop']+3,labels['PositiveX']),
                          (labels['ContinueX']+4,labels['PositiveY'])):
        assert (branch+2)>>8==target>>8
    return code,labels,b'',dict(source=source,cold_source='Inline clipped cells share the original visible advance.',
        source_SHA256=H(source.encode()),one_cell_guard_extra_cycles=1,
        nonfinal_clip_extra_cycles=1,final_clip_extra_cycles=2,
        original_entry=Existing.Base.START,tail=labels['LoopEnded'],all3_tail_JMPs_retargeted=True)

@lru_cache(maxsize=1)
def fast_worker():
    source='''tya
 bmi Clip4
 lda $0a
 eor #1
 ora $08
 ora $06
 bne Slow
Fast:
 clc
 lda ($03),y
 bpl PositiveX
 adc $07
 sta $0203,x
 bcc Clip4
 bcs ContinueX
PositiveX:
 adc $07
 sta $0203,x
 bcs Clip4
ContinueX:
 dey
 clc
 lda ($03),y
 bpl PositiveY
 adc $09
 sta $0200,x
 bcc Clip3
 bcs ContinueY
PositiveY:
 adc $09
 sta $0200,x
 bcs Clip3
ContinueY:
 dey
 lda ($03),y
 and #$f3
 sta $0202,x
 dey
 lda ($03),y
 sta $0201,x
 inx
 inx
 inx
 inx
 dey
 bne Fast
 jmp $bf28
Clip4:
 dey
Clip3:
 clv
 jmp $a65e
Slow:
 jmp $a5e5
'''
    generic_labels=fast_generic()[1]
    source=source.replace('jmp $a65e',f"jmp ${generic_labels['Skip3']:04x}")
    source=source.replace('jmp $a5e5',f"jmp ${generic_labels['RenderLoop']:04x}")
    code,labels=Asm.assemble(source,FAST_START)
    assert len(code)==88 and LEASE<=FAST_START<FAST_START+len(code)<=CARRIER_END
    assert all(pc>>8==FAST_START>>8 for pc in labels.values())
    return code,labels,dict(source=source,source_SHA256=H(source.encode()),bytes=len(code),
        guard='((Yhi xor1)|Xhi|Atr)==0; firstclip hands remainder to unchanged generic',
        original_allocation_capacity_rotation_and_tail_retained=True,new_RAM=0)

def fast_transform(raw,reverse=False):
    code,labels,proof=fast_worker();carrier_code,_=carrier()
    assert raw[off(CARRIER):off(LEASE)]==carrier_code[:LEASE-CARRIER]
    generic,generic_labels,cold,_=fast_generic()
    edits=[(off(FAST_START),b'\xff'*len(code),code),
           (Existing.Base.OFFSET,Existing.worker()[0],generic)]
    if cold:edits.append((off(COLD_START),b'\xff'*len(cold),cold))
    for pc in TAIL_JUMPS:
        old_target=Existing.worker()[1]['LoopEnded'];new_target=generic_labels['LoopEnded']
        edits.append((off(pc),bytes((0x4C,old_target&255,old_target>>8)),bytes((0x4C,new_target&255,new_target>>8))))
    result=bytearray(raw)
    for at,old,new in edits:
        before,after=(new,old)if reverse else(old,new)
        assert raw[at:at+len(before)]==before,hex(at)
        result[at:at+len(after)]=after
    return bytes(result)

def compose(raw,*,fast=False):
    image=transform(raw)
    if H(raw)==PARENT and CANDIDATE:assert H(image)==CANDIDATE
    result=fast_transform(image)if fast else image
    if fast and H(raw)==PARENT:assert H(result)==FAST_CANDIDATE
    return result

def inverse(image):
    if image[Existing.Base.OFFSET:Existing.Base.OFFSET+len(Existing.Base.OLD)]==fast_generic()[0]:
        image=fast_transform(image,True)
    return transform(image,True)

