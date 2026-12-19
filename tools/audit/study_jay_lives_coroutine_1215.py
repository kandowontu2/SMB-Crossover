"""Jay-only cooperative cold core inside its explicitly scoped1280B arena.

No delivery or display hook. Layout first; genuine full-transaction/yield
qualification follows. Old production composers remain immutable.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,struct
from unittest.mock import patch
from study_prince_byte_group_1215 import assemble

ROOT=Path(__file__).resolve().parents[2]
GRANT=ROOT/'docs/qa/allocations/jay-lives-coroutine-1215.json'
H=lambda b:sha256(b).hexdigest()
CORE=0xbc08

CONTEXT='''
Resume:
 php
 pha
 txa
 pha
 tya
 pha
 ldy #96
 jsr Save
 ldy #0
 jmp Load
Yield:
 php
 pha
 txa
 pha
 tya
 pha
 ldy #0
 jsr Save
 ldy #96
 jmp Load
Save:
 ldx #7
SaveZp:
 lda $03,x
 sta $bf00,y
 iny
 dex
 bpl SaveZp
 ldx #32
SaveSmc:
 lda $015a,x
 sta $bf00,y
 iny
 dex
 bpl SaveSmc
 lda $7da1
 sta $bf00,y
 iny
 tsx
 inx
 inx
 txa
 sta $bf00,y
 inx
 cpy #96
 bcc SaveCold
SaveOuter:
 lda $0100,x
 sta $be00,x
 inx
 bne SaveOuter
 rts
SaveCold:
 lda $0100,x
 sta $bd80,x
 inx
 bne SaveCold
 rts
Load:
 ldx #7
LoadZp:
 lda $bf00,y
 sta $03,x
 iny
 dex
 bpl LoadZp
 ldx #32
LoadSmc:
 lda $bf00,y
 sta $015a,x
 iny
 dex
 bpl LoadSmc
 lda $bf00,y
 jsr $80c2
 iny
 lda $bf00,y
 sta SetSp+1
 tax
 inx
 cpy #96
 bcc LoadCold
LoadOuter:
 lda $be00,x
 sta $0100,x
 inx
 bne LoadOuter
 beq SetSp
LoadCold:
 lda $bd80,x
 sta $0100,x
 inx
 bne LoadCold
SetSp:
 ldx #0
 txs
 pla
 tay
 pla
 tax
 pla
 plp
 rts
'''

READER='''
ReadFifo:
 php
 txa
 pha
WaitFifo:
 lda $bfc0
 bne FifoReady
 jsr Yield
 jmp WaitFifo
FifoReady:
 ldx $bfc1
 lda $bd00,x
 sta $bfc2
 inc $bfc1
 bne FifoReturn
 lda #0
 sta $bfc0
FifoReturn:
 pla
 tax
 plp
 lda $bfc2
 rts
OutputQuota:
 php
 dec $bfc3
 bne QuotaReady
 jsr Yield
QuotaReady:
 plp
 rts
'''


def program():
    grant=json.loads(GRANT.read_bytes())
    assert grant['ROM_packet_budget']['maximum_new_header_bytes']==1280
    context,labels=assemble(CONTEXT,CORE)
    reader,more=assemble(READER,CORE+len(context),labels)
    helper,tail=assemble('''BootOrContinue:
 cpx #48
 beq AllMounted
 pla
 pla
 jmp $b859
AllMounted:
 rts
''',CORE+len(context)+len(reader))
    code=context+reader+helper
    return code,labels|more|tail,dict(context_bytes=len(context),reader_and_quota_bytes=len(reader),
        mount_continuation_bytes=len(helper),total=len(code),available=0xbd00-CORE,
        overflow=max(0,CORE+len(code)-0xbd00),
        offsets=dict(cold_ZP=[0xbf00,0xbf08],cold_SMC=[0xbf08,0xbf29],cold_C=0xbf29,cold_SP=0xbf2a,
            outer_ZP=[0xbf60,0xbf68],outer_SMC=[0xbf68,0xbf89],outer_C=0xbf89,outer_SP=0xbf8a),
        stack='Only actual SP+1..FF; SP>=7F required by genuine typed-frame census, not arbitrary-frame acceptance. Save adjusts for its own real JSR frame. Both restored continuations are actual saved returnwords.',
        Native_A='Both scheduler callback and yield points execute with A-windowRAM1. Existing native FarCall return restores the external A-window. C-window is explicitly restored before stack return.')


def prototype(raw):
    """Real extra-page mount only. Coroutine entries remain dormant here."""
    import compose_jay_steve_byte_group_1215 as Parent
    info=Parent.inspect(raw);assert info['byte_group']
    packet=Parent.P.carrier(raw);head=bytearray(packet[:1024]);code,labels,layout=program()
    assert layout['overflow']==0
    assert packet[9787:]==b'\xff'*261
    assert head[0x2e7:0x30f]==bytes.fromhex('00c4030a0000000400c8030b0000000400cc030c0000000400d4020e0000000400d0030f4000bf03')
    # A real first row writes then independently rereads the extra page.
    # Its source index1 is physical375, never the unstaged oldA400 alias.
    extra=struct.pack('<HBBH H',0xdc00,1,1,0,256)
    assert len(extra)==8
    moved=bytes(head[0x2e7:0x400]);head[0x2e7:0x400]=extra+moved[:len(moved)-8]
    head.extend(moved[-8:])
    assert len(head)==1032
    # Only genuine opcode operands are relocated, not data that resembles one.
    import study_jay_output_loop_1215 as Graph
    for pc,op in Graph.graph(packet[:1024]).items():
        if len(op)==3:
            value=int.from_bytes(op[1:],'little')
            if 0xbb0f<=value<0xbc00:
                where=pc-0xb800+1
                # Control moved by8 too, so its own instruction positions move.
                if pc>=0xbbad:where+=8
                head[where:where+2]=(value+8).to_bytes(2,'little')
    assert head[0xbf:0xc3]==bytes.fromhex('e028d096')
    head[0xbf:0xc3]=bytes((0x20,labels['BootOrContinue']&255,labels['BootOrContinue']>>8,0xea))
    # Packed input now starts at row1+256 instead of row1+0.
    init,_=assemble('''lda #0
 sta $bad3
 inc $07
 inc $bacf
 jmp $ba36
''',0xb9ff)
    assert len(init)==13;head[0x1ff:0x20c]=init
    head.extend(code);head=head.ljust(1280,b'\xea');assert len(head)==1280
    encoded=packet[1024:9787];assert len(encoded)==8763
    provisional=bytes.fromhex('aa102014')+sha256(b'Jay coroutine mount study1215\0'+bytes(head)+encoded).digest()[:12]
    head[0x3a5:0x3b5]=provisional
    payload=bytes(head)+encoded;assert len(payload)==10043
    carrier=payload.ljust(Parent.P.CAPACITY,b'\xff');image=bytearray(raw)
    for index,page in enumerate(Parent.P.PAGES):
        at=Parent.P.CHR+page*1024;image[at:at+1024]=carrier[index*1024:(index+1)*1024]
    at=Parent.P.CHR+Parent.P.WAVE*1024+192;image[at:at+832]=carrier[9216:]
    for at in Parent.P.COOKIE_SITES[:2]:
        assert raw[at:at+16]==Parent.NEW_COOKIE;image[at:at+16]=provisional
    assert bytes(head[0x3a5:0x3b5])==provisional
    return bytes(image),dict(header=bytes(head),encoded=encoded,decoded=info['decoded'],cookie=provisional,
        original_cookie=Parent.NEW_COOKIE,labels=labels,layout=layout,used=len(payload),spare=5,
        extra_row=extra.hex(),original_header=packet[:1024])


def whole(output):
    import study_jay_steve_cold_bit_reader_1215 as S
    from collections import Counter
    raw=S.T.ROM.read_bytes();assert H(raw)=='9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'
    image,info=prototype(raw)
    counts=Counter();minimum=255
    Base=S.CPU
    class CPU(Base):
        def step(self):
            nonlocal minimum
            m=self.memory
            if m.rawtags[1]==1 and self.pc==0xb8bf and self.x==8:
                got=bytes(m.ram[1][0x1c00:0x1d00]);expected=info['header'][1024:1280]
                assert got==expected,('Extra-page before jump',[(i,x,y)for i,(x,y)in enumerate(zip(got,expected))if x!=y][:16],m.ram[1][0x1aef:0x1af7].hex(),tuple(m.rawtags))
            if m.rawtags[1]==1 and self.pc==info['labels']['BootOrContinue']:
                counts[self.x]+=1;minimum=min(minimum,self.sp)
                assert bytes(m.ram[1][0x1c00:0x1d00])==info['header'][1024:1280],'Execute only after fifth-page independent reread'
            return super().step()
    a,old=S.cold(raw,'JAY MCCRAY')
    with patch.object(S,'CPU',CPU):b,new=S.cold(image,'JAY MCCRAY')
    assert counts=={8:1,16:1,24:1,32:1,40:1,48:1},counts
    for bank in (1,2,3):
        assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie']
        b.ram[bank][0x1fe0:0x1ff0]=info['original_cookie']
    differences=[(bank,i)for bank in range(8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
    assert all(bank==1 and 0x1800<=i<0x1fe0 for bank,i in differences),differences[:32]
    native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native,native[:32]
    assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
    assert old['returns'][0]['AXYP_SP']==new['returns'][0]['AXYP_SP'],(old['returns'],new['returns'])
    q=dict(passed=True,source_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        mount_verified=True,independent_extra_page_before_execution=True,extra_row=info['extra_row'],
        original_five_rows_order_literal=True,packet_used=info['used'],packet_spare=info['spare'],
        cookie=info['cookie'].hex(),cookie_scope='Provisional private study key; no protocol/delivery qualification yet.',
        continuation_X_counts=dict(counts),minimum_SP=minimum,parent=old,candidate=new,
        actual_initialized_8WRAM_native_PPU_CHR_maps_public_AXYP_SP_exact_except_retired_kernel=True,
        scope='Actual genuine menu/Select/Start constructor plus first4Main. Extra raw256byte row uses existing two-pass source/readback. Context/FIFO entries remain dormant; no visible/yield claim yet.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_lives_coroutine_mount_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_COROUTINE_MOUNT',H(image),new['total_CPU']-old['total_CPU'],dict(counts),flush=True)
    return q


def layout(output):
    code,labels,meta=program()
    q=dict(passed=True,layout_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),grant_SHA256=H(GRANT.read_bytes()),
        temporary_core_half_open=[CORE,CORE+len(code)],code_SHA256=H(code),labels=labels,layout=meta,
        mount_plan='Prepend a sixth DirectRows record for RAM1DC00,source-row1(physical375),offset0,length256; its existing store+compare+fresh-readback passes finish before first new helper call. Original5 records retain order. SourceLow/High/BlockTable/ExpectedCookie/control shift8B; byte input begins1280.',
        scope='Code layout only; no new image emitted or CPU fixture executed. Genuine-frame roundtrip, actual fifth-page mount, source-driven full constructor yields and native-input loan remain pending.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_lives_coroutine_layout_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_COROUTINE_LAYOUT',json.dumps(meta,separators=(',',':')),flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--whole',action='store_true');a=p.parse_args()
    whole(a.output)if a.whole else layout(a.output)
