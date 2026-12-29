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
    # A still holds screen X on the full-speed branch. The half-speed
    # fallthrough has A=0. After a rescue near the right edge, even
    # the brothers need the extra step until the camera catches up.
    # The normal P2 trailing-edge guard still runs after this call.
    put(1,0xa78,'AD0260F016C908F012A50FC908D00CAD5A07C9719005C005B001C860',"""
iny
cmp #$71
bcc @exit
asl a
lda $6002
and #$f7
bne @extra
bcc @exit
extra:
lda $0f
cmp #$08
bne @exit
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
    # The ship bypasses ScrollHandler. Its P2 position lives in $6D9D
    # outside the draw exchange. Title clears $0767 and pair commit sets
    # it to $C2 before gameplay. Keep the native exit and legacy calls.
    put(77,0x286,'2000A09064A50FC905F03EC908D05AAD0760D01FAD2607D01AA0018D6A01A9088D6C01A9AA8D6D01A981205A01E675D002E65CA9008D65058D0107AD2607F0088D7607A9008D760760',"""
jsr $a000
bcc $a2ef
lda $0f
cmp #$05
beq $a2cf
cmp #$08
bne $a2ef
lda #$00
sta $0776
lda $6007
ora $0726
bne @clear
ldy #$01
cpy $6d9d
bcc @advance
lda $0767
bne @clear
advance:
sta $016a
lda #$08
sta $016c
lda #$aa
sta $016d
lda #$81
jsr $015a
inc $75
bne @clear
inc $5c
clear:
lda #$00
sta $0565
sta $0701
rts
""")
    return spans

def check_ships(image):
    """Exercise the physical gate, trapping only its far call and continuations."""
    from itertools import product
    from py65.devices.mpu6502 import MPU
    cpu=MPU()
    m=cpu.memory
    start=16+77*8192
    m[0xa000:0xc000]=image[start:start+8192]
    m[0x015a]=0x60
    count=0
    for hero,state,paired,lock,death,x,low in product(
            (0,18,19),(4,5,7,8,11),(0,194),(0,1),(0,1),(0,1,2,64,240),(0,255)):
        m[0x6002],m[15],m[0x767]=hero,state,paired
        m[0x726],m[0x6007],m[0x6d9d]=lock,death,x
        m[0x5d9d]=255-x
        m[0x75],m[0x5c]=low,3
        m[0x776],m[0x565],m[0x701]=7,5,4
        cpu.pc=0xa286
        cpu.stPushWord(0x7fff)
        calls=0
        for _ in range(64):
            if cpu.pc in (0xa2cf,0xa2ef,0x8000):break
            if cpu.pc==0x15a:
                assert (cpu.a,cpu.y,m[0x16c],m[0x16d])==(129,1,8,170)
                calls+=1
                m[0x776]=1
            cpu.step()
        if hero!=18 or state!=8:
            assert cpu.pc==(0xa2cf if hero==18 and state==5 else 0xa2ef)
            assert cpu.stPopWord()==0x7fff and calls==0
            assert (m[0x776],m[0x565],m[0x701])==(7,5,4)
        else:
            advance=int(not (lock or death) and (not paired or x>1))
            assert cpu.pc==0x8000 and calls==m[0x776]==advance
            assert not m[0x565] and not m[0x701]
            assert 256*m[0x5c]+m[0x75]==768+low+advance
        assert cpu.sp==255 and m[0x5d9d]==255-x and m[0x6d9d]==x
        count+=1
    return count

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
        if (lead==2 or x>=128) and state==8 and x>112 and 0<speed<5:speed+=1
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

def check_rescue_scroll(image):
    """Replay a right-edge rescue using the linked ScrollHandler and camera writes."""
    from py65.devices.mpu6502 import MPU
    from itertools import product
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    m[0xa000:0xc000]=image[8208:16400]
    m[0x8a1e]=0x60  # screen-position calculation after the camera writes
    count=0
    for lead,dx,start in product((0,8),(1,2,3),(128,210,230,234)):
        m[0x6002],m[0x767],m[15]=lead,194,8
        m[0x71d],m[0x71f]=7,254
        for frame in range(start-127):
            x=start-frame
            m[0x701],m[0x75a],m[0x5d9d]=dx,x,x-10
            before=m[0x71d]*256+m[0x71f]
            cpu.pc=0xa9d4
            for _ in range(80):
                if cpu.pc==0xaa47:break
                cpu.step()
            assert cpu.pc==0xaa47 and cpu.sp==255
            assert m[0x71d]*256+m[0x71f]-before==dx+1==m[0x776]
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

    if mode=='warp':
        from coop_sky import warp
        return warp(text)
    if mode=='sky':
        return script.replace('#qm.stage_Main_costs>=260','#qm.stage_Main_costs>=460').replace(
            'right=n>14 and x<285,a=gap<55','up=n<340,down=n>=340,b=n==342').replace(
            'right=n>=190,a=n>=312','right=false').replace(
            'local pos=r(0x5d9d)','local pos=r(0xbd)').replace(
            'math.abs(pos-qm.lastPos)<=6','math.abs(pos-qm.lastPos)<=10').replace(
            'pos,r(0x5d9e),r(15)','pos,r(0xa4),r(15)')
    if mode=='ships':
        script=script.replace("#qm.stage_Main_costs>=260","#qm.stage_Main_costs>=310")
        script=script.replace("right=n>14 and x<285,a=gap<55","a=n%12<5").replace("right=n>=190,a=n>=312","right=n>=165 and n<205")
        script=script.replace("local pos=r(0x5d9d)","local pos=r(0x6d9d)").replace("r(0x5d9e)","r(0x6d9e)")
        # A lag IRQ can poll while the ship and partner buffers are exchanged.
        # Sample after the complete restore instead.
        a=script.index(' if n>=25 then\n  local pos=')
        b=script.index('end),emu.eventType.inputPolled)',a)
        obs=script[a:b]
        script=script[:a]+script[b:]
        script=script.replace(' local n=qm.restored',' local n=qm.restored\n local cam=r(0x71d)*256+r(0x71f)\n local x=r(0x75)+256*r(0x5c)\n'+obs)
    if mode=='reverse':
        script=script.replace('right=n>14 and x<285,a=gap<55','right=n>=245,a=gap<55').replace('right=n>=190,a=n>=312','right=n>14 and n<245')
    return script

def check(result,mode=True,*,receipt=None):
    if mode=='warp':
        for name,v in result['rows'].items():
            q=v['receipt']['qm']
            print(name,q['route'][-12:],flush=True)
            assert q.get('warped') and q.get('crossed'),name
            assert q['warped'][1]==1 and q['route'][-1][6:8]==[3,1]
            assert any(x>2500 and y==0 and tile==82
                       for n,x,y,cam,u,v,state,world,tile in q['route']),name
        result['scope']='First area byte changed to underground 1-2. Controller-driven roof traversal to a warp pipe.'
        key='warp' if set(result['rows'])=={'KIRBY'} else 'warp-ships'
        Path('docs/qa',receipt or f'coop-{key}.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    if mode=='sky':
        from coop_guests import VEHICLES
        assert result['passed'] and set(result['rows'])==set(VEHICLES+('KIRBY',))
        for name,v in result['rows'].items():
            route=v['receipt']['qm']['route']
            print(name,route,flush=True)
            assert all(p[4:]==[1,8] for p in route)
            assert min(p[3] for p in route)<=8 and route[-1][3]>=40
        result['scope']='Hold Up above the first terrain row and descend without screen wrap in 1-1.'
        Path('docs/qa',receipt or 'coop-sky.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        print(name,q['route'])
        if mode=='ships':
            rows=q['route']
            assert q['restored']>=250
            assert all(p[5]==8 and p[3]<=2 for p in rows if 100<=p[0]<=150)
            assert rows[3][2]==rows[5][2] and rows[9][2]>rows[5][2]+45
            assert len(rows)>=12 and rows[9][2]==rows[10][2]==rows[11][2] and rows[11][3]==1
            assert q['firing']>0
            continue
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
    if mode=='ships':
        from coop_guests import VEHICLES
        assert set(result['rows'])==set(VEHICLES)
        result['scope']='Ship auto-scroll stops for idle P2, resumes on movement, then stops again.'
    suffix={True:'','reverse':'-reverse','ships':'-ships'}[mode]
    Path('docs/qa',receipt or f'coop-camera{suffix}.json').write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    from coop_private_probe import run
    run(camera=True)
