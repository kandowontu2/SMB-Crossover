"""Guarded WWF pose reuse in the existing native96 conversion envelope.

No new RAM, packet changes, art changes or skipped CHR publications. The owned
four-field key is unique across the390 real pose/facing records; the checker
proves its writers, cold miss, role reloads, public callers and interrupt ABI.
"""
from hashlib import sha256
import inspect_shared_header_pair_1130 as H

BANK=96
START,END=0xb43e,0xb547
OLD_MAP,NEW_MAP,COLD_CALL=0xb513,0xb51e,0xbfb7
BASE_SHA256="b474bf805dd5660fcc48065fcd12cb8481171177e6ba02c974ba9cc3e2b6290a"
CANDIDATE_SHA256="0b731bb8ac16c3b1bc1eaadc618cb4f58e6b0c9d9e18ef22f6f8d211dd586cdf"
OLD=bytes.fromhex("ad32c0cd42ca9002a9000aa8b944ca8d71ddb945ca8d72dd984a186901cd42ca9005ad43cab003b946ca38ed71dd8506ad34c0c5069002a900186d71dd8d71dd0a8506ad42ca0a1869026506a8b943ca4829078504b942ca1869428503a50469ca8504684a4a4a8d73dd0a0a8d2adda000b1038d70ddad3ac029018d75dda9018d74dda201ac74ddb103850629fe9d2adda5062901ac75ddf00209409d2bddac74ddc8b103ac75ddf0088505ad72dd38e5059d2dddac74ddc8c8b1039d2cddad74dd1869038d74dd8a186904aace73ddd0b3ad70ddc93a9016e93ac9129009e912186975a202d00c1869baa201d005186922a202a0008d6a01a9758d6c01a9a28d6d01a9be205a0160")
SOURCE=r"""
 ldx #0
 lda $c032
 cmp $ca42
 bcc GroupValid
 lda #0
GroupValid:
 asl a
 tay
 lda $ca44,y
 sta $06
 lda $ca45,y
 cmp $dd72
 beq WidthSame
 inx
WidthSame:
 sta $dd72
 tya
 lsr a
 sbc #$fe
 cmp $ca42
 bcc NextGroup
 lda $ca43
 bcs HaveEnd
NextGroup:
 lda $ca46,y
HaveEnd:
 sec
 sbc $06
 sta $07
 lda $c034
 cmp $07
 bcc FrameValid
 lda #0
FrameValid:
 clc
 adc $06
 cmp $dd71
 beq IndexSame
 inx
IndexSame:
 sta $dd71
 asl a
 sta $06
 lda $ca42
 asl a
 adc #2
 adc $06
 tay
 lda $ca43,y
 pha
 and #7
 sta $04
 lda $ca42,y
 clc
 adc #$42
 sta $03
 lda $04
 adc #$ca
 sta $04
 pla
 lsr a
 lsr a
 lsr a
 sta $08
 asl a
 asl a
 sta $dd2a
 ldy #0
 lda ($03),y
 cmp $dd70
 beq PageSame
 inx
PageSame:
 sta $dd70
 lda $c03a
 and #1
 cmp $dd75
 beq FaceSame
 inx
FaceSame:
 sta $dd75
 txa
 beq PageEntry
Decode:
 lda $08
 sta $dd73
 lda $dd75
 lsr a
 ror a
 lsr a
 sta $07
 ldx #1
 ldy #1
Cell:
 lda ($03),y
 sta $06
 and #$fe
 sta $dd2a,x
 lda $06
 and #1
 ora $07
 sta $dd2b,x
 iny
 lda ($03),y
 bit $07
 bvc XReady
 sta $05
 lda $dd72
 sec
 sbc $05
XReady:
 sta $dd2d,x
 iny
 lda ($03),y
 sta $dd2c,x
 iny
 inx
 inx
 inx
 inx
 dec $dd73
 bne Cell
 sty $dd74
PageEntry:
 lda $dd70
WfMapBodyPage:
 ldx #2
 cmp #58
 bcc BodyFirst
 cmp #76
 bcc BodySecond
 adc #40
 bne BodyPublish
BodyFirst:
 adc #34
 bne BodyPublish
BodySecond:
 dex
 adc #128
BodyPublish:
 ldy #0
 sta $016a
 lda #$75
 sta $016c
 lda #$a2
 sta $016d
 lda #$be
 jmp $015a
"""


def off(pc):return 16+BANK*8192+(pc&8191)


def program():
    code,labels=H.Asm.assemble(SOURCE,START)
    assert len(code)==END-START==265
    assert labels["WfMapBodyPage"]==NEW_MAP
    assert sha256(code).hexdigest()=="1c2ab5edcb7ab11ca63135bee0f3de9b4b325cba1ff72979ace3e29b93d29864"
    return code,labels


def changes():
    code,labels=program()
    return [(off(START),OLD,code,"owned compact decoder and existing-key reuse"),
            (off(COLD_CALL),bytes.fromhex("2013b5"),bytes((0x20,NEW_MAP&255,NEW_MAP>>8)),
             "only native96 external cold map entry")]


def transform(raw,reverse=False):
    image=bytearray(raw)
    for at,old,new,label in changes():
        before,after=(new,old)if reverse else(old,new)
        assert bytes(image[at:at+len(before)])==before,("WWF pose preimage",label,at)
        image[at:at+len(before)]=after
    return bytes(image)


def compose(raw):return transform(raw)


def inverse(raw):return transform(raw,True)


def extents():
    return [dict(offset=at,bytes=len(old),old_SHA256=sha256(old).hexdigest(),
                 new_SHA256=sha256(new).hexdigest(),role=label)
            for at,old,new,label in changes()]


def observer_layout():
    return dict(native_bank=96,raw_tag=224,BuildPose=START,
                original_MapBodyPage=OLD_MAP,MapBodyPage=NEW_MAP,
                ColdBody_map_call=COLD_CALL,Graphics=0xb3f1,DrawBody=END)

