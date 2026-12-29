"""Co-op partner entry to native vertical and side pipes when the lead is out."""
from functools import partial
from unittest.mock import patch
import coop_survivor_pole as pole
import coop_celeste_wall as wall
import coop_body_compact as geometry
from coop_expansion import call
from coop_survivor_pole import H, at, assemble, CHR, PAGES

START=0xaa4f
ENTRY=0xab96
SOURCE=pole.SOURCE.split('bne @normal\nstx')[0]+"""
bne @pipes
stx $09
jsr @position
jsr $9e47
done:
sec
rts
position:
lda $5d9d
clc
jmp $cb14
pipes:
lda $5d9f
bne @normal
lda $dd
and #$04
beq @side
; Match the same left/right contact points as partner ground movement.
lda $5d9e
and #$0f
bne @normal
jsr $c7dc
cmp #$10
bne @normal
sta $04
jsr $c7f5
cmp #$11
bne @normal
sta $03
lda #$04
sta $0559
jsr @position
jsr $9d71
sec
rts
side:
lda $dd
lsr a
bcc @normal
lda #$0d
sta $05
jsr $c7d0
cmp #$6c
beq @enter
cmp #$1f
bne @normal
enter:
jsr @position
jsr $9cee
sec
rts
"""

module=partial(geometry.compile_worker,shared_counts=True)

