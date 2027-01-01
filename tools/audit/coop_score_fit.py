"""Private co-op award paths, packed inside the original A3 score routines."""
import coop_score_credit as credit
import coop_mini_height as prev
from coop_mini_height import H, QA, read, assemble
from coop_score_credit import at

TOP_OLD=bytes.fromhex('208cb838adba07edae07adb907edad07adb807edac07adb707edab07adb607edaa07adb507eda907a205a0ff901ee8c8bdaf0799a907e8c8bdaf0799a907e8c8bdaf0799a907e8c8c00690e460adaf07cda907d028adb007cdaa07d020adb107cdab07d018adb207cdac07d010adb307cdad07d008adb407cdae07f0cf90cda200a000f0ab')
TOP=0xb83f
SOURCE="""
ldx #$05
jsr @compare
ldx #$0b
compare:
ldy #$05
sec
digit:
lda $07af,x
sbc $07a9,y
dex
dey
bpl @digit
bcc @done
copy:
inx
iny
lda $07af,x
sta $07a9,y
cpy #$05
bcc @copy
inx
iny
cpy #$06
done:
rts
immediate:
jsr @isP2
bcs @guest
bcc @normal
delayed:
asl a
bcs @guest
normal:
ldx $0758
bpl @award
guest:
ldx #$01
award:
txa
jmp $b818
setup:
jsr @isP2
lda #$60
ror a
sta $0129,x
lda $be,x
sta $011b,x
lda $76,x
sec
sbc $071f
sta $0114,x
rts
isP2:
"""+credit.helper_source().split('isP2:\n')[1]

def layout():
    code=bytes(assemble(SOURCE,TOP))
    labels={n:int.from_bytes(assemble(SOURCE+'\njmp @'+n,TOP)[-2:],'little')
            for n in ('immediate','delayed','setup','isP2')}
    assert len(code)<=len(TOP_OLD)==133,len(code)
    return code,labels

def compose(parent):
    assert H(parent)==prev.CHILD
    code,labels=layout()
    # Reuse the signed direct stomp and pickup sites from the source prototype.
    _,spec=credit.compose(parent,helper_pc=TOP,helper_preimage=TOP_OLD)
    image=bytearray(parent)
    def put(bank,pc,old,new):
        p=at(bank,pc)
        assert parent[p:p+len(old)]==old and len(new)<=len(old),(bank,hex(pc),len(new))
        image[p:p+len(old)]=new.ljust(len(old),b'\xea')
    for r in spec['journal']:
        if r['role'].startswith('P2 '):
            put(r['bank'],r['address'],bytes.fromhex(r['before']),bytes.fromhex(r['after']))
    put(3,TOP,TOP_OLD,code)
    delayed=labels['delayed']
    core=credit.core_source().replace('lda #$15\nsta $016c\nlda #$b8',
        f'lda #${delayed&255:02x}\nsta $016c\nlda #${delayed>>8:02x}')
    put(126,credit.CORE_START,assemble(credit.CORE_OLD,credit.CORE_START),assemble(core,credit.CORE_START))
    # Keep the same owner through the native decimal math and HUD calls.
    put(3,0xb815,bytes.fromhex('ae5807bc3bb8a20520c189ac5807b93db84c97be'),
        assemble(f"""
jmp ${labels['immediate']:04x}
pha
ldy $b83b,x
ldx #$05
jsr $89c1
pla
tay
lda $b83d,y
jmp $be97
""",0xb815))
    # Preserve the original flags across the entire FarCall and reload X position.
    pc=labels['setup']
    put(36,0xbfc0,bytes.fromhex('9d0d01a9309d2901b5be9d1b0108b57638ed1f072809009d1401209594a9008df67f60'),
        assemble(f"""
sta $010d,x
php
lda #${pc&255:02x}
sta $016c
lda #${pc>>8:02x}
sta $016d
lda #$83
jsr $015a
plp
lda $0114,x
jsr $9495
lda #$00
sta $7ff6
rts
""",0xbfc0))
    return bytes(image)

def native(image,tag):
    from coop_mini_walk import observe
    from coop_natural import route
    def track(text,marker):
        text=route(text).replace('#audio.frames<=700','#audio.frames<=1300').replace('>=750','>=735')
        text=text.replace('if update==90 then qm.jump','if update==415 then qm.jump')
        text=text.replace('if update==180 then qm.landing','if update==380 then qm.landing')
        if tag.startswith('coin'):
            text=text.replace('n>=435 and n<595 and x<421','n>=435 and n<565 and x<417').replace(
                'n>=595 and x>415','n>=565 and x>368')
        if tag.startswith('lead'):
            text=text.replace('px<309','px<210 or n>=516 and px<309').replace('a=n==363',
                'left=n>=411 and n<480 and px>264,a=n==363 or n>=482 and n<503')
        return text.replace(marker,marker+"""
   qm.motion=qm.motion or {}
   local a,b=0,0
   for k=0,5 do
    a=10*a+r(0x7af+k)
    b=10*b+r(0x7b5+k)
   end
   local key=table.concat({a,b,r(0x763),r(0x5daa),r(0x75b)},'/')
   if key~=qm.prevKey or update%100==0 then
    table.insert(qm.motion,{update,a,b,r(0x763),r(0x5daa),r(0x75b),r(0x758),r(0x5d9d)+r(0x71f)+256*r(0x71d),r(0x75)+256*r(0x5c),r(0xbd)})
    qm.prevKey=key
   end
""")
    name='scorefit-'+tag
    observe(image,'MINI MARIO',name,mirror=False,transform=track,expected_pages=[968])
    print(read(name)['checks']['motion'],flush=True)

