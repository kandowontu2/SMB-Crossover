"""Kamikaze uses SMB land movement. Mega Giant defeats enemies on contact."""
from unittest.mock import patch
import json
import coop_pose_runs as runs
from coop_pose_runs import CHR,PAGES,H,walk,read,QA
from coop_mini_walk import g
from coop_bass_pair import at,assemble
START=0xa7ad
END=0xa830
KAMIKAZE='KAMIKAZE MARIO'
GIANT='MEGA GIANT MARIO'
NAMES=walk.geometry.registry(True)

# B43E is reached only by non-ship extended partners. Their active index
# is in X. Use the same collision dispatch as star power for Giant.
# Keep $0768 and $076B stable even while the native movement code runs.
CODE="""
cpx #$17
bne @costume
lda #$f4
sta $5da8
jmp $c4b9
costume:
cpx #$14
beq @mario
jmp $c4b9
mario:
lda $0706
bne @water
; The original C4B9 platform prologue. Skip only the guest-ID test.
lda $10
ora $11
ora $12
ora $13
ora $14
ora $15
bne @lift
lda #$ff
sta $5dab
bne @move
lift:
jsr $c836
move:
jmp $c510
water:
jmp $c4b9
"""

def compose(parent):
    assert H(parent)==runs.CHILD
    assert NAMES[20]==KAMIKAZE and NAMES[23]==GIANT
    p=CHR+PAGES[1]*1024+START-0xa400
    tail=CHR+PAGES[2]*1024
    split=0xa800-START
    out=bytearray(parent)
    assert parent[p:p+split]+parent[tail:tail+END-0xa800]==b'\xea'*(END-START)
    code=assemble(CODE,START)
    assert len(code)<=END-START
    origin=at(78,0xc4b9)
    assert parent[origin:origin+24] in code
    out[p:p+min(split,len(code))]=code[:split]
    out[tail:tail+len(code[split:])]=code[split:]
    hook=CHR+PAGES[5]*1024+0x3e
    assert parent[hook-4:hook+3]==bytes.fromhex('e01ef0034cb9c4')
    out[hook:hook+3]=assemble('jmp $a7ad',0xb43e)
    return bytes(out)

def build():
    return compose(runs.build())

def route(kind):
    def track(text,marker):
        start=text.index(' emu.setInput({right=(n>=50')
        end=text.index(' if n%10==0 then',start)
        if kind=='giant':
            inputs=''' emu.setInput({right=n>=40 and n<113},0,0)
 emu.setInput({right=n>=31 and n<217,a=n>=80 and n<93},1,1)
'''
            text=text.replace('>=186','>=365').replace('#audio.frames<=700','#audio.frames<=900')
            start=text.index(' emu.setInput({right=(n>=50')
            end=text.index(' if n%10==0 then',start)
        else:
            inputs=''' local keys={right=(n>=36 and n<90) or n>=151,left=n>=109 and n<134,a=n>=80 and n<93,b=n>=151}
 emu.setInput(keys,0,0)
 emu.setInput(keys,1,1)
'''
        return (text[:start]+inputs+text[end:]).replace(marker,marker+"""
   qm.motion=qm.motion or {}
   local cam=r(0x71d)*256+r(0x71f)
   local count=0
   local gx,st=-1,-1
   for k=0,5 do
    if r(16+k)==1 and r(23+k)==6 then
     count=count+1
     gx=r(0x76+k)+256*r(0x5d+k)
     st=r(0x1f+k)
    end
   end
   if update<=186 or update%4==0 then
    table.insert(qm.motion,{update,r(0xdc),r(0xdd),r(0x75)+256*r(0x5c),r(0x5d9d)+cam,r(0xbd),r(0x5d9e),r(0x46),r(0x5da4),r(0x5da8),r(0x766),count,gx,st,r(0x5daa),r(0x75b)})
   end
""")
    return track

def play(image,kind):
    giant=kind=='giant'
    name=GIANT if giant else KAMIKAZE
    runs.mini.observe(image,name,'guest-'+kind,mirror=kind=='costume',transform=route(kind))
    t=read('guest-'+kind)['checks']['motion']
    print(t[::40],flush=True)

CHILD='8b1367d62057939956ab896a5fe0b584b131164999c79df06f56526ab874b053'

