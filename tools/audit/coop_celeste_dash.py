"""Independent P2 dash in the private MMC5 co-op image."""
from coop_fleet import at, H, assemble, call
from coop_expansion import PAGES, CHR
from coop_fleet_gate import FlightBus, MPU
import coop_body_coins as body
import coop_full_selector as menu
import coop_selector_compact as compact

WORKER=0xafdf
ROUTE=0xb0e2
# P2 has no generic fireball while using dash. Reuse its idle projectile
# coordinates for the countdown and direction. Never set the lane flags.
MOTION="""
lda $0706
bne @cancel
lda $5daa
cmp #$02
bne @cancel
lda $5dae
bmi @spent
bne @active
beq @input
spent:
lda $5d9f
bne @ordinary
jsr $c7dc
beq @ordinary
lda #$00
sta $5dae
input:
bit $dd
bvc @ordinary
lda $5db6
bne @ordinary
lda #$10
sta $5dae
lda #$00
sta $5da4
sta $5db8
jsr $c8f2
beq @active
cancel:
lda #$00
sta $5dae
ordinary:
lda $dd
and #$40
sta $5db6
jmp $c4b9
active:
lda #$40
sta $5db6
inc $5da3
lda #$ff
sta $5dab
lda $dd
and #$80
sta $5da0
lda $5dae
cmp #$0d
bcc @move
lda $dd
and #$0f
bne @direct
bit $5da2
bvc @direct
lda #$02
direct:
tax
lda @dirs,x
sta $5daf
ldx #$00
stx $5d9f
dec $5dae
sec
rts
move:
ldx $5daf
lda $b510,x
beq @vertical
ldy #$00
cmp #$80
bcc @face
ldy #$40
face:
sty $5da2
jsr $c9b6
vertical:
dec $5dae
bne @step
lda #$80
sta $5dae
step:
ldx $5daf
lda $b518,x
sta $09
cmp #$80
ror a
sta $5d9f
bmi @up
beq @done
jmp $c746
up:
jmp $c770
done:
sec
rts
dirs:
.hex 00000400060705060201030200000400
"""

