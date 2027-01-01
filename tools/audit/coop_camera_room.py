"""Extra on-screen walking room while the trailing player holds the camera."""
from unittest.mock import patch
import coop_giant_lead as prev
from coop_giant_lead import H,at,assemble,QA,read

LIMIT=176
CHILD='a73c0c71456d029a2741ee537e5ce40a5a20e7c16aedf621917bfd6b684a761f'

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    # Keep the native scroll entry AA08. Both paths now supply X=0
    # directly to the clipper, whose first A access is a load.
    for pc,before,after in [(0xa9e0,0xaa42,0xaa44),(0xa9e8,0xaa42,0xaa44),
                            (0xa9ef,0xaa42,0xaa44),(0xaa05,0xaa31,0xaa32)]:
        p=at(1,pc+1)
        assert parent[p]==before-pc-2
        out[p]=after-pc-2
    p=at(1,0xaa2e)
    code=assemble(f"""
ldx #$00
beq $aa49
lda $075a
cmp #${LIMIT:02x}
bcc @held
lda $75
sbc $0701
sta $75
bcs @held
dec $5c
held:
ldx #$00
stx $0776
""",0xaa2e)
    assert len(code)==0xaa49-0xaa2e
    assert parent[p:p+len(code)]==bytes.fromhex('4c47aa2c5a07100ca57538ed01078575b002c65ca9008d7607a200')
    out[p:p+len(code)]=code
    return bytes(out)

def build():
    return compose(prev.build())

def native(image,mode,tag):
    import coop_camera as camera
    import coop_private_probe as probe
    from coop_fleet_gate import compact
    import json
    original=probe.native.verify_game
    route=camera.route
    def controls(text,mode):
        src=route(text,mode)
        if mode is True:
            src=src.replace('and x<285,a=gap<55','and x<285,a=gap<92 or (n>=200 and n<220)')
        return src
    path=QA/('coop-room-'+tag+'.json')
    def launch(base,**kw):
        kw['receipt_name']=path.name
        return original(image,**kw)
    def check(result,*args,**kwargs):
        assert result['passed'] and result['candidate_SHA256']==H(image)
        rows={k:v['receipt']['qm']['route'] for k,v in result['rows'].items()}
        compact(result)
        result['positions']=rows
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
        print(rows,flush=True)
    with patch.object(camera,'check',check),patch.object(camera,'route',controls),patch.object(probe.native,'verify_game',launch):
        probe.run(camera=mode,expansion=True,fleet='body')

def compare(parent,image):
    from py65.devices.mpu6502 import MPU
    from itertools import product
    cpus=[]
    for rom in (parent,image):
        m=bytearray(65536)
        m[0xa000:0xc000]=rom[8208:16400]
        m[0x8000:0xa000]=rom[at(126,0x8000):at(126,0x8000)+8192]
        cpus.append(MPU(memory=m))
    total=extended=0
    for x,dx,edge,low,lock in product(range(0,256),(1,2,5),(None,0,1,3,15),(0,221),(0,1)):
        states=[]
        for c in cpus:
            m=c.memory
            m[0x75a],m[0x701],m[0x726]=x,dx,lock
            m[0x767],m[0x5d9d],m[15]=(194 if edge!=None else 0),edge or 0,8
            m[0x71d],m[0x71f],m[0x779],m[0x740]=4,low,0,0
            origin=1024+low+x+dx
            m[0x5c],m[0x75]=divmod(origin,256)
            c.pc,c.sp,c.p=0xa9d4,230,32
            for _ in range(100):
                if c.pc==0xaa49:break
                c.step()
            assert c.pc==0xaa49 and c.sp==230 and c.x==0
            states.append((m[0x776],m[0x71d]*256+m[0x71f],m[0x779],m[0x740],m[0x5c]*256+m[0x75]))
        a,b=states
        assert a[:-1]==b[:-1]
        if not lock and edge!=None and a[0]==0 and x>=128:
            assert a[-1]==origin-dx and b[-1]==origin-(dx if x>=LIMIT else 0)
            extended+=int(x<LIMIT)
        else:assert a==b
        total+=1
    return dict(cases=total,extra_room=extended)

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('giantlead-gate')['candidate_SHA256']
    summary={}
    for tag in ('forward','reverse','stage'):
        r=read('room-'+tag)
        assert r['passed'] and r['candidate_SHA256']==CHILD
        for name in ('MARIO','LUIGI'):
            if tag=='stage':
                q=r['rows'][name]['receipt']['qm']
                assert q['pole']<q['finished'] and q['route'][-1][9]==194
                continue
            trace={row[0]:row for row in r['positions'][name]}
            if tag=='forward':
                assert all(trace[n][2:4]==[63,1] for n in (125,150,175))
                assert trace[175][1]-63>=LIMIT and trace[225][2]>63
            else:
                assert all(trace[n][1:3]==[40,0] for n in (125,150,175,200,225))
                assert trace[225][3]==240 and trace[325][2]>0
            summary[tag+name]=trace[175]
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
                private_only=True,limit=LIMIT,cpu=compare(parent,image),samples=summary,
                scope='Mesen opening hold and release in both orders. Forward probe ends in enemy contact after release. Separate 1-1 through 1-2 replays. No console test.')
    (QA/'coop-room-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (prev.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
