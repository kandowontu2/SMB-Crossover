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

def records():
    data=mega_frames()
    out=bytearray(28)
    for i in range(14):
        addr=0xa980+len(out)
        out[i],out[i+14]=addr&255,addr>>8
        start=i*32
        out.extend(data[start:start+2+3*data[start+1]])
    assert len(out)==398
    for name,index in (('STAND',0),('WALK1',1)):
        frame=simon_frame(name,index)
        assert len(frame)==14
        out.extend(frame)
    return out

GUEST="""
lda $013c
bne @next
lda $0768
cmp #$09
beq @next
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
jsr $ac92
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
cpy #$05
bcs @link
cpy #$03
bne @buster
lda $dd
and #$08
beq @samus
ldx #$07
samus:
lda $ab42,x
sta $09
lda $ab4a,x
sta $0a
rts
buster:
jmp $ab52
link:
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
lda $acf6,x
sta $09
lda $acfb,x
sta $0a
rts
"""

POINTER="""
txa
ldx $5daa
beq @pointer
clc
adc #$07
pointer:
tax
lda $a980,x
sta $09
lda $a98e,x
sta $0a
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
and #$3f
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
beq @done
jmp @seek
done:
rts
"""

def proto_records():
    source=Path('src/protoman_art.inc').read_text()
    labels=re.findall(r'<Proto(\w+)Right',source.split('ProtoPoseRightLo:')[1].splitlines()[1])
    banks=re.findall(r'PROTO_CHR_FIRST\+(\d+)',source.split('ProtoPoseChrLo:')[1].splitlines()[1])
    poses=('STAND','WALK1','WALK2','WALK3','JUMP','SHOOT','JUMPSHOOT')
    out=bytearray(14)
    for i,name in enumerate(poses):
        addr=0xa9c0+len(out)
        out[i],out[7+i]=addr&255,addr>>8
        body=source.split(f'Proto{name}Right:\n')[1].split('Proto')[0]
        parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
        assert len(parts)*4==int(body.splitlines()[0].split()[1])
        out.extend([int(banks[labels.index(name)]),len(parts)])
        for t,a,y,x in parts:
            tile,attr=int(t,16),int(a,16)
            assert tile<64 and attr&60==0 and 0<=int(y)<64
            assert int(y)+16<64
            out.extend([tile|(attr&192),(int(y)+16)|((attr&3)<<6),int(x)&255])
    return out

# The high bit dispatch in the shared movement bank selects this renderer.
PROTO='lda $013c\nbne @next\njsr @mega\nnext:'+GUEST.split('next:',1)[1].split('form:',1)[0]+"""
form:
lda $0768
cmp #$83
bcc @normal
lda $5d9f
bne @normal
lda $dd
and #$0f
tay
lda $ae24,y
beq @normal
tax
normal:
jsr $ab50
start:
"""+GUEST.split('start:',1)[1].replace('sbc #$20','sbc #$28',1)

UPPER_POINTER="""
lda $0768
cmp #$81
beq @proto
cmp #$85
bne @bill
txa
adc #$09
tax
bill:
lda $aba0,x
sta $09
lda $abb4,x
sta $0a
ldy #$00
lda ($09),y
cmp $014e
bne @publish
bit $73e7
bpl @ready
publish:
sta $014e
sty $73e7
inc $0146
ready:
rts
proto:
lda $a9c0,x
sta $09
lda $a9c7,x
sta $0a
ldy #$00
lda ($09),y
sta $014e
lda #$81
sta $73e7
lda #$01
sta $73ee
sta $0146
rts
"""

