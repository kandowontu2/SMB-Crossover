"""Native SMB land movement in the retired Luigi dry movement profile."""
from hashlib import sha256

# $5da4 and $5db8 hold signed horizontal speed and its shared force.
# $5da6/7 hold fractional vertical velocity and position on native land.
# The row and column for a bump are retained in $5dbb.
LAND="""
lda $10
ora $11
ora $12
ora $13
ora $14
ora $15
bne @occupied
lda #$ff
sta $5dab
bne @begin
occupied:
jsr @lift
begin:
lda $0768
lsr a
bcs @classicGuest
lda $0706
beq @native
classicGuest:
lda $dd
and #$03
beq @vertical
lsr a
bne @left
sta $5da2
lda $5d9d
cmp #$f0
bcs @vertical
lda #$0d
jsr @side
bne @vertical
inc $5d9d
bne @vertical
left:
lda #$40
sta $5da2
lda $5d9d
beq @vertical
lda #$00
jsr @side
bne @vertical
dec $5d9d
vertical:
clc
rts
native:
inc $5da3
lda #$00
sta $08
lda $5d9f
ora $5da6
bne @airborne
jsr @feet
beq @airborne
inc $08
airborne:
lda $5da4
bpl @speed
eor #$ff
clc
adc #$01
speed:
sta $0a
; The host computes skid friction before updating the facing direction.
lda $5da4
asl a
lda #$00
ror a
lsr a
eor $5da2
sta $05
lda $5da0
and #$07
cmp #$05
bcc @indexOk
lda #$00
indexOk:
sta $0b
bit $dd
bpl @release
bit $5da0
bmi @horizontal
lda $08
beq @horizontal
ldx #$00
lda $0a
cmp #$09
bcc @launch
inx
cmp #$10
bcc @launch
inx
cmp #$19
bcc @launch
inx
cmp #$1c
bcc @launch
inx
launch:
stx $0b
lda @initial,x
sta $5d9f
lda #$00
sta $5da6
sta $5da7
sta $08
lda $0768
cmp #$0c
bne @horizontal
lda #$3c
sta $5db9
bne @horizontal
release:
lda $5db9
cmp #$3c
beq @horizontal
lda #$00
sta $5db9
horizontal:
lda $5da0
and #$78
ora $0b
sta $5da0
lda $dd
and #$80
ora $5da0
sta $5da0
lda $5da5
beq @timer
dec $5da5
timer:
lda $dd
and #$03
sta $04
lda $08
beq @airX
lda $04
beq @walk
lsr a
lda #$00
bcs @face
lda #$40
face:
sta $5da2
lda $5da4
bne @moving
lda $5db8
bne @runInput
; The first ground input starts with neutral moving direction. The host
; applies doubled walking friction before B can arm its run timer.
ldx #$18
stx $09
lda #$30
sta $06
lda #$01
sta $07
jmp @drive
moving:
lda $04
cmp #$02
bcs @leftInput
bit $5da4
bmi @reverse
bpl @runInput
leftInput:
bit $5da4
bpl @reverse
runInput:
bit $dd
bvc @coast
lda #$0a
sta $5da5
coast:
lda $5da5
bne @running
beq @walk
reverse:
lda $0a
cmp #$0b
bcs @walk
lda #$00
sta $5db8
sta $5da4
beq @walk
airX:
lda $04
bne @airDrive
jmp @integrateX
airDrive:
lda $0a
cmp #$19
bcc @walk
running:
ldx #$28
lda #$e4
bne @traction
walk:
ldx #$18
lda $0a
cmp #$21
lda #$98
bcc @traction
lda #$d0
traction:
stx $09
sta $06
lda #$00
sta $07
lda $05
beq @drive
asl $06
rol $07
drive:
lda $04
bne @direction
lda $5da4
beq @integrateX
bmi @plus
bpl @minus
direction:
lsr a
bcc @minus
plus:
lda $5db8
clc
adc $06
sta $5db8
lda $5da4
adc $07
cmp $09
bmi @set
lda $09
bne @set
minus:
lda $09
eor #$ff
clc
adc #$01
sta $09
lda $5db8
sec
sbc $06
sta $5db8
lda $5da4
sbc $07
cmp $09
bpl @set
lda $09
set:
sta $5da4
integrateX:
; Position remainder and acceleration are separate in SMB. Bits 3..6
; of the previous-A byte hold the horizontal sixteenths.
lda $5da0
and #$78
asl a
sta $06
lda $5da4
asl a
asl a
asl a
asl a
clc
adc $06
php
lsr a
sta $06
lda $5da0
and #$87
ora $06
sta $5da0
lda $5da4
lsr a
lsr a
lsr a
lsr a
cmp #$08
bcc @dx
ora #$f0
dx:
plp
adc #$00
beq @verticalStep
sta $09
bmi @back
forward:
lda $5d9d
cmp #$f0
bcs @halt
lda #$0d
jsr @side
bne @halt
inc $5d9d
dec $09
bne @forward
beq @verticalStep
back:
lda $5d9d
beq @halt
lda #$00
jsr @side
bne @halt
dec $5d9d
inc $09
bne @back
beq @verticalStep
halt:
lda #$00
sta $5da4
sta $5db8
verticalStep:
lda $08
beq @verticalAir
jsr @feet
beq @verticalAir
jmp @land
verticalAir:
ldx $0b
lda $5db9
beq @rising
lda $5da6
clc
adc #$40
lda $5d9f
adc #$00
bmi @rising
bit $dd
bpl @fall
dec $5db9
lda $0e
lsr a
lsr a
lsr a
and #$03
tax
lda @floatInt,x
sta $5d9f
lda @floatFrac,x
sta $5da6
lda #$00
beq @integrate
rising:
lda $5d9f
bpl @fall
bit $dd
bpl @fall
lda @rise,x
bne @integrate
fall:
lda @down,x
integrate:
sta $06
lda $5da7
clc
adc $5da6
sta $5da7
lda $5d9f
adc #$00
sta $09
lda $5da6
clc
adc $06
sta $5da6
lda $5d9f
adc #$00
bmi @store
cmp #$04
bcc @store
bit $5da6
bpl @store
lda #$04
ldx #$00
stx $5da6
store:
sta $5d9f
lda $09
beq @complete
bmi @up
downward:
jsr @feet
bne @land
inc $5d9e
lda $5d9e
cmp #$e0
bcs @land
dec $09
bne @downward
jsr @feet
beq @complete
land:
lda #$00
sta $5db9
sta $5d9f
sta $5da6
sta $5da7
lda $5da0
and #$f8
sta $5da0
complete:
sec
rts
up:
lda $5d9e
beq @land
jsr @head
sec
sbc #$01
jsr @pair
beq @free
sta $5dba
stx $5dbb
lda $05
sta $5da5
jmp @land
free:
dec $5d9e
inc $09
bne @up
beq @complete
initial:
.hex fcfcfcfbfb
rise:
.hex 20201e2828
down:
.hex 7070609090
floatInt:
.hex ff000000
floatFrac:
.hex c0004000
head:
lda $5d9e
ldy $5daa
beq @short
sec
sbc #$10
short:
rts
side:
sta $05
jsr @head
jsr @tile2
bne @done
lda $5d9e
jsr @tile2
bne @done
lda $5d9e
clc
adc #$0c
tile2:
clc
adc #$02
jmp @tile
feet:
lda $5d9e
cmp $5dab
bne @terrainFeet
lda #$01
rts
terrainFeet:
clc
adc #$10
pair:
sta $06
ldx #$02
stx $05
jsr @tile
bne @done
lda #$0b
sta $05
lda $06
tile:
cmp #$20
bcc @air
cmp #$f0
bcs @air
and #$f0
adc #$e0
sta $07
lda $5d9d
; All four X offsets are stored one low. Row addition sets carry.
adc $05
adc $071f
ldy $071d
bcc @column
iny
column:
lsr a
lsr a
lsr a
lsr a
ora $07
tax
tya
lsr a
bcc @even
lda $03d0,x
bcs @filter
even:
lda $0300,x
filter:
beq @done
cmp #$c2
beq @done
cmp #$c3
done:
rts
air:
lda #$00
rts
; Reuse the contact slot only until Draw clears it. P2 can start native
; platforms without setting P1's contact flag or moving P1 directly.
lift:
lda #$fe
sta $5dab
lda $5d9f
bpl @scanStart
rts
scanStart:
ldx #$06
nextLift:
dex
bpl @scan
rts
scan:
lda $10,x
cmp #$01
bne @nextLift
lda $17,x
cmp #$24
bcc @nextLift
cmp #$2d
bcs @nextLift
lda $a5,x
cmp #$01
bne @nextLift
lda $be,x
jsr @close
bcc @sameRow
lda $17,x
cmp #$2b
bcc @nextLift
; The two converted water rooms track the second lift independently.
lda $0755
cmp #$62
bne @paired
lda $0764
cmp #$01
beq @custom
cmp #$04
bne @paired
custom:
lda $1f,x
jmp @second
paired:
lda $be,x
eor #$80
second:
jsr @close
bcs @nextLift
sameRow:
; Player right edge relative to the platform, in world coordinates.
lda $5d9d
clc
adc #$0c
adc $071f
sta $07
lda $071d
adc #$00
tay
lda $07
sec
sbc $76,x
sta $07
tya
sbc $5d,x
bne @nextLift
lda $17,x
cmp #$2b
bcc @largeLift
lda #$22
bne @width
largeLift:
lda $1f,x
and #$e0
cmp #$60
beq @tiny
lda $0646,x
cmp #$06
beq @wide
lda #$2a
bne @width
wide:
lda #$3a
bne @width
tiny:
lda #$1a
width:
cmp $07
bcs @onLift
jmp @nextLift
onLift:
lda $06
sta $5dab
cmp $5d9e
bcc @snap
beq @snap
ldy $5d9f
bne @noLift
sec
sbc $5d9e
cmp #$03
bcs @noLift
snap:
jsr @carry
lda $06
sta $5d9e
lda #$00
sta $5d9f
sta $5da6
sta $5da7
noLift:
rts
close:
cmp #$20
bcc @outside
cmp #$f0
bcs @outside
sec
sbc #$10
sta $06
sec
sbc $5d9e
clc
adc #$02
cmp #$09
rts
outside:
sec
rts
carry:
lda $074a
ora $5d9f
bne @still
lda $17,x
cmp #$2a
beq @rightLift
cmp #$29
beq @dropLift
cmp #$28
bne @still
lda $1f,x
and #$c0
cmp #$40
bne @oscillate
ldy $73ae,x
beq @still
cpy #$04
bcs @still
dey
lda $73b7,y
bne @still
lda $7396,y
sec
sbc $739f,y
jmp @translate
; P1 already moved a shared drop lift if its collision flag is nonnegative.
dropLift:
lda $0566,x
bpl @still
txa
pha
jsr $8cdb
pla
tax
; If the platform sinks into solid terrain, leave P2 on its top edge.
lda $be,x
sec
sbc #$01
jsr @pair
beq @freeDrop
lda $06
and #$f0
bne @surface
freeDrop:
lda $06
clc
adc #$01
surface:
sec
sbc #$10
sta $06
sta $5dab
rts
rightLift:
lda $47,x
bne @inMotion
lda #$10
sta $47,x
rts
inMotion:
cmp #$10
bne @still
lda #$01
bne @translate
still:
rts
oscillate:
; Native fractional speed is unsigned magnitude in sixteenths.
; Reverse the last fractional add to recover the whole pixel step.
lda $47,x
asl a
asl a
asl a
asl a
sta $09
lda $8f,x
and #$02
beq @west
lda $05d0,x
cmp $09
bcs @stationary
lda #$01
bne @translate
west:
lda $05d0,x
clc
adc $09
bcc @stationary
lda #$ff
translate:
beq @stationary
cmp #$05
bcc @moveRight
cmp #$fc
bcc @stationary
sta $09
moveLeft:
lda $5d9d
beq @stationary
lda #$00
jsr @side
bne @stationary
dec $5d9d
inc $09
bne @moveLeft
rts
moveRight:
sta $09
carryRight:
lda $5d9d
cmp #$f0
bcs @stationary
lda #$0d
jsr @side
bne @stationary
inc $5d9d
dec $09
bne @carryRight
stationary:
rts




"""

