"""Private 6502 prototype. E-window audio alias use still requires qualification."""
from coop_pair_shots import SHOTS
from coop_second_guest import GUEST,records,PROTO
from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU

def assemble(source,base):
    # Absolute labels only. Check branch reach before py65 can truncate it.
    asm=Assembler(MPU())
    labels={}
    for final in (False,True):
        out=bytearray()
        for line in source.strip().splitlines():
            line=line.partition(';')[0].strip()
            if not line:continue
            pc=base+len(out)
            if line.startswith('.org '):
                target=int(line[5:],16)
                assert pc<=target,(hex(pc),hex(target))
                out.extend(bytes([0xea])*(target-pc))
                continue
            if line.endswith(':'):
                if not final:assert line[:-1] not in labels,('duplicate label',line)
                labels[line[:-1]]=pc
                continue
            if line.startswith('.hex '):
                out.extend(bytes.fromhex(line[5:]))
                continue
            if '@' in line:
                op,key=line.split('@')
                key,_,suffix=key.partition(',')
                addr=labels[key] if final else pc
                if op.startswith('b'):assert -128<=addr-pc-2<=127,line
                line=op+f'${addr:04x}'+(','+suffix if suffix else '')
            out.extend(asm.assemble(line,pc))
    return out

def probe(parent):
    image=bytearray(parent)
    # The Pit entry at BE28 jumps to its replacement at DDE6. Relocate the
    # lead form query into its retired body, keeping the entire call in A30
    # even when different DMC pages occupy E. All internal branches are local.
    base=16+30*8192
    query=bytes.fromhex('adfd6b f004 ad016c 60 8d6a01 a9cb 8d6c01 a9a6 8d6d01 a986 205a01 60')
    at=16+127*8192+0xb68
    assert image[at:at+28]==query
    assert image[base+0x1dbb:base+0x1dbe]==bytes.fromhex('2068eb')
    assert image[base+0x1e28:base+0x1e50]==bytes.fromhex('4ce6dd')+bytes([234])*37
    image[base+0x1dbb:base+0x1dbe]=bytes.fromhex('202bbe')
    image[base+0x1e2b:base+0x1e47]=query
    hook=16+126*8192+0x41a
    old=bytes.fromhex('ad3b01 f007 ad3c01 c90d 9019 8d6a01 a9b4 8d6c01 a9a7 8d6d01 a9d6 205a01 a900 8d3c01 f003 ee3c01 a900 8d3b01')
    assert image[hook:hook+len(old)]==old
    dispatch=assemble(DISPATCH,0x841a)
    assert len(dispatch)<=len(old)
    assert len(assemble(WRAPPER.split('simulate:')[0],0xa98f))==20
    image[hook:hook+len(old)]=dispatch.ljust(len(old),b'\xea')
    mount(image,43,SOURCE)
    mount(image,110,SHOTS)
    mount(image,119,GUEST)
    mount(image,120,PROTO)
    return bytes(image)

def mount(image,bank,source):
    assert bank in (43,109,110,119,120)
    start=16+bank*8192+0x880
    reference=16+127*8192+0x880
    code=assemble(source,0xa880)
    if bank==119:
        assert len(code)<=256
        code=code.ljust(256,b"\xea")+records(image)
    if bank==120:
        # A920 selector moved to A125. Its 61 bytes end before EXTRA offsets.
        from coop_smb2 import records as smb2_records
        code[0xa0:0xdd]=smb2_records(image)[1]
        assert len(code)<=229,len(code)
        code=code.ljust(229,b"\xea")+assemble(EXCHANGE,0xa965)
        assert len(code)<=256
        code=code.ljust(256,b"\xea")+bytes.fromhex('24241418140c1815 23240219 233904')
        code.extend(assemble(WRAPPER,0xa98f))
        assert len(code)<=320,len(code)
        code=code.ljust(320,b"\xea")
    if bank in (119,120):
        from coop_second_guest import guest_extensions
        end=0xb42 if bank==119 else 0x9c0
        for off,data in guest_extensions(image,bank):
            assert off>=end,(hex(off),hex(end))
            if off==0x9c0:assert len(data)<=220
            end=off+len(data)
            assert end<=0xbcc or 0xc0b<=off<end<=0xd0a,hex(end)
            a,b=start+off-0x880,reference+off-0x880
            assert image[a:a+len(data)]==image[b:b+len(data)]
            image[a:a+len(data)]=data
    limit={43:0xd0a,110:0xbcc}.get(bank,0xb42)
    assert len(code)<=limit-0x880,len(code)
    if bank==110:
        # P1's extended-guest renderer calls EB68 while DMC maps E110.
        lo,hi=0xb68-0x880,0xb84-0x880
        assert code[lo:hi]==bytes([234])*(hi-lo)
        code[lo:hi]=image[reference+lo:reference+hi]
    if bank==43:
        # PRG29 calls the seven original nine-byte audio leaves through E.
        # Never let an enlarged pre-gap routine be silently truncated.
        assert code[0xbcc-0x880:0xc0b-0x880]==bytes([234])*63
        assert len(code)<=0xd0a-0x880,len(code)
        for lo,hi in ((0x880,0xbcc),(0xc0b,0x880+len(code))):
            a,b=lo-0x880,hi-0x880
            assert image[start+a:start+b]==image[reference+a:reference+b]
            image[start+a:start+b]=code[a:b]
        return
    assert image[start:start+len(code)]==image[reference:reference+len(code)]
    image[start:start+len(code)]=code

