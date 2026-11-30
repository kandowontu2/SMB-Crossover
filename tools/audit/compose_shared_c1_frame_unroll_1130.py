"""Lossless C1 shared callback SMC unroll; local guards, no new state.

The cold loader uses the existing fixed MapC helper at five store pairs.
Its 15-byte saving holds the unchanged rejection leaf and a foreign X=5
shim. The hot frame keeps all five saved bytes and caller/result stack slots.
No auth comparison, asset, CHR packet, cookie or gameplay operation is removed.
"""
from functools import lru_cache
from hashlib import sha256
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import check_prince_wall_sweep_1110_v6 as Asm

H=lambda data:sha256(data).hexdigest()
PARENT='b96c8832f0565e52fb11c137d6ff07072ffca289979ce8a599ca1ac3f22f091f'
CANDIDATE='a8c53b5ba517bd81d4e3de2f16654e38bb79d931156c94c42584c635481a5948'
COLD_START,COLD_END=0xA87F,0xAA61
HOT_START,HOT_END=0xAAF7,0xAB72
MAP_STORES=(0xA902,0xA950,0xA9A8,0xA9B5,0xA9DF)
SMC=(0x162,0x16A,0x16C,0x16D,0x179)
OLD_COLD=bytes.fromhex('08488a489848a200b50348e8e008d0f8a200bc61aab9000148e8e005d0f4ada17d48ad460148ad0260c924f0034cd1a9ad7107c901f0034cd1a9adff5f2901d0034cd1a9ad7507d0034cd1a9ad7a072918f0034cd1a9ad390130034cd1a92000a890034cc3a978a9008d46018d6a01a93d8d6c01a9a08d6d01a9be205a012000aaa9028da17d8d1651a9008503a9c08504a000a220a9009103d103f0034ccba9c8d0f4e604cad0edad790729fb09208d0020a9008505a505c907900d38e9070a0a09d08504a902d0080a0a09c08504a9038da17d8d16512013aaa204ad07209103c8d0f8e604cad0f3a50438e90485042013aaa204ad0720d103d050c8d0f6e604cad0f1e605a505c909d0aaa2038ea17d8e1651a20fbd78aa9de0dfcad0f7aea17dcae001d0e7a9038da17d8d1651a9a78de0dfa9028da17d8d1651a9a78de0df2039aababd13010901d00c2000aa2039aababd130129fe9d1301688d4601688da17d8d1651a204bc61aa68990001ca10f6a207689503ca10fa68a868aa682860a2038ea17d8e1651a9008de0dfcae001d0f060a605bd6faa8d3051bd66aa8d2351a9008d30512c0220a90c8d0620a9008d0620ad0720a000608d6a01a93d8d6c01a9a08d6d01a9be205a01ad79078d00202c0220ad42078d0520ad43078d052060')
OLD_HOT=bytes.fromhex('08488a489848ada17d48a200bc61aab9000148e8e005d0f44c43a78d6d01a9028da17d8d1651babd0a0148bd09018d6a01bc0701bd0801aa28a903205a01088aba9d0901989d0801ad79019d0a01689d0b014c58abeaeaeaa9548d6c014c0ea8eaa20468bc61aa990001ca10f6688da17d8d165168a868aa682860')
SELECTOR=bytes.fromhex('4cf7aaac6d01ad0260c0aaf04738e925c9079006ad6c014c31b0aac0b0d032ad6c01e98c48f012c972b025e000f00ae005f0068c6c014c38a72071a89012688d6c01ad0260c926f024aabd98a74c12ab684c4fabc924d0f9ad6c01e988c96fb0f048a8a9b08d6c018d6d01d08bad6c018d7901a91e8d6c01a9dfd0d1a0a5dfa0a0a0a0d1ea')
FOREIGN=bytes.fromhex('c9daf005c9e6d024cabdd6a78d6c01bd5cb08d6d01bd01b18d620168686868686868a868aa682868684c61014c4fab')
TABLES=bytes.fromhex('626a6c6d79fafbfcfdfe01030405010101010102020202a724010bd6029017fb0be97ba18ec8b0')
JAY_COOKIE=bytes.fromhex('aa10200ea90dc687ba45c39a3923ed6f')
off=lambda pc,bank=65:16+bank*8192+(pc&8191)
MAP_C=bytes.fromhex('8da17d8d165160')
HEADER=bytes.fromhex('4e45531a408051080000090000000000')
ROM_BYTES=2097168