def motion_checks(parent,image):
    from itertools import product
    from coop_full_selector import PARTNERS
    old,new=g.FlightBus(parent),g.FlightBus(image)
    names=(*NAMES,*PARTNERS)
    count=0
    for name,pad,tier,kind in product(names,(0,1,2,65,129,130,192,255),range(3),('floor','lift','air','water')):
        ref='MARIO' if name==KAMIKAZE and kind!='water' else name
        results=[]
        for bus,key in ((old,ref),(new,name)):
            bus[0:256]=bytes(256)
            bus[0x200:0x800]=bytes(1536)
            bus[0x145]=171
            bus[0x5d9c:0x5dbd]=bytes(33)
            bus[0x768]=PARTNERS.get(key,35)
            bus[0x76b]=NAMES.index(key) if key in NAMES else int(key=='GB PIT')
            bus[0x5daa],bus[0xdd],bus[0xdc],bus[15]=tier,pad,pad^255,8
            bus[0x5d9c:0x5da0]=[194,80,157 if kind=='lift' else 192,3 if kind=='air' else 0]
            if kind=='lift':
                bus[0x11],bus[0x18],bus[0xa6],bus[0x77],bus[0xbf]=1,0x26,1,72,173
            elif kind!='air':
                bus[0x3b0:0x3c0]=[84]*16
                bus[0x706]=int(kind=='water')
            carry,_=g.tick(bus)
            state=bytearray(bus[0x5d9c:0x5dbd])
            if bus is old and name==GIANT:state[12]=244
            results.append((state,carry))
        assert results[0]==results[1],(name,pad,tier,kind,results)
        count+=1
    return count

def giant_checks(image):
    from itertools import product
    m=g.FlightBus(image)
    count=0
    entry=walk.f.star.addr('contact')
    for slot,tier,p1,actor in product(range(6),range(3),range(3),(0,6,8,10,12,13,14,18,21,51)):
        m[:256]=bytes(256)
        m[0x200:0x800]=bytes(1536)
        m[0x145]=171
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x768],m[0x76b],m[0x5daa],m[0x75b],m[0x79c]=35,23,tier,p1,17
        m[0x5d9d],m[0x5d9e],m[0x5dab]=96,192,255
        m[0x10+slot],m[0x17+slot],m[0xa5+slot]=1,actor,1
        m[0x76+slot],m[0xbe+slot]=96,192
        g.tick(m)
        cpu=m.cpu=g.MPU(memory=m,pc=entry)
        cpu.sp=244
        cpu.stPushWord(0x7fff)
        for _ in range(600):
            if cpu.pc in (0x9af5,0x8000):break
            cpu.step()
        assert cpu.pc==0x9af5 and cpu.x==slot,(hex(cpu.pc),slot,tier,p1,actor)
        assert m[0x5daa]==tier and m[0x75b]==p1 and m[0x79c]==17
        count+=1
    return count

def native(parent,image):
    assert H(parent)==runs.CHILD and H(image)==CHILD
    runs.mini.observe(parent,KAMIKAZE,'guest-prior',transform=route('costume'))
    for kind in ('giant','costume','mario'):
        play(image,kind)
    runs.mini.aim.rapid.base.rygar(image,'guestsmb')
    w=walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='guestsmb')
    w.wall.partners(builder=lambda:image,digest=CHILD,receipt='coop-guestsmb-opening.json')

def qualify():
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    parent=runs.build()
    image=compose(parent)
    assert H(parent)==read('runs-gate')['candidate_SHA256'] and H(image)==CHILD
    assert check_mount(image)==read('wall-gate')['bootstrap']
    motion=motion_checks(parent,image)
    encounters=giant_checks(image)
    assert motion==9792 and encounters==540
    def trace(kind):
        row=read('guest-'+kind)
        assert row['candidate_SHA256']==(runs.CHILD if kind=='prior' else CHILD)
        assert row['name']==(GIANT if kind=='giant' else KAMIKAZE)
        assert row['checks']['readback']==6144 and row['checks']['cookie']==165
        return row['checks']['motion']
    before,after,standard=map(trace,('prior','costume','mario'))
    assert len(before)==len(after)==len(standard)==157
    for old,new,ref in zip(before,after,standard):
        assert all(old[k]==new[k] for k in (0,1,2,3,5,7,10,15))
        assert ref[1]==ref[2]==new[2]
        assert all(new[k]==ref[k] for k in (4,6,8))
        assert ref[5]+16==ref[6]
        assert abs(ref[7]-ref[8])<=1 and abs(ref[3]+24-ref[4])<=2
        if ref[0]<152:assert ref[7]==ref[8] and ref[3]+24==ref[4]
    giant=trace('giant')
    assert all(r[9] in (244,245) and r[10]==2 and r[14:]==[0,0] for r in giant)
    n=next(k for k,r in enumerate(giant) if r[13]==34)
    prev,hit=giant[n-1:n+1]
    assert prev[13]==0 and 0<prev[12]-prev[4]<=14
    assert prev[6]==hit[6]==192 and hit[3]+80<hit[12] and hit[2]==0
    for pose in ('standing','duck'):
        row=read('rygar-guestsmb-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-runs-'+pose)['trace'] and len(row['trace'])==147
    stage=read('guestsmb-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('guestsmb-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
               motion=motion,contact_dispatches=encounters,first_defeated_sample=hit[0],matched_P1_samples=len(before),
               scope='P2 Kamikaze uses Mario dry movement. Vertical match with Mario, up to two pixels horizontal drift running after reversal. P1 Kamikaze retains its distinct motion. Giant uses star contact on eligible actors, no block destruction or giant art. Shared shots. No hardware test.')
    (QA/'coop-guestsmb-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    proof=read('guestsmb-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==runs.CHILD and proof['motion']==9792
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (runs.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
