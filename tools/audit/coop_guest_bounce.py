"""P2 Mini and Kamikaze use the native two-slot fireball path."""
import coop_ceiling_column as prev
from coop_ceiling_column import H,at,assemble,QA,read
from coop_pair_shots import SHOTS

# Only extended selections use variants above 1. All other selectors
# publish 0 or 1. Keep the real identity in 0768 for the entire call.
KIND="""
kind:
lda $076b
cmp #$14
beq @miss
cmp #$1b
beq @miss
lda $0768
lsr a
rts
"""

def source():
    tick=SHOTS.split('\ntick:\n')[1].split('\ndraw:\n')[0]
    tick=tick.replace('bne @active\nrts','beq $a909').replace('lda #$00\nhorizontal:', 'asl a\nhorizontal:')
    tick=tick.replace('lda $0768\nlsr a','jsr @kind')
    draw=SHOTS.split('\ndraw:\n')[1].split('\ntile:\n')[0]
    draw=draw.replace('ldy #$fc','lda $0768\ncmp #$89\nbeq @return\nldy #$fc')
    draw=draw.replace('lda $0768\nlsr a\n','').replace('slot:\n','slot:\njsr @kind\n')
    tile=SHOTS.split('\ntile:\n')[1].split('\nhit:\n')[0]
    tile='adc #$e0\ncmp #$d0\nbcs @air\nand #$f0\nsta $09\nlda $5dae,x\nadc #$04\n'+tile[tile.index('adc $071f'):]
    tile=tile.replace('clc\nadc $09','ora $09').replace('jmp @filter','bcs @filter').replace('cmp #$c2\nbeq @solid\ncmp #$c3','and #$fe\ncmp #$c2')
    hit=SHOTS.split('\nhit:\n')[1].split('\n; $5dbb')[0]
    hit=hit[:hit.index('cmp #$06')]+"""cmp #$06
beq @goomba
state:
lda #$20
bne @mask
goomba:
lda #$fe
mask:
and $001f,y
"""+hit[hit.index('bne @skip\nlda $00a5,y'):]
    hit=hit.replace('ldy #$05','txa\ntay\nldx #$05').replace(',x',',Y').replace(',y',',x').replace(',Y',',y')
    hit=hit.replace('lda $0076,x\nsec','lda $0076,x').replace('dey\nbpl @next','dex\nbpl @next\ntya\ntax\nmiss:')
    hit=hit.replace('impact:\ntxa','impact:\ntya').replace('sty $04\ntya\ntax','stx $04')
    # X < 248, Y < 232 after the movement guards. Bias the shot first,
    # rejecting borrow before testing the 20-pixel interval on either axis.
    hit=hit[:hit.index('lda $5dae,y')]+"""lda $5dae,y
clc
adc #$06
cmp $09
bcc @skip
sbc $09
cmp #$14
bcs @skip
lda $5db0,y
adc #$0b
cmp $be,x
bcc @skip
sbc $be,x
cmp #$14
bcc @impact
"""+hit[hit.index('skip:\n'):]
    return tick+'\ndraw:\n'+draw+'\ntile:\n'+tile+'\nhit:\n'+hit+KIND

def compose(parent):
    assert H(parent)==prev.CHILD
    off=at(110,0xa8a7)
    assert parent[off:off+2]==bytes.fromhex('984a')
    code=assemble(source(),0xa90a)
    kind=0xa90a+len(code)-len(assemble(KIND.replace('@miss','@kind'),0xaaad))
    assert kind+16<=0xaabd,(hex(kind),len(code))
    out=bytearray(parent)
    out[off:at(110,0xa8fb)]=assemble(f'jsr $'+format(kind,'04x')+'\nbcs $a8b3\nlda $5daa\ncmp #$02\nbne $a8fb\nbit $dd\nbvc $a8fb\nldx #$01\nsearch:\nlda $5dac,x\nbeq @free\ndex\nbpl @search\nbmi $a8fb\nfree:',0xa8a7)+parent[at(110,0xa8c2):at(110,0xa8fa)]
    # Tank's unconditional repeat enters the relocated BIT instruction.
    out[at(110,0xa89a)]+=1
    assert len(out)==len(parent)
    out[at(110,0xa90a):at(110,0xaabd)]=code.ljust(435,b'\xea')
    return bytes(out)

