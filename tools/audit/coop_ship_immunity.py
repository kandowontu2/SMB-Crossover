"""P2 actor shots use shell damage on Buzzy Beetles and Bullet Bills."""
import coop_ship_reward as prev
from coop_ship_reward import H,QA,at,read,assemble,MPU,product
PARENT=prev.CHILD

def candidate(parent):
    assert H(parent)==PARENT
    out=bytearray(parent)
    def patch(bank,pc,data):
        start=at(bank,pc)
        out[start:start+len(data)]=data
    # The only direct caller of the unconditional Bowser defeat entry is
    # the PRG90 adapter. Retain that bypass of the HP decrement.
    assert parent.count(bytes.fromhex('4cb89a'))==1
    assert parent[at(90,0xbe09):at(90,0xbe0c)]==bytes.fromhex('4cb89a')
    patch(90,0xbe09,bytes.fromhex('4cae9a'))
    # $8d0f returns A=0. Reuse this for the duplicate enemy flag clear.
    assert parent[at(126,0x8d0f):at(126,0x8d17)]==bytes.fromhex('a900958f9d030660')
    code=assemble("""
beq @boss
ldx $04
lda $17,x
cmp #$2d
bne @ordinary
boss:
dec $063a
bne $9b27
win:
ldy $0764
lda $9a87,y
sta $17,x
jsr $8d0f
sta $47,x
sta $06c9
ldy $06cd
sta $06e2,y
lda #$fe
sta $8f,x
lda #$20
cpy #$03
bcs @state
ora #$03
state:
sta $1f,x
lda #$80
sta $0104
ldx $04
lda #$09
bne $9b1f
ordinary:
cmp #$0c
beq $9b27
cmp #$15
bcs $9b27
cmp #$02
beq @resist
cmp #$08
bne $9af5
resist:
lda $7da1
cmp #$0d
bne $9b27
nop
""",0x9a9f)
    assert code[15:18]==bytes.fromhex('ac6407')
    assert len(code)==0x9af5-0x9a9f,len(code)
    patch(126,0x9a9f,code)
    # No credit on contact with an undefeated actor, including Podoboo.
    patch(75,0xb506,assemble('lda $074f,y\nand #$20\nbeq $b53b',0xb506))
    return bytes(out)


CHILD='a4677290e32ced7457056e33af5c2d5e52e32b38a5ef3efea663b2a5ef9839f6'

def fixture(image,kind):
    assert kind in (2,8)
    seed=bytes.fromhex('1ec2006b068b8663b7')
    assert image.count(seed)==1 and H(image)==CHILD
    return image.replace(seed,seed[:4]+bytes([kind])+seed[5:])


def native(image,index=0):
    from unittest.mock import patch
    import coop_mini_walk as mini
    import coop_ship_clone as clone
    prefix='resistance-' if H(image)==CHILD else ('beetle-' if bytes.fromhex('1ec2006b028b8663b7') in image else 'bullet-')
    key=prefix+str(index)
    observe=mini.observe
    test=clone.natural_test
    def ship(p,q,n):
        return test(p,q,index)
    def run(rom,name,old,transform,**kw):
        def track(t,h):
            t=transform(t,h)
            if index:
                t=t.replace('for k=3,11 do if vic(0x1d80+k)~=0','for k=1,27 do if vic(0x1ec4+k)>=128')
                t=t.replace("assert(vic(0x1d1c)==0 and vic(0x1d33)==0,'preflight')",'')
            return t.replace('r(0x13c),mark}', 'r(0x13c),mark,qm.shot or {},qm.after or {}}')+"""
emu.addMemoryCallback(guarded(function()
 local p=emu.convertAddress(0xa880)
 if not p or p.address//8192~=110 or qm.shot then return end
 local x=r(4)
 qm.shot={x,r(23+x),r(0x7da1),#qm.stage_Main_costs}

end),emu.callbackType.exec,0x9a8f)
emu.addMemoryCallback(guarded(function()
 if not qm.shot or qm.after then return end
 local x=qm.shot[1]
 qm.after={r(23+x),r(31+x),r(0x7da1)}

end),emu.callbackType.exec,0xaa9e)
"""
        return observe(rom,name,key,transform=track,**kw)
    with patch.object(mini,'observe',run),patch.object(clone,'natural_test',ship),patch.object(prev,'read',lambda _:read(key)):
        prev.native(image,0,index==0 and H(image)==CHILD)
    q=read(key)['checks']
    print(q['motion'][-1][-2:],flush=True)


def compare(parent,image):
    cpus=[]
    for rom in (parent,image):
        m=bytearray(65536)
        a=at(126,0x8000)
        m[0x8000:0xa000]=rom[a:a+8192]
        cpus.append(MPU(memory=m))
    def case(c,slot,kind,bank,world,hp,dup,direct):
        m=c.memory
        m[:2048]=bytes(2048)
        m[0x7da1]=bank
        m[4]=c.x=slot
        m[0x764]=world
        m[0x63a]=hp
        m[0x6cd]=dup
        m[0x6e2+dup]=1
        m[16+slot]=1
        m[23+slot]=kind
        if slot!=dup:
            m[16+slot]=128+dup
            m[23+dup]=45
        c.pc,c.sp,c.p=0x9a8f,246,32
        if direct:
            c.pc=0x9ab8 if c is cpus[0] else 0x9aae
        c.stPushWord(0x7ffe)
        for _ in range(80):
            if c.pc in (0x7fff,0x9af5,0x9b1f):break
            c.step()
        assert c.pc in (0x7fff,0x9af5,0x9b1f)
        return (c.pc,c.x,c.sp,m[:256],m[512:2048],m[260])
    count=changes=0
    for slot,kind,bank in product(range(6),range(256),range(256)):
        if bank not in (13,0,147) and kind not in (2,8):continue
        a,b=[case(c,slot,kind,bank,2,4,slot,False) for c in cpus]
        if bank==13 and kind in (2,8):
            assert a[0]==0x7fff and b[0]==0x9af5 and b[1]==slot and b[2]==244
            changes+=1
        else:
            assert a==b,(slot,kind,bank)
        count+=1
    boss=0
    for slot,dup,world,hp,direct in product(range(6),range(6),range(8),range(1,6),(False,True)):
        a,b=[case(c,slot,45,13,world,hp,dup,direct) for c in cpus]
        assert a==b and (b[0]==0x9b1f)==(direct or hp==1)
        boss+=1
    return dict(ordinary=count,new_damage=changes,boss=boss)