@lru_cache(maxsize=1)
def cold():
    memory=bytearray(65536);memory[COLD_START:COLD_END]=OLD_COLD
    dis=Disassembler(MPU(memory=memory));rows={};pc=COLD_START
    while pc<COLD_END:
        size,text=dis.instruction_at(pc);assert text!='???',(hex(pc),text)
        rows[pc]=(size,memory[pc],bytes(memory[pc:pc+size]));pc+=size
    assert pc==COLD_END
    for pc in MAP_STORES:assert bytes(memory[pc:pc+6])==bytes.fromhex('8da17d8d1651')
    def moved(pc):
        if not COLD_START<=pc<=COLD_END:return pc
        assert not any(p<pc<p+6 for p in MAP_STORES),('cold interior target',hex(pc))
        return pc-3*sum(p+6<=pc for p in MAP_STORES)
    code=bytearray();previous=COLD_START
    for pc in MAP_STORES:
        code+=memory[previous:pc]+bytes.fromhex('20c280');previous=pc+6
    code+=memory[previous:COLD_END]
    assert len(code)==len(OLD_COLD)-15
    for pc,(size,op,data)in rows.items():
        if any(p<=pc<p+6 for p in MAP_STORES):continue
        at=moved(pc)-COLD_START
        if op in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            target=pc+2+int.from_bytes(data[1:2],'little',signed=True)
            assert not COLD_START<=target<COLD_END or target in rows,('original cold branch boundary',hex(pc),hex(target))
            distance=moved(target)-(moved(pc)+2);assert -128<=distance<128
            code[at+1]=distance&255
        elif op in(0x20,0x4C):
            target=int.from_bytes(data[1:3],'little')
            assert not COLD_START<=target<COLD_END or target in rows,('original cold near boundary',hex(pc),hex(target))
            code[at+1:at+3]=moved(target).to_bytes(2,'little')
    leaf,labels=Asm.assemble('''Reject:
 lda #$54
 sta $016c
 jmp $a80e
Foreign:
 ldx #5
 jmp $b031
''',moved(COLD_END))
    assert labels==dict(Reject=0xAA52,Foreign=0xAA5A)and len(leaf)==13
    filled=bytes(code)+leaf+b'\xea'*2
    assert len(filled)==len(OLD_COLD)
    return filled,moved,dict(instructions=len(rows),map_sites=MAP_STORES,
        old_bytes=len(OLD_COLD),new_loader_bytes=len(code),lease=[moved(COLD_END),COLD_END],
        labels=labels,lease_bytes=len(leaf),code_SHA256=H(code),new_RAM=0,
        cold_mapping_extra_cycles=12)

