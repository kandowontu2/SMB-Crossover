"""P2 star contact in the existing co-op collision worker."""
import json
import coop_rygar_reach as base
from coop_mario_kernel import SOURCE,assemble
from coop_rygar_pair import at,H,QA

OLD=('contact:'+SOURCE.split('contact:')[1]).replace('ldy $5daa','ldy $5dbc')
NEW="""
contact:
ldx $5dab
lda #$00
sta $5dab
lda $5da8
jmp @protect
check:
beq @returnTouch
ldx #$05
enemy:
lda $10,x
cmp #$01
bne @skip
lda $17,x
cmp #$2e
beq @item
cmp #$33
bne @class
lda #$08
class:
cmp #$16
bcs @skip
tay
lda @policy,y
beq @skip
sta $09
cpy #$06
beq @walker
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
cmp #$04
bcs @skip
common:
"""+OLD.split('common:')[1].split('overlap:')[0]+"""
overlap:
ldy $17,x
cpy #$2e
bne @actor
lda $34,x
cmp #$02
bcc @growth
bne @life
lda #$f4
sta $5da8
bne @queueItem
life:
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
ldy $5da8
bne @star
ldy $09
"""+OLD[OLD.index('cpy #$03\nbeq @sideHit'):].replace('jmp @hurt','jmp @hurt\nstar:\njmp $9af5')

# Rebuild only the co-op worker. The intervening music leaves remain literal.
HEAD=SOURCE[:SOURCE.index('alive:')]+"""
alive:
lda #$b1
sta $016c
lda #$b0
sta $016d
lda #$0c
jmp $015a
"""+SOURCE[SOURCE.index('head:'):SOURCE.index('contact:')].replace('ldy $5daa','ldy $5dbc')
# Only initial spawn called respawn. The following loop already clears
# both velocity bytes, and immediately replaced the old X with lead+24.
HEAD=HEAD.replace('jsr @respawn\ntxa','''lda $bd
clc
adc #$10
bcc @initial
lda #$10
initial:
sta $5d9e
lda $0571''')
def source():
    s=HEAD+NEW
    a=s.index('respawn:')
    b=s.index('resetV:')
    # Values 01..F0 retain ordinary hurt/reentry countdown behavior.
    # A star starts at F4, advancing to zero over 12 frame-counter ticks.
    s=s[:a]+"""
protect:
beq @resume
cmp #$f1
bcs @powered
dec $5da8
rts
powered:
lda $0e
and #$3f
bne @resume
inc $5da8
resume:
inx
jmp @check
"""+s[b:]
    # Both vertical additions follow a successful unsigned upper bound.
    s=s.replace('lda $5d9e\nclc\nadc #$0f','lda $5d9e\nadc #$0f').replace('lda $5d9e\nclc\nadc #$0b','lda $5d9e\nadc #$0b')
    s=s.replace('jsr @face\nlda #$03','jsr @face').replace('sta $053f,x\nrts','sta $053f,x\nlda #$03\nrts')
    s=s.replace('sty $5d9f\nldy #$04','sty $5d9f\naward:\nldy #$04').replace('sbc #$04\nldy #$04\nbne @score','sbc #$04\nbcs @award')
    s=s.replace('sbc $be,x\nbcc @skip','sbc $be,x\nlowSkip:\nbcc @skip')
    s=s.replace('cmp #$08\nbcs @bodyHit\nbit $5d9f\nbpl @bodyHit\njmp @skip','bit $5d9f\nbpl @bodyHit\ncmp #$08\nbcc @lowSkip')
    return s

def addr(label):
    return int.from_bytes(assemble(source()+'\njmp @'+label,0xa880)[-2:],'little')

def compose(parent):
    assert H(parent)==base.CHILD
    out=bytearray(parent)
    start=at(43,0xa880)
    pre=SOURCE.split('alive:')[0]+"""
alive:
.hex a9b18d6c01a9b08d6d01a90c4c5a01c915a9f769004c5a01
"""+SOURCE[SOURCE.index('head:'):SOURCE.index('contact:')].replace('ldy $5daa','ldy $5dbc')+OLD
    old=assemble(pre,0xa880)
    new=assemble(source(),0xa880)
    assert len(new)<=len(old)==0x485
    assert new[0x34c:0x38b]==old[0x34c:0x38b]==bytes([234])*63
    for a,b in ((0,0x34c),(0x38b,len(old))):
        assert parent[start+a:start+b]==old[a:b]
        out[start+a:start+b]=new[a:b].ljust(b-a,b'\xea')
    assert parent[at(126,0x9af5):at(126,0x9afb)]==bytes.fromhex('2010eeb517c9')
    return bytes(out)

