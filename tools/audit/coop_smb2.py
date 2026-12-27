"""Partner body records for the eight slot-24 variants."""
from itertools import product
from py65.devices.mpu6502 import MPU
from coop_mario_kernel import assemble

NAMES=('SMB2 MARIO','SMB2 LUIGI','SMB2 TOAD','SMB2 PEACH','IMAJIN','LINA','PAPA','MAMA')
PAGES=(796,802,800,798,804,805,806,807)
MODES=('s2mario','s2luigi','s2toad','s2peach','imajin','lina','papa','mama')

def route(text,row,mode):
    from coop_ff import route as original
    i=MODES.index(mode)
    text=original(text,row,'fighter')
    text=text.replace('a=n>=80 and n<93','a=n>=80 and n<168')
    return (text.replace('{4,4,1,1,1,1}','{4,4,4,1,1,1,1,1,1,1}')
            .replace('==21 and r(0x6002)==22','==24 and r(0x6002)==25')
            .replace('for j=1,4 do\n  if r(0x5fef)','for j=1,8 do\n  if r(0x5fef)')
            .replace('r(0x5fef)==0',f'r(0x5fe3)=={i}').replace('FF slot','S2 slot')
            .replace('FF class','S2 variant'))

def check_opening(result,mode,receipt):
    i=MODES.index(mode)
    assert result['passed'] and set(result['rows'])=={'MARIO','LUIGI'}
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        assert q['classPages']=={str(PAGES[i]):255},q['classPages']
        assert q['ringChecks']>0 and len(q['poses'])==121
        for n in ('30','90'):
            assert q['poses'][n][:3]==[PAGES[i]%256,PAGES[i]%256,5 if i<4 else 4],q['poses'][n]
        assert q['poses']['90'][7]<q['poses']['30'][7]
        heights=[q['poses'][str(n)][7] for n in range(81,151)]
        assert min(heights)=={'s2luigi':50,'mama':81}.get(mode,108)
        # Gravity's first zero-velocity update probes one pixel down.
        plateau=heights[-36:]
        print(name,mode,min(heights),plateau[0],plateau[-1])
        assert (len(set(plateau))==1 and plateau[0]<=min(heights)+1)==(mode in ('s2peach','lina'))
        assert all(p[8:]==[0 if name=='MARIO' else 8,209+2*i] for p in q['poses'].values())
    print(mode,'both leads passed')

