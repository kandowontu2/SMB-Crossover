"""Rygar on controller two. Use the native crouch pair and lower his Diskarmor."""
import json
from unittest.mock import patch
import coop_partner_walk as walk
import coop_rygar_reach as reach
from coop_rygar_reach import assemble,START,H,at,QA,CHR,PAGES
from functools import partial

# $07 nonzero selects an explicit pose. $08 holds its foot anchor.
# Both are consumed before the common pose reader starts. The original
# flight routine owns $03..06 and uses the nonzero crouch flag for disc Y.
PRE=0xa884
SETUP="""
ldx #$00
ldy #$12
lda $dd
and #$04
beq @save
lda $5d9e
and #$0f
ora $5d9f
ora $0706
bne @save
dey
ldx #$29
save:
stx $07
sty $08
rts
"""
POST="""
lda $5db3
bne @throw
bit $dd
bvc @end
throw:
ldx #$28
lda $07
beq @set
ldx #$30
set:
stx $07
end:
rts
"""
BODY="""
lda #$18
cpx #$30
bne @which
dex
which:
cpy #$a0
bne @store
lda $07
beq @ordinary
tax
ordinary:
lda $08
cpx #$24
bne @store
sbc #$01
store:
sta $04
rts
"""

compact=partial(walk.compact,nibble_counts=True)
def compose(parent,raw):
    assert H(parent)==walk.CHILD
    new=compact(raw,all_partners=True)['blob']
    setup=assemble(SETUP,PRE)
    post=assemble(POST,PRE+len(setup))
    assert len(new)<=PRE-0xa000 and PRE+len(setup)+len(post)<=0xa8b7,len(new)
    packet=bytearray(b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    assert packet[:0x8b7]==walk.compact(raw,all_partners=True)['blob'].ljust(0x8b7,b'\xea')
    packet[:0x8b7]=(new.ljust(PRE-0xa000,b'\xea')+setup+post).ljust(0x8b7,b'\xea')
    disc=f'jsr ${PRE:04x}\njsr @main\njmp ${PRE+len(setup):04x}\nmain:\n'+reach.DISC
    disc=disc.replace('sbc #$08\nsta $5db1','sbc #$08\nldx $07\nbeq @placeY\nclc\nadc #$07\nplaceY:\nsta $5db1')
    code=assemble(disc,START)
    assert len(code)<=304,len(code)
    k=START-0xa000
    assert packet[k:k+304]==assemble(reach.DISC,START).ljust(304,b'\xea')
    packet[k:k+304]=code.ljust(304,b'\xea')
    out=bytearray(parent)
    for j,p in enumerate(PAGES[:3]):
        pos=CHR+p*1024
        out[pos:pos+1024]=packet[j*1024:j*1024+1024]
    # Bass's two shooting pointers and pages are identical. Route both
    # through $2f before reusing $30. Rygar $28/$29 were duplicates too.
    def entry(x):
        return [at(120,pc+x) for pc in (0xa9c0,0xaa06,0xaa4c)]
    for x,ptr,page in [(0x29,0xc0e8,219),(0x30,0xc134,220)]:
        assert [out[i] for i in entry(x)]==[out[i] for i in entry(x-1)]
        for pos,v in zip(entry(x),(ptr&255,ptr>>8,page)):out[pos]=v
    p=at(120,0xac43)
    assert out[p:p+9]==bytes.fromhex('209fab4c7eaceaeaea')
    out[p:p+9]=assemble('jsr $ac0b\njsr $ab9f\njmp $ac7e',0xac43)
    p=at(120,0xab9f)
    body=assemble(BODY,0xab9f)
    assert len(body)==27
    out[p:p+27]=body
    return bytes(out)

def build():
    return compose(walk.build(),walk.f.raw_input())

CHILD='f1bf73ce14b66632529d9a8b64a0552a39af6cda9828942d58c4cb959b56a22b'

def duck_route(text):
    text=reach.route(text)
    text=text.replace('b=n>=35 and n<39 or n>=101','down=n>=30 and n<56 or n>=100 and n<165,b=n>=35 and n<39 or n>=101')
    assert 'down=n>=30' in text
    text=text.replace('and r(i+1)<=197','')
    return text.replace('{r(0x5daa),r(0x75b),r(0x5db3),r(0x5db2)}',
                        '{r(0xdd),r(0x5d9f),r(0x5db3),r(0x5da2),p[10],p[11],p[12]}')

def native(image):
    assert H(image)==CHILD
    for route,label in [(duck_route,'duck'),(reach.route,'standing')]:
        with patch.object(reach.pair,'route',route):
            reach.pair.native(lambda:image,'LEONARDO','low-'+label)

def validate():
    from itertools import product
    from coop_expanded_checks import check_mount
    from coop_expanded_gate import read
    from coop_edn8_pair import PIN
    parent=walk.build()
    raw=walk.f.raw_input()
    image=compose(parent,raw)
    assert H(image)==CHILD and H(parent)==read('walk-gate')['candidate_SHA256']
    assert check_mount(image)==read('wall-gate')['bootstrap']
    with patch.object(walk.geometry,'compile_worker',compact):
        renderer=walk.geometry.check(raw,all_partners=True)
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    assert renderer['cases']==24840 and H(packet[:PRE-0xa000])==renderer['compact_SHA256']
    assert reach.test(image,contact_pc=walk.f.star.addr('contact'))==216
    assert reach.edges(image)==8676
    count=0
    for name,face,pad,vy,offset,water in product(('BASS','RYGAR'),(0,1),(4,68,69),(0,252,2),(0,7),(0,1)):
        case=(name,face,pad,60,0)
        arg=dict(velocity=vy,height=192-offset,water=water)
        before=walk.f.render(parent,case,0,**arg)
        after=walk.f.render(image,case,0,**arg)
        if name=='BASS' or vy or offset or water:
            assert before[:3]==after[:3],(case,arg)
        else:
            tiles=[217,219,221,223,225] if pad&64 else [199,251,253,255]
            assert list(after[1][17:17+4*len(tiles):4])==tiles
        count+=1
    checks=walk.f.cases(parent,image,parent_flashes=True)
    assert checks['cases']==3060 and checks['low_sp']>=192
    return dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
               assembled=checks,renderer=renderer['cases'],prefix=renderer['bytes'],stances=count,
               standing_throws=216,edges=8676)