def build():
    return compose(base.build())

def fixture(image):
    seed=bytes.fromhex('a9 00 2c a9 02 2c a9 03')
    assert image.count(seed)==1
    return image.replace(seed,bytes([169,2])+seed[2:])

def native(lead=False):
    import coop_natural as n
    import coop_rygar_pair as pair
    from unittest.mock import patch
    initial=n.route
    def play(text,menu=pair.route):
        before=menu(text)
        text=initial(before[:before.index(' emu.setInput({b=n>=35')]+text[text.index(' emu.setInput({right=(n>=50'):])
        text=text.replace('>=750','>=1410').replace('<=800','<=1500')
        text=text.replace('n>=435 and n<595 and x<421','n>=435 and x<424').replace('left=n>=595 and x>415','left=false')
        text=text.replace('px<130 or n>310 and px<309','px<130 or n>310 and px<309 or n>580 and px<546').replace('a=n==363','a=n==363 or (n>=674 and n<703)').replace('and x<424','and (x<424 or n>=580 and x<689)').replace('a=jump or (n>=405 and n<425) or (n>=650 and n<670)','a=(jump and n<560) or (n>=405 and n<425) or (n>=580 and n<605) or (n>=743 and n<770)')
        if lead:
            text=text.replace('px<309 or n>580 and px<546','px<422').replace('x<424 or n>=580 and x<689','x<341').replace('a=n==363 or (n>=674 and n<703)','a=n==363')
        return text.replace(' if n%25==0 then','''
 if n%20==0 or (n>=720 and n<890 and n%3==0) or qm.savedStar~=r(0x5da8) then
  qm.savedStar=r(0x5da8)
  qm.test=qm.test or {}
  local v={n,px,x,r(0x5d9e),r(0x5daa),r(0x75b),r(0x5da8),r(0x79c),r(0xe),r(15),r(0x766)}
  for i=0,5 do if r(16+i)==1 then
    table.insert(v,{r(23+i),r(31+i),r(0x76+i)+256*r(0x5d+i),r(0xbe+i),r(52+i)})
  end end
  table.insert(qm.test,v)
 end
 if n%25==0 then''')
    with patch.object(pair,'route',play):
        pair.native(lambda:fixture(build()),'MARIO','star-p1' if lead else 'star')

CHILD='2d106fe54cda6ce91243a7c0cc8b093196669259c744a2b0f93709fa2458a53e'

def timers(image):
    from py65.devices.mpu6502 import MPU
    from itertools import product
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    p=at(43,0xa000)
    m[0xa000:0xc000]=image[p:p+8192]
    entry=addr('contact')
    def call():
        cpu.pc,cpu.sp=entry,255
        cpu.stPushWord(0x7fff)
        for _ in range(512):
            if cpu.pc==0x9af5:return True
            if cpu.pc==0x8000:
                assert cpu.sp==255
                return False
            cpu.step()
        raise AssertionError(hex(cpu.pc))
    changes=0
    for timer,frame in product(range(1,256),range(64)):
        m[0xe],m[0x5da8],m[0x5dab]=frame,timer,255
        assert not call()
        assert m[0x5da8]==(timer-1 if timer<=240 else (timer+(not frame))%256)
        changes+=1
    tests=0
    for slot,p1,p2,actor in product(range(6),range(3),range(3),(0,6,8,10,12,13,14,18,21,51,46)):
        m[0x10:0x16]=bytes(6)
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x75b],m[0x79c],m[0x5daa],m[0x768]=p1,17,p2,137
        m[0x5d9d],m[0x5d9e]=96,192
        m[0x10+slot],m[0x17+slot],m[0xa5+slot]=1,46,1
        m[0x76+slot],m[0xbe+slot],m[0x34+slot]=96,192,2
        m[0x1f+slot]=7
        assert not call() and not m[0x5da8]
        m[0x1f+slot]=128
        assert not call() and m[0x5dab]==slot+1 and m[0x5da8]==244
        m[0x17+slot]=actor
        m[0x1f+slot]=0 if actor!=46 else 128
        m[0xe]=45
        assert call()==(actor!=46)
        assert m[0x5da8]==244 and m[0x5daa]==p2 and m[0x75b]==p1 and m[0x79c]==17
        m[0x5da8]=240
        assert not call() and m[0x5da8]==239
        tests+=1
    return changes,tests

