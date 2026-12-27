"""Drive the leader past an idle partner with real controller input."""
from pathlib import Path
import json

def install(image):
    from coop_mario_kernel import assemble
    spans=[]
    def put(bank,offset,old,source):
        start=16+bank*8192+offset
        old=bytes.fromhex(old)
        assert image[start:start+len(old)]==old
        code=assemble(source,0xa000+offset)
        assert len(code)<=len(old),(len(code),len(old))
        image[start:start+len(old)]=code.ljust(len(old),b'\xea')
        spans.append((bank,offset,len(old)))
    # Keep the public ScrollScreen and offscreen clamp entries fixed.
    put(1,0x9d4,'AD0107186D65058D0107AD2607D057AD5A07C9509050AD8207D04BAC0107883045C8C002900188AD5A07C9709006AC01072078AA',"""
lda $0701
clc
adc $0565
sta $0701
tay
dey
bmi $aa42
lda $0726
ora $0782
bne $aa42
lda $075a
cmp #$50
bcc $aa42
cmp #$70
bcs @full
tya
bne @limit
full:
jsr $aa78
limit:
lda $0767
cmp #$c2
bne $aa08
cpy $5d9d
bcs $aa31
""")
    # When P2 pins the camera, leave room for the flagpole dismount.
    # Undo only the attempted forward step from x=128. Keep Y movement.
    # The native edge query restores X=0 on every return.
    put(1,0xa08,'988D7607186D40078D400798186D1F078D1F078D4207AD1D0769008D1D0729018503AD790729FE05038D7907201E8A4C3FAAA9008D7607A200201A8B85030AB009A001A5032920F01DEAB91F0738F974AA8575B91D07E900855CAD5A05D976AAF004A9008546A9008D650560',"""
tya
sta $0776
clc
adc $0740
sta $0740
tya
clc
adc $071f
sta $071f
sta $0742
bcc @screen
inc $071d
lda $0779
eor #$01
sta $0779
screen:
jsr $8a1e
jmp @clip
hold:
bit $075a
bpl @init
lda $75
sec
sbc $0701
sta $75
bcs @init
dec $5c
init:
lda #$00
sta $0776
clip:
ldx #$00
jsr $8b1a
ldy #$00
asl a
bcs @snap
and #$40
beq @exit
iny
snap:
lda $071f,y
sec
sbc $aa74,y
sta $75
lda $071d,y
sbc #$00
sta $5c
lda $055a
cmp $aa76,y
beq @exit
stx $46
exit:
stx $0565
rts
""")
    put(1,0xa78,'AD0260F016C908F012A50FC908D00CAD5A07C9719005C005B001C860',"""
iny
lda $6002
and #$f7
beq @exit
lda $0f
cmp #$08
bne @exit
lda $075a
cmp #$71
bcc @exit
cpy #$05
bcs @exit
iny
exit:
rts
""")
    # Samus runs an extra displacement pass after ScrollHandler. In co-op
    # keep the one shared camera step and still refresh the collision box.
    put(11,0x1c0b,'AD0B6BF0533051AD26070D8207D049A57538ED1F07C971903F38E970CD0B6B9003AD0B6BA8186D76078D760798186D40078D400798186D1F078D1F078D4207AD1D0769008D1D0729018503AD790729FE05038D7907201E8A',"""
lda $0767
cmp #$c2
beq $bc63
ldy $6b0b
beq $bc63
bmi $bc63
lda $0726
ora $0782
bne $bc63
lda $75
sec
sbc $071f
sec
sbc #$70
bcc $bc63
cmp $6b0b
bcs @advance
tay
advance:
tya
clc
adc $0776
sta $0776
tya
clc
adc $0740
sta $0740
tya
clc
adc $071f
sta $071f
sta $0742
lda $071d
adc #$00
sta $071d
eor $0779
and #$01
eor $0779
sta $0779
jsr $8a1e
""")
    return spans