def qualify():
    from coop_expanded_gate import read
    proof=validate()
    standing=read('rygar-low-standing')
    duck=read('rygar-low-duck')
    stage=read('duck-stage')
    for test in (standing,duck,stage):
        assert test['passed'] and test['candidate_SHA256']==CHILD
    assert standing['trace']==read('rygar-walk-leo')['trace']
    rows={v[0]:v for v in duck['trace']}
    assert [p[1] for p in rows[32][10]]==[199,251,253,255]
    for n,left in [(40,0),(104,64)]:
        v=rows[n]
        assert v[9][3:]==[left,22,48,39] and v[7]==v[4]-1
        assert [p[1] for p in v[10][:5]]==[217,219,221,223,225]
        assert all(p[2]&3==2 for p in v[10])
        assert [p[0] for p in v[10][-3:]]==[v[7]-6,v[7],v[7]]
    assert rows[150][7]==rows[150][4]-8
    for n in range(161,165):
        assert rows[n][9][0]&4 and rows[n][10][0][0]==rows[n][4]-16
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    proof.update(standing_samples=len(standing['trace']),low_throws=['right','left'],
        scope='Leonardo with P2 Rygar in 1-1. Tile-aligned low throw, unchanged damage box. No moving-platform or hardware qualification.')
    (QA/'coop-duck-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('duck-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==walk.CHILD and proof['standing_samples']==147
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (walk.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
