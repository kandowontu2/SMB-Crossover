"""Generate private second-player poses from the existing guest atlas."""
from pathlib import Path
import re

def mega_frames():
    source=Path('src/megaman_metasprites.inc').read_text()
    banks=[int(x,16) for x in re.findall(r'\$(..)',source.split('MegaManSpriteBanks:')[1].splitlines()[1])]
    result=bytearray()
    for form,base in [('HAIR',0),('HELMET',16)]:
        for pose,i in [('STAND',0),('WALK1',1),('WALK2',2),('WALK3',3),('JUMP',10),('SHOOT',5),('JUMPSHOOT',11)]:
            body=source.split(f'MmMM_{form}_{pose}Right:',1)[1].split('MetaspriteData',1)[0]
            pieces=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
            assert len(pieces)==int(body.splitlines()[1].split()[1])//4
            record=bytearray([banks[base+i],len(pieces)])
            for t,a,y,x in pieces:
                tile,attr=int(t,16),int(a,16)
                assert attr&0x3c==0 and tile<64 and 0<=int(y)<64
                assert int(y)+8<64
                record.extend((tile|(attr&192),(int(y)+8)|((attr&3)<<6),int(x)&255))
            assert len(record)<=32
            result.extend(record.ljust(32,b'\0'))
    return result

def simon_frame(name,index):
    source=Path('src/simon_metasprites.inc').read_text()
    banks=re.findall(r'\$(..)',source.split('RgSIMONBanks:')[1].splitlines()[1])
    body=source.split(f'RgSIMON0_{name}Right:\n')[1].split('Rg')[0]
    parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
    assert 0<len(parts)*4==int(body.splitlines()[0].split()[1])
    out=bytearray((int(banks[index],16),len(parts)))
    for t,a,y,x in parts:
        tile,attr=int(t,16),int(a,16)
        assert tile<64 and attr&56==0 and 0<=int(y)+16<64
        out.extend((tile|(attr&192),(int(y)+16)|((attr&3)<<6),int(x)&255))
    return out

def records(image):
    """Read the actual solo poses, including the repacked tile numbers."""
    from coop_mario_kernel import assemble
    from coop_native_pose import READER
    mega=image[16+12*8192:16+13*8192]
    cd=image[16+80*8192:16+81*8192]
    banks=image[16+119*8192+239:16+119*8192+303]
    rows=[]
    p=0
    poses=[]
    for i in range(32):
        poses.append((p,banks[i]))
        for _ in range(2):
            assert mega[p] and mega[p]%4==0
            p+=1+mega[p]
    for base in (0,16):
        for i in (0,1,2,3,10,5,11):
            p,page=poses[base+i]
            rows.append((p,page))
    for base in (0,25):
        for i in (1,4,5,6,14,16,17):
            t=0xacc+base+i
            p=cd[t]+256*cd[t+60]-0xc000
            # The solo facing correction deliberately swaps the two labels.
            assert 0<=p<0xacc and cd[t+120]+256*cd[t+180]==0xc001+p+cd[p]
            rows.append((p,cd[t+240]))
    for j,(p,page) in enumerate(rows):
        data=mega if j<14 else cd
        for _ in range(2):
            n=data[p]
            assert n and n%4==0 and max(data[p+1:p+1+n:4])<64
            p+=1+n
    scan=READER.split('sta $05',1)[1].replace('ora #$01\nsta $0202,x','and #$c3\nsta $0202,x\nand #$03\nbne @palette\ninc $0202,x\npalette:')
    mike=image[16+97*8192:16+98*8192]
    assert mike[50:64]==bytes.fromhex('0e1f303041526374859696a7b8c9')
    for offset in mike[50:64]:
        start=256+offset
        assert mike[start]==16 and max(mike[start+1:start+17:4])<64
    out=assemble(DIRECT+scan+'\n.org aa98\n'+YOYO,0xa980)
    assert len(out)<=314,len(out)
    out=out.ljust(314,b'\xea')
    out+=bytes(p&255 for p,_ in rows)+bytes(192+(p>>8) for p,_ in rows)+bytes(b for _,b in rows)
    assert len(out)==398
    for name,index in (('STAND',0),('WALK1',1)):
        out+=simon_frame(name,index)
    assert len(out)==426
    # Direct CHR selectors, page, Jay/Steve poses, Mike poses.
    return out+bytes.fromhex('828080 c4d8dc 00010201040004 00010201030504')