def check_scroll(image):
    """Compare the assembled scroll decision to the original speed rules."""
    from py65.devices.mpu6502 import MPU
    from itertools import product
    cpu=MPU()
    m=cpu.memory
    m[0xa000:0xc000]=image[8208:16400]
    count=0
    for lead,dx,x,lock,state,edge in product((0,8,2),(0,1,2,3,4,5,128,255),
            (79,80,111,112,113,230),(0,1,2),(7,8),(None,0,1,2,4,6,240)):
        m[0x6002],m[0x701],m[0x75a],m[15]=lead,dx,x,state
        m[0x726],m[0x782]=int(lock==1),int(lock==2)
        m[0x767]=0 if edge is None else 194
        m[0x5d9d]=edge or 0
        m[0x75],m[0x5c]=0,2
        cpu.pc=0xa9d4
        for _ in range(64):
            if cpu.pc in (0xaa08,0xaa42):break
            cpu.step()
        speed=dx if not lock and x>=80 and 1<=dx<=128 else 0
        if x<112 and speed>1:speed-=1
        if lead==2 and state==8 and x>112 and 0<speed<5:speed+=1
        if edge is not None and speed>=edge:speed=0
        assert cpu.pc==(0xaa08 if speed else 0xaa42) and cpu.sp==255
        if speed:assert cpu.y==speed
        if edge is not None and lock==0 and x>=80 and 0<dx<=5 and not speed:
            # Execute the actual rollback, including a low-byte borrow.
            for _ in range(16):
                if cpu.pc==0xaa47:break
                cpu.step()
            assert cpu.pc==0xaa47 and m[0x776]==0
            assert m[0x75]+256*m[0x5c]==512-(dx if x>=128 else 0),(lead,dx,x,lock,state,edge,m[0x75],m[0x5c],m[0x701])
        count+=1
    return count

def route(text,mode=True):
    text=text.replace('>=186','>=350').replace('#audio.frames<=192','#audio.frames<=400')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    script=text[:a]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local x=r(0x75)+r(0x5c)*256
 local gap=999
 for i=0,5 do
  if r(16+i)==1 and r(23+i)==6 and r(31+i)<2 then
   local d=r(0x76+i)+256*r(0x5d+i)-x
   if d>0 then gap=math.min(gap,d) end
  end
 end
 emu.setInput({right=n>14 and x<285,a=gap<55},0,0)
 emu.setInput({right=n>=190,a=n>=312},1,1)
 if n>=25 then
  local pos=r(0x5d9d)
  if qm.lastPos then assert(math.abs(pos-qm.lastPos)<=6,'P2 camera warp '..table.concat({n,x,cam,qm.lastPos,pos,r(0x5da8),r(15)},',')) end
  qm.lastPos=pos
  if n%25==0 then
   qm.route=qm.route or {}
   table.insert(qm.route,{n,x,cam,pos,r(0x5d9e),r(15)})
  end
 end
"""+text[b:]

    if mode=='reverse':
        script=script.replace('right=n>14 and x<285,a=gap<55','right=n>=245,a=gap<55').replace('right=n>=190,a=n>=312','right=n>14 and n<245')
    return script

def check(result,mode=True):
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        print(name,q['route'])
        if mode=='reverse':
            assert all(p[2]==0 and p[1]==40 for p in q['route'] if p[0]<=225)
            assert q['route'][8][3]>=235 and q['route'][-1][2]>0
            assert all(row[-1]==8 for row in q['route'])
            continue
        holds=[p for p in q['route'] if 125<=p[0]<190]
        assert len(holds)>=2 and len({p[2] for p in holds})==1
        assert all(0<=p[3]<6 and p[1]-p[2]<=132 for p in holds)
        assert q['route'][-1][2]>holds[-1][2]+40
        assert all(row[-1]==8 for row in q['route'])
    result['scope']='Idle partner stops scrolling. Walking together releases the camera in both brother orders.'
    if mode=='reverse':result['scope']='P2 reaches right boundary. Camera waits for P1 in both brother orders.'
    Path('docs/qa/coop-camera-reverse.json' if mode=='reverse' else 'docs/qa/coop-camera.json').write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(camera=True)