def cpu_checks(parent,image):
    from itertools import product
    from random import Random
    from coop_giant_mixed import MixedBus
    from coop_mario_kernel import MPU
    def mount(data,bank):
        m=MixedBus(data)
        m.map(1,128+bank)
        m[0x145]=128+bank
        c=m.cpu=MPU(memory=m,pc=TOP)
        return m,c
    def execute(pair,pc,stack=b'',slot=2,stop=0x7fff):
        m,c=pair
        c.sp,c.pc,c.a,c.x,c.y,c.p=0xc0,pc,6,slot,77,0x61
        m[0x1c1:0x200]=stack.ljust(63,b'\x24')
        c.stPushWord(0x7ffe)
        for _ in range(3000):
            if c.pc==stop:break
            c.step()
        else:raise AssertionError(hex(c.pc))
        assert m[0x145]==m.maps[1]
        return c.a,c.x,c.y,c.p,c.sp,bytes(m[0x7a9:0x7bb])
    old,new=mount(parent,3),mount(image,3)
    rng=Random(104)
    top=scores=setup=0
    for a,b,d in product((0,1,99999,999998,999999,None),repeat=3):
        for _ in range(10):
            data=bytes(map(int,''.join(f'{v if v is not None else rng.randrange(1000000):06}' for v in (a,b,d))))
            for m,c in (old,new):m[0x7a9:0x7bb]=data
            baseline,actual=execute(old,TOP),execute(new,TOP)
            assert baseline==actual,(data,baseline,actual)
            top+=1
    for tag,control,slot,lead in product((0,128),range(1,12),range(6),range(2)):
        m,c=new
        m[0x771],m[0x758]=1,lead
        m[0x10d+slot],m[0x129+slot]=control,tag+43
        m[0x130:0x137]=bytes(7)
        m[0x7af:0x7bb]=bytes(12)
        result=execute(new,0x8964,slot=slot,stop=0xb826)
        owner=1 if tag else lead
        amount=(100,200,400,500,800,1000,2000,4000,5000,8000,0)[control-1]
        digits=bytearray(12)
        digits[owner*6:owner*6+6]=bytes(map(int,f'{amount:06}'))
        assert result[0]==(19 if owner else 2) and bytes(m[0x7af:0x7bb])==digits,(tag,control,lead,result)
        scores+=1
    before,after=mount(parent,36),mount(image,36)
    for slot,x,scroll,guest in product(range(6),(0,60,255),(0,42,255),range(2)):
        for m,c in (before,after):
            m[0x76+slot],m[0xbe+slot],m[0x71f]=x,166,scroll
        frame=credit.P2_FRAME if guest else b''
        one,two=[execute(pair,0xbfc0,frame,slot) for pair in (before,after)]
        a,b=before[0],after[0]
        assert b[0x129+slot]==48+128*guest
        assert one==two and all(a[p]==b[p] for p in (0x10d+slot,0x11b+slot,0x114+slot,0x7ff4,0x7ff5,0x7ff6)),(one,two)
        setup+=1
    return dict(high_score=top,popup=scores,setup=setup)

CHILD='30279739699d0e923cf7bd68fbf205dc489e88a3b3f365190bd72089dec779c4'

def build():
    return compose(prev.build())

def verify(parent):
    import json
    image=compose(parent)
    assert H(image)==CHILD
    outcomes={}
    for name in ('before','mini','coin','lead'):
        rec=read('scorefit-'+name)
        assert rec['candidate_SHA256']==(prev.CHILD if name=='before' else CHILD)
        rows=rec['checks']['motion']
        assert all(r[6]==0 for r in rows)
        outcomes[name]=rows[-1][1:4]
    assert outcomes['before']==[1000,0,0]
    assert outcomes['mini']==[0,1000,0]
    assert outcomes['coin']==[0,1020,1]
    assert outcomes['lead']==[20,1000,1],outcomes
    proof=dict(parent_SHA256=prev.CHILD,candidate_SHA256=CHILD,installed=False,
        cpu=cpu_checks(parent,image),controller_totals_P1_P2_coins=outcomes,
        scope='World 1-1 Mario and Mini. Counters only. Header still shares VRAM targets. No installer.',
        remaining=['Stacked names and scores, shared coins and HUD attributes',
                   'Delayed chain ownership, stage awards and native interrupt checks'])
    (QA/'coop-scorefit-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    return proof