DIRECT="""
ldy $0768
cpy #$11
bcs @mike
cpy #$01
beq @mega
cpy #$03
beq @chip
cpy #$0b
beq @dale
jsr $ab60
jmp $a8d5
mike:
lda $7da1
pha
lda #$e1
sta $7da1
sta $5116
tya
lsr a
lsr a
lsr a
lsr a
lsr a
tay
lda $ab2a,y
sta $73e7
; Physical pages below 256 still need the direct publisher enabled.
lda #$01
sta $73ee
lda $ab2d,y
sta $014e
inc $0146
lda $ab30,x
cpy #$00
bne @direction
lda $ab37,x
direction:
bit $5da2
bvc @rightMike
clc
adc #$07
rightMike:
tax
lda $c032,x
sta $09
lda #$c1
sta $0a
ldy #$00
jmp @read
dale:
txa
clc
adc #$07
tax
chip:
txa
clc
adc #$0e
tax
lda #$81
sta $73e7
lda #$01
sta $73ee
ldy #$d0
bne @mount
mega:
lda $5daa
beq @plain
txa
clc
adc #$07
tax
plain:
lda #$00
sta $73e7
ldy #$8c
mount:
lda $7da1
pha
sty $7da1
sty $5116
lda $aaf2,x
sta $014e
inc $0146
lda $aaba,x
sta $09
lda $aad6,x
sta $0a
ldy #$00
bit $5da2
bvs @read
lda ($09),y
sec
adc $09
sta $09
bcc @read
inc $0a
read:
lda ($09),y
sta $05
"""

GUEST="""
jsr $ab42
bne @next
lda $0768
cmp #$09
bne @other
jsr $abac
bcc @next
other:
lsr a
bcc @next
jsr @mega
next:
sta $016a
lda #$70
sta $016c
lda #$a9
sta $016d
lda #$ed
jmp $015a
mega:
ldx #$00
lda $5d9f
beq @ground
ldx #$04
bne @attack
ground:
lda $dd
and #$03
beq @attack
lda $5da3
lsr a
lsr a
and #$03
bne @walking
lda #$02
walking:
tax
attack:
bit $dd
bvc @form
ldx #$05
lda $5d9f
beq @form
inx
form:
jmp $a980
header:
ldy #$00
lda ($09),y
ldx $0768
cpx #$07
bne @mapped
sta $014e
lda #$81
sta $73e7
lda #$01
sta $73ee
sta $0146
bne @start
mapped:
cmp $014e
bne @publish
bit $73e7
bpl @start
publish:
sta $014e
sty $73e7
inc $0146
start:
"""

PARTNER_POINTER="""
ldy $0768
lda $5dac
beq @stride
ldx #$02
cmp #$08
bcs @pose
inx
cmp #$04
bcs @pose
inx
bne @pose
stride:
ldx #$01
lda $5d9f
bne @pose
dex
lda $dd
and #$03
beq @pose
lda $5da3
and #$04
beq @pose
inx
pose:
cpy #$07
bcc @table
txa
cpy #$0d
bcc @zelda
adc #$09
zelda:
adc #$0a
tax
table:
lda $ac0b,x
sta $09
lda $ac10,x
sta $0a
rts
"""

POINTER="""
lda $0768
cmp #$11
bne @draw
jsr $aa98
draw:
lda $013c
rts
"""