# The draw throttle retains OAM, but both controllers still get an update.
DISPATCH="""
lda $013b
beq @render
lda $013c
cmp #$0d
bcs @render
inc $013c
lda #$a3
bne @target
render:
sta $016a
lda #$8f
target:
sta $016c
lda #$a9
sta $016d
lda #$f8
jsr $015a
lda #$00
sta $013b
"""

# The vehicle weapons never use the melee block map. Exchange all 33 bytes
# twice, including when the partner falls, respawns or skips rendering.
EXCHANGE="""
lda $6002
cmp #$12
bne @done
ldx #$20
swap:
lda $5d9c,x
ldy $6d9c,x
sta $6d9c,x
tya
sta $5d9c,x
dex
bpl @swap
done:
rts
"""

WRAPPER="""
; Dispatch has already set $016a for the original draw FarCall.
lda #$b4
sta $016c
lda #$a7
sta $016d
lda #$d6
jsr $015a
lda #$00
sta $013c
simulate:
lda $0767
cmp #$c2
bne @done
jsr $a965
lda #$80
sta $016c
lda #$a8
sta $016d
lda #$ab
jsr $015a
jmp $a965
done:
rts
"""

SOURCE="""
lda $0f
; Keep the partner active through P1's death arc. State six is
; the final update before PlayerLoseLife disables the screen.
cmp #$06
beq @step
cmp #$08
bcs @active
reset:
; The partner is hidden during scripted movement. Release the camera.
sta $5d9d
lda #$00
sta $5d9c
leave:
rts
active:
lda #$c2
cmp $5d9c
beq @step
sta $5d9c
jsr @respawn
txa
clc
adc #$18
sta $5d9d
lda #$00
ldx #$1d
clear:
cpx #$0c
beq @next
sta $5d9e,x
next:
dex
bne @clear
lda $071f
sta $5db7
sta $5da1
step:
lda $5d9d
clc
adc $5da1
sec
sbc $071f
cmp #$f1
bcc @keep
; Never move a live partner to the leader on a camera boundary.
lda #$00
keep:
sta $5d9d
lda $071f
sta $5da1
lda $7da1
pha
lda #$ce
sta $7da1
sta $5116
jsr $ca29
pla
sta $7da1
sta $5116
bcc @vertical
lda $5d9e
cmp #$e0
bcc @nativeDone
rts
nativeDone:
jmp @draw
vertical:
bit $dd
bpl @edge
bit $5da0
bmi @edge
; Native swim flag selects strokes, but only pad 2 supplies the edge.
ldx $0706
beq @land
lda #$fd
bne @launch
land:
lda $5d9f
bne @edge
jsr @feet
beq @edge
lda #$f9
launch:
sta $5d9f
edge:
inc $5da3
lda $dd
sta $5da0
; Only Peach arms this countdown. Keep horizontal motion and contact
; checks active while A is held at the apex, before gravity resumes.
bpl @gravity
lda $5db9
beq @gravity
lda $5d9f
bne @gravity
dec $5db9
bpl @draw
gravity:
lda $5da3
and #$03
bne @move
lda $5d9f
ldx $0706
beq @dry
cmp #$01
bpl @move
dry:
cmp #$06
beq @move
inc $5d9f
move:
lda $5d9f
bmi @rise
bne @count
lda #$01
count:
sta $09
fall:
jsr @feet
bne @floor
dropPixel:
inc $5d9e
lda $5d9e
cmp #$e0
bcc @more
rts
more:
cmp $5dab
beq @floor
dec $09
beq @draw
; Feet are Y+16. Probe again only at the next row.
and #$0f
beq @fall
bne @dropPixel
rise:
sta $09
up:
lda $5d9e
beq @stop
jsr @head
sec
sbc #$01
jsr @pair
beq @freeHead
sta $5dba
stx $5dbb
bne @stop
freeHead:
dec $5d9e
inc $09
beq @draw
; The next head probe is Y-1 or Y-17.
lda $5d9e
and #$0f
bne @freeHead
beq @up
floor:
inc $5da4
stop:
jsr @resetV
draw:
lda $0768
and #$c5
cmp #$05
bne @normalContact
jsr @swordTick
normalContact:
jsr @contact
; A hit at minimum power underflows once. Both lethal paths leave
; feet at $e0 for the C78 lifecycle worker on the next update.
bit $5daa
bpl @alive
inc $5daa
lda #$e0
sta $5d9e
rts
alive:
; Both destination renderers immediately load $013c and ignore FarCall A.
lda #$80
sta $016c
lda #$a8
sta $016d
lda $0768
and #$9f
cmp #$15
lda #$f7
adc #$00
jmp $015a
head:
lda $5d9e
ldy $5daa
beq @short
sec
sbc #$10
short:
rts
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
sta $5da6
ldx #$02
stx $5da5
jsr @tile
bne @done
lda #$0b
sta $5da5
lda $5da6
tile:
cmp #$20
bcc @air
cmp #$f0
bcs @air
and #$f0
adc #$e0
sta $5da7
lda $5d9d
; All four X offsets are stored one low. Row addition sets carry.
adc $5da5
adc $071f
ldy $071d
bcc @column
iny
column:
lsr a
lsr a
lsr a
lsr a
ora $5da7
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

; P2 contact after the shared enemy step. Use native shell states and
; speeds without calling EnemyFacePlayer, which always targets P1.
contact:
ldx $5dab
lda #$00
sta $5dab
lda $5da8
beq @check
dec $5da8
rts
check:
inx
bne @actors
rts
actors:
ldx #$05
enemy:
lda $10,x
cmp #$01
bne @skip
live:
lda $17,x
cmp #$2e
beq @item
cmp #$33
beq @shell
cmp #$16
bcs @skip
cmp #$06
beq @walker
tay
lda @policy,y
beq @skip
shell:
lda $1f,x
and #$20
bne @skip
beq @common
walker:
lda $1f,x
cmp #$02
bcc @common
skip:
dex
bpl @enemy
returnTouch:
rts
item:
lda $1f,x
bpl @skip
lda $34,x
; Leave stars and lead-specific drops alone until their partner handlers exist.
cmp #$03
beq @common
lsr a
bne @skip
common:
lda $a5,x
cmp #$01
bne @skip
lda $76,x
; Successful page comparison already set carry.
sbc $071f
sta $5da9
lda $5d,x
sbc $071d
bne @skip
lda $0768
and #$c5
cmp #$05
bne @touch
jsr @swordHit
bcs @returnTouch
touch:
lda $5da9
sec
sbc $5d9d
bcs @positive
eor #$ff
adc #$01
positive:
cmp #$0d
bcs @skip
lda $5d9e
clc
adc #$0f
sec
sbc $be,x
bcc @skip
cmp #$1e
bcc @overlap
ldy $5daa
beq @skip
cmp #$2e
bcs @skip
overlap:
ldy $17,x
cpy #$2e
bne @actor
; $0766 is P2's reserve count after the menu commits. Saturate before
; the sign bit, which marks an eliminated partner.
lda $34,x
cmp #$03
bcc @growth
inc $0766
bpl @queueItem
dec $0766
bpl @queueItem
growth:
adc #$01
cmp $5daa
bcc @queueItem
sta $5daa
queueItem:
inx
stx $5dab
rts
actor:
; Y becomes a contact category. Cannon and frenzy Bills share a rule.
pha
cpy #$33
bne @class
ldy #$08
class:
lda @policy,y
tay
pla
cpy #$03
beq @sideHit
stompable:
; A stomp can leave the feet inside the top pixels for another update.
; Let the upward bounce separate before testing the shell or demoted walker.
cmp #$08
bcs @bodyHit
bit $5d9f
bpl @bodyHit
jmp @skip
bodyHit:
cpy #$01
bne @testStomp
ldy $1f,x
bmi @movingShell
cpy #$02
bcc @testStomp
jmp @kick
movingShell:
; Ignore the trailing edge after a kick, even while falling onto it.
pha
lda $5da9
cmp $5d9d
lda $47,x
bcc @leftSide
bmi @approach
bpl @depart
leftSide:
bpl @approach
depart:
pla
rts
approach:
pla
ldy #$01
testStomp:
cmp #$08
bcs @sideHit
lda $5d9f
beq @sideHit
bmi @sideHit
jmp @eligible
sideHit:
jmp @hurt
swordHit:
ldy $5dac
beq @miss
lda $5dad
bne @miss
lda $17,x
cmp #$2e
beq @miss
cmp #$15
beq @miss
lda $5da9
sec
sbc $5d9d
bit $5da2
bvs @facingLeft
bcc @miss
bcs @reach
facingLeft:
bcs @miss
eor #$ff
adc #$01
reach:
cmp #$04
bcc @miss
cmp #$16
bcc @level
cpy #$08
bcc @miss
cmp #$1e
bcc @level
ldy $0768
cpy #$0d
bne @miss
cmp #$2c
bcs @miss
level:
lda $5d9e
clc
adc #$0b
sec
sbc $be,x
cmp #$17
bcs @miss
strike:
inc $5dad
lda $04
pha
lda $0d
pha
stx $04
jsr $9a8f
pla
sta $0d
pla
sta $04
sec
rts
miss:
clc
rts
.org ac0b
eligible:
cpy #$04
bcs @defeat
lda $17,x
cmp #$0e
bcs @demote
lda #$04
sta $1f,x
lda #$10
ldy $076f
beq @timer
lda #$0b
timer:
sta $0793,x
lda #$01
bne @bounce
demote:
and #$01
sta $17,x
lda #$00
sta $1f,x
sta $8f,x
sta $0603,x
lda #$08
jsr @face
lda #$03
bne @bounce
kick:
tya
ora #$80
sta $1f,x
lda #$30
jsr @face
lda #$03
ldy #$08
bne @score
bounce:
ldy #$fc
sty $5d9f
ldy #$04
score:
sta $010d,x
tya
ora $0105
sta $0105
lda $5da9
sta $0114,x
lda $be,x
sta $011b,x
lda #$30
sta $0129,x
rts
defeat:
lda #$20
sta $1f,x
dec $be,x
dec $be,x
lda #$00
sta $8f,x
sta $0603,x
sta $47,x
lda #$fd
sta $5d9f
tya
; CPY at eligible supplied carry. DEC and the stores preserve it.
sbc #$04
ldy #$04
bne @score
hurt:
lda #$40
sta $5da8
dec $5daa
rts
respawn:
ldx $0571
stx $5d9d
lda $bd
clc
adc #$10
; Keep feet at or above the first solid row when rejoining on a roof.
cmp #$10
bcs @inside
lda #$10
inside:
sta $5d9e
resetV:
lda #$00
sta $5d9f
sta $5db9
rts
face:
ldy $5da9
cpy $5d9d
ldy #$01
bcs @speed
iny
eor #$ff
adc #$01
speed:
sta $47,x
tya
sta $053f,x
rts
; $00 ignores non-actors, 1 shell, 2 walker/wing, 3 contact damage,
; 4 + native popup index for airborne foes defeated by a stomp.
policy:
.hex 01010101000a020a0600030303030202020903000603
swordTick:
lda $5dac
beq @press
dec $5dac
press:
lda $dd
and #$40
tax
eor $5db6
and $dd
stx $5db6
beq @idle
lda $5dac
bne @idle
sta $5dad
lda #$0c
sta $5dac
idle:
rts

"""

