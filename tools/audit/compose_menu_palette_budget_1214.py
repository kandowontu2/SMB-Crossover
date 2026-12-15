"""Source-funded initialized-menu palette queue normalization.

Reuses only the existing153B shadow-drop and228B merge functions. The
palette invariants and actual coupled caller/ISR proofs are separate gates.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json
import compose_lives_menu_portraits_1214 as Compiler
import compose_shared_ui_preview_1214 as Shared

H=lambda b:sha256(b).hexdigest()
off=Compiler.off
OLD=bytes.fromhex('adae04c906b0034ccbbc38e9068503aabdaf04c93ff00160bdb004c911d079bdb104c903d072a200e403b06cbdaf04c93fd057bdb004c910f0034c30bbbdb104c901f004c904d0421869038504bdb20448a50338e504850320b0bda603a9109db004a9049db104bdb4049db504bdb3049db404bdb2049db304689db204a9009db604eeae04a2004c5bbcbdb104a8e8e8e8e888d0fc4c5bbc60a200ecae0490034cafbdbdaf04c93ff0034ca1bdbdb004c910d050bdb104c901f0034ca1bdbdb304c93ff0034ca1bdbdb404c911f0034ca1bdbdb504c903f0034ca1bda9049db104bdb6049db304bdb7049db404bdb8049db5048a186907aaa903850420b0bda2004ccebcc91dd066bdb104c903d05fbdb504c93fd058bdb604c919d051bdb704c903d04abdb20448bdb30448bdb40448a9199db004a9079db104bdb8049db204bdb9049db304bdba049db404a90f9db504689db804689db704689db6048a18690aaaa902850420b0bda2004ccebcbdb104a8e8e8e8e888d0fc4ccebc60')
assert len(OLD)==381 and H(OLD)=='3d57ab11108772cd5cbdb136a9401a78db076b235ba27474e9ec4278386fb599'
PRED_PC=0xbb5f
OLD_PRED=bytes.fromhex('ad7107d01dad0773c902d016ad7407d011')
NEW_PRED=bytes.fromhex('ad07734902f002490a0d71070d7407d011')
assert len(OLD_PRED)==len(NEW_PRED)==17
SOURCE='''
.segment "DROP"
Drop:
ldx #0
Scan:
cpx $04ae
bcc Command
rts
Command:
lda $04af,x
cmp #$3f
bne Next
lda $04b0,x
cmp #$10
beq Backdrop
cmp #$19
bne Next
lda $04b1,x
cmp #3
bne Next
jsr P2Constant
bne Next
lda #6
bne Delete
Backdrop:
lda $6002
beq Next
lda $04b2,x
cmp #$0f
bne Next
lda $04b1,x
cmp #1
beq Whole
cmp #4
bne Next
lda #$11
sta $04b0,x
lda #3
sta $04b1,x
txa
clc
adc #3
tax
lda #1
bne Delete
Whole:
lda #4
Delete:
sta $04
jsr $bdb0
ldx #0
beq Scan
Next:
txa
clc
adc $04b1,x
adc #3
tax
jmp Scan

P2Constant:
lda $04b2,x
eor #$16
bne ConstantDone
lda $04b3,x
eor #$30
bne ConstantDone
lda $04b4,x
eor #$27
ConstantDone:
rts

.segment "MERGE"
Merge:
jmp Shadow
Adjacent:
ldx #0
ALoop:
cpx $04ae
bcc ACommand
rts
ACommand:
lda $04af,x
cmp #$3f
bne ANext
lda $04b0,x
cmp #$10
bne ANext
lda $04b1,x
cmp #1
bne ANext
lda $04b4,x
cmp #$11
bne ANext
lda $04b5,x
cmp #3
bne ANext
lda #4
sta $04b1,x
txa
clc
adc #4
tax
lda #3
sta $04
jsr $bdb0
ldx #0
beq ALoop
ANext:
txa
clc
adc $04b1,x
adc #3
tax
jmp ALoop
Shadow:
lda $04ae
cmp #6
bcc Adjacent
sec
sbc #6
sta $03
tax
lda $04af,x
cmp #$3f
bne Adjacent
lda $04b0,x
cmp #$11
bne Adjacent
lda $04b1,x
cmp #3
bne Adjacent
ldx #0
SLoop:
cpx $03
bcc SCommand
jmp Adjacent
SCommand:
lda $04af,x
cmp #$3f
bne SNext
lda $04b0,x
cmp #$11
beq Earlier
cmp #$15
bne SNext
jmp AppendP1
Earlier:
lda $04b1,x
cmp #3
bne SNext
lda #6
sta $04
lda $03
sec
sbc #6
sta $03
jsr $bdb0
ldx #0
beq SLoop
SNext:
txa
clc
adc $04b1,x
adc #3
tax
jmp SLoop
AppendP1:
ldy $04ae
lda #$0f
sta $04af,y
lda $04b2,x
sta $04b0,y
lda $04b3,x
sta $04b1,y
lda $04b4,x
sta $04b2,y
lda #0
sta $04b3,y
lda #7
sta $04ab,y
tya
clc
adc #4
sta $04ae
lda #6
sta $04
jmp $bdb0
'''

@lru_cache(None)
def program():
    compiler=Compiler.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    p=compiler.assemble(SOURCE,{'DROP':(0xbc33,153),'MERGE':(0xbccc,228)})
    return dict(drop=p['images']['DROP'],merge=p['images']['MERGE'],symbols=p['symbols'])

def transform(raw,reverse=False):
    raw=bytes(raw);p=program();replacement=p['drop'].ljust(153,b'\xea')+p['merge'].ljust(228,b'\xea')
    out=bytearray(raw)
    for pc,before,after in((0xbc33,OLD,replacement),(PRED_PC,OLD_PRED,NEW_PRED)):
        if reverse:before,after=after,before
        at=off(66,pc);actual=raw[at:at+len(before)]
        if actual==after:continue
        assert actual==before,('Exact existing menu postprocessor preimage',hex(pc),H(actual),H(before))
        out[at:at+len(before)]=after
    old=Shared.program()['image'];new=bytearray(old);new[19]=0x50;new[24]=0xbb
    assert old[18:25]==bytes.fromhex('a9d58d6c01a9aa')
    at=off(111,Shared.ORIGIN);actual=raw[at:at+34]
    if actual==bytes([255])*34:pass
    else:
        before,after=(bytes(new),old)if reverse else(old,bytes(new))
        if actual!=after:
            assert actual==before,('Exact shared preview worker',H(actual),H(before))
            out[at:at+34]=after
    assert out[1048592:]==raw[1048592:]
    return bytes(out)

def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Compiler.ROM.read_bytes();p=program();image=compose(raw);assert inverse(image)==raw and compose(image)==image
    q=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),bytes=[len(p['drop']),len(p['merge'])],capacities=[153,228],
        symbols=p['symbols'],scope='Unqualified exact reversible owned-function composition. Requires initialized menu palette invariants, all101 coupled producers, native/busyIRQ cuts and physical late-mask controls before adoption.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['menu_palette_budget_component_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print(json.dumps(q,separators=(',',':')))

if __name__=='__main__':main()
