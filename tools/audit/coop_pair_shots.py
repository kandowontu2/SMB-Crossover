"""Private Mario pair shots. $5DAC..$5DB7 are two independent projectile lanes."""
SHOTS="""
lda $5dba
beq @nohit
jsr @bump
lda #$00
sta $5dba
nohit:
lda $0768
and #$c5
cmp #$05
beq @end
ranged:
lda $dd
and #$40
tax
ldy $0768
cpy #$0e
bne @edge
txa
bne @allowed
beq @run
edge:
eor $5db6
and $dd
stx $5db6
beq @run
tya
lsr a
bcs @allowed
lda $5daa
cmp #$02
bne @run
allowed:
ldx #$01
lda $5dad
beq @free
dex
lda $5dac
bne @run
free:
lda #$04
bit $5da2
bvc @right
lda #$fc
right:
sta $5dac,x
lda $5d9d
clc
adc #$04
sta $5dae,x
lda $5d9e
; P2 screen X never exceeds $f0, so the preceding ADC cleared C.
adc #$f8
sta $5db0,x
lda #$03
sta $5db2,x
lda #$00
sta $5db4,x
jsr @aim
lda $0105
ora #$20
sta $0105
run:
ldx #$01
lane:
jsr @tick
dex
bpl @lane
end:
lda $071f
sta $5db7
rts
tick:
lda $5dac,x
bne @active
rts
active:
cmp #$80
bne @horizontal
lda #$00
horizontal:
clc
adc $5dae,x
clc
adc $5db7
sec
sbc $071f
cmp #$f8
bcs @gone
sta $5dae,x
lda $0768
lsr a
lda $5db0,x
bcc @terrain
clc
adc $5db4,x
cmp #$18
bcc @gone
cmp #$e8
bcs @gone
sta $5db0,x
terrain:
adc #$08
jsr @tile
bne @gone
lda $0768
lsr a
bcs @check
lda $5db4,x
adc #$50
sta $5db4,x
bcc @move
lda $5db2,x
cmp #$03
beq @move
inc $5db2,x
move:
lda $5db0,x
clc
adc $5db2,x
cmp #$e8
bcs @gone
sta $5db0,x
adc #$0b
jsr @tile
beq @check
lda $5db2,x
bmi @gone
; The tile probe retained the aligned row minus $20.
lda $09
clc
adc #$14
sta $5db0,x
lda #$fd
sta $5db2,x
lda #$00
sta $5db4,x
check:
jsr @hit
bcc @draw
gone:
lda #$00
sta $5dac,x
return:
rts
draw:
lda $013c
bne @return
ldy #$fc
find:
lda $0200,y
cmp #$f0
bcs @slot
dey
dey
dey
dey
cpy #$10
bcs @find
rts
slot:
lda $5db0,x
sta $0200,y
lda $5dae,x
sta $0203,y
lda $0768
lsr a
bcc @ball
; Slot 1 holds the shared ring. Slot 7 changes with every partner pose.
lda #$58
sta $0201,y
lda #$03
bne @attr
ball:
; DK Jr uses slots 4-6 for body and effects and leaves slot 0 unused.
; The shared world pages in slots 1-3 must stay untouched.
lda $6002
cmp #$28
beq @junior
lda #$12
sta $014d
lda #$00
sta $73e6
lda #$bd
bne @pattern
junior:
lda #$12
sta $0147
lda #$3c
pattern:
inc $0146
sta $09
lda $0e
and #$02
ora $09
sta $0201,y
lda $0e
and #$04
asl a
asl a
asl a
asl a
ora #$02
attr:
sta $0202,y
rts
tile:
cmp #$20
bcc @air
cmp #$f0
bcs @air
and #$f0
adc #$e0
sta $09
lda $5dae,x
; Valid rows $20..$e0 plus $e0 always set carry.
adc #$03
adc $071f
tay
lda $071d
adc #$00
lsr a
php
tya
lsr a
lsr a
lsr a
lsr a
clc
adc $09
tay
plp
bcc @even
lda $03d0,y
jmp @filter
even:
lda $0300,y
filter:
beq @solid
cmp #$c2
beq @solid
cmp #$c3
solid:
rts
air:
lda #$00
rts
hit:
ldy #$05
next:
lda $0010,y
beq @skip
lda $0017,y
cmp #$2d
beq @state
cmp #$15
bcs @skip
cmp #$06
bne @state
lda $001f,y
cmp #$02
bcs @skip
state:
lda $001f,y
and #$20
bne @skip
lda $00a5,y
cmp #$01
bne @skip
lda $0076,y
sec
sbc $071f
sta $09
lda $005d,y
sbc $071d
bne @skip
lda $5dae,x
sec
sbc $09
bcs @rightOf
cmp #$fa
bcc @skip
bcs @height
rightOf:
cmp #$0e
bcs @skip
height:
lda $5db0,x
sec
sbc $00be,y
bcs @below
cmp #$f5
bcs @impact
bcc @skip
below:
cmp #$09
bcc @impact
skip:
dey
bpl @next
clc
rts
impact:
txa
pha
lda $04
pha
lda $0d
pha
sty $04
tya
tax
jsr $9a8f
pla
sta $0d
pla
sta $04
pla
tax
sec
rts
; $5dbb is the probed block index within either 208-byte half.
; Rebuild the original R2/R6/R7 arguments and exact struck column.
bump:
cmp #$51
bcc @ignore
cmp #$61
bcc @admit
and #$fe
cmp #$c0
beq @admit
ignore:
rts
admit:
lda $0781
bne @ignore
lda $0753
beq @ignore
; Roof and air are already excluded by the metatile admission above.
lda $75
pha
lda $5c
pha
lda $bd
pha
lda $8e
pha
lda $0759
pha
lda $075b
pha
lda $0717
pha
lda $0d
pha
; Both motion paths save the packed collision index. R2 is volatile
; after a native land probe and may still hold the horizontal offset.
lda $5dbb
and #$0f
sta $09
eor $5dbb
sta $05
lda #$03
sta $0a
lda $5d9d
; The shared collision probe stores its X offset one low.
sec
adc $5da5
; Screen X <= $f0 plus probe offset <= $0c leaves carry clear.
adc $071f
and #$f0
sta $75
lda $071d
adc #$00
sta $5c
lsr a
bcc @column
lda $09
; Odd page supplies the final +1.
adc #$cf
sta $09
column:
ldx #$00
stx $0717
lda $5daa
sta $075b
bne @large
inx
large:
stx $0759
lda #$10
dex
beq @small
asl a
small:
clc
adc $05
sta $bd
lda $5dba
jsr $9ef5
pla
sta $0d
pla
sta $0717
pla
sta $075b
pla
sta $0759
pla
sta $8e
pla
sta $bd
pla
sta $5c
pla
sta $75
rts
; Straight shots use the fireball fraction byte as a signed Y step.
; $80 marks an active vertical lane with zero horizontal displacement.
aim:
lda $dd
and #$0c
bne @aiming
rts
.org ab84
aiming:
ldy $0768
cpy #$83
bcc @flat
cpy #$87
beq @beam
bcs @flat
; Down with no horizontal input only works in midair.
lda $dd
and #$03
bne @diagonal
lda $5d9f
bne @vertical
beam:
lda $dd
and #$08
beq @flat
vertical:
lda #$80
sta $5dac,x
ldy #$04
bne @sign
diagonal:
lda $5dac,x
bmi @aimLeft
dec $5dac,x
bne @three
aimLeft:
inc $5dac,x
three:
ldy #$03
sign:
lda $dd
and #$08
beq @save
tya
eor #$ff
tay
iny
save:
tya
sta $5db4,x
flat:
rts
"""

COINS="""
jsr $a985
jsr $ac55
collect:
; RemoveCoin_Axe takes over buffer 2. Never replace a pending transfer.
lda $0774
beq @coinReady
rts
coinReady:
lda $5d9d
clc
adc #$08
adc $071f
tax
lda $071d
adc #$00
and #$01
beq @firstPage
lda #$d0
firstPage:
sta $09
txa
lsr a
lsr a
lsr a
lsr a
ora $09
sta $09
lda #$03
sta $0a
lda $5d9e
clc
adc #$08
jmp @row
.org ac0b
row:
cmp #$20
bcc @skipCoin
cmp #$f0
bcs @skipCoin
and #$f0
adc #$e0
tay
lda ($09),y
jsr $9d83
bcs @credit
lda $5daa
beq @skipCoin
tya
sec
sbc #$10
bcc @skipCoin
tay
lda ($09),y
jsr $9d83
bcc @skipCoin
credit:
sty $05
lda $0d
pha
jsr $9d2b
pla
sta $0d
skipCoin:
rts
"""
