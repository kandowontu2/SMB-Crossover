"""Partner cannon direction on the private co-op image."""
from unittest.mock import patch
import coop_partner_toads as previous
import coop_bass_aim as aim
from coop_bass_aim import assemble,H,at,read
from coop_expanded_gate import QA

AIM="""
cpy #$83
bcc @flat
bcs @aiming
.org ab84
aiming:
cpy #$87
beq @beam
bcc @soldier
cpy #$8f
beq @beam
cpy #$8b
bne @flat
cmp #$08
bcc @diagonal
soldier:
lda $dd
and #$03
bne @diagonal
lda $5d9f
bne @vertical
beam:
lda $dd
and #$08
beq @flat
vertical:
lda #$80
ldy #$04
bne @store
diagonal:
ldy #$03
tya
bit $5da2
bvc @store
lda #$fd
store:
sta $5dac,x
lda $dd
and #$08
beq @save
tya
eor #$ff
tay
iny
save:
tya
rts
flat:
lda #$00
rts
"""


def compose(parent):
    assert H(parent)==previous.CHILD
    out=bytearray(parent)
    old=assemble(aim.AIM,0xab61)
    new=assemble(AIM,0xab61)
    assert len(new)==len(old)==105
    p=at(110,0xab61)
    for lo,hi in ((0,7),(35,105)):
        assert parent[p+lo:p+hi]==old[lo:hi]
        out[p+lo:p+hi]=new[lo:hi]
    return bytes(out)

def replay(image,name):
    pair=aim.g.reach.pair
    select=pair.route
    def play(text):
        menu=select(text)
        slot=11 if name=='sophia' else 6
        menu=menu.replace('s==7 then',f's=={slot} then').replace('==7 and r(0x6002)==7',f'=={slot} and r(0x6002)=={slot}')
        if slot==11:
            menu=menu.replace('s>=8 and 8 or 1','s==0 and 4 or 1').replace('up=p==8','up=p==8,down=p==4')
        if name=='gbpit':
            menu=menu.replace(' qm.pair_selection='," edge(32)\n assert(r(0x5fe0)==1)\n qm.pair_selection=")
        start=menu.index(' emu.setInput({b=n>=35')
        end=menu.index('end),emu.eventType.inputPolled)',start)
        return menu[:start]+"""
 emu.setInput({},0,0)
 emu.setInput({b=n==35 or n==43 or n==100 or n==108,up=n>=33 and n<=36 or n>=97 and n<=101,
   right=n>=33 and n<=39,left=n>=95 and n<=103,a=n>=89 and n<99},1,1)
 if (n>=34 and n<=49 or n>=99 and n<=114) and qm.last~=n then
  qm.last=n
  qm.test=qm.test or {}
  table.insert(qm.test,{n,r(0x768),r(0xdd),r(0x5d9f),r(0x5dac),r(0x5db4),r(0x5dae),r(0x5db0),r(0x5dad),r(0x5db5),r(0x5daf),r(0x5db1),r(0x76b)})
 end
 """+menu[end:]
    with patch.object(pair,'route',play):
        pair.native(lambda:image,'MARIO','up-'+name)

CHILD='65330726236ae2e32341ac054594d725122756237ce3d9465ad0acb31da884a5'


def build():
    return compose(previous.build())


def validate(name,hero,child):
    row=read('rygar-up-'+name)
    assert row['passed'] and row['candidate_SHA256']==child
    trace={r[0]:r for r in row['trace']}
    for start,dx in ((36,4),(101,-4)):
        assert trace[start][1]==hero and trace[start][2]&72==72
        assert trace[start][12]==int(name=='gbpit')
        assert bool(trace[start][3])==(start==101)
        for n in range(start,start+14):
            r=trace[n]
            assert r[8:10]==[128,252] and r[10]==trace[start][10] and r[11]==trace[start][11]-4*(n-start)
            if n>=start+8:
                a=trace[start+8]
                assert r[4:6]==[dx&255,0] and r[6]==a[6]+dx*(n-start-8) and r[7]==a[7]
    return len(trace)


def qualify():
    import json
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    parent=previous.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('toads-gate')['candidate_SHA256']
    count=aim.spawn_checks(parent,image,new_beams={143})
    assert count>6000
    samples=validate('sophia',143,CHILD)
    for pose in ('standing','duck'):
        row=read('rygar-cannon-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-toads-'+pose)['trace']
    stage=read('cannon-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,spawn_cases=count,samples=samples,
        scope='P2 Sophia with P1 Mario. Upward fire followed by horizontal fire, ground and air. Shared ring artwork. No hardware test.')
    (QA/'coop-cannon-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (previous.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
