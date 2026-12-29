"""Ground-aware P2 Rygar crouch in the existing private co-op packet."""
from functools import partial
from unittest.mock import patch
import json
import coop_rygar_duck as duck
from coop_rygar_duck import assemble,START,H,at,QA,CHR,PAGES,walk,reach
compact=partial(duck.compact,count_runs=True)
ENTRY=0xa866
# C78 has finished horizontal movement and published any ridden platform.
# $5dbc is the existing partner height field. Keep the actual tier intact.
GROUND="""
cmp #$89
beq @rygar
jmp $c4b9
rygar:
jsr $c4b9
lda #$01
sta $5dbc
lda $dd
and #$84
cmp #$04
bne @done
lda $5d9f
ora $0706
bne @done
jsr $c7dc
beq @done
dec $5dbc
done:
clc
rts
"""
SETUP="""
ldx #$00
ldy #$12
lda $5dbc
bne @save
dey
ldx #$29
save:
stx $07
sty $08
rts
"""
def compose(parent,raw):
    assert H(parent)==duck.CHILD
    packet=bytearray(b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    assert packet[:duck.PRE-0xa000]==duck.compact(raw,all_partners=True)['blob']
    new=compact(raw,all_partners=True)['blob']
    assert len(new)==ENTRY-0xa000
    ground=assemble(GROUND,ENTRY)
    setup=assemble(SETUP,ENTRY+len(ground))
    post=duck.PRE+len(assemble(duck.SETUP,duck.PRE))
    assert ENTRY+len(ground)+len(setup)<=post,(len(ground),len(setup),post-ENTRY)
    packet[:post-0xa000]=(new+ground+setup).ljust(post-0xa000,b'\xea')
    def edit(addr,old,new):
        p=addr-0xa000
        assert packet[p:p+len(old)]==old and len(new)<=len(old)
        packet[p:p+len(old)]=new.ljust(len(old),b'\xea')
    edit(START,assemble('jsr $a884',START),assemble(f'jsr ${ENTRY+len(ground):04x}',START))
    # B4AB dispatch already has the partner ID in A. Preserve Kirby carry.
    edit(0xb400,bytes.fromhex('ad6807 c921 d024 ad6807 c921 d01a'),
         bytes.fromhex('c921 f00a c923 f023 4c66a8'))
    out=bytearray(parent)
    for j in (0,1,2,5):
        pos=CHR+PAGES[j]*1024
        out[pos:pos+1024]=packet[j*1024:j*1024+1024]
    p=at(78,0xca12)
    assert out[p:p+4]==bytes.fromhex('c9249003')
    out[p:p+4]=bytes.fromhex('b005eaea')
    return bytes(out)

def build():
    return compose(duck.build(),walk.f.raw_input())

from coop_fleet_gate import FlightBus,MPU
from itertools import product
CHILD='7f1b4552cce73653303bcbe5b8696fc66387ad4a193e29b2a88b69c9b527bb84'

def tick(m,entry=0xca05):
    cpu=m.cpu=MPU(memory=m,pc=entry)
    cpu.sp=244
    cpu.stPushWord(0x7fff)
    for _ in range(6000):
        if cpu.pc==0x8000:break
        cpu.step()
    assert cpu.pc==0x8000 and cpu.sp==244 and m.maps==[254,171,206,255],hex(cpu.pc)
    m.reads.clear()
    m.writes.clear()
    return cpu.p&1,cpu.processorCycles

def movement(parent,image):
    from coop_full_selector import PARTNERS
    names=walk.geometry.registry(True)
    previous,current=FlightBus(parent),FlightBus(image)
    cost=count=0
    for name,pad,wet in product((*names,*PARTNERS),(0,1,4,8,68,128,255),(0,1)):
        if name=='RYGAR':continue
        results=[]
        for m in (previous,current):
            m[:0x100]=bytes(256)
            m[0x200:0x800]=bytes(1536)
            m[0x145]=171
            m[0x768]=PARTNERS.get(name,35)
            m[0x76b]=names.index(name) if name in names else int(name=='GB PIT')
            m[0xdd],m[0xdc],m[0x706]=pad,pad^255,wet
            m[0x5d9c:0x5dbd]=bytes(33)
            m[0x5d9d],m[0x5d9e],m[0x5d9f]=100,160,3
            carry,cycles=tick(m)
            results.append((m[0x5d9c:0x5dbd],carry,cycles))
        assert results[0][:2]==results[1][:2],(name,pad,results)
        cost=max(cost,results[1][2]-results[0][2])
        count+=1
    return count,cost

def stances(image):
    m=FlightBus(image)
    count=0
    for kind,tier,pad,dy in product(('air','floor','lift','water'),range(3),(0,4,68,132),(-24,0)):
        m[:0x100]=bytes(256)
        m[0x200:0x800]=bytes(1536)
        m[0x145]=171
        m[0x5d9c:0x5dbd]=bytes(33)
        y=157 if kind=='lift' else 192
        m[15],m[0x768],m[0x5daa],m[0xdd]=8,137,tier,pad
        m[0x5d9c:0x5da0]=[194,80,y,0]
        if kind=='lift':
            m[0x11],m[0x18],m[0xa6],m[0x77],m[0xbf]=1,0x26,1,72,y+16
        elif kind!='air':
            m[0x3b0:0x3c0]=[84]*16
            m[0x706]=int(kind=='water')
        m[0x10],m[0x17],m[0xa5],m[0x76],m[0xbe]=1,6,1,80,y+dy
        tick(m)
        low=kind in ('floor','lift') and pad in (4,68)
        assert m[0x5dbc]==int(not low) and m[0x5daa]==tier,(kind,pad,m[0x5dbc],m[0x5dab])
        tick(m,walk.f.star.addr('contact'))
        assert m[0x5daa]==(tier-int(not low or not dy))%256,(kind,tier,pad,dy,m[0x5daa])
        count+=1
    return count

def native(image):
    assert H(image)==CHILD
    for route,label in [(duck.duck_route,'duck'),(reach.route,'standing')]:
        with patch.object(reach.pair,'route',route):
            reach.pair.native(lambda:image,'LEONARDO','ground-'+label)
    w=walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='ground')
    w.wall.partners(builder=lambda:image,digest=CHILD,receipt='coop-ground-opening.json')

