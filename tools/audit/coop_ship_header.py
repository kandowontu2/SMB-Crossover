"""Keep the complete ship bar and both co-op scores visible."""
import coop_meter_rows as prev
from coop_meter_rows import H,QA,at,read,assemble

START=0xbe32
SOURCE="""
lda $6002
cmp #$12
bne @finish
sta $04eb
lda #$1a
sta $04fd
lda #$c6
sta $04b4
finish:
lda #$54
sta $04ae
rts
target:
lda $6002
cmp #$12
bne @usual
lda @ship,y
rts
usual:
lda $bfa0,y
rts
ship:
.hex f000120062001c001c007a
blank:
cmp #$12
beq @special
and #$bf
cmp #$22
rts
special:
lda $6002
cmp #$12
bne @out
lda $0767
cmp #$c2
out:
rts
"""

def compose(parent):
    assert H(parent)==prev.CHILD
    data=bytearray(parent)
    def put(pc,old,new):
        p=at(3,pc)
        assert len(old)==len(new) and parent[p:p+len(old)]==old
        data[p:p+len(new)]=new
    def jump(label):
        return assemble(SOURCE+'\njsr @'+label,START)[-3:]
    body=assemble(SOURCE,START)
    assert START+len(body)<=0xbe97
    put(START,b'\xea'*len(body),body)
    put(0xbdd1,bytes.fromhex('a9548dae04'),assemble('jsr $be32',0xbdd1)+b'\xea\xea')
    put(0xbf63,bytes.fromhex('b9a0bf'),jump('target'))
    put(0xbec7,bytes.fromhex('29bfc922'),jump('blank')+b'\xea')
    # The old labels borrowed F G J K Q V X Y Z, including letters
    # needed by P2. Use the stock SPD abbreviation and shift the next
    # five cells into the unused end of each private label page.
    chr0=16+1024*1024
    for n in range(3):
        base=chr0+1024*(396+n)
        row=at(77,0xbdef+28*n)
        assert parent[row:row+9]==bytes([15,16,19,20,26,31,33,34,35])
        assert max(parent[row:row+28])<=56
        data[row:row+9]=bytes([28,25,13,36,59,60,61,62,63])
        if n==2:
            assert parent[row+19]==34
            data[row+19]=62
        for k,old in enumerate(parent[row:row+9]):
            a=base+old*16
            if k>=4:
                dest=base+(55+k)*16
                assert parent[dest:dest+16]==parent[chr0+dest-base:chr0+dest-base+16]
                data[dest:dest+16]=parent[a:a+16]
            data[a:a+16]=parent[chr0+old*16:chr0+old*16+16]
        assert data[base:base+37*16]==parent[chr0:chr0+37*16]
        def pixels(rom):
            return b''.join(rom[base+i*16:base+i*16+16] for i in rom[row+4:row+28])
        assert pixels(data)==pixels(parent)
    return bytes(data)

def build():
    return compose(prev.build())

CHILD='fb3bdd4bcbbd14d95cadb22f1d4df2f73354a472e9efbd7d4032682941299dcd'

def double(image):
    import coop_mini_walk as m
    m.observe(image,'VIC VIPER','shipdouble',transform=lambda t,h:t.replace(h,
        h+'; qm.motion={qm.exchanges or 0,qm.jointFire or 0,qm.autofire or 0}'))

def qualify():
    import json
    from coop_fleet import SHIPS
    from coop_edn8_pair import PIN
    import coop_hud_route as route
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD
    before=read('meterrows-beforevic')
    assert before['candidate_SHA256']==prev.CHILD
    assert before['checks']['motion'][-1][2][18:22]!=[46,41,0,0]
    for n,lead in enumerate(SHIPS):
        test=read('meterrows-ship'+str(n))
        assert test['candidate_SHA256']==CHILD
        rows=test['checks']['motion']
        assert [v[0] for v in rows]==[40,100,160]
        def name(line):
            return ''.join(' ' if t==36 else chr(t+55) for t in line[:18]).strip()
        for _,a,b,c,d in rows:
            assert name(a)==lead and name(c)=='MINI MARIO'
            assert a[18:24]==d[2:8]==[36,0,0,0,0,0]
            assert a[26:30]==[46,41,0,0] and d[19:22]==[1,40,1]
            if n:
                p=at(77,0xbdef+28*(n-1))
                assert bytes(b[2:30])==image[p:p+28]
            else:
                assert b[4:28]==before['checks']['motion'][-1][2][4:28]
    pair=read('shipdouble')
    assert pair['candidate_SHA256']==CHILD
    swaps,joint,fire=pair['checks']['motion']
    assert swaps>=120 and joint>0 and fire>5
    proof=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,
        mapper_SHA256=PIN,leads=SHIPS,partner='MINI MARIO',double_viper_exchanges=swaps,
        double_viper_joint_fire_samples=joint,normal=route.check(parent,image),
        ship=route.check(parent,image,ship=True),
        scope='Mesen openings and nametable samples, label pattern comparison, CPU score packets. No hardware testing.',
        remaining=['P2 ship upgrades and separate meter','Character-specific mechanics and campaign tests'])
    (QA/'coop-shipheader-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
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
