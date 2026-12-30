"""Compare each row-four SMB2 partner's horizontal motion with its P1 profile."""
from unittest.mock import patch
import coop_partner_charge as prev
from coop_partner_charge import family,pair,read,H
from coop_partner_charge import bodies,ring

# The ordinary guest floor handler increments $5da4 once. Keep signed
# speed in bits 7..1 and discard that landing bit on the next update.
# This family only tests bit 6 of $5da2 for facing. Its low nibble
# carries the horizontal fraction across direction changes.
PACE="""
ldx $0706
beq @dry
lda #$00
sta $5db8
sta $5da4
jmp $c4b9
dry:
lda $dd
pha
stx $dd
jsr $c4b9
pla
sta $dd
and #$03
tax
cpx #$01
lda $5da4
and #$fe
bcs @walk
bmi @negative
sbc #$05
bpl @apply
bmi @zero
negative:
inx
adc #$06
bmi @apply
zero:
lda #$00
beq @apply
walk:
ldy $0768
cpy #$d9
ldy #$30
bcs @limit
bit $dd
bvc @limit
ldy #$48
limit:
sty $09
dex
beq @increase
dec $09
eor #$ff
increase:
clc
adc #$04
bmi @sign
cmp $09
bcc @sign
lda $09
sign:
cpx #$01
bcc @apply
eor #$ff
apply:
sta $5da4
beq @charge
clc
adc #$60
lsr a
sta $09
lda $5da2
and #$0f
clc
adc $09
tay
and #$0f
cpx #$01
bcc @right
ora #$40
right:
sta $5da2
tya
lsr a
lsr a
lsr a
lsr a
sec
sbc #$03
beq @clear
jsr $c9b6
jmp @clear
charge:
"""

def code():
    src=prev.CODE.split('jsr $c4b9')[0]+PACE+"""lda $5d9f
bne @clear
jsr $c7dc
beq @clear
ldx $5db8
cpx #$3c
bcs @armed
lda $dd
and #$04
beq @clear
inx
stx $5db8
armed:
bit $dd
bpl @done
bit $5da0
bmi @done
cpx #$3c
bcc @clear
ldx $0768
"""+prev.CODE.split('ldx $0768\n')[1].split('edge:')[0]
    return bodies.assemble(src,0xbf00)


def compose(parent):
    assert H(parent)==prev.CHILD
    p=ring.BASE+768
    body=code()
    assert len(body)==240
    assert parent[p:p+240]==bodies.assemble(prev.CODE,0xbf00).ljust(224,b'\xff')+bytes(16)
    return parent[:p]+body+parent[p+240:]

def trial(image,idx,tag='pace'):
    original=pair.route
    def route(text):
        text=original(text)
        a=text.index(' for i=1,12 do')
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 if r(0x7309)==0 then for j=1,3 do edge(4) end end
 assert(r(0x7309)==24 and r(0x6002)==25)
 for j=1,8 do
  if r(0x5fe3)==INDEX then break end
  edge(32)
 end
 assert(r(0x5fe3)==INDEX)
