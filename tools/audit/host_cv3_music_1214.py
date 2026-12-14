"""Private zero-page context and deterministic restart for the shared CV3 reader."""
from component_cv3_music_1214 import assemble,component
ZP=(0x21,0x23,0x24,0x2b,*range(0xd8,0xdc),*range(0xe0,0xf0))
START=0xaed0
def host(ids):
    core,score,labels=component(ids)
    # BF20-BF37 holds the caller, BF38-BF4F the live driver context.
    # A carries the cartridge request at Start. Initialize on its own frame.
    src=f"""
.segment "SERVICE"
Start:
 pha
 jsr Save
 lda #0
 sta $4015
 ldx #$ff
Clear:
 sta $6f3d,x
 sta $6f4d,x
 dex
 cpx #$ff
 bne Clear
 ldx #23
Reset:
 ldy Slots,x
 sta $0000,y
 dex
 bpl Reset
 lda #$98
 sta $21
 jsr ${labels[0xe227]:04x}
 pla
 jsr ${labels[0xe25f]:04x}
 jmp Done
Play:
 jsr Save
 ldx #23
Load:
 ldy Slots,x
 lda $bf38,x
 sta $0000,y
 dex
 bpl Load
 jsr ${labels[0xe24e]:04x}
Done:
 ldx #23
Restore:
 ldy Slots,x
 lda $0000,y
 sta $bf38,x
 lda $bf20,x
 sta $0000,y
 dex
 bpl Restore
 rts
Save:
 ldx #23
Push:
 ldy Slots,x
 lda $0000,y
 sta $bf20,x
 dex
 bpl Push
 rts
Slots:
 .byte {','.join(map(str,ZP))}
"""
    obj=assemble(src,{'SERVICE':(START,0xb100-START)})
    blob=obj['images']['SERVICE']
    at=START-0xa000
    assert not any(core[at:0x1100]) and not any(core[0x1f20:0x1f50])
    core[at:at+len(blob)]=blob
    return core,score,obj['symbols']