def apply(image,info,rows,fixture=False):
    assert H(image)==body.CHILD
    out=bytearray(image)
    def write(pc,data):
        for i,value in enumerate(data,pc-0xa000):
            out[CHR+PAGES[i//1024]*1024+i%1024]=value
    start=info['menu']
    old=menu.code(rows,info['names'],start)
    new=compact.code(rows,info['names'],start)
    assert start+len(old)==info['draw']==0xb0b1
    assert start+len(new)==WORKER and info['mounted']==ROUTE-0xa000
    write(start,new)
    code=assemble(MOTION,WORKER)
    assert len(code)<=len(old)-len(new)
    write(WORKER,code)
    # After Pit's final RTS at B506, before the first repacked cell.
    write(0xb510,bytes.fromhex('060400fcfafc0004 00fcfafc00040604'))
    route=assemble("""
lda $0768
cmp #$09
beq @previous
cmp #$21
bcs @previous
cmp #$12
beq @dash
cmp #$14
beq @dash
jmp $c4b9
previous:
jmp $b4ab
dash:
"""+('jmp $b507' if fixture else 'jmp $afdf'),ROUTE)
    if fixture:
        write(0xb507,assemble('lda #$02\nsta $5daa\njmp $afdf',0xb507))
    assert len(route)<=30,len(route)
    write(ROUTE,route)
    begin=at(78,0xca05)
    dispatch=assemble("""
jsr $c4f7
cmp #$09
beq @dispatch
cmp #$12
bcc @normal
cmp #$24
bcc @dispatch
normal:
jmp $c4b9
dispatch:
"""+call(12,ROUTE),0xca05)
    assert len(dispatch)<=36
    out[begin:begin+36]=dispatch.ljust(36,b'\xea')
    return bytes(out)


def build(fixture=False):
    image,info,_,_,source,rows=body.compose()
    return apply(image,info,rows,fixture),info,source,rows


def test(image):
    from itertools import product
    count=0
    for ident,tier,pad in product((18,20),range(3),(0,1,2,4,5,6,8,9,10)):
        m=FlightBus(image)
        cpu=m.cpu=MPU(memory=m)
        m[15],m[0x768],m[0x5daa]=8,ident,tier
        m[0x5d9c:0x5da0]=[194,100,112,0]
        draw=bytes(m[0xa880:0xab00]).index(bytes.fromhex('ad680729c5'))+0xa880
        def tick(keys):
            m[0xdd]=keys
            cpu.pc,cpu.sp=0xa880,244
            for _ in range(3500):
                if cpu.pc==draw:break
                cpu.step()
            else:raise AssertionError((hex(cpu.pc),ident,tier,pad))
            assert m.maps==[254,171,206,255] and m[0x5daa]==tier
            m.writes.clear()
            m.reads.clear()
            return tuple(m[0x5d9d:0x5d9f])
        first=tick(pad|64)
        if tier<2:
            assert m[0x5dae]==0
            count+=1
            continue
        for _ in range(3):assert tick(pad|64)==first==(100,112)
        for _ in range(12):x,y=tick(pad)
        dx,dy={0:(6,0),1:(6,0),2:(-6,0),4:(0,6),5:(4,4),6:(-4,4),
               8:(0,-6),9:(4,-4),10:(-4,-4)}[pad]
        assert (x,y)==(100+dx*12,112+dy*12),(pad,x,y)
        assert m[0x5dae]==128
        tick(64)
        assert m[0x5dae]==128
        m[0x3b0:0x3c0]=[0x54]*16
        m[0x5d9e],m[0x5d9f]=192,0
        tick(0)
        assert m[0x5dae]==0
        tick(64)
        assert m[0x5dae]==15
        count+=1
    return count

CHILD='61b7a0d61cf7334185993cecd00252b3a29c327eb907129f9de60dac581d7a40'
FIXTURE='0e6735c35840fcaf04e487900a3efe5bba583f2b13dd0fed0edd9db56cf02152'


def native(alt,fixture=True):
    from unittest.mock import patch
    import coop_private_probe as probe
    import coop_mushroom_probe as mushroom
    import json
    from pathlib import Path
    from coop_fleet_gate import compact as reduce
    assert alt in ('celeste','madeline')
    image=build(fixture)[0]
    assert H(image)==(FIXTURE if fixture else CHILD)
    receipt='coop-dash-'+('powered-' if fixture else '')+alt+'.json'
    run=probe.native.verify_game
    route=mushroom.route
    def replace(parent,**kw):
        assert H(parent)==body.CHILD
        kw['receipt_name']=receipt
        return run(image,**kw)
    def controls(text,mode):
        text=route(text,mode)
        if not fixture:return text
        marker="qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
        assert 'right=n>=70' in text and marker in text
        return text.replace('right=n>=70','b=n>=96 and n<102,up=n>=96 and n<107,right=n>=70').replace(marker,marker+"""
 local step=#qm.stage_Main_costs
 if step>=90 and step<=120 then
  assert(r(0x5daa)==2 and r(0x75b)==0,'Power ownership')
  assert(r(0x5dac)==0 and r(0x5dad)==0,'Unexpected fireball')
  qm.dash=qm.dash or {}
  table.insert(qm.dash,{step,r(0x5dae),r(0x5daf),r(0x5d9d),r(0x5d9e),r(0x71f)})
 end
""")
    def verify(result,mode,_):
        assert result['passed'] and result['candidate_SHA256']==H(image)
        for lead,v in result['rows'].items():
            q=v['receipt']['qm']
            assert q['pages']=={str(742 if mode=='celeste' else 740):True}
            if fixture:
                samples=q['dash']
                by_step={row[0]:row for row in samples}
                assert all(by_step[row[0]]==row for row in samples)
                path=q['dash']=list(by_step.values())
                assert list(by_step)==list(range(90,121))
                print(lead,path[5:9],path[-8:],flush=True)
                turns=[p[1] for p in path if 0<p[1]<128]
                assert turns==list(range(15,0,-1)),turns
                moves=[p for p in path if p[1]==12 or p[1]==128]
                a,b=moves[0],moves[1]
                assert a[2]==b[2]==1 and b[3]+b[5]-a[3]-a[5]==48 and a[4]-b[4]==48
        data={n:v['receipt']['qm'].get('dash') for n,v in result['rows'].items()}
        reduce(result)
        if fixture:
            for n,v in result['rows'].items():v['receipt']['qm']['dash']=data[n]
        result['scope']='Test ROM forced P2 power tier 2. Pad 2 airborne diagonal dash.' if fixture else 'Regular co-op opening with separate small-body partner.'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
    with patch.object(probe.native,'verify_game',replace),patch.object(mushroom,'route',controls),patch.object(mushroom,'check',verify):
        probe.run(expansion=True,fleet='body',alt=alt)


def stage(alt):
    import coop_private_probe as probe
    import coop_stage
    from coop_fleet_gate import compact as reduce
    from unittest.mock import patch
    image=build()[0]
    assert alt in ('celeste','madeline') and H(image)==CHILD
    receipt='coop-dash-stage-'+alt+'.json'
    run=probe.native.verify_game
    original=coop_stage.check
    def replace(parent,**kw):
        assert H(parent)==body.CHILD
        kw['receipt_name']=receipt
        return run(image,**kw)
    def verify(result,powered,_,mirror,mode):
        assert result['passed'] and result['candidate_SHA256']==CHILD
        original(reduce(result),powered,receipt,mirror,mode)
    with patch.object(probe.native,'verify_game',replace),patch.object(coop_stage,'check',verify):
        probe.run(expansion=True,fleet='body',alt=alt,stage=True)


def obstacles(image):
    from itertools import product
    count=0
    for ident,direction in product((18,20),(1,2,4,8)):
        m=FlightBus(image)
        cpu=m.cpu=MPU(memory=m)
        m[15],m[0x768],m[0x5daa]=8,ident,2
        m[0x5d9c:0x5da0]=[194,100,112,0]
        if direction in (4,8):
            line=0x300+(160 if direction==4 else 64)-32
            m[line:line+16]=[0x51]*16
        else:
            col=9 if direction==1 else 4
            for y in range(13):m[0x300+col+y*16]=0x51
        draw=bytes(m[0xa880:0xab00]).index(bytes.fromhex('ad680729c5'))+0xa880
        for n in range(16):
            m[0xdd]=direction|64
            cpu.pc,cpu.sp=0xa880,244
            for _ in range(3500):
                if cpu.pc==draw:break
                cpu.step()
            else:raise AssertionError(hex(cpu.pc))
            assert m.maps==[254,171,206,255]
            assert m[0x5daa]==2 and m[0x5dac]==m[0x5dad]==0
        x,y=m[0x5d9d],m[0x5d9e]
        assert (x,y)=={1:(130,112),2:(78,112),4:(100,144),8:(100,80)}[direction],(ident,direction,x,y)
        if direction==8:assert m[0x5dba]==0x51
        count+=1
    return count


def qualify():
    import json
    from unittest.mock import patch
    from coop_expanded_checks import check_menu,check_mount
    from coop_expanded_gate import read,QA
    parent,info,_,solo,src,rows=body.compose()
    previous=read('body-gate')
    assert previous['candidate_SHA256']==H(parent)==body.CHILD
    assert previous['installed_solo_SHA256']==H(solo)
    image=apply(parent,info,rows)
    assert H(image)==CHILD and H(apply(parent,info,rows,True))==FIXTURE
    profiles=menu.snapshots(src,rows)
    decoder=compact.decoder_checks(rows,info['names'])
    with patch.object(menu,'code',compact.code):
        matrix=menu.matrix(rows,profiles,info['names'],info['menu'])
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    assert H(packet[info['menu']-0xa000:WORKER-0xa000])==matrix['code_SHA256']
    assert matrix['pairs']==10404 and matrix['duplicates']==102 and not matrix['blocked']
    assert check_mount(image)==previous['bootstrap']
    gateway=check_menu(image,rows,profiles,info['names'])
    assert gateway==previous['gateway']
    assert body.height.check(image)==(CHILD,66) and body.height.interactions(image)==36
    assert body.pit.verify_image(image)==CHILD and body.reach(image)==3438
    assert test(image)==54 and obstacles(image)==8
    routes={}
    for alt in ('celeste','madeline'):
        for kind,digest in (('powered',FIXTURE),('stage',CHILD)):
            report=read('dash-'+kind+'-'+alt)
            assert report['candidate_SHA256']==digest and report['passed']
            assert set(report['rows'])=={'MARIO','LUIGI'}
            for lead,row in report['rows'].items():
                r=row['receipt']
                assert r['ROM_SHA256']==digest and r['passed'] and r['controller_only']
                assert not r['script_RAM_writes']
                state=r['qm']
                key=lead+' + '+alt+' '+kind
                if kind=='powered':
                    path=state['dash']
                    assert [p[0] for p in path]==list(range(90,121))
                    assert [p[1] for p in path if 0<p[1]<128]==list(range(15,0,-1))
                    a,b=[p for p in path if p[1] in (12,128)][:2]
                    assert a[2]==b[2]==1 and b[3]+b[5]-a[3]-a[5]==48 and a[4]-b[4]==48
                    routes[key]=[a,b]
                else:
                    assert state['pole']<state['arrived']<=state['finished']-32
                    assert state['reentry']==[8 if lead=='LUIGI' else 0,18 if alt=='celeste' else 20,int(lead=='LUIGI')]
                    routes[key]=dict(pole=state['pole'],lives=state['lifeChanges'],restarts=state.get('restarts',[]))
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=body.CHILD,fixture_SHA256=FIXTURE,
        installed_solo_SHA256=H(solo),mapper_SHA256=previous['mapper_SHA256'],menu=matrix,decoder=decoder,
        gateway=gateway,bootstrap=previous['bootstrap'],cases=54,obstacles=8,routes=routes,
        scope='P2 tier 2 only. Direction table, four aim updates and twelve movement updates. Integer speed approximation. Powered starts in separate test ROMs. No wall climb or physical hardware qualification.')
    (QA/'coop-dash-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    return proof


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET,read
    proof=read('dash-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==body.CHILD and len(proof['routes'])==8
    assert proof['menu']['pairs']==10404 and not proof['menu']['blocked']
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (body.CHILD,CHILD)
    image=build()[0]
    assert H(image)==CHILD
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
