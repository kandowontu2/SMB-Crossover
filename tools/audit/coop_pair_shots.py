"""Private Mario pair shots. $5C10..1B are two independent projectile lanes."""
SHOTS="""
lda $dd
and #$40
tax
eor $5c1a
and $dd
stx $5c1a
and #$40
beq @run
lda $5c0e
cmp #$02
bne @run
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
ldx #$00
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
sta $0202,y
rts
tile:
cmp #$20
bcc @air
cmp #$f0
bcs @air
and #$f0
sec
sbc #$20
sta $5c1c
lda $5c12,x
clc
adc #$04
clc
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
"""