def build():
    import coop_expanded_checks as checks
    raw=checks.assemble()[2]
    base=pole.build()
    packet=bytearray(b''.join(base[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    assert packet[:2706]==geometry.compile_worker(raw,all_partners=True)['blob']
    compact=module(raw,all_partners=True)['blob']
    assert len(compact)==START-0xa000
    worker=assemble(wall.WALL,START)
    code=assemble(SOURCE,ENTRY)
    assert START+len(worker)==ENTRY and ENTRY+len(code)<=0xac1c,(len(worker),len(code))
    packet[:3100]=(compact+worker+code).ljust(3100,b'\xea')
    assert packet[0x102a:0x102d]==assemble('jmp $aa92',0xb02a)
    packet[0x102a:0x102d]=assemble('jmp $aa4f',0xb02a)
    image=bytearray(base)
    addr=at(78,0xca05)
    before=assemble(call(12,pole.ENTRY),0xca05)
    pos=image.index(before,addr,addr+36)
    image[pos:pos+len(before)]=assemble(call(12,ENTRY),0xca05)
    for i,page in enumerate(PAGES):
        pos=CHR+page*1024
        image[pos:pos+1024]=packet[1024*i:1024*(i+1)]
    return bytes(image)

def shortcut(text,kind):
    text=pole.route(text,kind)
    start=text.index(' emu.setInput({right=(n>=30')
    end=text.index('end),emu.eventType.inputPolled)',start)
    return text[:start]+"""
 local phase=qm.phase or 0
 if r(15)==3 and phase==0 then phase=1;qm.enter=n end
 if survivor and phase==1 and u<250 then phase=2;qm.below=n end
 if phase==2 and r(15)==2 then phase=3;qm.exit=n end
 if phase==3 and survivor and u>1000 then phase=4;qm.back=n end
 qm.phase=phase
 local going=(n>=30 and n<90) or (survivor and n>=466)
 local wait=phase==0 and u>=918
 if phase==0 and u>914 then action=false end
 if phase==2 then action=false end
 emu.setInput({right=going and not wait,left=wait and u>924,down=wait,a=survivor and n>=466 and action,b=phase==4},1,1)
 if phase==4 and r(15)==4 then phase=5 end
 if phase==5 and survivor and r(0x761)==1 then phase=6;qm.next=n end
 qm.phase=phase
 if n%15==0 or qm.lastEngine~=r(15) or qm.lastPhase~=phase then
  qm.trace=qm.trace or {}
  table.insert(qm.trace,{n,r(15),r(0x75f),r(0x766),u,v,cam,r(0x75)+256*r(0x5c),r(0xbd),phase,r(0x5d9c),r(0x5daa),vy,r(0x6dc)})
  qm.lastEngine=r(15);qm.lastPhase=phase
 end
 if (qm.next and n>=qm.next+45) or n>4200 then qm.finish=n end
 if qm.lastX~=u or not survivor then qm.moved=n end
 if n>500 and n>qm.moved+90 then qm.finish=n end
 qm.lastX=u
"""+text[end:]

def native(*,builder=build,route=shortcut,receipt='coop-shortcut-pipe.json',description=None):
    import json
    from pathlib import Path
    import coop_private_probe as probe
    import coop_lead_native as lead
    import coop_body_coins
    from coop_fleet_gate import compact
    base=coop_body_coins.compose()[0]
    candidate=pole.fixture(builder(),'continue')
    original=probe.native.verify_game
    path=Path('docs/qa',receipt)
    def launch(image,**kw):
        assert image==pole.fixture(base,'continue')
        kw['receipt_name']=path.name
        return original(candidate,**kw)
    def check(result,*_):
        assert result['passed'] and result['candidate_SHA256']==H(candidate)
        paths={}
        for name,row in result['rows'].items():
            q=row['receipt']['qm']
            print(name,q.get('phase'),q['trace'][-10:])
            paths[name]=q['trace']
        compact(result)
        result['trace']=paths
        result['scope']=description or 'Last-life fixture. P2 presses Down on the fourth pipe and walks right in the underground room, then clears 1-1.'
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
        for trace in paths.values():assert trace[-1][9]==6
    with patch.object(lead,'route',route),patch.object(lead,'verify',check),patch.object(probe.native,'verify_game',launch):
        probe.run(expansion=True,fleet='body',natural='lead-watch')

def tile_tests(image):
    from coop_celeste_wall import FlightBus,MPU
    m=FlightBus(image)
    m.map(1,12)
    m[0x145]=12
    cpu=m.cpu=MPU(memory=m)
    def probe(left,right,side,keys,vy=0):
        m[0x75f],m[15],m[0x5daa]=255,6,2
        m[0x5d9d],m[0x5d9e],m[0x5d9f]=136,112,vy
        m[0x368],m[0x369],m[0x359],m[0xdd]=left,right,side,keys
        cpu.pc,cpu.sp=ENTRY,244
        for _ in range(300):
            if cpu.pc in (0xb0e2,0x9e47,0x9d71,0x9cee):break
            cpu.step()
        assert m[0x75f]==255 and m[0x5daa]==2
        if cpu.pc==0x9d71:assert [m[3],m[4],m[0x559]]==[17,16,4]
        return cpu.pc
    for t in range(256):
        assert probe(t,17,0,4)==(0x9d71 if t==16 else 0xb0e2),t
        assert probe(16,t,0,4)==(0x9d71 if t==17 else 0xb0e2),t
        if t not in (36,37):
            assert probe(0,0,t,1)==(0x9cee if t in (31,108) else 0xb0e2),t
    for v in (1,255):
        assert probe(16,17,0,4,v)==probe(0,0,108,1,v)==0xb0e2
    assert probe(16,17,0,0)==probe(0,0,108,2)==0xb0e2
    return pole.tiles(image,ENTRY)+3*256-2+6

CHILD='96564e5b1779e2e67ee94bc11b558520cfaac8c70e90a44b9dc78e775416a1b4'

def openings():
    wall.partners(builder=build,digest=CHILD,receipt='coop-shortcut-opening.json')

def checks():
    from coop_expanded_checks import assemble as base, check_mount
    from coop_expanded_gate import read
    from coop_fleet_gate import motion_cases
    from coop_motion_checks import check_bump
    image=build()
    parent=pole.build()
    assert H(image)==CHILD
    prev=read('survivor-gate')
    assert H(parent)==prev['candidate_SHA256']
    solo,_,raw,_,_,meta=base()
    assert H(solo)==prev['installed_solo_SHA256']
    assert check_mount(image)==read('wall-gate')['bootstrap']
    assert tile_tests(image)==1028
    assert wall.tests(image)==12 and wall.dash.test(image)==54 and wall.dash.obstacles(image)==8
    assert check_bump(image)==4096
    motion=motion_cases(image,meta,parent)
    assert motion==prev['motion']
    with patch.object(geometry,'compile_worker',module):
        renderer=geometry.check(raw,all_partners=True)
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    assert H(packet[:2639])==renderer['compact_SHA256'] and renderer['cases']==23760
    return dict(private_only=True, candidate_SHA256=CHILD,parent_SHA256=H(parent),
        installed_solo_SHA256=H(solo),mapper_SHA256=prev['mapper_SHA256'],motion=motion,
        tiles=1028,renderer=renderer,fixture_SHA256=H(pole.fixture(image,'continue')))

def qualify():
    from coop_expanded_gate import read,QA
    import json
    proof=checks()
    routes={}
    for kind in ('pipe','stage','continue'):
        result=read('shortcut-'+kind)
        digest=CHILD if kind=='stage' else proof['fixture_SHA256']
        assert result['passed'] and result['candidate_SHA256']==digest
        assert set(result['rows'])=={'MARIO','LUIGI'}
        for name,row in result['rows'].items():
            r=row['receipt']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['ROM_SHA256']==digest
            q=r['qm']
            if kind=='pipe':
                trace=result['trace'][name]
                phases=[next(v for v in trace if v[9]==i) for i in range(1,7)]
                assert [v[1] for v in phases]==[3,6,2,6,4,6]
                assert [v[0] for v in phases]==sorted(v[0] for v in phases)
                assert 915<=phases[0][4]<=925 and phases[0][13]==48
                assert phases[1][4]<100 and phases[2][4]>180 and phases[2][13]>0
                assert phases[3][4]>=2600 and phases[4][4]>=3150
                assert all(v[2:4]==[255,0] for v in trace if v[0]>=phases[0][0])
                assert trace[-1][4]>phases[-1][4]+20 and trace[-1][10]==194
                data=dict(zip(('down','room','exit','surface','pole','next_stage'),[v[0] for v in phases]))
            elif kind=='continue':
                trace=q['spectator']
                assert trace[-1][1:4]==[8,2,0]
                data=next(v[0] for v in trace if v[2]==2)
                assert 525<=data<535
            else:
                assert q['pole']<q['finished'] and q['route'][-1][9]==194
                data=[q['pole'],q['finished']]
            routes[name+' '+kind]=data
    opening=read('shortcut-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    for row in opening['rows'].values():
        assert row['bodyChecks']>=16 and row['cookie']==165 and row['readback']==6144
    proof.update(routes=routes,openings=list(opening['rows']),
        scope='Last-life fixture and normal 1-1 in both Mario and Luigi orders. No physical hardware, warp zone, slide artwork or powered reentry certification.')
    (QA/'coop-shortcut-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(routes)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('shortcut-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==pole.CHILD and len(proof['routes'])==6
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (pole.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