# Slot 7 avoids CV3 projectiles in slot 5. The active P2 record at
# $5D9C..$5DBC fits between Zelda II caches. Vehicles exchange it above.
# Keep $5d9e at the lower
# row so growth and shrinking never change the feet or floor probes.
DRAW="""
jsr $ab92
sta $016a
lda #$80
sta $016c
lda #$a8
sta $016d
lda #$ee
jmp $015a
body:
ldx $5dab
beq @render
dex
jsr @collect
render:
lda $013c
bne @retained
ldy $0768
tya
lsr a
bcc @brother
retained:
rts
brother:
; Index one of five poses in the lower or upper half of the pair table.
lda #$04
ldx $5d9f
bne @index
lda $dd
and #$03
beq @index
lda $5da3
lsr a
lsr a
and #$03
bne @index
lda #$02
index:
cpy #$0e
beq @firstPlayer
cpy #$0a
bcc @stock
tax
lda #$00
cpy #$0c
bne @small
tya
small:
sta $5dbc
lda #$01
sta $73ee
lda #$d4
cpy #$10
bcc @mushroom
beq @pageTwo
; Celeste and Madeline use the unused upper row of small Luigi.
txa
adc #$09
tax
sec
lda #$f8
sbc $0768
pageTwo:
ldy #$82
bne @direct
mushroom:
txa
adc #$14
tax
lda #$86
cpy #$0c
bcc @first
lda #$8d
first:
cpx #$18
adc #$00
ldy #$83
direct:
sty $73e7
sta $014e
inc $0146
; CPY left carry set for Sunny. Mushroom page ADC always clears it.
txa
rol a
asl a
bcc @cursor
stock:
; Only Mario (0) and Luigi (8) reach here with carry clear.
dey
bmi @firstPlayer
adc #$0a
firstPlayer:
clc
ldy $5daa
sty $5dbc
beq @mario
adc #$05
mario:
tax
lda @banks,x
bank:
ldy #$00
; firstPlayer cleared carry and adding five cannot overflow.
bcc @direct
cursor:
tay
ready:
ldx #$10
scan:
lda $0200,x
and $0204,x
cmp #$f0
bcc @next
lda $5dbc
beq @found
cpx #$f4
bcs @next
lda $0208,x
and $020c,x
cmp #$f0
bcs @found
next:
inx
inx
inx
inx
cpx #$fc
bcc @scan
rts
found:
lda $5d9e
sta $0200,x
sta $0204,x
jsr @row
lda $5dbc
beq @finish
lda $5d9e
sec
sbc #$10
sta $0200,x
sta $0204,x
row:
lda $5d9d
bit $5da2
bvs @flip
sta $0203,x
clc
adc #$08
sta $0207,x
bne @pieces
flip:
sta $0207,x
clc
adc #$08
sta $0203,x
pieces:
jsr @piece
piece:
lda @poses,y
pha
ora #$c1
sta $0201,x
pla
and #$c0
ora #$01
eor $5da2
sta $0202,x
iny
inx
inx
inx
inx
finish:
rts
collect:
; Erase leaves PowerUpType intact. Start P2's 1-Up popup one tick
; below the $2b trigger, which would also award P1 a life.
jsr $8d2f
ldy #$30
lda $34,x
cmp #$03
lda #$06
bcc @reward
ldy #$2a
lda #$0b
reward:
sta $010d,x
tya
sta $0129,x
lda #$20
bcc @sound
asl a
sound:
ora $0104
sta $0104
lda $5da9
sta $0114,x
lda $be,x
sta $011b,x
rts
"""