def check_stage(q,mode,lead):
    i=MODES.index(mode)
    assert q['pole']<q['arrived']<=q['finished']-32
    assert q['reentry']==[lead,209+2*i,lead//8]
    assert q['route'][-1][5:10]==[8,1,194,209+2*i,194]
    assert q['ringChecks']>0 and q['reentryWrites']>5
    assert q['classReturn']=={str(PAGES[i]):255}

def records(image):
    bank=image[16+80*8192:16+81*8192]
    # The US profiles share two facing records per unladen pose. Luigi
    # uses Mario's record offsets with a different physical graphics page.
    pointers=[]
    for profile,action,face in product((0,128,64),(0,4,12),(0,1)):
        i=bank[0xe00+profile+action+face]
        addr=0xec8+21*i
        assert i<70 and bank[addr]==20 and max(bank[addr+1:addr+21:4])<64
        pointers.append(0xc000+addr)
    # Fold the source DdqBuildPose cell loop at build time. All four
    # characters share the template and tile indices, but not the CHR.
    frames=bank[0x15bd:0x15bd+44]
    assert frames[:4]==bytes((0,2,4,6))
    data=bytearray()
    for action,face in product((0,2,6),(0,1)):
        pointers.append(0xca10+len(data))
        data.append(16)
        for cell in range(4):
            tile=frames[4*action+(cell^face)]+6
            assert tile<64 and tile%2==0
            data.extend((tile,face*64,16*(cell//2),8*(cell%2)))
    assert len(data)==102 and len(pointers)==24
    tables=bytes(p&255 for p in PAGES)+bytes((0,0,6,12,18))
    tables+=bytes(p&255 for p in pointers)+bytes(p>>8 for p in pointers)
    assert len(tables)==61
    return data,tables

def reader(image):
    code=assemble("""
; Every full land jump passes -6, including launch on a gravity tick.
; Swims and stomps start at -3 and -4. Run before retained-OAM skip.
lda $5d9f
cmp #$fa
bne @ready
lda $5db9
bne @ready
ldx $0768
cpx #$d7
beq @float
cpx #$db
beq @float
cpx #$df
beq @high
cpx #$d3
bne @ready
dec $5d9f
high:
dec $5d9f
; Negative until resetV. The hover path falls through to gravity for
; a negative countdown, so holding A cannot freeze a high jumper.
dec $5db9
bne @ready
float:
lda #$3c
sta $5db9
ready:
lda $013c
bne @resume
jsr @render
resume:
jmp $a895
render:
lda $7da1
pha
lda $0768
lsr a
and #$07
tax
lda $a920,x
sta $014e
lda #$83
sta $73e7
lda #$01
sta $73ee
inc $0146
ldy #$d0
cpx #$04
bcc @usa
ldy #$fd
ldx #$04
usa:
sty $7da1
sty $5116
lda $a928,x
tax
lda $5d9f
bne @jump
lda $dd
and #$03
beq @face
lda $5da3
and #$04
beq @face
bne @step
jump:
inx
inx
step:
inx
inx
face:
bit $5da2
bvs @pointer
inx
pointer:
lda $a92d,x
sta $09
lda $a945,x
sta $0a
lda #$10
sta $04
ldy #$00
jmp $ac8e
""",0xaab3)
    assert len(code)<=0xab50-0xaab3,len(code)
    return code

def check(image):
    cpu=MPU()
    m=cpu.memory
    def bank(n):
        return image[16+n*8192:16+(n+1)*8192]
    m[0xa000:0xc000]=bank(120)
    src=bank(80)
    assert bank(125)[0xa10:0xa76]==records(image)[0]
    count=0
    for i,left,pose,free in product(range(8),(0,1),range(3),(0,2,48)):
        m[0x768]=209+2*i
        m[0x5da2]=64*left
        m[0x5d9d],m[0x5d9e]=96,192
        m[0x5d9f],m[0xdd],m[0x5da3]=(253 if pose==2 else 0),int(pose==1),4
        m[0x7da1]=m[0x5116]=0xbe
        m[0x200:0x300]=[43]*256
        slots=[0x210+4*j for j in range(60) if j%5][:free]
        for slot in slots:m[slot]=248
        expected=m[0x200:0x300]
        cpu.pc=0xa880
        switches=[]
        for _ in range(1600):
            if cpu.pc==0x15a:break
            old=m[0x5116]
            cpu.step()
            if old!=m[0x5116]:
                switches.append(m[0x5116])
                m[0xc000:0xe000]=bank(m[0x5116]&127)
        assert cpu.pc==0x15a and cpu.sp==255 and cpu.a==0xed
        assert switches==[208 if i<4 else 253,190] and m[0x7da1]==190,(i,switches,m[0x7da1],m[0x13c])
        assert (m[0x73ee],m[0x73e7],m[0x14e])==(1,131,PAGES[i]&255)
        face=1-left
        if i<4:
            idx=(0,0,128,64)[i]+4*(0,1,3)[pose]+face
            off=0xec9+21*src[0xe00+idx]
            parts=[src[t:t+4] for t in range(off,off+20,4)]
        else:
            off=0x15bd+(0,8,24)[pose]
            parts=[(src[off+(j^face)]+6,64*face,16*(j//2),8*(j%2)) for j in range(4)]
        for slot,(tile,attr,y,x) in zip(slots,parts):
            expected[slot-512:slot-508]=[(176+y)&255,193|tile,(attr&192)|(attr&3 or 1),96+x]
        assert m[0x200:0x300]==expected,(i,left,pose,free)
        count+=1
    return count

def check_jumps(image):
    """Run both physical code banks through the real motion-to-guest handoff."""
    banks={n:image[16+n*8192:16+(n+1)*8192] for n in (43,120)}
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    def jump(i,phase,held,water):
        bank=80 if i<4 else 125
        m[0xc000:0xe000]=image[16+bank*8192:16+(bank+1)*8192]
        m[:0x8000]=bytes(32768)
        m[0x3b0:0x3c0]=bytes([0x51])*16
        m[0x768],m[0x706],m[15]=209+2*i,water,8
        m[0x5d9c:0x5da0]=bytes((194,96,192,0))
        m[0x5da3]=phase
        trace=[]
        for frame in range(160):
            m[0xdd]=128 if frame==0 or held else 0
            m[0x13c]=frame%3
            m[0x200:0x300]=bytes([248])*256
            for n in (43,120):
                physical=78 if n==43 else bank
                m[0xc000:0xe000]=image[16+physical*8192:16+(physical+1)*8192]
                m[0xa000:0xc000]=banks[n]
                cpu.pc=0xa880
                for _ in range(1800):
                    if cpu.pc==0x15a:break
                    cpu.step()
                assert cpu.pc==0x15a and cpu.sp==255 and cpu.a==(248 if n==43 else 237),(i,n,frame,cpu)
            trace.append((m[0x5d9e],m[0x5d9f],m[0x5db9]))
            if trace[-1]==(192,0,0):break
        assert trace[-1]==(192,0,0) and trace[0][0]<192,(i,phase,trace[-4:])
        return trace
    count=0
    for phase,held,water in product(range(4),(0,1),(0,1)):
        traces=[jump(i,phase,held,water) for i in range(8)]
        count+=8
        assert traces[0]==traces[2]==traces[4]==traces[6]
        assert traces[3]==traces[5]
        if water:
            assert all(t==traces[0] for t in traces)
        else:
            assert min(traces[1])[0]<min(traces[7])[0]<min(traces[0])[0]
            assert len(traces[3])-len(traces[0])==60*held
            assert sum(1 for _,v,h in traces[3] if v==0 and 0<h<60)==59*held
    return count

if __name__=='__main__':
    import coop_alias_checks as audit
    from coop_menu_matrix import check as menu
    from roster_madeline_1226 import roster
    raw=audit.N.Lives.T.B.ROM.read_bytes()
    image=audit.M.compose(audit.K.probe(raw))
    print(check(image),check_jumps(image),menu(image,roster(audit.C.source_parent(raw)))['accepted'])