def build():
    return compose(prev.build())

CHILD='7e6832a71a35ea71fe2e6e20e246f24d6c5633b518fefa75763524925b3e10a2'

def qualify():
    import json
    import coop_costume_fire as costume
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and read('ceiling-gate')['candidate_SHA256']==H(parent)
    openings={}
    for tag,name in [('mini','MINI MARIO'),('costume','KAMIKAZE MARIO')]:
        for suffix,rom in [('',powered(image)),('-base',image)]:
            row=read('bounce-'+tag+suffix)
            assert row['candidate_SHA256']==H(rom) and row['name']==name
            t=row['checks']['motion']
            assert len(t)==157 and all(r[2]==0 for r in t)
            assert any(r[3]&64 for r in t)
            if suffix:
                assert all(r[1]==r[4]==r[5]==0 for r in t)
            else:
                assert any(r[4]==r[5]==4 for r in t)
                for n in range(2):
                    assert any(r[4+n]==4 and r[10+n]==253 and r[8+n]==196 for r in t)
            openings[tag+suffix]=len(t)
    stage=read('bounce-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    lag={}
    for pose in ('standing','duck'):
        result=read('rygar-bounce-'+pose)
        assert result['passed'] and result['candidate_SHA256']==CHILD
        lag[pose]=result['rows']['LEONARDO']['receipt']['native_lag_NMI']
    proof=dict(private_only=True,parent_SHA256=H(parent),candidate_SHA256=CHILD,
        mapper_SHA256=PIN,armed_fixture_SHA256=H(powered(image)),openings=openings,
        rygar_lag=lag,transitions=costume.transitions(image),ticks=lanes(parent,image),
        contacts=contacts(image),columns=prev.columns(image),
        scope='Mesen unpowered P2 openings and powered ROM fixture replacing bump dispatch, both brother orders clearing 1-1 and Leonardo/Rygar throws. CPU compares guest fire against Mario, other lanes against parent, axes independently with native enemy reward stubbed. Shared Mario projectile graphics. No hardware test.')
    assert (proof['ticks'],proof['transitions'],proof['contacts'],proof['columns'])==(51408,1296,122880,2304)
    (QA/'coop-bounce-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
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

def contacts(image):
    from py65.devices.mpu6502 import MPU
    m=bytearray(65536)
    p=at(110,0xa000)
    m[0xa000:0xc000]=image[p:p+8192]
    c=MPU(memory=m)
    m[0x15]=m[0xaa]=1
    src=source()
    pc=0xa90a+len(assemble(src,0xa90a))-len(assemble(src.split('\nhit:\n')[1],0xaa00))
    count=0
    for axis,limit,bias in ((0,248,6),(1,232,11)):
        m[0x5dae:0x5db2]=bytes(4)
        m[0x7b]=m[0xc3]=0
        for shot in range(limit):
            slot=shot&1
            m[0x5dae+slot+2*axis]=shot
            for enemy in range(256):
                m[0xc3 if axis else 0x7b]=enemy
                c.pc,c.sp,c.p,c.x=pc,240,32,slot
                c.stPushWord(0x7ffe)
                for _ in range(100):
                    if c.pc in (0x9a8f,0x7fff):break
                    c.step()
                expected=0<=shot+bias-enemy<20
                assert c.pc==(0x9a8f if expected else 0x7fff),(axis,shot,enemy,hex(c.pc))
                if expected:
                    assert c.x==m[4]==5
                    c.pc=c.stPopWord()+1
                    for _ in range(12):
                        if c.pc==0x7fff:break
                        c.step()
                assert c.sp==240 and c.pc==0x7fff and c.x==slot and bool(c.p&1)==expected
                count+=1
    return count

def lanes(parent,image):
    from py65.devices.mpu6502 import MPU
    from itertools import product
    from coop_costume_fire import base
    from coop_menu_matrix import PARTNERS
    assert base.NAMES[20]=='KAMIKAZE MARIO' and base.NAMES[27]=='MINI MARIO'
    roster=[(35,n) for n in range(len(base.NAMES))]+[(n,0) for n in set(PARTNERS.values())]+[(9,1)]
    cpus=[]
    for rom in (parent,image):
        m=bytearray(65536)
        p=at(110,0xa000)
        m[0xa000:0xc000]=rom[p:p+8192]
        m[0x3b0:0x3c0]=bytes([0x54])*16
        m[0x480:0x490]=bytes([0x54])*16
        cpus.append(MPU(memory=m))
    count=0
    for (hero,variant),lead,side,pad in product(roster,(0,40),(0,64),(0,8,5)):
        for k,c in enumerate(cpus):
            m=c.memory
            m[0x768],m[0x76b]=((0,0) if not k and variant in (20,27) else (hero,variant))
            m[0x5d9c:0x5dbd]=bytes(33)
            m[0x5d9d],m[0x5d9e],m[0x5da2],m[0x6002]=112,192,side,lead
            m[0x146:0x14f]=bytes(9)
            m[0x105],m[0x73e6]=0,3
        for frame in range(42):
            states=[]
            for c in cpus:
                m=c.memory
                m[0x200:0x300]=bytes([248])*256
                m[0xe]=frame
                m[0x71f]=frame//3
                m[0xdd]=pad|(64 if frame in (0,2,3,5,7,9,12,31) else 0)
                m[0x5daa]=2 if 3<=frame<10 else int(frame>=10)
                c.pc,c.sp,c.p=0xa880,240,32
                c.stPushWord(0x7ffe)
                for _ in range(900):
                    if c.pc==0x7fff:break
                    c.step()
                assert c.pc==0x7fff and c.sp==240
                states.append((m[0x5dac:0x5db8],m[0x200:0x300],m[0x146:0x14f],m[0x73e6],m[0x105]))
            assert states[0]==states[1],(hero,variant,lead,side,pad,frame,states[0][0],states[1][0])
            count+=1
    return count

def powered(image):
    # For the armed opening only, replace pending head bump dispatch
    # before the launch path. The route never reaches a block.
    p=at(110,0xa880)
    assert image[p:p+13]==bytes.fromhex('adba5df00820bdaaa9008dba5d')
    return image[:p]+assemble('lda #$02\nsta $5daa',0xa880).ljust(13,b'\xea')+image[p+13:]

def native(image,name,tag):
    from coop_mini_walk import observe
    def route(text,marker):
        start=text.index(' emu.setInput({right=(n>=50')
        end=text.index(' if n%10==0 then',start)
        return (text[:start]+"""
 emu.setInput({right=n>=51 and n<92,a=n>=80 and n<93},0,0)
 emu.setInput({right=n>=51 and n<92,a=n>=80 and n<93,b=n==40 or n==112 or n==118 or n==122 or n==132},1,1)
"""+text[end:]).replace(marker,marker+"""
   qm.motion=qm.motion or {}
   table.insert(qm.motion,{update,r(0x5daa),r(0x75b),r(0xdd),r(0x5dac),r(0x5dad),r(0x5dae),r(0x5daf),r(0x5db0),r(0x5db1),r(0x5db2),r(0x5db3)})
""")
    observe(image,name,'bounce-'+tag,mirror=False,transform=route,
            expected_pages=[698] if name=='KAMIKAZE MARIO' else [968])
    print(read('bounce-'+tag)['checks']['motion'][78:108:4],flush=True)