def pair_tables():
    """Pack flip bits above the six-bit tile offset. Slot 7, feet first."""
    from pathlib import Path
    import re
    luigi=Path('src/luigi_metasprites.inc').read_text()
    banks=bytearray()
    poses=bytearray()
    for guest in (False,True):
        for large in (0,1):
            for i,name in enumerate(('STAND','WALK1','WALK2','WALK3','JUMP')):
                if guest:
                    body=luigi.split(f'XgLUIGI{large}_{name}Right:',1)[1].split('XgLUIGI',1)[0]
                    parts=[(int(t,16),int(a,16)) for t,a in re.findall(
                        r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..)',body)]
                    banks.append(0xde if large and i else 0xdd)
                else:
                    t=(0,4,8,12,20)[i]
                    parts=[(t,0),(t+2,0)]
                    if large:parts.extend([(t+32,0),(t+34,0)])
                    banks.append(16 if large else 18)
                assert len(parts)==2+2*large
                for tile,flags in parts[2:]+parts[:2]:
                    assert tile<64 and tile%2==0 and flags&3==0
                    poses.append(tile|flags)
                if not large:poses.extend(bytes(2))
    # Sunny's five small poses occupy the unused upper cells of small Mario.
    sunny=Path('src/sunny_art.inc').read_text()
    for i,frame in enumerate((0,3,4,3,5)):
        body=sunny.split(f'SunnyFrame{frame}R:',1)[1].split('SunnyFrame',1)[0]
        tiles=bytes(int(t,16) for t in re.findall(r'MetaspriteVramOffset\{\$(..)\}',body))
        assert len(tiles)==2 and tiles[1]==tiles[0]+2
        poses[4*i+2:4*i+4]=tiles
    for i,t in enumerate((44,0,4,8,16)):
        poses[42+i*4:44+i*4]=bytes((t,t+2))
    for t in (36,44,52,60,4):
        poses.extend((t,t+2,t-4,t-2))
    return '\nbanks:\n.hex '+banks.hex()+'\nposes:\n.hex '+poses.hex()

DRAW+=pair_tables()