def compare(parent,image):
    from itertools import product
    from py65.devices.mpu6502 import MPU
    copies=[]
    for data in (parent,image):
        m=bytearray(65536)
        for bank,pc in ((43,0xa000),(78,0xc000)):
            p=at(bank,pc)
            m[pc:pc+8192]=data[p:p+8192]
        copies.append(MPU(memory=m))
    def tick(cpu):
        m=cpu.memory
        m[15],m[0xdd],m[0x768]=8,pad,hero
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x5d9c:0x5da0]=bytes((194 if active else 0,88,y,v&255))
        m[0xbd],m[0x571],m[0x5daa]=y,64,tier
        m[0x3b0:0x3c0]=bytes([84])*16
        cpu.pc,cpu.sp,cpu.p=0xa880,244,0x24
        cpu.stPushWord(0x7fff)
        for _ in range(2500):
            if cpu.pc in (0x15a,0x8000):break
            cpu.step()
        else:raise AssertionError(hex(cpu.pc))
        return cpu.pc,cpu.sp,m[0x5d9c:0x5dbd],m[0x16c:0x16e]
    count=0
    for active,hero,tier,y,v,pad in product((0,1),(0,5,137,35),range(3),(0,32,176,192,239,240,255),(-4,0,3),(0,1,2,64,128)):
        assert tick(copies[0])==tick(copies[1]),(active,hero,tier,y,v,pad)
        count+=1
    return count

def qualify():
    from coop_expanded_gate import read
    from coop_edn8_pair import PIN
    from coop_expanded_checks import check_mount
    from coop_contact_checks import check
    from coop_motion_checks import check_bump
    parent=base.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('rygar-reach-gate')['candidate_SHA256']
    assert check_mount(image)==read('wall-gate')['bootstrap']
    assert check(image,contact_pc=addr('contact'))==read('rygar-gate')['combat']
    assert base.test(image,contact_pc=addr('contact'))==216
    assert timers(image)==(16320,594)
    assert compare(parent,image)==2520 and check_bump(image)==4096
    stage=read('star-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('star-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    sha=H(fixture(image))
    routes={}
    for lead in (False,True):
        r=read('rygar-star-p1' if lead else 'rygar-star')
        assert r['candidate_SHA256']==sha and r['passed']
        t=r['trace']
        assert any(a[0]==46 and a[4]==2 and a[1]>=128 for v in t for a in v[11:])
        index=7 if lead else 6
        assert all(v[13-index]==0 and v[4:6]==[0,0] and v[10]==2 for v in t)
        start=next(v[0] for v in t if v[index])
        end=next(v[0] for v in t if v[0]>start and not v[index])
        if not lead:
            assert 705<=end-start<=768
            assert sorted(set(v[6] for v in t))==[0,*range(244,256)]
            assert any(start<v[0]<end and v[3]==192 and any(a[0]==6 and a[1]&32 for a in v[11:]) for v in t)
        routes['P1' if lead else 'P2']=dict(observed_start=start,observed_end=end)
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=base.CHILD,
        mapper_SHA256=PIN,fixture_SHA256=sha,star_routes=routes,clock_cases=16320,
        pickup_contacts=594,motion_pairs=2520,bumps=4096,diskarmor=216,
        scope='Star fixture changes first mushroom block to a star. Mario and Rygar alternate pickups. P2 contact tested against a Goomba in Mesen. No P2 star palette animation or music change.')
    (QA/'coop-star-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('star-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==base.CHILD and set(proof['star_routes'])=={'P1','P2'}
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (base.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
