"""P2-only warp zone test starting at the 1-2 underground entrance."""
import json
from unittest.mock import patch
import coop_survivor_pipe as pipe
from coop_expanded_gate import TARGET,QA

def build():
    from coop_lead_spectator import layout
    base=pipe.build()
    assert pipe.H(base)==pipe.CHILD
    image=bytearray(base)
    gate,camera,_=layout()
    pos=pipe.at(1,0xb924)
    assert image[pos:pos+51]==gate+b'\x60'+camera+b'\xea'
    # Move the common tail into the retired JMP slot. BCC enters the
    # camera with carry clear. Preserve the unrelated B93E RTS.
    assert image[pos+15:pos+17]==bytes.fromhex('9006')
    image[pos+16]=0x0a
    image[pos+23:pos+26]=pipe.assemble('jmp $aa08',0xb93b)
    code=pipe.assemble("""
jsr $a326
lda $0726
bne $b93e
lda $5d9d
sbc #$6f
bcc $b93e
cmp #$06
bcc @step
lda #$05
step:
tay
bpl $b93b
""",0xb93f)
    assert len(code)<=24,len(code)
    image[pos+27:pos+51]=code.ljust(24,b'\xea')
    # Clear the death lock once when P1 becomes a spectator. On a
    # borrowed reserve the caller no longer needs the victim index.
    charge=pipe.assemble("""
lda $075f,x
bmi @out
bne @charge
lda $075f,y
beq @empty
bmi @empty
tya
tax
charge:
dec $075f,x
lda #$5a
rts
empty:
dec $075f,x
txa
bne @absent
stx $0726
out:
txa
bne @absent
lda $dc
and #$10
beq @absent
lda #$02
sta $075f
rts
absent:
lda #$ff
rts
""",0xcab0)
    first=pipe.at(78,0xcab0)
    assert image[first:first+49]==layout()[2][0x87:0xb8]
    assert len(charge)<=49,len(charge)
    image[first:first+49]=charge.ljust(49,b'\xea')
    assert pipe.H(image)==CHILD
    return bytes(image)

def fixture(image):
    assert pipe.H(image)==CHILD
    areas=bytes.fromhex('25 29 c0 26 60 28 29 01 27 62')
    assert image.count(areas)==1
    return pipe.pole.fixture(image.replace(areas,areas[2:3]+areas[1:]),'continue')