GUEST+="""
iny
lda ($09),y
sta $5dbc
iny
ldx #$10
scan:
lda $0200,x
cmp #$f0
bcs @part
seek:
txa
clc
adc #$04
tax
bne @scan
rts
part:
lda ($09),y
ora #$c1
sta $0201,x
lda ($09),y
and #$c0
eor $5da2
sta $0202,x
iny
lda ($09),y
and #$3f
clc
adc $5d9e
sec
sbc #$20
sta $0200,x
lda ($09),y
and #$c0
asl a
rol a
rol a
bne @flags
lda #$01
flags:
ora $0202,x
sta $0202,x
iny
lda ($09),y
bit $5da2
bvc @right
eor #$ff
clc
adc #$09
right:
; BIT above copied the facing byte's sign into N. Test the actual X delta.
ora #$00
bmi @negative
clc
adc $5d9d
sta $0203,x
bcc @advance
bcs @hide
negative:
clc
adc $5d9d
sta $0203,x
bcs @advance
hide:
lda #$f8
sta $0200,x
advance:
iny
dec $5dbc
bne @seek
done:
rts
"""

# High-bit partners share one native reader. The disc also ticks on frames
# when the game retains OAM, so its range is independent of draw cadence.
PROTO="""
lda $0768
cmp #$35
bcc @action
jmp $aa9a
.org a88a
action:
jsr $aceb
render:
lda $013c
bne @next
jsr @mega
next:
"""+GUEST.split('next:',1)[1].split('form:',1)[0]+"""
form:
lda $0768
jmp $ac37
.org a8d6
; Bit 6 of the packed high byte records which facing comes first.
lda $a9c0,x
sta $09
lda $aa06,x
pha
ora #$40
sta $0a
pla
eor $5da2
and #$40
beq @first
lda ($09),y
sec
adc $09
sta $09
bcc @first
inc $0a
first:
rts
none:
lda #$00
rts
tank:
lda #$8f
rts
rygar:
lda #$89
rts
.org a900
lda $aa4c,x
sta $014e
cpy #$c1
ldy #$00
bcc @publish
lda #$01
sta $73ee
lda #$81
sta $73e7
bne @reload
publish:
sty $73e7
reload:
inc $0146
rts
.org a920
; Return a P2 ID only for supported base variants.
lda $6002
cmp #$07
beq @rygar
cmp #$09
beq @bass
cmp #$0a
beq @ryu
cmp #$0b
beq @tank
cmp #$0c
bne @rodent
jmp $ac1a
rodent:
cmp #$0e
bne @none
lda $5fe1
asl a
asl a
asl a
ora #$03
rts
bass:
lda $5fe5
and #$20
ora $5feb
bne @none
lda #$8b
rts
ryu:
bit $5fe5
bvs @none
lda #$8d
rts
.org a95d
.hex 1c003f00232a3138
"""

DISC="""
lda $5dad
beq @done
; Reserve the second lane while the disc is out.
lda #$40
sta $5db6
lda $5d9e
sec
sbc #$08
sta $5db1
lda $5db3
cmp #$0f
bcs @return
inc $5db3
rts
return:
lda $5daf
sec
sbc $5d9d
bcc @right
cmp #$09
bcc @caught
lda #$fc
bne @set
right:
lda #$04
bne @set
caught:
lda #$00
set:
sta $5dad
done:
rts
"""

YOYO=DISC.split('return:')[0].replace('@done','@inactive').replace('cmp #$0f','cmp #$09').replace('bcs @return','bcc @advance\njmp $acdb\nadvance:')+'inactive:\nrts\n'

