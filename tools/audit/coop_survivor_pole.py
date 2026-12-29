"""Route a last-survivor P2 flag touch through the native flagpole engine."""
from coop_celeste_wall import H, at, assemble, CHR, PAGES, CHILD as BASE
from coop_rejoin import fixture
from coop_expanded_gate import TARGET
import json

ENTRY=0xabd9
SOURCE="""
lda $075f
bpl @normal
lda $0f
cmp #$08
bne @check
; Scripts briefly use the lead's native coordinates. Restore spectator
; control when normal play starts again, without granting a reserve.
lda #$06
sta $0f
lda #$02
sta $a4
normal:
jmp $b0e2
check:
cmp #$06
bne @normal
lda #$0d
jsr $c7be
and #$fe
cmp #$24
bne @normal
stx $09
lda $5d9d
clc
jsr $cb14
jsr $9e47
sec
rts
"""


def apply(base):
    assert H(base)==BASE
    image=bytearray(base)
    def edit(bank,addr,old,new):
        start=at(bank,addr)
        assert image[start:start+len(old)]==old
        assert len(new)==len(old)
        image[start:start+len(old)]=new
    edit(78,0xc50a,bytes.fromhex('60eaeaea'),bytes.fromhex('2c5f0760'))
    old=base[at(78,0xca05):at(78,0xca29)]
    assert old[:3]==bytes.fromhex('20f7c4') and old[-3:]==bytes([234]*3)
    from coop_expansion import call
    entry=assemble("""
jsr $c4f7
bmi @dispatch
cmp #$09
beq @dispatch
cmp #$12
bcc @normal
cmp #$24
bcc @dispatch
normal:
jmp $c4b9
dispatch:
"""+call(12,ENTRY),0xca05)
    edit(78,0xca05,old,entry.ljust(36,b'\xea'))
    code=assemble(SOURCE,ENTRY)
    assert ENTRY+len(code)<=0xac1c
    for i,v in enumerate(code,ENTRY-0xa000):
        pos=CHR+PAGES[i//1024]*1024+i%1024
        assert image[pos]==234
        image[pos]=v
    return bytes(image)

def route(text,kind):
    text=text.replace('frame<=2000','frame<=12500').replace('#audio.frames<=690','#audio.frames<=12000')
    text=text.replace('#qm.stage_Main_costs>=610','(qm.finish or #qm.stage_Main_costs>=6000)')
    first=text.index(' emu.setInput({right=n>14 and n<250')
    end=text.index('end),emu.eventType.inputPolled)',first)
    return text[:first]+"""
 local cam=r(0x71d)*256+r(0x71f)
 local u=cam+r(0x5d9d)
 local v=r(0x5d9e)
 local vy=r(0x5d9f)
 local function solid(x,y)
  if y<32 or y>=240 then return false end
  local t=r(0x300+((x>>8)&1)*208+((y-32)//16)*16+((x>>4)&15))
  return t~=0 and t~=0xc2 and t~=0xc3
 end
 local function leap()
  for i=0,5 do
   local gap=r(0x76+i)+256*r(0x5d+i)-u
   if r(16+i)==1 and r(23+i)<21 and r(31+i)<2 and gap>=0 and gap<45 and math.abs(r(0xbe+i)-v)<26 then return true end
  end
  return solid(u+17,v+15) or solid(u+26,v+15) or not solid(u+28,v+17)
 end
 emu.setInput({right=n>14 and n<250},0,0)
 local survivor=r(0x75f)==255 and r(15)==6
 local action=vy>=128 or vy==0 and leap()
 if u>=1430 and u<1645 then action=u>=1495 and u<1540 end
 emu.setInput({right=(n>=30 and n<90) or (survivor and n>=466),a=survivor and n>=466 and action,b=survivor and u>=970},1,1)
 if survivor and n>466 then qm.alone=qm.alone or n end
 if r(15)==4 then qm.pole=qm.pole or n end
 if r(0x761)==1 and survivor then
  qm.arrival=qm.arrival or n
  if n>=qm.arrival+45 then qm.finish=n end
 end
 if n%35==0 or u>1600 and u<1730 and n%5==0 or qm.lastEngine~=r(15) or qm.finish then
  qm.trace=qm.trace or {}
  table.insert(qm.trace,{n,r(15),r(0x75f),r(0x766),u,v,cam,r(0x75)+256*r(0x5c),r(0xbd),r(0x761),r(0x5d9c),r(0x5daa)})
  qm.lastEngine=r(15)
 end
 if n>475 and not qm.pole and r(0x5d9e)>=224 then qm.finish=n end
 if survivor and (not qm.high or u>qm.high) then qm.high=u;qm.move=n end
 if qm.move and n>qm.move+220 and not qm.pole then qm.finish=n end
"""+text[end:]


CHILD='e71c35ab9cb0642eb85e0a2e2021d14e42247e8211afc13d1e28685a9f630cf2'

def build():
    from coop_celeste_wall import build as parent
    image=apply(parent())
    assert H(image)==CHILD
    return image

def native(kind='pole',*,builder=build,prefix='survivor'):
    from unittest.mock import patch
    import coop_lead_native as lead
    import coop_private_probe as probe
    from coop_fleet_gate import compact
    from pathlib import Path
    assert kind in ('pole','continue','stage')
    image=builder()
    candidate=image if kind=='stage' else fixture(image,'continue')
    original=probe.native.verify_game
    path=Path('docs/qa/coop-'+prefix+'-'+kind+'.json')
    verify=lead.verify
    def launch(image,**kw):
        assert image==(dashbase if kind=='stage' else fixture(dashbase,'continue'))
        kw['receipt_name']=path.name
        return original(candidate,**kw)
    def check(result,*_):
        assert result['passed'] and result['candidate_SHA256']==H(candidate)
        if kind=='continue':
            verify(result,'lead-continue',path.name)
            compact(result)
            path.write_text(json.dumps(result,separators=(',',':'))+'\n')
            return
        paths={}
        for name,row in result['rows'].items():
            q=row['receipt']['qm']
            print(name,q.get('high'),q.get('pole'),q.get('arrival'),q['trace'][-8:])
            assert q.get('pole') and q['alone']<q['pole']<q['arrival']<q['finish']
            paths[name]=q['trace']
        compact(result)
        result['trace']=paths
        result['scope']='Last-life controller fixture. P1 exhausted, P2 alone reaches flag and resumes in next stage.'
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
    import coop_body_coins
    dashbase=coop_body_coins.compose()[0]
    if kind=='stage':
        import coop_stage
        original_check=coop_stage.check
        def stage_check(result,powered,_,mirror,mode):
            assert result['candidate_SHA256']==H(candidate)
            compact(result)
            original_check(result,powered,path.name,mirror,mode)
        with patch.object(coop_stage,'check',stage_check),patch.object(probe.native,'verify_game',launch):
            return probe.run(expansion=True,fleet='body',stage=True)
    with patch.object(lead,'route',route if kind=='pole' else lead.route),patch.object(lead,'verify',check),patch.object(probe.native,'verify_game',launch):
        probe.run(expansion=True,fleet='body',natural='lead-watch' if kind=='pole' else 'lead-continue')


def tiles(image,entry=ENTRY):
    from coop_celeste_wall import FlightBus, MPU
    m=FlightBus(image)
    m.map(1,12)
    m[0x145]=12
    cpu=m.cpu=MPU(memory=m)
    for tile in range(256):
        m[0x75f],m[15],m[0x5daa]=255,6,2
        m[0x5d9d],m[0x5d9e]=130,112
        m[0x359]=tile
        cpu.pc,cpu.sp=entry,244
        for _ in range(300):
            if cpu.pc in (0xb0e2,0x9e47):break
            cpu.step()
        hit=tile in (36,37)
        assert cpu.pc==(0x9e47 if hit else 0xb0e2),(tile,hex(cpu.pc),m[9])
        assert m[0x75f]==255 and m[0x5daa]==2
        if hit:
            assert m[9]&15==9 and m[0x75]==130 and m[0xbd]==96,(m[9],m[0x75],m[0xbd])
    return 256


def qualify():
    import coop_celeste_wall as wall
    from coop_expanded_checks import assemble as assemble_base,check_mount
    from coop_expanded_gate import read,QA
    from coop_fleet_gate import motion_cases
    from coop_motion_checks import check_bump
    parent=wall.build()
    candidate=apply(parent)
    previous=read('wall-gate')
    assert H(candidate)==CHILD and previous['candidate_SHA256']==BASE
    solo,_,_,_,_,meta=assemble_base()
    assert H(solo)==previous['installed_solo_SHA256']
    assert tiles(candidate)==256
    assert check_mount(candidate)==previous['bootstrap']
    assert wall.tests(candidate)==12 and wall.dash.test(candidate)==54 and wall.dash.obstacles(candidate)==8
    assert check_bump(candidate)==4096
    motion=motion_cases(candidate,meta,parent)
    assert motion==previous['motion'],motion
    routes={}
    seed=H(fixture(candidate,'continue'))
    for kind in ('pole','continue','stage'):
        result=read('survivor-'+kind)
        digest=CHILD if kind=='stage' else seed
        assert result['passed'] and result['candidate_SHA256']==digest
        assert set(result['rows'])=={'MARIO','LUIGI'}
        for name,row in result['rows'].items():
            r=row['receipt']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['ROM_SHA256']==digest
            q=r['qm']
            if kind=='pole':
                trace=result['trace'][name]
                dead=next(v for v in trace if v[1]==6)
                flag=next(v for v in trace if v[1]==4)
                walk=next(v for v in trace if v[1]==5)
                back=next(v for v in trace if v[1]==6 and v[9]==1)
                assert dead[0]<flag[0]<walk[0]<back[0] and flag[4]>=3150
                assert all(v[2:4]==[255,0] for v in trace if v[0]>=dead[0])
                assert trace[-1][4]>back[4]+20 and trace[-1][10]==194
                data=dict(loss=dead[0],flag=flag[0],walk=walk[0],next_stage=back[0],x=[back[4],trace[-1][4]])
            elif kind=='continue':
                trace=q['spectator']
                assert trace[-1][1:4]==[8,2,0]
                data=next(v[0] for v in trace if v[2]==2)
                assert 525<=data<535
            else:
                assert q['pole']<q['finished'] and q['route'][-1][9]==194
                data=[q['pole'],q['finished']]
            routes[name+' '+kind]=data
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=BASE,
        mapper_SHA256=previous['mapper_SHA256'],installed_solo_SHA256=H(solo),
        fixture_SHA256=seed,routes=routes,motion=motion,tiles=256,
        scope='Mario and Luigi in both orders. Last-life fixture changes initial reserves only. Normal stages use unmodified candidate. Tile sweep checks power and position at handoff. Slide artwork, powered next-stage persistence, survivor pipes and physical N8 Pro unverified.')
    (QA/'coop-survivor-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(routes)
    return proof


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read
    proof=read('survivor-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==BASE and len(proof['routes'])==6
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (BASE,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