def route(text,kind,world):
    assert world in (2,3,4)
    text=pipe.pole.route(text,kind)
    text=text.replace("for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end","assert(r(0x754)==0 and r(0x753)==2,'Expected underground room')")
    text=text.replace('r(0x754)==5','r(0x754)==0 and r(0x753)==2')
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,down=p==4,right=p==1')
    a=text.index(' for cycle=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 for _,key in ipairs({4,1,1,1,1}) do
  pairPad=key
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 assert(r(0x7309)==12 and r(0x6002)==13,'Expected Kirby')
"""+text[b:]
    a=text.index(' local function solid(x,y)')
    b=text.index('end),emu.eventType.inputPolled)',a)
    return text[:a]+"""
 local dead=r(0x75f)==255 and r(15)==6
 local w=r(0x764)
 local dest=TARGET_X
 if dead and not qm.dead then qm.dead=n end
 if u>=3008 and dead and w==0 then qm.drop=true end
 local advance=dead and (w>0 or not qm.drop)
 emu.setInput({right=n>14 and n<340},0,0)
 emu.setInput({up=w==0 and n>20 and (not qm.drop or (qm.drop and u>dest+6 and v>95)),right=advance and (w>0 or v<=16),left=qm.drop and w==0 and v>=56 and u>dest or false,down=qm.drop and w==0 or false},1,1)
 if w>0 and dead then qm.arrival=qm.arrival or n end
 if n%50==0 or qm.prev~=r(15) or qm.lastWorld~=w or (qm.drop and n%10==0) then
  qm.trace=qm.trace or {}
  table.insert(qm.trace,{n,r(15),r(0x75f),r(0x766),u,v,cam,r(0x75)+256*r(0x5c),r(0xbd),w,r(0x768),r(0x5d9c),r(0x6dc),r(0x753),r(0x754),r(0x726),r(0x300+((u>>8)&1)*208+((u>>4)&15)),r(0x450),r(0x453),r(0x456),r(0x459),r(0x45a)})
  qm.prev=r(15);qm.lastWorld=w
 end
 if qm.arrival and n>qm.arrival+60 or not qm.dead and n>700 then qm.finish=n end
 if u~=qm.lastX or not dead then qm.move=n end
 if qm.move and n>qm.move+170 then qm.finish=n end
 qm.lastX=u
""".replace('TARGET_X',str(2984-64*(world-2)))+text[b:]

def native(world=2):
    import coop_private_probe as probe
    import coop_lead_native as lead
    import coop_body_coins
    from coop_fleet_gate import compact
    base=pipe.pole.fixture(coop_body_coins.compose()[0],'continue')
    candidate=fixture(build())
    original=probe.native.verify_game
    path=QA/f'coop-warp-survivor-{world}.json'
    def launch(image,**kw):
        assert image==base
        kw.update(receipt_name=path.name,names=('MARIO',))
        return original(candidate,**kw)
    def check(result,*_):
        assert result['passed'] and result['candidate_SHA256']==pipe.H(candidate)
        q=result['rows']['MARIO']['receipt']['qm']
        trace=q['trace']
        print(q.get('arrival'),trace[-7:])
        compact(result)
        result['trace']=trace
        result['scope']='First room redirected to 1-2, zero reserves. P1 Mario and P2 Kirby.'
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
        assert trace[-1][9]==world-1 and q.get('arrival')
    with patch.object(lead,'route',lambda t,k:route(t,k,world)),patch.object(lead,'verify',check),patch.object(probe.native,'verify_game',launch):
        probe.run(expansion=True,fleet='body',natural='lead-watch')

def simulate(image):
    from py65.devices.mpu6502 import MPU
    from itertools import product
    m=bytearray(65536)
    cpu=MPU(memory=m)
    for bank,base in ((1,0xa000),(78,0xc000)):
        p=pipe.at(bank,base)
        m[base:base+8192]=image[p:p+8192]
    def execute(pc):
        cpu.pc,cpu.sp=pc,255
        cpu.stPushWord(0x7fff)
        for _ in range(40):
            if cpu.pc in (0x8000,0xaa08,0xa26d):return cpu.pc
            cpu.step()
        raise AssertionError(hex(cpu.pc))
    count=0
    reserves=(*range(128),255)
    for x,own,other,start in product((0,7),reserves,reserves,(0,16)):
        y=7-x
        m[0x75f+x],m[0x75f+y],m[0xdc],m[0x726]=own,other,start,1
        cpu.x,cpu.y=x,y
        assert execute(0xcab0)==0x8000 and cpu.sp==255
        borrowed=own==0 and 0<other<128
        left=own-1 if 0<own<128 else 0 if borrowed else 255
        resume=left==255 and x==0 and start
        assert cpu.a==(2 if resume else 255 if left==255 else 90)
        assert m[0x75f+x]==(2 if resume else left) and m[0x75f+y]==other-borrowed
        assert m[0x726]==int(not (x==0 and own==0 and not borrowed))
        count+=1
    cams=0
    for lock,x,y in product((0,1,2,255),range(256),(0,192,223,224,255)):
        m[0x75f],m[0x767],m[0x726],m[0x6e1]=255,194,lock,77
        m[0x5d9d],m[0x5d9e]=x,y
        end=execute(0xb924)
        if y>=224:
            assert end==0xa26d and m[0x75f]==0
        else:
            assert m[0x6e1]==0 and m[0x75f]==255
            assert (cpu.y if end==0xaa08 else 0)==(0 if lock else min(5,max(x-112,0)))
            if lock:assert end==0x8000
        cams+=1
    return count,cams

CHILD='829d85ce37a6bd8aeb0cf0c07a8d3cd331d03cb6290001620ad0d3c0830d2c02'

def borrow(mode):
    import coop_private_probe as probe
    import coop_body_coins as body
    import coop_rejoin as lives
    from coop_fleet_gate import compact
    assert mode in ('borrow','lead-borrow')
    path=QA/f'coop-warp-{mode}.json'
    image=build()
    candidate=lives.fixture(image,mode)
    original=probe.native.verify_game
    verify=lives.verify_borrow
    base=lives.fixture(body.compose()[0],mode)
    def launch(parent,**kw):
        assert parent==base
        kw['receipt_name']=path.name
        return original(candidate,**kw)
    def check(result,_,lead):
        assert result['passed'] and result['candidate_SHA256']==pipe.H(candidate)
        verify(result,path.name,lead=lead)
        trace={k:v['receipt']['qm']['loss'] for k,v in result['rows'].items()}
        compact(result)
        result['loss']=trace
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
    with patch.object(lives,'verify_borrow',check),patch.object(probe.native,'verify_game',launch):
        probe.run(expansion=True,fleet='body',natural=mode)

def regress():
    borrow('borrow')
    borrow('lead-borrow')
    pipe.pole.native('continue',builder=build,prefix='lock')
    pipe.native(builder=build,receipt='coop-lock-shortcut.json')
    pipe.pole.native('stage',builder=build,prefix='lock')

def qualify():
    from coop_expanded_gate import read
    from coop_edn8_pair import PIN
    image=build()
    assert pipe.H(image)==CHILD
    previous=read('shortcut-gate')
    assert previous['candidate_SHA256']==pipe.CHILD and previous['mapper_SHA256']==PIN
    parent=pipe.build()
    edits=[i for i,(a,b) in enumerate(zip(parent,image)) if a!=b]
    assert len(parent)==len(image)
    for i in edits:
        assert (pipe.at(1,0xb924)<=i<pipe.at(1,0xb957) or
                pipe.at(78,0xcab0)<=i<pipe.at(78,0xcae1))
    debit,cams=simulate(image)
    assert (debit,cams)==(66564,5120)
    def receipt(name,sha,owners=('MARIO','LUIGI')):
        result=read(name)
        assert result['passed'] and result['candidate_SHA256']==sha
        assert set(result['rows'])==set(owners)
        for row in result['rows'].values():
            r=row['receipt']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['ROM_SHA256']==sha
        return result
    warp=pipe.H(fixture(image))
    destinations={}
    for world,area in ((2,8),(3,4),(4,2)):
        result=receipt(f'warp-survivor-{world}',warp,('MARIO',))
        assert result['rows']['MARIO']['receipt']['qm']['pair_selection']==dict(p1=0,p2=13,variant=0)
        trace=result['trace']
        dead=next(v for v in trace if v[1]==6)
        assert all(v[2:4]==[255,0] for v in trace if v[0]>=dead[0])
        assert any(v[4]>2300 and v[5]<=16 for v in trace)
        locked=[v for v in trace if v[9]==0 and v[4]>2900 and v[15]]
        assert len(locked)>3 and all(v[6]==2816 for v in locked)
        assert max(v[6] for v in trace)==2816
        entry=next(v for v in trace if v[1]==3)
        assert entry[9]==world-1 and entry[12]==48 and entry[4]==entry[7]
        arrived=next(v for v in trace if v[9]==world-1 and v[1]==6)
        assert arrived[10:12]==[33,194] and arrived[13:15]==[1,area]
        assert trace[-1][4]>arrived[4]+40 and trace[-1][9]==world-1
        destinations[world]=dict(camera=2816,pipe_contact=entry[4],arrival=arrived[0],area=area)
    routes={}
    for mode in ('borrow','lead-borrow'):
        result=receipt('warp-'+mode,pipe.H(pipe.pole.fixture(image,mode)))
        for name,t in result['loss'].items():
            first,last=([0,2],[0,1]) if mode=='lead-borrow' else ([2,0],[1,0])
            assert t[0][2:4]==first and t[-1][2:4]==last
            assert all(v[1] in (8,11) for v in t)
            assert any(v[2:4]==last and v[1]==8 and v[6]<224 and v[14 if mode=='lead-borrow' else 7]>0 for v in t)
            routes[name+' '+mode]=last
    seed=pipe.H(pipe.pole.fixture(image,'continue'))
    for name,t in receipt('lock-shortcut',seed)['trace'].items():
        assert set(v[9] for v in t)==set(range(7)) and t[-1][1:4]==[6,255,0]
        assert t[-1][4]>84
        routes[name+' shortcut']=t[-1][0]
    for name,row in receipt('lock-continue',seed)['rows'].items():
        t=row['receipt']['qm']['spectator']
        assert t[-1][1:4]==[8,2,0]
        routes[name+' continue']=next(v[0] for v in t if v[2]==2)
    for name,row in receipt('lock-stage',CHILD)['rows'].items():
        q=row['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
        routes[name+' normal']=q['finished']
    assert len(routes)==10
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=pipe.CHILD,
        mapper_SHA256=PIN,warp_fixture_SHA256=warp,changed_bytes=len(edits),camera_cases=cams,
        debit_cases=debit,destinations=destinations,routes=routes,
        scope='P1 Mario, P2 Kirby, redirected underground entrance with no reserves. All three 1-2 pipes. Brother pair regressions. No hardware or all-stage certification.')
    (QA/'coop-warp-lock-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read
    proof=read('warp-lock-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==pipe.CHILD and len(proof['routes'])==10
    assert set(proof['destinations'])=={'2','3','4'}
    assert proof['mapper_SHA256']==PIN==pipe.H(TARGET.with_suffix('.rbf').read_bytes())
    assert pipe.H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert pipe.H(TARGET.read_bytes()) in (pipe.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,pipe.H(image))