def link_extension():
    source=Path('src/link_metasprites.inc').read_text()
    banks=re.findall(r'\$(..)',source.split('RgLINKBanks:')[1].splitlines()[1])
    out=bytearray(30)
    for i,(name,index) in enumerate((('STAND',0),('WALK1',1),('ATTACK1',9),('ATTACK2',10),('ATTACK3',11))):
        addr=0xac0b+len(out)
        out[i],out[i+5]=addr&255,addr>>8
        body=source.split(f'RgLINK0_{name}Right:\n')[1].split('Rg')[0]
        parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
        assert 0<len(parts)*4==int(body.splitlines()[0].split()[1])
        out.extend((int(banks[index],16),len(parts)))
        for t,a,y,x in parts:
            tile,attr=int(t,16),int(a,16)
            assert tile<64 and attr&63==0 and 0<=int(y)+16<64
            out.extend((tile|attr,int(y)+16,int(x)&255))
    z2=Path('src/zelda2_link_art.inc').read_text()
    for i,pose in enumerate((3,1,5,5,4)):
        if i==3:
            out[13],out[18]=out[12],out[17]
            continue
        addr=0xac0b+len(out)
        out[i+10],out[i+15]=addr&255,addr>>8
        body=z2.split(f'Z2Pose{pose}Right:\n')[1].split('Z2Pose')[0]
        parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
        assert 0<len(parts)*4==int(body.splitlines()[0].split()[1])
        out.extend((52+pose,len(parts)))
        for t,a,y,x in parts:
            assert int(t,16)<64 and int(a,16)==64
            out.extend((int(t,16)|64,int(y)+16,int(x)&255))
    whip=0xac0b+len(out)
    out.extend(simon_frame('ATTACK3',11))
    recovery=0xac0b+len(out)
    out.extend(simon_frame('ATTACK2',10))
    for i,addr in enumerate((0xa980+398,0xa980+412,whip,whip,recovery)):
        out[20+i],out[25+i]=addr&255,addr>>8
    return out

GB_PIT="""
; The slot-7 draw follows this hook. Prepare both base and WALK3 pages.
ldy $076b
bne @gb
lda #$d5
sta $05
sta $04
sty $73e7
clc
rts
gb:
lda #$28
sta $04
lda #$2c
sta $05
lda #$83
jmp $ab57
"""