def contra_records():
    """Shared air and air-fire pose, distinct standing fire and walk cycles."""
    out=bytearray(40)
    for base,hero,prefix in ((0,'BILL','RgBILL0'),(10,'LANCE','RgLANCE')):
        source=Path(f'src/{hero.lower()}_metasprites.inc').read_text()
        banks=source.split(f'Rg{hero}Banks:')[1].splitlines()[1].split('.byte')[1]
        pages=[int(v.strip().replace('$','0x'),0) for v in banks.split(',')]
        labels=re.findall(r'<(\w+)Right',source.split(f'Rg{hero}RightLo:')[1].splitlines()[1])
        seen={}
        for i,index in enumerate((0,1,2,3,4,9,4,17,18,19)):
            if index not in seen:
                name=labels[index]
                assert name.startswith(prefix+'_')
                body=source.split(name+'Right:\n')[1].split('Rg')[0]
                parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
                assert 0<len(parts)*4==int(body.splitlines()[0].split()[1])
                if len(out)<=552 and len(out)+2+3*len(parts)>552:
                    out=out.ljust(0xadd4-0xaba0,b'\x00')
                seen[index]=0xaba0+len(out)
                out.extend((pages[index],len(parts)))
                for t,a,y,x in parts:
                    tile,attr=int(t,16),int(a,16)
                    assert tile<64 and attr&56==0 and 0<=int(y)+24<64,(name,tile,attr,y)
                    out.extend((tile|(attr&192),(int(y)+24)|((attr&3)<<6),int(x)&255))
            out[base+i],out[20+base+i]=seen[index]&255,seen[index]>>8
    assert len(out)<=0xae24-0xaba0
    return out.ljust(0xae24-0xaba0,b'\x00')+bytes((0,0,0,0,0,9,9,9,7,8,8,8,7,8,8,8))

def samus_records(pointer):
    source=Path('src/samus_metasprites.inc').read_text()
    labels=re.findall(r'<SmP0_(\w+)Right',source.split('SamusPoseRightLo:')[1].splitlines()[1])
    banks=re.findall(r'\$(..)',source.split('SamusPoseBanks:')[1].splitlines()[1])
    out=bytearray(16)+pointer
    for i,name in enumerate(('STAND','WALK1','WALK2','WALK3','JUMP','SHOOT','JUMPSHOOT','UPSHOOT')):
        addr=0xab42+len(out)
        out[i],out[i+8]=addr&255,addr>>8
        body=source.split(f'SmP0_{name}Right:\n')[1].split('SmP')[0]
        pieces=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
        assert 0<len(pieces)*4==int(body.splitlines()[0].split()[1])
        out.extend([int(banks[labels.index(name)],16),len(pieces)])
        for t,a,y,x in pieces:
            tile,attr=int(t,16),int(a,16)
            assert tile<64 and attr&56==0 and 0<=int(y)+16<64
            out.extend((tile|(attr&192),(int(y)+16)|((attr&3)<<6),int(x)&255))
    return out

def link_extension(worker):
    """Use Link's existing 8x16 body and sword tiles in sprite slot 7."""
    assert len(worker)<=0xacf6-0xac92
    source=Path('src/link_metasprites.inc').read_text()
    banks=re.findall(r'\$(..)',source.split('RgLINKBanks:')[1].splitlines()[1])
    out=bytearray(30)
    for i,(name,index) in enumerate((('STAND',0),('WALK1',1),('ATTACK1',9),('ATTACK2',10),('ATTACK3',11))):
        addr=0xacf6+len(out)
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
        addr=0xacf6+len(out)
        out[i+10],out[i+15]=addr&255,addr>>8
        body=z2.split(f'Z2Pose{pose}Right:\n')[1].split('Z2Pose')[0]
        parts=re.findall(r'MetaspriteVramOffset\{\$(..)\}, \{SPRITE_BANK_0\}, \$(..), (-?\d+), (-?\d+)',body)
        assert 0<len(parts)*4==int(body.splitlines()[0].split()[1])
        out.extend((52+pose,len(parts)))
        for t,a,y,x in parts:
            assert int(t,16)<64 and int(a,16)==64
            out.extend((int(t,16)|64,int(y)+16,int(x)&255))
    whip=0xacf6+len(out)
    out.extend(simon_frame('ATTACK3',11))
    recovery=0xacf6+len(out)
    out.extend(simon_frame('ATTACK2',10))
    for i,addr in enumerate((0xa980+398,0xa980+412,whip,whip,recovery)):
        out[20+i],out[25+i]=addr&255,addr>>8
    return worker.ljust(0xacf6-0xac92,b'\xea')+out
