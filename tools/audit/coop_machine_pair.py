"""P2 machine gun. Use the existing held-button edge and private fractional clock."""
import coop_disc_fast as fast
from coop_disc_fast import H,at,QA,CHR,PAGES,assemble,g,patch,json,walk
from coop_expanded_gate import read
from functools import partial
from itertools import product
compact=partial(g.compact,uniform=True)
START=0xa833

# Only Bill and Lance use $5db8 here. Native-land X fractions belong
# to other partners. 33 fifths of an update per shot gives 7,7,6,7,6.
CODE="""
cmp #$83
beq @hero
cmp #$85
bne @other
hero:
lda $5daa
cmp #$01
bne @reset
bit $dd
bvc @reset
lda $5db6
beq @first
lda $5db8
clc
adc #$05
cmp #$21
bcc @save
sbc #$21
first:
ldx #$00
stx $5db6
save:
sta $5db8
jmp $c4b9
reset:
lda #$00
beq @save
.org a866
other:
"""

def compose(parent,raw):
    assert H(parent)==fast.CHILD
    packet=bytearray(b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    old=g.compact(raw,all_partners=True)
    new=compact(raw,all_partners=True)
    assert old['profiles']==new['profiles']
    assert packet[:g.ENTRY-0xa000]==old['blob']
    assert new['bytes']==START-0xa000
    code=assemble(CODE,START)
    assert len(code)<=g.ENTRY-START,len(code)
    packet[:g.ENTRY-0xa000]=new['blob']+code.ljust(g.ENTRY-START,b'\xea')
    assert packet[0x1408:0x140b]==bytes.fromhex('4c66a8')
    packet[0x1408:0x140b]=assemble('jmp $a833',0xb408)
    out=bytearray(parent)
    for j in (0,1,2,5):
        pos=CHR+PAGES[j]*1024
        out[pos:pos+1024]=packet[j*1024:j*1024+1024]
    return bytes(out)

def build():
    return compose(fast.build(),walk.f.raw_input())

CHILD='f30cdc050c7651dc38ae4b31ba6bdb6a0f82229573e93d69c6c1abd5b3506698'

def native(image,lance,*,bass=False,prefix='machine'):
    import coop_natural as n
    pair=g.reach.pair
    select=pair.route
    natural=n.route
    def play(text):
        menu=select(text).replace('s==7 then','s==3 then').replace('==7 and r(0x6002)==7','==3 and r(0x6002)==3')
        if bass:
            menu=menu.replace('s==3 then','s==9 then').replace('==3 and r(0x6002)==3','==9 and r(0x6002)==9')
            menu=menu.replace('s>=8 and 8 or 1','s==0 and 4 or 1').replace('up=p==8','up=p==8,down=p==4')
        if lance:menu=menu.replace(' qm.pair_selection=', ' edge(32)\n qm.pair_selection=')
        joined=menu[:menu.index(' emu.setInput({b=n>=35')]+text[text.index(' emu.setInput({right=(n>=50'):]
        script=natural(joined).replace('right=n>106','b=n>=620 and n<710,right=n>106')
        return script.replace(' if n%25==0 then','''
 if n%50==0 or (n>=615 and n<=715) then
  qm.test=qm.test or {}
  table.insert(qm.test,{n,r(0x768),r(0x5daa),r(0x75b),r(0xdd),r(0x5db8),r(0x5dac),r(0x5dad),r(0x5dae),r(0x5daf),r(0x5db6)})
 end
 if n%25==0 then''')
    label=prefix+'-'+('bass' if bass else 'lance' if lance else 'bill')
    with patch.object(pair,'route',play):
        pair.native(lambda:image,'MARIO',label)
    row=read('rygar-'+label)
    print(row['trace'][20:27],flush=True)

def rygar(image,prefix='machine'):
    for route,label in [(g.reach.route,'standing'),(g.duck.duck_route,'duck')]:
        with patch.object(g.reach.pair,'route',route):
            g.reach.pair.native(lambda:image,'LEONARDO',prefix+'-'+label)

def gun_test(image,heroes=(131,133)):
    count=0
    for hero,tier,p1,pad in product(heroes,range(3),range(3),(64,72,73)):
        m=g.FlightBus(image)
        m[0x768],m[0x5daa],m[0x75b]=hero,tier,p1
        shots=[]
        for frame in range(70):
            m[0xdd]=pad if frame!=68 else 0
            m[0x5d9c:0x5da0]=[194,112,160,0]
            m[0x5dac]=m[0x5dad]=0
            g.tick(m)
            pos=at(110,0xa000)
            m[0xa000:0xc000]=image[pos:pos+8192]
            g.tick(m,0xa880)
            assert m[0x75b]==p1 and m[0x5daa]==tier
            if m[0x5dad]:shots.append(frame)
        expected=[0,7,14,20,27,33,40,47,53,60,66,69] if tier==1 else [0,69]
        if hero==139:
            expected=[0,5,9,14,18,23,27,32,36,41,45,50,54,59,63,69]
        assert shots==expected,(hero,tier,pad,shots)
        count+=1
    return count

def qualify():
    parent=fast.build()
    raw=walk.f.raw_input()
    image=compose(parent,raw)
    assert H(image)==CHILD and read('discfast-gate')['candidate_SHA256']==H(parent)
    verify(parent,image,raw,CHILD,'machine',False)

def verify(parent,image,raw,digest,prefix,rapid,*,aim=None):
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    assert H(image)==digest
    assert check_mount(image)==read('wall-gate')['bootstrap']
    with patch.object(walk.geometry.Original,'compile_worker',compact):
        rendered=walk.geometry.Original.check(raw,all_partners=True,palette_map=(1,1,1,1))
    assert rendered['cases']==24840 and rendered['bytes']==START-0xa000
    render=walk.f.render
    def standing(data,case,*args):
        return render(data,case,*args,body_height=int(case[0]=='RYGAR'))
    with patch.object(walk.f,'render',standing):
        sprites=walk.f.cases(parent,image,parent_flashes=True)
    assert sprites['cases']==3060 and sprites['low_sp']>=192
    motion,cost=g.movement(parent,image)
    heroes=[('bill',131),('lance',133)]
    if rapid:heroes.append(('bass',139))
    cadence=gun_test(image,tuple(hero for _,hero in heroes))
    assert motion==1414 and cadence==27*len(heroes)
    assert g.stances(image)==96 and g.reach.test(image,contact_pc=walk.f.star.addr('contact'),body_height=1)==216
    assert g.reach.edges(image)==8676
    lags={}
    for label in ('standing','duck'):
        row=read('rygar-'+prefix+'-'+label)
        assert row['passed'] and row['candidate_SHA256']==digest
        assert row['trace']==read('rygar-fast-'+label)['trace'] and len(row['trace'])==147
        lags[label]=row['rows']['LEONARDO']['receipt']['native_lag_NMI']
    for name,hero in heroes:
        row=read('rygar-'+prefix+'-'+name)
        assert row['passed'] and row['candidate_SHA256']==digest
        trace={r[0]:r for r in row['trace']}
        assert trace[50][1:4]==[hero,0,0]
        assert all(trace[n][1:4]==[hero,1,0] and trace[n][4]&64 for n in range(621,711))
        second,remainder=(626,11) if hero==139 else (628,6 if rapid else 2)
        assert trace[621][5:8]==[0,0,252] and trace[second][5:8]==[remainder,252,252]
        if rapid:
            step=22 if hero==139 else 15
            assert all(trace[n][5]==((n-621)*step)%99 for n in range(621,711))
        assert trace[715][5]==trace[715][10]==0
    stage=read(prefix+'-stage')
    assert stage['candidate_SHA256']==digest and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read(prefix+'-opening')
    assert opening['candidate_SHA256']==digest and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof=dict(candidate_SHA256=digest,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
               lag_NMI=lags,stances=96,throws=216,edges=8676,rendered=rendered['cases'],sprites=sprites['cases'],
               movement=motion,max_extra_cycles=cost,cadence_cases=cadence,
               scope=('Bass auto-fire, forward shots only. ' if rapid else '')+'P2 Bill and Lance grab the mushroom and hold B with Mario in Mesen. Two shot slots. No six-shot pause or spread. Leo/Rygar standing and duck replays, brother transitions and three openings. No hardware test.')
    if aim:
        assert rapid and aim['directions']==7 and aim['spawn_checks']>=6768
        proof.update(aim)
        proof['scope']=proof['scope'].replace('forward shots only','seven directions in Mesen with integer velocities and shared shot graphics')
    (QA/f'coop-{prefix}-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    install_checked(build,'machine',fast.CHILD,CHILD,54)

def install_checked(builder,prefix,parent,digest,cases):
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read(prefix+'-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==digest
    assert proof['parent_SHA256']==parent and proof['cadence_cases']==cases
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=builder()
    assert H(image)==digest and H(TARGET.read_bytes()) in (parent,digest)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
