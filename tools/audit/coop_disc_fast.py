"""Run P2 Diskarmor during RAM12 draw dispatch, avoiding a nested bank switch."""
import coop_rygar_ground as g
from coop_rygar_ground import assemble,H,at,QA,CHR,PAGES,reach,walk,duck,patch,json

DRAW="""
lda $0768
cmp #$23
beq @extended
cmp #$89
bne @basic
jsr $a91f
lda #$89
basic:
and #$9f
cmp #$15
ldx #$a8
ldy #$80
lda #$f7
adc #$00
bne @send
extended:
jsr $a000
ldx #$a9
ldy #$70
lda #$ed
send:
stx $016d
sty $016c
jmp $015a
"""

def compose(parent):
    assert H(parent)==g.CHILD
    out=bytearray(parent)
    p=CHR+PAGES[4]*1024+0xb1
    code=assemble(DRAW,0xb0b1)
    assert len(code)<=49,len(code)
    assert out[p:p+49]==bytes.fromhex('ad6807c923f018a9808d6c01a9a88d6d01ad6807299fc915a9f769004c5a012000a0a9708d6c01a9a98d6d01a9ed4c5a01')
    out[p:p+49]=code.ljust(49,b'\xea')
    p=at(120,0xaaa9)
    assert out[p:p+10]==bytes.fromhex('c909d0032090ab4c8aa8')
    out[p+4:p+7]=assemble('jmp $ab90',0xaaad)
    # The disc step has resolved both the animation and the foot anchor.
    # Only ordinary movement needs the generic input-to-pose walk.
    fast=assemble("""
ldx $07
beq @slow
lda $013c
bne @slow
lda $08
sta $04
ldy #$a0
jsr $ac7e
jmp $a895
slow:
jmp $a88a
""",0xab90)
    body=assemble(duck.BODY.replace('lda #$18','').replace('lda $07\nbeq @ordinary\ntax',''),0xab90+len(fast))
    palette=assemble("""
lda #$81
ldx $0768
cpx #$89
bne @save
asl a
save:
sta $06
rts
""",0xab90+len(fast)+len(body))
    start=at(120,0xab90)
    seq=fast+body+palette
    assert len(seq)<=57,(len(fast),len(body),len(palette))
    out[start:start+57]=seq.ljust(57,b'\xea')
    p=at(120,0xac43)
    # Shift the Samus case one byte. CMP #87 leaves C set on equality
    # through BIT-free pose selection and TXA, so ADC #13 adds twenty.
    assert out[p+9:p+24]==bytes.fromhex('c987d011a5dd2908f002a2078a1869')
    out[p-2:p]=bytes.fromhex('900a')
    out[p:p+25]=assemble(f'jsr $ac0b\nlda #$18\njsr ${0xab90+len(fast):04x}\n.hex d031 c987d010a5dd2908f002a2078a6913',0xac43)
    assert len(out)==len(parent)
    p=at(120,0xac8e)
    out[p:p+3]=assemble(f'jsr ${0xab90+len(fast)+len(body):04x}',0xac8e)
    return bytes(out)

def build():
    return compose(g.build())

def openings(image):
    for route,label in [(reach.route,'standing'),(duck.duck_route,'duck')]:
        with patch.object(reach.pair,'route',route):
            reach.pair.native(lambda:image,'LEONARDO','fast-'+label)
        row=json.loads((QA/('coop-rygar-fast-'+label+'.json')).read_text())
        print(label,len(row['trace']),row['rows']['LEONARDO']['receipt']['native_lag_NMI'],flush=True)

CHILD='9862d6315168ac3617e3fd72d1d205154469283827475c406c19453fc4dbd825'

def check(parent,image):
    from coop_full_selector import PARTNERS
    from itertools import product
    render=walk.f.render
    def standing(data,case,*args):
        return render(data,case,*args,body_height=int(case[0]=='RYGAR'))
    with patch.object(walk.f,'render',standing):
        checks=walk.f.cases(parent,image,parent_flashes=True)
    assert checks['cases']==3060 and checks['low_sp']>=192
    saved={}
    count=0
    for name in PARTNERS:
        if PARTNERS[name]<128:continue
        for face,pad,vy in product((0,1),(0,1,4,8,64,65,68,72,74),(0,252,2)):
            case=(name,face,pad,60,0)
            height=int(not (pad&4 and not vy))
            old,new=[render(data,case,0,velocity=vy,body_height=height) for data in (parent,image)]
            assert old[:3]==new[:3],(case,vy)
            if name=='RYGAR':
                assert old[4]>new[4]
                if not face and not vy:saved[str(pad)]=old[4]-new[4]
            count+=1
    return dict(sprite_checks=checks,extended=count,rygar_saved_cycles=saved)

def qualify():
    from coop_expanded_gate import read
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    parent=g.build()
    image=compose(parent)
    assert H(image)==CHILD and read('ground-gate')['candidate_SHA256']==H(parent)
    assert check_mount(image)==read('wall-gate')['bootstrap']
    proof=check(parent,image)
    assert g.stances(image)==96 and reach.test(image,contact_pc=walk.f.star.addr('contact'),body_height=1)==216
    assert reach.edges(image)==8676
    for label in ('standing','duck'):
        row=read('rygar-fast-'+label)
        old=read('rygar-ground-'+label)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-low-'+label)['trace'] and len(row['trace'])==147
        new=row['rows']['LEONARDO']['receipt']
        baseline=old['rows']['LEONARDO']['receipt']
        assert baseline['physical_frames']==new['physical_frames']==648
        assert new['native_lag_NMI']==7 and baseline['native_lag_NMI']==8
    stage=read('discfast-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('discfast-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof.update(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
                 lag_NMI=7,parent_lag_NMI=8,samples_per_run=147,stances=96,throws=216,edges=8676,
                 scope='Leonardo with Rygar in 1-1, standing and crouched throws. Brother transitions and three matching openings. No hardware test.')
    (QA/'coop-discfast-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('discfast-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==g.CHILD and proof['samples_per_run']==147
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (g.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
