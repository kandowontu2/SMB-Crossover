"""Private Mario pair shots. $5C10..1B are two independent projectile lanes."""
SHOTS="""
lda $5c1e
beq @nohit
jsr @bump
lda #$00
sta $5c1e
nohit:
lda $dd
and #$40
tax
eor $5c1a
and $dd
stx $5c1a
beq @run
lda $0768
lsr a
bcs @allowed
lda $5c0e
cmp #$02
bne @run
allowed:
ldx #$01
lda $5c11
beq @free
dex
lda $5c10
bne @run
free:
lda #$04
bit $5c06
bvc @right
lda #$fc
right:
sta $5c10,x
lda $5c01
clc
adc #$04
sta $5c12,x
lda $5c02
sec
sbc #$08
sta $5c14,x
lda #$03
sta $5c16,x
lda #$00
sta $5c18,x
lda $0105
ora #$20
sta $0105
run:
lda $5c10
ora $5c11
beq @end
lda #$12
cmp $014d
bne @publish
bit $73e6
bpl @published
publish:
sta $014d
lda #$00
sta $73e6
inc $0146
published:
ldx #$01
jsr @tick
dex
jsr @tick
end:
lda $071f
sta $5c1b
rts
tick:
lda $5c10,x
beq @return
clc
adc $5c12,x
clc
adc $5c1b
sec
sbc $071f
cmp #$f8
bcs @gone
sta $5c12,x
lda $5c14,x
clc
adc #$08
jsr @tile
bne @gone
lda $0768
lsr a
bcs @check
lda $5c18,x
clc
adc #$50
sta $5c18,x
bcc @move
lda $5c16,x
cmp #$03
beq @move
inc $5c16,x
move:
lda $5c14,x
clc
adc $5c16,x
cmp #$e8
bcs @gone
sta $5c14,x
clc
adc #$0b
jsr @tile
beq @check
lda $5c16,x
bmi @gone
lda $5c14,x
clc
adc #$0b
and #$f0
sec
sbc #$0c
sta $5c14,x
lda #$fd
sta $5c16,x
lda #$00
sta $5c18,x
check:
jsr @hit
bcc @draw
gone:
lda #$00
sta $5c10,x
return:
rts
draw:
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
lda $5c14,x
sta $0200,y
lda $5c12,x
sta $0203,y
lda $0768
lsr a
bcc @ball
lda #$43
sta $0201,y
lda #$03
bne @attr
ball:
lda $0e
and #$02
ora #$bd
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
sta $5c1c
lda $5c12,x
clc
adc #$04
adc $071f
tay
lda $071d
adc #$00
and #$01
sta $5c1d
tya
lsr a
lsr a
lsr a
lsr a
clc
adc $5c1c
tay
lda $5c1d
beq @even
lda $03d0,y
jmp @filter
even:
lda $0300,y
filter:
cmp #$c2
beq @air
cmp #$00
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
sta $5c1c
lda $005d,y
sbc $071d
bne @skip
lda $5c12,x
sec
sbc $5c1c
clc
adc #$06
cmp #$14
bcs @skip
height:
lda $5c14,x
sec
sbc $00be,y
clc
adc #$0b
cmp #$14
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
; $5C1F is the probed block index within either 208-byte half.
; Rebuild the original R2/R6/R7 arguments and exact struck column.
bump:
cmp #$c0
beq @admit
cmp #$c1
beq @admit
cmp #$51
bcc @ignore
cmp #$61
bcc @admit
ignore:
rts
admit:
lda $0781
bne @ignore
lda $0753
beq @ignore
lda $5c0a
cmp #$20
bcc @ignore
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
lda $5c0b
sta $05
lda $5c1f
sec
sbc $05
sta $09
lda #$03
sta $0a
lda $5c01
clc
adc $5c09
clc
adc $071f
and #$f0
sta $75
lda $071d
adc #$00
sta $5c
and #$01
beq @column
lda $09
clc
adc #$d0
sta $09
column:
lda #$00
sta $0717
lda $5c0e
sta $075b
cmp #$01
lda #$00
rol a
eor #$01
sta $0759
lsr a
lda #$10
bcs @small
asl a
small:
clc
adc $05
sta $bd
lda $5c1e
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
"""
