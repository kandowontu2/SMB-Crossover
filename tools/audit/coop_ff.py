"""Private P2 class renderer and selector. Keep E125 playback intact."""
from itertools import product
from pathlib import Path
from py65.devices.mpu6502 import MPU
from coop_mario_kernel import assemble

CLASSES=('fighter','white','black','thief')
PAGES=({764,766,779},{782},{767,774,784},{761,785})

def route(text,row,mode):
    import coop_mega_probe
    text=coop_mega_probe.route(text,row,'mega')
    text=text.replace('right=p==1','right=p==1,down=p==4')
    text=text.replace(' qm.pair_selection=',"""
 for _,key in ipairs({4,4,1,1,1,1}) do
  pairPad=key
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x7309)==21 and r(0x6002)==22,'FF slot '..r(0x7309))
 for j=1,4 do
  if r(0x5fef)==CLASS then break end
  pairPad=32
  for k=1,4 do coroutine.yield() end
  pairPad=0
  for k=1,15 do coroutine.yield() end
 end
 assert(r(0x5fef)==CLASS and r(0x766)==2,'FF class unavailable')
 qm.pair_selection=""".replace('CLASS',str(CLASSES.index(mode))))
    return text+"""
emu.addMemoryCallback(guarded(function(a,v)
 if not qm.stage_Main_costs or #qm.stage_Main_costs<30 then return end
 qm.classPages=qm.classPages or {}
 qm.classPages[tostring(qm.upper*256+v)]=r(0x72da)
end),emu.callbackType.write,0x5127)
"""

def check_opening(result,mode,receipt):
    assert result['passed'] and set(result['rows'])=={'MARIO','LUIGI'}
    i=CLASSES.index(mode)
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        assert q['classPages']=={str(page):255 for page in PAGES[i]}
        assert q['poses']['30'][:3]==[[11,11,10],[14,14,11],[6,6,11],[17,17,11]][i]
        assert q['poses']['90'][:3]==[[254,254,13],[14,14,11],[255,255,13],[17,17,11]][i]
        assert q['poses']['90'][7]<q['poses']['30'][7]
        assert q['ringChecks']>0 and len(q['poses'])==121
        assert all(p[8:]==[0 if name=='MARIO' else 8,145+2*i] for p in q['poses'].values())

def mount_partner(image):
    from coop_pair_menu import STATUS
    from coop_second_guest import PROTO
    from coop_smb2 import records
    # Reuse the original selector and its backward branches in the new bank.
    selector=PROTO.split('first:\nrts\n',1)[1].split('.org a900')[0]
    selector+='\niceSlot:\nlda $5fec\nasl a\nora #$1d\nrts\n.org a9c0\n'+PROTO.split('.org a920')[1].split('.org a95d')[0]
    selector=selector.replace('jmp $ac1a','lda $73df\nbne @none\nlda #$15\nrts')
    selector=selector.replace('lda $6002','lda $6002\ncmp #$13\nbne @otherSlot\njmp $ac0b\notherSlot:\ncmp #$14\nbeq @iceSlot\ncmp #$19\nbeq @eight')
    selector+='.org aa10\n.hex '+records(image)[0].hex()
    code=assemble("""
lda $0768
and #$06
lsr a
jsr $ac16
sta $016a
lda #$70
sta $016c
lda #$a9
sta $016d
lda #$ed
jmp $015a
body:
"""+SELECT+READER+"""
.org a999
eight:
lda $5fe3
asl a
ora #$d1
rts
.org a9a1
ldx $076a
dex
bne @leave
lda $5eaf
sta $076c
leave:
rts
.org a9b0
"""+selector+'\n.org aa80\n.hex 24241418140c181523240219233904\n.org aa8f\nlda #$c6\nsta $7da1\nsta $5116\njmp $c3e6\n.org aa9a\n'+STATUS.replace('$a98','$aa8').replace('done','statusDone'),0xa880)
    assert len(code)<=0xb68-0x880,len(code)
    start=16+125*8192+0x880
    ref=16+127*8192+0x880
    assert image[start:start+len(code)]==image[ref:ref+len(code)]
    image[start:start+len(code)]=code
    return (125,0x880,len(code))

# Input A = class 0..3. Preserve existing P2 movement and attack timing.
SELECT="""
ldx $013c
beq @choose
rts
choose:
bit $dd
bvs @attacking
ldy $5d9f
beq @walk
ldx #$04
bne @decode
attacking:
ldx #$05
bne @decode
walk:
pha
lda $dd
and #$03
beq @idle
lda $5da3
lsr a
lsr a
and #$03
bne @step
lda #$02
step:
tax
idle:
pla
decode:
"""

