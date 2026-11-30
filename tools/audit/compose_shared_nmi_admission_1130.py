"""Native-only common NMI admission with full owning/retirement fallbacks.

Requires the separately qualified DMC funding prefix. FE2C..FE34 belongs to
another tail component; this stage owns only FE34..FE40 in the four E aliases.
"""
from hashlib import sha256
import inspect_shared_header_pair_1130 as H
import compose_shared_dmc_funding_1130 as Funding

START,END=0xbe9f,0xbefa
PROBE=0xbcb9
DIRECT,FULL=0xfe34,0xfe3b
OLD=bytes.fromhex("a9bf8d1551688da17dbabd0101a8bd03019d0101bd020148a9009d0201a9b69d030168aaa98048a94248ada17d4cc580688da17dbabd0101a8bd03019d0101bd020148a9ce9d0201a9f09d030168aaa98048a94248ada17d4cc580")
RETURN_SOURCE=r"""
Foreign:
 lda #$bf
 sta $5115
 clc
Common:
 pla
 sta $7da1
 tsx
 lda $0101,x
 tay
 lda $0103,x
 sta $0101,x
 lda $0102,x
 pha
 lda #0
 bcc StoreLow
 lda #$ce
StoreLow:
 sta $0102,x
 lda #$b6
 bcc StoreHigh
 lda #$f0
StoreHigh:
 sta $0103,x
 pla
 tax
 jmp Tail
Done:
 sec
 jmp Common
Tail:
 lda #$80
 pha
 lda #$42
 pha
 lda $7da1
 jmp $80c5
"""
SELECTOR_SOURCE=r"""
 php
 lda $6002
 cmp #25
 bcc Direct
 cmp #33
 bcc Full
Direct:
 lda $727d
 cmp #25
 beq Full
 lda #$bf
 jmp $fe34
Full:
 jmp $fe3b
"""
FIXED_SOURCE=r"""
 plp
 sta $5115
 jmp $b448
 sei
 txa
 jmp $bcbc
"""


def off(bank,pc):return 16+bank*8192+(pc&8191)


def program():
    ret,rl=H.Asm.assemble(RETURN_SOURCE,0xde9f)
    select,sl=H.Asm.assemble(SELECTOR_SOURCE,0xbedf)
    fixed,fl=H.Asm.assemble(FIXED_SOURCE,DIRECT)
    assert len(ret)==64 and len(select)==27 and len(fixed)==12
    assert rl["Done"]==0xdecf and rl["Tail"]==0xded3
    assert sha256(ret+select+fixed).hexdigest()=="39f55587e7b4e7e4bde56bd4dfeb306ad9fe1972fe7303c400f552eaf2bb0ed9"
    return ret+select,fixed,dict(rl,**sl)


def changes():
    body,fixed,labels=program()
    rows=[(off(96,PROBE),bytes.fromhex("08788a"),bytes.fromhex("4cdfbe"),"same public NMI probe, preserve owning prologue"),
          (off(96,START),OLD,body,"fold duplicate atomic returns; common admission in exact recovered27B")]
    rows.extend((off(bank,DIRECT),b"\xff"*12,fixed,"reserved fixed NMI continuation")for bank in Funding.ALIASES)
    return rows


def funded(raw):
    for bank in Funding.ALIASES:
        assert raw[off(bank,Funding.START):off(bank,Funding.LEASE)]==Funding.PREFIX,("NMI funding prefix",bank)
    assert raw[off(127,0xf05d):off(127,0xf069)]==bytes.fromhex("ad450148a9e08d15514cb9bc")
    assert raw[off(127,0xf0ce):off(127,0xf0d3)]==bytes.fromhex("688d155160")
    assert raw[off(126,0x8043)]==0x40
    assert raw[off(126,0x80c2):off(126,0x80c9)]==bytes.fromhex("8da17d8d165160")


def transform(raw,reverse=False):
    funded(raw);out=bytearray(raw)
    for at,old,new,label in changes():
        before,after=(new,old)if reverse else(old,new)
        assert raw[at:at+len(before)]==before,("NMI preimage",label,at,reverse)
        out[at:at+len(before)]=after
    return bytes(out)


def compose(raw):return transform(raw)


def inverse(raw):return transform(raw,True)


def extents():
    return [dict(offset=at,bytes=len(old),old=old.hex(),new=new.hex(),role=label)
            for at,old,new,label in changes()]