def credit(image):
    # Reach the real $9af5 on accepted hits. Stub only the global banking,
    # knockback and score subroutines. Mirror 2 KiB before consuming the tag.
    m=bytearray(65536)
    for bank,start in ((126,0x8000),(110,0xa000)):
        m[start:start+8192]=image[at(bank,start):at(bank,start)+8192]
    m[0xb502:0xb541]=image[at(75,0xb502):at(75,0xb541)]
    for s in (0xee10,0x9d95,0x98b5):m[s]=96
    c=MPU(memory=m)
    total=0
    for slot,kind,bank in product(range(6),(2,6,8,12,45),(13,147)):
        m[:2048]=bytes(2048)
        m[0x7da1]=bank
        m[0x63a]=3
        m[16+slot]=1
        m[23+slot]=kind
        m[0xdd1c]=0
        c.pc,c.x,c.sp,c.p=0xaa91,slot,244,32
        c.stPushWord(0x7ffe)
        for _ in range(160):
            if c.pc==0x7fff:break
            c.step()
        assert c.pc==0x7fff and c.y==208+slot and c.sp==244
        hit=kind==6 or (kind in (2,8) and bank==13)
        assert bool(m[31+slot]&32)==hit
        if bank==13:
            m[2048:4096]=m[:2048]
            c.pc=0xb502
            c.stPushWord(0x7ffe)
            c.stPush(7)
            for _ in range(50):
                if c.pc==0x7fff:break
                c.step()
            assert c.pc==0x7fff and c.x==7 and m[0xdd1c]==int(hit)
        total+=1
    return total

def build():
    image=candidate(prev.build())
    assert H(image)==CHILD
    return image


def qualify(parent):
    from coop_edn8_pair import PIN
    from coop_ship_fraction import SHIPS
    image=candidate(parent)
    assert H(image)==CHILD
    native_hits={}
    for k,name in enumerate(SHIPS):
        t=read('resistance-'+str(k))
        assert t['candidate_SHA256']==CHILD and t['name']==name
        rows=t['checks']['motion']
        shot,after=rows[-1][-2:]
        assert shot[1:3]==[6,13] and after==[6,34,13]
        native_hits[name]=dict(shot=shot,after=after,script=t['checks']['script'])
        if not k:
            earlier=read('vic-reward-route')
            assert earlier['candidate_SHA256']==PARENT
            assert [r[:-2] for r in rows]==earlier['checks']['motion']
    assert len(native_hits)==4
    return image,dict(private_only=True,parent_SHA256=PARENT,candidate_SHA256=CHILD,
        mapper_SHA256=PIN,native=native_hits,comparison=compare(parent,image),
        shot_and_credit_cases=credit(image),
        scope='Mesen 1-1 opening Goomba contacts with P1 Mario. Shot records slot, ID, C bank and update. After records ID, state and C bank. Full Vic sample trace through Speed matches the prior test.',
        limitations='Beetle, Bullet Bill, Podoboo and Bowser use CPU tests only. Comparison covers dispatch and enemy state. Credit tests stub banking, knockback and scoring. No hardware test. Podoboo still consumes the P2 shot.')

def install():
    import json
    from coop_expanded_gate import TARGET
    from pathlib import Path
    parent=TARGET.read_bytes()
    image,report=qualify(parent)
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==report['mapper_SHA256']
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-ship-immunity-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(H(image),report['comparison'])


def fixtures(image):
    from coop_ship_fraction import SHIPS
    import json
    result=dict(private_SHA256=H(image),scope='Controller tests on a one-byte substitution of the first Goomba in World 1-1. No other enemy changes. No fixture installed.',tests={})
    for kind,prefix in ((2,'beetle'),(8,'bullet')):
        replacement=fixture(image,kind)
        changed,=[n for n,(a,b) in enumerate(zip(image,replacement)) if a!=b]
        assert image[changed]==6 and replacement[changed]==kind
        test=dict(id=kind,offset=changed,fixture_SHA256=H(replacement),players={})
        for k,name in enumerate(SHIPS):
            source=prefix+'-'+str(k)
            t=read(source)
            assert t['candidate_SHA256']==H(replacement) and t['name']==name
            rows=t['checks']['motion']
            shot,after=rows[-1][-2:]
            assert shot[1:3]==[kind,13] and after[0]==kind and after[1]&32 and after[2]==13,(name,shot,after)
            assert all(r[11]==0 for r in rows)
            if k==0:assert rows[-1][4]==1
            test['players'][name]=dict(receipt='coop-'+source+'.json',update=shot[-1],state=after[1])
        assert len(test['players'])==4
        result['tests'][prefix]=test
    (QA/'coop-ship-fixtures.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
