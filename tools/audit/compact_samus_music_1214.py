"""Fit the 24 Samus death pieces into one bank. Private music layout trial."""
from component_direct_music_1214 import ROOT,ROM,CHR,H,assemble
import component_mini_audio_1214 as Audio
from component_fast_music_1214 import encode
from py65.devices.mpu6502 import MPU
import json
PARENT='f0491d2716ca2e79c9f12c67170d38a80f6e941b909edc4a48da55ec844205a5'
ENTRY=86223
PC=0xa000+(ENTRY-16)%8192
TABLE=111867
LO=111927
START=CHR+111*1024
CODE="""
.segment "DEATH"
 lda $6008
 bne Done
 lda $6009
 cmp #41
 bcc Active
Done:
 rts
Active:
 lsr
 and #3
 sta $6b4f
 lda #$a3
 cmp $0147
 beq Same
 sta $0147
 inc $0146
Same:
 lda $06de
 pha
 lda #0
 sta $06de
 lda #5
 sta $6b4b
Loop:
 lda $6b4f
 asl
 adc $6b4f
 asl
 adc $6b4b
 asl
 asl
 adc #$eb
 sta $03
 lda #$d4
 adc #0
 sta $04
 ldy $6009
 lda $b209,y
 sta $6b0b
 ldx $6b4b
 txa
 lsr
 bcc Left
 lda $600a
 adc $6b0b
 sta $07
 lda $600b
 adc #0
 jmp World
Left:
 lda $600a
 sbc $6b0b
 sta $07
 lda $600b
 sbc #0
World:
 sta $08
 sec
 lda $07
 sbc $071f
 sta $07
 lda $08
 sbc $071d
 sta $08
 ; The next sprite's length doubles as this sprite's X displacement.
 sec
 lda $07
 sbc $d54c,x
 sta $07
 bcs Ready
 dec $08
Ready:
 txa
 lsr
 tax
 lda $b188,x
 sta $09
 lda $b18b,x
 sta $0a
 lda ($09),y
 clc
 adc $bd
 sta $09
 lda #1
 sta $0a
 lsr
 sta $06
 sta $016a
 lda #$ba
 sta $016c
 lda #$a5
 sta $016d
 lda #$84
 jsr $015a
 dec $6b4b
 bmi Exit
 jmp Loop
Exit:
 pla
 sta $06de
 rts
"""
def build(raw,payload):
    assert H(raw)==PARENT and len(payload)<=3072
    assert raw[1044038+163:1044038+167]==bytes(range(110,114))
    code=assemble(CODE,{'DEATH':(PC,0xb188-PC)})['images']['DEATH']
    out=bytearray(raw)
    out[ENTRY:ENTRY+len(code)]=code
    for j in range(24):
        record=16+13*8192+raw[LO+j]+256*raw[LO+24+j]-0xc000
        n,tile,attr,y,x=raw[record:record+5]
        assert n==4 and tile==2*(j%6) and x in (252,253)
        src=CHR+(110+j//6)*1024+tile*16
        dst=CHR+110*1024+j*32
        out[dst:dst+32]=raw[src:src+32]
        # Keep the two right-shifted pieces distinct via the screen offset.
        assert (x==253)==(j%6==3)
        a=TABLE+4*j
        out[a:a+5]=bytes([4,2*j,attr,y,4])
    out[TABLE+97:TABLE+103]=bytes((7,9,7,8,7,9))
    out[START:START+3072]=payload.ljust(3072,b'\0')
    return bytes(out),len(code)





def runner(raw):
    mem=[0]*65536
    for page,bank in [(0xa000,10),(0xc000,13)]:
        start=16+bank*8192
        mem[page:page+8192]=raw[start:start+8192]
    cpu=MPU(memory=mem)
    def draw(age,x,pit=0):
        mem[0x6008:0x600c]=[pit,age,x&255,(x>>8)&255]
        mem[0x71d]=0x30
        mem[0x71f]=239
        mem[0xbd]=201
        mem[0x147]=1
        mem[0x146]=0
        mem[0x6de]=128
        cpu.pc=PC
        cpu.sp=255
        cpu.stPushWord(0x5ffe)
        sprites=[]
        for _ in range(900):
            if cpu.pc==0x5fff:
                assert cpu.sp==255 and mem[0x6de]==128
                return sprites
            if cpu.pc==0x15a:
                assert mem[0x16a]==0 and mem[0x16c:0x16e]==[0xba,0xa5] and cpu.a==0x84
                ptr=mem[3]+256*mem[4]
                size,tile,attr,dy,dx=mem[ptr:ptr+5]
                assert size==4
                page=raw[1044038+mem[0x147]]
                base=CHR+page*1024+tile*16
                position=lambda a,d:(mem[a]+256*mem[a+1]+(d if d<128 else d-256))&65535
                sprites.append((position(7,dx),position(9,dy),attr,raw[base:base+32]))
                cpu.pc=cpu.stPopWord()+1
            else:
                cpu.step()
        raise AssertionError('loop')
    return draw
def test():
    raw=ROM.read_bytes()
    payload=encode(bytes(Audio.component()['images']['PLAYER']).ljust(8192,b'\0'))
    image,size=build(raw,payload)
    a,b=runner(raw),runner(image)
    draws=sprites=0
    for age in range(42):
        for x in range(-128,385,4):
            old=a(age,x+0x30ef)
            new=b(age,x+0x30ef)
            assert old==new and len(old)==(6 if age<41 else 0),(age,x)
            draws+=1
            sprites+=len(old)
    assert a(0,0,1)==b(0,0,1)==[]
    result=dict(passed=True,parent=PARENT,layout=H(image),code_bytes=size,compressed=len(payload),
        draws=draws,sprites=sprites,scope='Paired CPU calls through SamusDrawDeath up to the render call. Coordinates, attributes and both tile halves. Other CHR clients and emulator visibility unverified.')
    print(result)
    path=ROOT/'build/mini-music-1214/layout.json'
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    test()