def validate():
    from coop_expanded_checks import check_mount
    from coop_expanded_gate import read
    from coop_edn8_pair import PIN
    parent=duck.build()
    raw=walk.f.raw_input()
    image=compose(parent,raw)
    assert H(image)==CHILD and H(parent)==read('duck-gate')['candidate_SHA256']
    assert check_mount(image)==read('wall-gate')['bootstrap']
    with patch.object(walk.geometry,'compile_worker',compact):
        renderer=walk.geometry.check(raw,all_partners=True)
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    assert renderer['cases']==24840 and H(packet[:ENTRY-0xa000])==renderer['compact_SHA256']
    render=walk.f.render
    def standing(data,case,*args):
        return render(data,case,*args,body_height=int(case[0]=='RYGAR'))
    with patch.object(walk.f,'render',standing):
        checks=walk.f.cases(parent,image,parent_flashes=True)
    assert checks['cases']==3060 and checks['low_sp']>=192
    assert stances(image)==96
    cases,extra=movement(parent,image)
    assert cases==1414
    return dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
                assembled=checks,renderer=renderer['cases'],stances=96,movement=cases,max_added_cycles=extra)

def qualify():
    from coop_expanded_gate import read
    proof=validate()
    standing=read('rygar-ground-standing')
    duck=read('rygar-ground-duck')
    stage=read('ground-stage')
    for test in (standing,duck,stage):
        assert test['passed'] and test['candidate_SHA256']==CHILD
    # The input callback missed update 146. At 147 position is current but
    # the visible OAM is the preceding sample. Verify both against the old run.
    ref=read('rygar-walk-leo')['trace']
    frames={v[0]:v for v in ref}
    assert len(standing['trace'])==146 and len(ref)==147
    assert set(frames)-{v[0] for v in standing['trace']}=={146}
    for row in standing['trace']:
        n=row[0]
        assert row[:10]==frames[n][:10] and row[10]==frames[146 if n==147 else n][10]
    for label,report in [('standing',standing),('duck',duck)]:
        now=report['rows']['LEONARDO']['receipt']
        old=read('rygar-low-'+label)['rows']['LEONARDO']['receipt']
        assert now['physical_frames']==old['physical_frames']==648
        assert now['native_lag_NMI']==8 and old['native_lag_NMI']==7
    proof.update(missed_input_sample=146,previous_oam=147,lag_NMI=8,parent_lag_NMI=7)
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
    opening=read('ground-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof.update(standing_samples=len(standing['trace']),low_throws=['right','left'],
        scope='Leonardo with P2 Rygar in 1-1. CPU checks on lift, floor, air and water with high and low enemy contact. No hardware test.')
    (QA/'coop-ground-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('ground-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==duck.CHILD and proof['standing_samples']==146
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (duck.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