def guest_extensions(image,bank):
    from coop_mario_kernel import assemble
    from coop_native_pose import READER
    if bank==119:
        return ((0xb42,assemble(POINTER,0xab42)),
                (0xb57,assemble('sta $73e7\nsty $73ee\nclc\nrts',0xab57)),
                (0xb60,assemble(PARTNER_POINTER,0xab60)),
                (0xbac,assemble(GB_PIT,0xabac)),
                (0xc0b,link_extension()),(0xcdb,assemble(DISC.split('return:')[1],0xacdb)))
    assert bank==120
    from coop_pair_menu import SAVE_LEAD
    tables=bytearray(140)
    pages=bytearray()
    for hero,physical in [('bill',19),('lance',19),('samus',13),('protoman',65),('rygar',32),('bass',34),('ryu',35),('sophia',36),('scrooge',33)]:
        src=Path('src/protoman_art.inc' if hero=='protoman' else f'src/{hero}_metasprites.inc').read_text()
        data=image[16+physical*8192:16+(physical+1)*8192]
        if hero=='protoman':
            labels=re.findall(r'<(\w+)Right',src.split('ProtoPoseRightLo:')[1].splitlines()[1])
            banks=[int(x) for x in re.findall(r'PROTO_CHR_FIRST\+(\d+)',src.split('ProtoPoseChrLo:')[1].splitlines()[1])]
            indices=[labels.index('Proto'+p) for p in ('STAND','WALK1','WALK2','WALK3','JUMP','SHOOT','JUMPSHOOT')]
        elif hero in ('rygar','bass','ryu','sophia','scrooge'):
            labels=re.findall(r'<(\w+)Right',src.split('Xg'+hero.upper()+'RightLo:')[1].splitlines()[1])
            banks=[int(x.strip().replace('$','0x'),0) for x in src.split('Xg'+hero.upper()+'Banks:')[1].splitlines()[1].split('.byte')[1].split(',')]
            indices=(0,1,2,3,4,7,13) if hero=='scrooge' else (0,1,2,3,4,7,4 if hero=='sophia' else 7)
        elif hero=='samus':
            labels=re.findall(r'<(\w+)Right',src.split('SamusPoseRightLo:')[1].splitlines()[1])
            banks=[int(x,16) for x in re.findall(r'\$(..)',src.split('SamusPoseBanks:')[1].splitlines()[1])]
            indices=[labels.index('SmP0_'+p) for p in ('STAND','WALK1','WALK2','WALK3','JUMP','SHOOT','JUMPSHOOT','UPSHOOT')]
        else:
            prefix='Rg'+hero.upper()
            labels=re.findall(r'<(\w+)Right',src.split(prefix+'RightLo:')[1].splitlines()[1])
            banks=[int(v.strip().replace('$','0x'),0) for v in src.split(prefix+'Banks:')[1].splitlines()[1].split('.byte')[1].split(',')]
            indices=(0,1,2,3,4,9,4,17,18,19)
        for i in indices:
            pair=[]
            for face in ('Left','Right'):
                name=labels[i]+face
                if name+' = ' in src:
                    name=src.split(name+' = ',1)[1].splitlines()[0].strip()
                lines=src.split(name+':')[1].splitlines()
                n=int(lines[1].split()[1])
                parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)','\n'.join(lines[2:2+n//4]))
                assert n==4*len(parts)>0
                raw=bytes([n])+b''.join(bytes([int(t,16),int(a,16),int(y)&255,int(x)&255]) for t,a,y,x in parts)
                assert max(raw[1::4])<64
                pair.append(raw)
            addr=data.find(pair[0]+pair[1])
            first=0xc0
            if addr<0:
                addr=data.find(pair[1]+pair[0])
                first=0x80
            assert addr>=0,(hero,name)
            pos=len(pages)
            tables[pos],tables[pos+70]=addr&255,first+(addr>>8)
            pages.append(banks[i])
    assert len(pages)==70
    aim=bytes((0,0,0,0,0,9,9,9,7,8,8,8,7,8,8,8))
    scan='jsr $a8d6\nlda ($09),y\nsta $05'+READER.split('sta $05',1)[1]
    scan=scan.replace('sbc #$18','sbc $04').replace('ora #$01\nsta $0202,x','and #$c3\nsta $0202,x\nand #$03\nbne @palette\ninc $0202,x\npalette:')
    return ((0x9c0,tables+pages+bytes.fromhex("c100a100a0a2a3a4")),(0xb50,assemble(SAVE_LEAD,0xab50)),
            (0xb90,assemble(DISC,0xab90)),(0xc0b,assemble(EXTRA,0xac0b)),
            (0xc1a,assemble('lda $73df\nbne @lock\nlda #$15\nrts\nlock:\nlda #$00\nrts',0xac1a)),
            (0xc27,aim),(0xc37,assemble(NATIVE+scan,0xac37)),(0xceb,assemble(POGO,0xaceb)))

POGO="""
ldx $0768
cpx #$15
bne @exit
lsr $5da4
bcc @exit
lda $0706
bne @exit
lda $dd
and #$44
cmp #$44
bne @exit
lda #$fa
sta $5d9f
exit:
rts
"""

EXTRA="""
lsr a
and #$07
tay
txa
clc
adc $a95d,y
tax
lda $aa92,y
tay
rts
"""

NATIVE="""
ldy #$10
sty $04
cmp #$82
bcc @extra
cmp #$89
bcc @old
extra:
jsr $ac0b
lda #$18
sta $04
bne @map
old:
cmp #$87
bne @soldier
lda $dd
and #$08
beq @suit
ldx #$07
suit:
txa
clc
adc #$14
tax
ldy #$8d
bne @map
soldier:
lda $5d9f
bne @variant
lda $dd
and #$0f
tay
lda $ac27,y
beq @variant
tax
variant:
lda $0768
cmp #$85
bne @bill
txa
adc #$09
tax
bill:
ldy #$93
map:
lda $7da1
pha
sty $7da1
sty $5116
jsr $a900
"""
