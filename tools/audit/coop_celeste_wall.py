"""P2 Celeste wall contact, stamina and kicks. Private MMC5 overlay."""
from coop_celeste_dash import at, H, assemble, PAGES, CHR, FlightBus, MPU
import coop_celeste_dash as dash
import coop_body_compact as geometry

START=0xaa92
# These partners never launch generic projectiles. Use only their own
# inactive lane coordinates. B0 grace, B1 side, B2:B3 used stamina,
# B4 kick delay and B5 buffered jump. Dash retains AE and AF.
WALL="""
lda $0706
bne @reset
lda $5daa
beq @reset
lda $5d9f
bne @air
lda $5da6
bne @air
jsr $c7dc
beq @air
reset:
lda #$00
ldx #$05
clear:
sta $5db0,x
dex
bpl @clear
jmp $c4b9
air:
lda $5db5
beq @edge
dec $5db5
edge:
bit $dd
bpl @grace
bit $5da0
bmi @grace
lda #$06
sta $5db5
grace:
lda $5db0
beq @kick
dec $5db0
kick:
lda $5db4
beq @sides
dec $5db4
jmp $c4b9
sides:
lda #$00
jsr $c7be
beq @tryRight
lda #$0d
jsr $c7be
bne @miss
ldx #$02
bne @found
tryRight:
lda #$0d
jsr $c7be
beq @miss
ldx #$01
found:
lda $5d9f
bmi @admit
lda $dd
and #$03
sta $09
cpx $09
bne @miss
admit:
stx $5db1
lda #$0a
sta $5db0
lda $5db5
bne @jump
lda $5d9f
bmi @normal
jsr @grip
bcc @slide
inc $5db2
bne @hold
inc $5db3
hold:
lda #$00
jsr $c8f2
jmp $c4b9
slide:
lda $5d9f
cmp #$02
bcc @normal
lda #$02
jsr $c8f2
normal:
jmp $c4b9
miss:
lda $5db0
beq @normal
lda $5db5
beq @normal
jump:
lda #$00
sta $5db0
sta $5db5
sta $5db8
ldx #$30
ldy #$14
jsr @grip
bcc @launch
; Up spends one hundred stamina points. Saturate at 299.
clc
lda $5db2
adc #$64
sta $5db2
bcc @cost
inc $5db3
cost:
lda $5db3
beq @debitDone
lda $5db2
cmp #$2b
bcc @debitDone
lda #$2b
sta $5db2
debitDone:
ldy #$03
lda $dd
and #$03
cmp $5db1
bne @launch
ldx #$20
ldy #$01
launch:
sty $5db4
lda $5db1
cmp #$01
bne @right
lda #$40
sta $5da2
txa
eor #$ff
clc
adc #$01
bne @speed
right:
lda #$00
sta $5da2
txa
speed:
sta $5da4
lda #$fc
jsr $c8f2
lda #$10
sta $5da6
lda #$80
sta $5da0
jmp $c4b9
grip:
lda $dd
and #$08
beq @empty
lda $5db3
beq @yes
cmp #$01
bne @empty
lda $5db2
cmp #$2b
bcs @empty
yes:
sec
rts
empty:
clc
rts
"""