def mount(image):
    from coop_mario_kernel import assemble
    spans=[]
    def patch(off,original,source):
        p=16+8192+off
        old=bytes.fromhex(original)
        assert image[p:p+len(old)]==old,hex(off)
        data=assemble(source,0xa000+off)
        assert len(data)<=len(old)
        image[p:p+len(old)]=data.ljust(len(old),b'\xea')
        spans.append((1,off,len(old)))
    # Preserve variant routing, including the conditional tank mount.
    patch(0x5d7,'ad0260','jmp $b957')
    patch(0x1957,'8d6a01a96e8d6c01a9a48d6d01a9ce4c5a01',"""
lda $6002
bne @old
lda $730a
beq @native
lda #$00
old:
jmp $a5da
native:
jmp $a6c1
""")
    patch(0x5f2,'4c57b9eaeaea','jsr $edf9\njmp $a6c1')
    patch(0x1923,'ad0607','rts')
    patch(0x193e,'ad0260','rts')
    start=16+78*8192+0x4b9
    old=image[start:start+0x652]
    assert sha256(old).hexdigest()=='fc7d4e44993bc4ba50d26d9165bce7c31c8394bcf4f4c51084bf59321e725481'
    from coop_land_compact import compact
    data=assemble(compact(LAND),0xc4b9)
    from coop_rejoin import worker,continue_partner
    assert 0xc4b9+len(data)==0xc9e6
    continuation=continue_partner()
    assert len(continuation)<=67
    data+=continuation.ljust(67,b'\xea')
    assert 0xc4b9+len(data)==0xca29
    # The sole farcall to LuigiSourceNativeTractionBody follows the
    # retired B93E entry above. Leave the next CB58 function intact.
    assert image[16+8192+0x193e]==0x60
    tail=image[start+0x652:start+0x652+77]
    assert sha256(tail).hexdigest()=='16388a446081b652ef7c2191aa72ea54fb154a9df4e21a4e0d814e7d060009d0'
    old+=tail
    data+=worker()
    assert len(data)<=len(old)
    image[start:start+len(data)]=data
    from coop_sky import mount as sky
    return spans+sky(image)+[(78,0x4b9,len(data))]