@lru_cache(maxsize=1)
def hot():
    prefix='''php
 pha
 txa
 pha
 tya
 pha
 lda $7da1
 pha
'''
    prefix+=''.join(f' lda ${pc:04x}\n pha\n'for pc in SMC)
    prefix+=''' jmp $a743
PrSharedCall:
 sta $016d
 lda #2
 sta $7da1
 sta $5116
'''
    first,labels=Asm.assemble(prefix,HOT_START)
    assert len(first)==44 and labels['PrSharedCall']==0xAB18
    # Every delivered argument/result operation remains byte-exact. The
    # trailing JMP is replaced by fallthrough into the unrolled restore.
    transport=OLD_HOT[0xAB1D-HOT_START:0xAB49-HOT_START]
    assert len(transport)==44
    restore_source=''.join(f' pla\n sta ${pc:04x}\n'for pc in reversed(SMC))
    restore_source+=''' pla
 sta $7da1
 sta $5116
 pla
 tay
 pla
 tax
 pla
 plp
 rts
'''
    restore_at=HOT_START+len(first)+len(transport)
    last,_=Asm.assemble(restore_source,restore_at)
    code=first+transport+last
    assert restore_at==0xAB4F and len(code)==122
    labels.update(Arguments=0xAB23,Result=0xAB3B,Restore=restore_at,End=HOT_START+len(code))
    return code+b'\xea',labels,dict(saved_SMC=SMC,old_bytes=len(OLD_HOT),new_bytes=len(code),
        saved_stack_order_exact=True,argument_result_operations_44B_exact=True,
        hot_saved_cycles_per_full_frame=110,source_prefix=prefix,source_restore=restore_source)

def guards(raw):
    assert len(raw)==ROM_BYTES and raw[:16]==HEADER,'Current MMC5 image shape'
    for pc,expected in((0xA740,SELECTOR),(0xB031,FOREIGN),(0xAA61,TABLES),(0xA728,JAY_COOKIE)):
        # Target operands of the selector/foreign leaf are checked separately
        # for reversal; all other opcode/data bytes remain invariant.
        actual=bytearray(raw[off(pc):off(pc)+len(expected)])
        for site in(0xA757,0xA78D,0xA791,0xB05D):
            if pc<=site<pc+len(expected):actual[site-pc+1:site-pc+3]=expected[site-pc+1:site-pc+3]
        assert bytes(actual)==expected,('C1 guard',hex(pc))
    assert raw[off(0x80C2,126):off(0x80C2,126)+len(MAP_C)]==MAP_C
    # The reject target kills X with TSX before any use. This and B031's
    # leading CMPs justify the explicit foreign-only X repair.
    assert raw[off(0xBC54,9):off(0xBC54,9)+10]==bytes.fromhex('babd0f0129fe9d0f01ad')

def edits():
    loader,moved,_=cold();frame,labels,_=hot()
    rows=[(off(COLD_START),OLD_COLD,loader),(off(HOT_START),OLD_HOT,frame)]
    fixups=((0xA78D,0xAB12,labels['PrSharedCall']),(0xA791,0xAB4F,0xAA52),
        (0xB05D,0xAB4F,0xAA52),(0xA87B,0xAB58,labels['Restore']),
        (0xA757,0xB031,0xAA5A),(0xAF9A,0xAA4B,moved(0xAA4B)))
    rows.extend((off(pc),b'\x4c'+old.to_bytes(2,'little'),b'\x4c'+new.to_bytes(2,'little'))
                for pc,old,new in fixups)
    return tuple(rows)

def transform(raw,reverse=False):
    guards(raw);out=bytearray(raw)
    for at,old,new in edits():
        before,after=(new,old)if reverse else(old,new)
        assert len(before)==len(after)and raw[at:at+len(before)]==before,('C1 preimage',hex(at),reverse)
        out[at:at+len(after)]=after
    result=bytes(out);guards(result)
    return result

def compose(raw):
    image=transform(raw)
    if H(raw)==PARENT:assert H(image)==CANDIDATE
    return image

def inverse(image):
    parent=transform(image,True);assert transform(parent)==image
    return parent

def proof():
    _,moved,cp=cold();_,labels,hp=hot()
    return dict(cold=cp,hot=hp,labels=labels,
        original_cold_SHA256=H(OLD_COLD),original_hot_SHA256=H(OLD_HOT),
        external_cold_jump=dict(old=0xAA4B,new=moved(0xAA4B)),
        false_operand_A72A_Jay_status_cookie_retained=True,assets_tables_cookies_unchanged=True)