# X = stand, three steps, jump, attack (also used in the air).
# P2 Y is the top of the lower 16 pixels. Always emit the second (ink) layer.
READER="""
tay
lda $7da1
pha
lda #$dd
sta $7da1
sta $5116
lda @classes,y
clc
adc @poses,x
tax
lda $d028,x
tax
lda $d0c6,x
sta $09
lda $d116,x
sta $0a
ldy #$00
lda ($09),y
and #$1f
clc
adc #$f4
sta $014e
lda #$82
adc #$00
sta $73e7
iny
sty $73ee
inc $0146
lda ($09),y
sta $05
ldx #$10
iny
lda ($09),y
sta $04
iny
scan:
lda $0200,x
cmp #$f0
bcc @next
lda ($09),y
asl a
ora #$c1
sta $0201,x
lda ($09),y
and #$20
bne @ink
lda ($09),y
asl a
rol a
rol a
and #$03
bne @face
lda #$01
bne @face
ink:
lda #$03
face:
ora $5da2
sta $0202,x
iny
lda ($09),y
and #$38
asl a
adc $5d9e
sec
sbc #$1d
sta $0200,x
lda ($09),y
and #$07
bit $5da2
bvc @place
eor #$ff
clc
adc #$06
place:
asl a
asl a
asl a
sec
sbc #$10
clc
bmi @negative
adc $5d9d
bcc @store
bcs @hide
negative:
adc $5d9d
bcs @store
hide:
lda #$f8
sta $0200,x
store:
sta $0203,x
dec $04
bne @advance
dec $05
beq @done
iny
lda ($09),y
sta $04
advance:
iny
next:
inx
inx
inx
inx
bne @scan
done:
pla
sta $7da1
sta $5116
rts
classes:
.hex 0024486c
poses:
.hex 000201020c05
"""

def check(image):
    cpu=MPU()
    m=cpu.memory
    code=assemble(SELECT+READER,0xa880)
    assert len(code)<=255
    m[0xa880:0xa880+len(code)]=code
    base=16+93*8192
    m[0xc000:0xe000]=image[base:base+8192]
    count=0
    for hero,pose,face,x,free in product(range(4),range(7),(0,64),(0,120,252),(0,3,48)):
        m[0x200:0x300]=[42]*256
        slots=[0x210+4*i for i in range(60) if i%5][:free]
        for slot in slots:m[slot]=248
        m[0x5d9d],m[0x5d9e],m[0x5da2]=x,192,face
        m[0x7da1]=m[0x5116]=0x93
        m[0x146]=0
        m[0xdd]=(0,1,2,1,1,64,65)[pose]
        m[0x5d9f]=252 if pose in (4,6) else 0
        m[0x5da3]=pose*4
        cpu.a,cpu.x,cpu.pc=hero,255,0xa880
        cpu.stPushWord(0x7fff)
        for _ in range(3000):
            if cpu.pc==0x8000:break
            cpu.step()
        assert cpu.pc==0x8000 and cpu.sp==255 and m[0x5116]==m[0x7da1]==0x93
        index=m[0xd028+36*hero+(0,2,1,2,12,5,5)[pose]]
        p=m[0xd0c6+index]+256*m[0xd116+index]
        assert m[p]&128 and m[p+1]==2
        page=756+(m[p]&31)
        assert (m[0x73e7],m[0x14e],m[0x73ee],m[0x146])==(128+page//256,page%256,1,1)
        p+=2
        parts=[]
        for layer in range(2):
            n=m[p]
            p+=1
            for _ in range(n):
                tile,pos=m[p:p+2]
                p+=2
                dx=(pos%8)*8-16
                sx=x+(8-dx if face else dx)
                sy=192+16*((pos>>3)&7)-29
                attr=3 if tile&32 else (tile>>6 or 1)
                parts.append([sy if 0<=sx<256 else 248,193+2*(tile&31),face|attr,sx if 0<=sx<256 else 248])
        for slot,part in zip(slots,parts):
            assert m[slot:slot+4]==part,(hero,pose,face,x,slot,m[slot:slot+4],part)
        assert all(m[i:i+4]==[42]*4 for i in range(0x200,0x300,4) if i not in slots)
        count+=1
    # A retained-OAM frame must skip both the body and CHR requests.
    m[0x13c]=1
    before=m[:]
    cpu.pc=0xa880
    cpu.stPushWord(0x7fff)
    for _ in range(3):cpu.step()
    assert cpu.pc==0x8000 and cpu.sp==255
    assert m[:0x1fe]==before[:0x1fe] and m[0x200:]==before[0x200:]
    return count,len(code)

if __name__=='__main__':
    print(check(Path('build/coop-local/SMB-Crossover-2P-MMC5.nes').read_bytes()))