def apply(image, raw, *, fixture=False):
    assert H(image)==dash.CHILD
    module=geometry.compile_worker(raw,all_partners=True)
    assert module['bytes']==START-0xa000 and module['saved_bytes']==394
    packet=bytearray(b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    assert H(packet[:3100])==module['reference_SHA256']
    packet[:2706]=module['blob']
    code=assemble(WALL,START)
    assert len(code)<=394
    packet[2706:3100]=code.ljust(394,b'\xea')
    assert packet[0x102a:0x102d]==bytes.fromhex('4cb9c4')
    packet[0x102a:0x102d]=assemble('jmp $aa92',0xb02a)
    if fixture:
        # Test-only P2 tier one. The climb still requires actual tile contact.
        assert packet[0x10fb:0x10fe]==bytes.fromhex('4cdfaf')
        packet[0x10fb:0x10fe]=assemble('jmp $b507',0xb0fb)
        packet[0x1507:0x150f]=assemble('lda #$01\nsta $5daa\njmp $afdf',0xb507)
    out=bytearray(image)
    for i,p in enumerate(PAGES):
        pos=CHR+p*1024
        out[pos:pos+1024]=packet[1024*i:1024*(i+1)]
    return bytes(out)


def build(fixture=False):
    import coop_expanded_checks as checks
    raw=checks.assemble()[2]
    return apply(dash.build()[0],raw,fixture=fixture)


def tests(image):
    from itertools import product
    count=0
    for ident,tier,direction in product((18,20),range(3),(1,2)):
        m=FlightBus(image)
        cpu=m.cpu=MPU(memory=m)
        x=130 if direction==1 else 78
        col=9 if direction==1 else 4
        m[15],m[0x768],m[0x5daa]=8,ident,tier
        m[0x5d9c:0x5da0]=[194,x,112,1]
        for y in range(13):m[0x300+16*y+col]=0x51
        draw=bytes(m[0xa880:0xab00]).index(bytes.fromhex('ad680729c5'))+0xa880
        def tick(keys):
            m[0xdd]=keys
            cpu.pc,cpu.sp=0xa880,244
            for _ in range(3500):
                if cpu.pc==draw:break
                cpu.step()
            else:raise AssertionError((hex(cpu.pc),ident,tier,direction))
            assert m.maps==[254,171,206,255]
            assert m[0x5daa]==tier and m[0x5dac]==m[0x5dad]==0
            m.reads.clear()
            m.writes.clear()
            return tuple(m[0x5d9d:0x5da0])
        if not tier:
            assert tick(direction|8)[1]>112 and m[0x5db0]==0
            count+=1
            continue
        for i in range(299):
            assert tick(direction|8)[:2]==(x,112),(i,ident,tier,direction,m[0x5d9e])
            assert m[0x5db2]+256*m[0x5db3]==i+1
        for _ in range(12):tick(direction|8)
        assert m[0x5d9e]>112 and m[0x5db0]==10
        m[0x3b0:0x3c0]=[0x54]*16
        m[0x5d9e],m[0x5d9f],m[0x5da6]=192,0,0
        tick(0)
        assert m[0x5db0:0x5db6]==[0]*6
        for up,delay in ((0,0),(8,0),(0,7),(0,11)):
            m[0x5d9d:0x5da1]=[x,112,1,0]
            m[0x5da4]=m[0x5db8]=m[0x5da6]=m[0x5da7]=0
            m[0x5db0:0x5db6]=[0]*6
            tick(direction|8)
            for _ in range(delay):tick(0)
            xx,yy,vy=tick(128|up|(direction if not delay else 0))
            if delay>10:
                assert vy<128
            else:
                assert vy>=128 and yy<130 and (xx-x)*(1 if direction==2 else -1)>0,(direction,xx,yy,vy)
                assert m[0x5db2]==1+(100 if up else 0)
        count+=1
    return count

CHILD='f828995f30f719fffa67c844fe6a0a300f29ca96324a090ddad166b31ccadf4b'
FIXTURE='6d38882287d5913a1d7b642037f5755a42b9935c8d9e43b95207e671ef4e5fe6'


def pipe_route(text,powered,partner):
    script=original_route(text,powered,partner)
    start=script.index(' emu.setInput({right=not qm.startHold')
    end=script.index(' if n%40==0',start)
    return script[:start]+"""
 emu.setInput({right=x<515 and not qm.startHold and (x-u<88 or r(0x1e)~=0 or jump(x,y+32,50)),b=not slow,a=n<=(qm.hold or -10)},0,0)
 local jump2=r(0x5d9f)>=128 or r(0x5d9f)==0 and jump(u,v+16,25)
 if u>=396 or qm.pipeStart then
  if u==594 and v==192 then qm.pipeStart=qm.pipeStart or n end
  local at=qm.pipeStart and n-qm.pipeStart or -1
  if r(0x5db2)>0 and at>=0 then qm.held=qm.held or n end
  local kick=qm.held and n-qm.held or -1
  emu.setInput({right=kick<=10,up=at>=0 and kick<=10,a=at==0 or kick==10},1,1)
  qm.test=qm.test or {}
  if n%5==0 or kick>=8 and kick<=14 then
   table.insert(qm.test,{n,u,v,r(0x5d9f),r(0x5db0),r(0x5db2),r(0x5db4),r(0x5daa),r(0x75b)})
  end
  if kick>=20 then qm.finished=n end
 else
  emu.setInput({right=true,a=jump2},1,1)
 end
 if n>=560 then qm.finished=n end
"""+script[end:]


from coop_stage import route as original_route


def native(alt,fixture=True):
    from unittest.mock import patch
    import coop_private_probe as probe
    import coop_stage
    from coop_fleet_gate import compact
    from pathlib import Path
    import json
    assert alt in ('celeste','madeline')
    image=build(fixture)
    assert H(image)==(FIXTURE if fixture else CHILD)
    receipt='coop-wall-'+('pipe-' if fixture else 'stage-')+alt+'.json'
    run=probe.native.verify_game
    check=coop_stage.check
    def replace(parent,**kw):
        assert H(parent)==dash.body.CHILD
        kw['receipt_name']=receipt
        return run(image,**kw)
    def verify(result,powered,_,mirror,mode):
        assert result['passed'] and result['candidate_SHA256']==H(image)
        if not fixture:
            return check(compact(result),powered,receipt,mirror,mode)
        evidence={}
        for name,row in result['rows'].items():
            state=row['receipt']['qm']
            samples=state.get('test',[])
            print(name,state.get('pipeStart'),state.get('held'),samples[-7:])
            held=state['held']
            before=next(p for p in samples if p[0]==held+10)
            after=next(p for p in samples if held+10<p[0]<=held+14 and p[1]<594)
            assert before[1]==594 and before[4]==10 and before[5]>=10
            assert after[1]<before[1] and after[2]<before[2] and after[3]>=128
            assert after[5]==before[5]+100 and after[7:]==[1,0]
            evidence[name]=[before,after]
        compact(result)
        result['scope']='P2 tier 1 test ROM, pad-only jump, hold and kick at second pipe in 1-1.'
        result['wall']=evidence
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
    with patch.object(probe.native,'verify_game',replace),patch.object(coop_stage,'route',pipe_route if fixture else original_route),patch.object(coop_stage,'check',verify):
        probe.run(expansion=True,fleet='body',alt=alt,stage=True)


def partners(*,builder=build,digest=CHILD,receipt="coop-wall-opening.json"):
    """Sample the repacked renderer through complete two-pad openings."""
    from unittest.mock import patch
    import coop_private_probe as probe
    import coop_quick_isolation as quick
    from coop_expanded_gate import QA
    import json
    image=builder()
    assert H(image)==digest
    run=probe.native.verify_game
    isolate=quick.apply
    def extend(parent,meta):
        _,info=isolate(parent,meta)
        return image,dict(info,candidate_SHA256=digest)
    def separate(candidate,**kw):
        assert H(candidate)==digest
        kw['receipt_name']=receipt
        return run(candidate,**kw)
    results={}
    with patch.object(quick,'apply',extend),patch.object(probe.native,'verify_game',separate):
        for name in ('QUICK MAN','VIC VIPER','DONKEY KONG'):
            q=probe.run(expansion=name,fleet='quick',mirror=True)
            assert q['candidate']==digest
            results[name]={k:q[k] for k in ('script','emulator','readback','cookie','pages','origin','jump',
                'landing','bodyChecks','turns','exchanges','jointFire','actionReads','hover','autofire') if k in q}
    (QA/receipt).write_text(json.dumps(dict(candidate_SHA256=digest,rows=results),indent=1)+'\n')


def qualify():
    import json
    from coop_expanded_gate import read,QA
    from coop_expanded_checks import assemble as build_base, check_mount, check_menu, menu
    from coop_motion_checks import check_bump
    from coop_fleet_gate import motion_cases
    solo,src,raw,rows,_,info=build_base()
    parent=dash.build()[0]
    image=apply(parent,raw)
    assert H(image)==CHILD and H(apply(parent,raw,fixture=True))==FIXTURE
    previous=read('dash-gate')
    assert H(solo)==previous['installed_solo_SHA256'] and H(parent)==previous['candidate_SHA256']
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    assert H(packet[info['menu']-0xa000:dash.WORKER-0xa000])==previous['menu']['code_SHA256']
    assert check_menu(image,rows,menu.snapshots(src,rows),info['names'])==previous['gateway']
    boot=check_mount(image)
    assert boot==previous['bootstrap']
    assert tests(image)==12 and dash.test(image)==54 and dash.obstacles(image)==8
    assert dash.body.height.check(image)==(CHILD,66) and dash.body.height.interactions(image)==36
    assert dash.body.pit.verify_image(image)==CHILD and dash.body.reach(image)==3438
    assert check_bump(image)==4096
    motion=motion_cases(image,info,parent)
    renderer=geometry.check(raw,all_partners=True)
    assert H(packet[:2706])==renderer['compact_SHA256'] and renderer['cases']==23760
    print(motion,renderer['cases'],flush=True)
    routes={}
    for variant in ('celeste','madeline'):
        for mode,digest in (('pipe',FIXTURE),('stage',CHILD)):
            r=read('wall-'+mode+'-'+variant)
            assert r['passed'] and r['candidate_SHA256']==digest and set(r['rows'])=={'MARIO','LUIGI'}
            for lead,v in r['rows'].items():
                receipt=v['receipt']
                assert receipt['passed'] and receipt['controller_only'] and not receipt['script_RAM_writes']
                assert receipt['ROM_SHA256']==digest
                name=lead+' + '+variant+' '+mode
                if mode=='pipe':
                    a,b=r['wall'][lead]
                    assert a[1]==594 and a[4]==10 and a[5]>=10
                    assert b[1]<594 and b[2]<a[2] and b[3]>=128
                    assert b[5]==a[5]+100 and b[7:]==[1,0]
                    routes[name]=[a,b]
                else:
                    state=receipt['qm']
                    assert state['pole']<state['arrived']<=state['finished']-32
                    assert state['reentry'][1]==(18 if variant=='celeste' else 20)
                    routes[name]=dict(pole=state['pole'],lives=state['lifeChanges'],restarts=state.get('restarts',[]))
    openings=read('wall-opening')
    assert openings['candidate_SHA256']==CHILD
    assert set(openings['rows'])=={'QUICK MAN','DONKEY KONG','VIC VIPER'}
    for v in openings['rows'].values():
        assert v['bodyChecks']>=16 and v['cookie']==165 and v['readback']==6144
        assert v['landing'][1]==v['origin'][1]>v['jump'][1]
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=H(parent),fixture_SHA256=FIXTURE,
        installed_solo_SHA256=H(solo),mapper_SHA256=previous['mapper_SHA256'],menu=previous['menu'],
        gateway=previous['gateway'],bootstrap=boot,motion=motion,renderer=renderer,routes=routes,
        openings=list(openings['rows']),scope='Menu matrix inherited from byte-identical selector. Native tier-one pipe fixtures and separate regular clears. CPU checks cover 299 hold updates, grace, both sides and both jump modes. No physical cartridge or exact solo physics claim.')
    (QA/'coop-wall-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    return proof


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET,read
    proof=read('wall-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==dash.CHILD and len(proof['routes'])==8
    assert proof['menu']['pairs']==10404 and not proof['menu']['blocked']
    assert proof['renderer']['cases']==23760 and len(proof['openings'])==3
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (dash.CHILD,CHILD)
    image=build()
    assert H(image)==CHILD
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