""".replace('INDEX',str(idx))+text[b:]
        text=text.replace('right=p==1,up=p==8','right=p==1,up=p==8,down=p==4')
        a=text.index(' emu.setInput({b=n>=35')
        b=text.index('end),emu.eventType.inputPolled)',a)
        return text[:a]+"""
 local pad={right=(n>=36 and n<78) or (n>=119 and n<159),left=n>=82 and n<114,b=n>=119}
 emu.setInput(pad,0,0)
 emu.setInput(pad,1,1)
 if n>=30 and n<=175 and qm.last~=n then
  qm.last=n
  qm.test=qm.test or {}
  table.insert(qm.test,{n,r(0x768),r(0x75)+256*r(0x5c),r(0x5d9d)+r(0x71f)+256*r(0x71d),r(0x46),r(0x5da4),r(0x5da3),r(0xdc),r(0xdd),r(0x5dad),r(0x5da2)})
 end
 """+text[b:]
    label=tag+'-'+family.MODES[idx]
    with patch.object(pair,'route',route):
        pair.native(lambda:image,family.NAMES[idx],label)
    t=read('rygar-'+label)['trace']
    print(label,[(r[0],r[2],r[3],r[4],r[5]) for r in t if r[0]%10==0],flush=True)

CHILD='8cd11f9514bee57fb940dc8770ad37a2c580dba3ca66f52f82a2debab0321dea'

def build():
    return compose(prev.build())

def controls(image):
    assert H(image)==CHILD
    aim=ring.prev.prev.aim
    aim.rapid.base.rygar(image,'pace')
    w=aim.walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='pace')

def jump_tests(image):
    native=pair.native
    def play(builder,lead,label):
        native(builder,lead,label.replace('superjump','pacejump'))
    with patch.object(pair,'native',play),patch.object(prev,'read',jump_read),patch.object(prev,'CHILD',CHILD):
        for idx in (0,1,5,7):
            for full in (False,True):
                prev.play(image,idx,full,double=idx==0)
            prev.verify(idx,idx==0)

def jump_read(key):
    return read(key.replace('superjump','pacejump'))


def check_trial(idx):
    base=read('rygar-walkbase-'+family.MODES[idx])
    assert base['passed'] and base['candidate_SHA256']==prev.CHILD
    # Input polling can straddle two gameplay updates. Align on the
    # partner's actual step counter, not the emulator callback index.
    old={r[6]:r for r in base['trace']}
    old_delta=max(abs(r[3]-r[2]-24) for r in old.values())
    assert old_delta>10
    row=read('rygar-pace-'+family.MODES[idx])
    assert row['passed'] and row['candidate_SHA256']==CHILD
    trace=row['trace']
    assert len(trace)>=130 and trace[0][2:4]==[40,64]
    delta=0
    saw=set()
    limit=36 if idx<4 else 24
    matched=0
    for n,ident,x,y,v,w,phase,lead,pad,shot,face in trace:
        assert ident==209+2*idx and lead==pad
        if phase in old:
            assert (x,v,lead)==(old[phase][2],old[phase][4],old[phase][7]),(idx,n,x,v,lead,old[phase])
            matched+=1
        assert (2*v)&255==w&254,(idx,n,v,w)
        delta=max(delta,abs(y-x-24))
        if 55<=n<=76 and v==24:saw.add('walk')
        if 101<=n<=113 and v==232:saw.add('left')
        if 120<=n<=123 and v>=240 and pad==65:
            assert face<16 and shot==4
            saw.add('turn_shot')
        if 145<=n<=158 and v==limit:saw.add('run')
        if n>=172 and v==0:saw.add('stop')
    assert matched>=120 and delta<=2 and len(saw)==5,(idx,delta,saw)
    return dict(samples=len(trace),lead_samples_unchanged=matched,prior_max_difference_px=old_delta,
                max_position_difference_px=delta,walk=24,hold_B=limit,
                turn_shot='right while moving left')


def simulations(parent,image):
    import coop_full_selector as selector
    from itertools import product
    others={k:v for k,v in selector.PARTNERS.items() if k not in family.NAMES}
    with patch.object(selector,'PARTNERS',others):
        report=prev.simulations(parent,image)
    count=0
    for idx,tier,left in product(range(8),range(3),range(2)):
        hero=209+idx*2
        m=prev.actor(image,hero)
        m[0x5daa]=tier
        m[0x3a4 if left else 0x3a8]=84
        pad=66 if left else 65
        for _ in range(40):
            prev.step(m,pad)
            assert 78<=m[0x5d9d]<=114 and m[0xdd]==pad
        assert m[0x5d9d]==(78 if left else 114)
        for _ in range(32):
            prev.step(m,pad^3)
        assert (m[0x5d9d]>78 if left else m[0x5d9d]<114)
        m[0x706]=1
        prev.step(m,pad)
        assert m[0x5da4]==m[0x5db8]==0
        count+=1
    report['wall_and_water']=count
    return report


def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('superjump-gate')['candidate_SHA256']
    for pose in ('standing','duck'):
        r=read('rygar-pace-'+pose)
        assert r['passed'] and r['candidate_SHA256']==CHILD
        assert r['trace']==read('rygar-superjump-'+pose)['trace']
        assert r['rows']['LEONARDO']['receipt']['native_lag_NMI']<=7
    stage=read('pace-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    with patch.object(prev,'read',jump_read),patch.object(prev,'CHILD',CHILD):
        jumps={family.NAMES[k]:prev.verify(k,k==0) for k in (0,1,5,7)}
    trials={name:check_trial(k) for k,name in enumerate(family.NAMES)}
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,paired_motion=trials,charge=jumps,simulation=simulations(parent,image),
        bootstrap=prev.mount(image),worker_bytes=len(code()),
        scope='Eight same-character paired openings. Ground speeds in sixteenths of a pixel per update. No hardware test. Does not establish complete airborne or carrying physics.')
    (prev.QA/'coop-pace-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (prev.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
