"""Route co-op status packets without combining different players' totals."""
import coop_score_fit as score
from coop_score_fit import H,QA,at,read,assemble

START=0xbe97
END=0xbfac
OLD=bytes.fromhex('48c902f004c913d00320d0be68203fbfacae04c009901fb9a604c920d018b9a704c962d011b9a804c906d00ab9a904d005a92499a904a60d60acae04c00e9067c055b063b9af04d05eb9a104c920d057b9a204c96dd050b9a304c902d049b9a604c920d042b9a704c962d03bb9a804c906d0349838e90e8506a200e406f025b026bdaf04f021bdb104293ff01a8505bdb1042940f004a90185058a1869036505aa4c12bf8eae0460')
OLD+=bytes.fromhex('8503204abfa5034a4a4a4a186901290fc906b044480aa820acbfb03dc000d002a9229daf04b99abf9db004b99bbf9db1048506860568aabda6bf38f99bbfa8a605b9a9079db204e8c8c606d0f4a9009db204e8e8e88eae04606860f006620662066d026d027a03060c12141619')
SOURCE="""
ldx $0767
cpx #$c2
bne @solo
cmp #$13
bne @send
lda #$12
bne @send
solo:
cmp #$02
beq @test
cmp #$13
bne @send
test:
pha
jsr @merge
pla
send:
jsr @both
ldy $04ae
cpy #$09
bcc @out
lda $04a6,y
cmp #$20
bne @out
lda $04a7,y
and #$bf
cmp #$22
bne @out
lda $04a8,y
cmp #$06
bne @out
lda $04a9,y
bne @out
lda #$24
sta $04a9,y
out:
ldx $0d
rts
merge:
ldy $04ae
cpy #$0e
bcc @done
cpy #$55
bcs @done
lda $04af,y
bne @done
ldx #$07
match:
lda @pattern,x
beq @skip
cmp $04a8,y
bne @done
skip:
dey
dex
bpl @match
tya
sec
sbc #$06
sta $06
ldx #$00
parse:
cpx $06
beq @rewind
bcs @done
lda $04af,x
beq @done
lda $04b1,x
asl a
asl a
beq @done
bcc @literal
lda #$04
literal:
lsr a
lsr a
sta $05
txa
clc
adc #$03
adc $05
tax
bne @parse
rewind:
stx $04ae
done:
rts
pattern:
.hex 206d020000206206
both:
sta $03
jsr @number
lda $03
lsr a
lsr a
lsr a
lsr a
number:
clc
adc #$01
and #$0f
cmp #$06
bcs @end
asl a
tay
jsr $bfac
bcs @end
cpy #$00
bne @write
lda #$22
write:
sta $04af,x
lda $0767
cmp #$c2
bne @stock
lda @paired,y
bne @address
stock:
lda @native,y
address:
sta $04b0,x
lda @length,y
sta $04b1,x
sta $06
stx $05
lda @first,y
tay
loop:
lda $07a9,y
sta $04b2,x
inx
iny
dec $06
bne @loop
lda #$00
sta $04b2,x
inx
inx
inx
stx $04ae
end:
rts
native:
.hex f0
length:
.hex 06620662066d026d027a03
paired:
.hex f0
first:
.hex 002206620c341234147a16
"""

def layout():
    code=assemble(SOURCE,START)
    target=int.from_bytes(assemble(SOURCE+'\njmp @both',START)[-2:],'little')
    return code,target

def compose(parent):
    assert H(parent)==score.CHILD
    p=at(3,START)
    code,_=layout()
    assert len(code)==len(OLD)==END-START and parent[p:p+len(OLD)]==OLD
    return parent[:p]+code+parent[p+len(OLD):]

def check(parent,image,*,ship=False):
    from coop_giant_mixed import MixedBus
    from coop_mario_kernel import MPU
    from itertools import product
    def mount(data):
        m=MixedBus(data)
        m.map(1,131)
        m[0x145]=131
        m[0x771]=1
        m[0x7a9:0x7c2]=bytes(range(6))+bytes((0,0,0,1,2,3,0,4,5,6,7,8,1,2,3,4,5,6,7))
        m.cpu=MPU(memory=m,pc=START)
        return m
    def run(m,a):
        c=m.cpu
        c.pc,c.a,c.sp=START,a,0xdf
        c.stPushWord(0x7ffe)
        for _ in range(4000):
            if c.pc==0x7fff:break
            c.step()
        assert c.pc==0x7fff and c.sp==0xdf and m.maps[1]==131
        return bytes(m[0x4af:0x4af+m[0x4ae]])
    old,new=mount(parent),mount(image)
    if ship:
        old[0x6002]=new[0x6002]=18
    count=0
    tail=bytes.fromhex('206d020102206206240000010203')
    for a,prefix,mode in product((2,19,80,81,82,83,84,95),(
            b'',bytes.fromhex('21350101'),bytes.fromhex('21124522'),bytes.fromhex('20130022'),
            bytes.fromhex('21400412'),bytes.fromhex('20404124')*16),range(3)):
        queue=prefix+(tail if mode==1 else tail[:-1] if mode==2 else b'')
        for m in (old,new):
            m[0x4ae]=len(queue)
            m[0x4af:0x505]=queue.ljust(86,b'\0')
            m[0x5ff6]=0
        before,after=run(old,a),run(new,a)
        assert before==after and old[0x5ff6]==new[0x5ff6],(a,queue,before,after)
        count+=1
    new[0x767]=194
    for order in ((2,19),(19,2)):
        new[0x4ae]=0
        expected=b''
        for a in order:
            expected+=bytes.fromhex('201c020102' if ship else '2034020102')+bytes.fromhex(
                ('201206240000010203' if ship else '202206240000010203') if a==2 else '206206240405060708')
            actual=run(new,a)
            assert actual==expected,(a,actual.hex(),expected.hex())
    return dict(solo=count,paired_orders=2)

CHILD='807a226a0e27707b7dd8c8fb96111ec9d9f6becef3875754db96d2d18a5537c3'

def native(image,key='routehud'):
    import coop_natural
    from coop_mini_walk import observe
    def route(text):
        text=coop_natural.route(text).replace('#audio.frames<=700','#audio.frames<=1300').replace('>=750','>=735')
        text=text.replace('if update==90 then qm.jump','if update==415 then qm.jump')
        text=text.replace('if update==180 then qm.landing','if update==380 then qm.landing')
        return text.replace('px<309','px<210 or n>=516 and px<309').replace('a=n==363',
                'left=n>=411 and n<480 and px>264,a=n==363 or n>=482 and n<503')
    def track(text,marker):
        return route(text).replace(marker,marker+"""
   qm.motion=qm.motion or {}
   if update==100 or update==510 or update==600 or update==700 then
    local function tiles(p,n)
     local line={}
     for i=0,n-1 do line[#line+1]=emu.read(p+i,emu.memType.nesPpuDebug) end
     return line
    end
    table.insert(qm.motion,{update,tiles(0x2000,32),tiles(0x2020,32),tiles(0x2040,32),tiles(0x2060,32),
        tiles(0x23c0,8),r(0x7b3),r(0x7b7),r(0x763),r(0x5ff6)})
   end
""")
    observe(image,'MINI MARIO',key,mirror=False,transform=track,expected_pages=[968])
    for n,a,b,c,d,attr,*r in read(key)['checks']['motion']:
        print(n,b[2:8],d[2:8],b[20:22],r,flush=True)
