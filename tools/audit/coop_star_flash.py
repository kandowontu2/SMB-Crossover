"""Private co-op star palette. Preserve P1, NPCs and all previously occupied OAM."""
from functools import partial
from unittest.mock import patch
import json
import coop_star as star
from coop_rygar_pair import geometry,module,START,H,QA,assemble,at
from coop_expansion import CHR,PAGES,call

compact=partial(module,direct_static=True)
DISPATCH=0xb0b1
FLASH="""
lda $5da8
cmp #$f1
bcc @normal
lda $013c
bne @normal
lda $0e
and #$03
beq @snapshot
normal:
jmp $b0b1
snapshot:
; Pack eight vacancy bits per stack byte, including the four reserved
; slots in the first group. The restore loop stops before those four.
ldx #$00
group:
lda #$01
sta $04
before:
lda $0200,x
cmp #$f0
rol $04
inx
inx
inx
inx
bcc @before
lda $04
pha
txa
bne @group
jsr $b0b1
ldx #$00
unpack:
pla
sta $04
after:
dex
dex
dex
dex
lsr $04
bcc @next
lda $0200,x
cmp #$f0
bcs @next
lda $0201,x
and #$c1
cmp #$c1
bne @next
lda $0202,x
eor #$03
sta $0202,x
next:
cpx #$10
beq @done
txa
and #$1f
beq @unpack
bne @after
done:
rts
"""

def parts(raw):
    old=module(raw,all_partners=True)['blob']
    new=compact(raw,all_partners=True)['blob']
    start=0xa000+len(new)
    code=assemble(FLASH,start)
    assert len(old)==START-0xa000
    assert start+len(code)<=START,(hex(start),len(code),START-start)
    return old,(new+code).ljust(len(old),b'\xea'),start

def compose(parent,raw):
    assert H(parent)==star.CHILD
    old,new,start=parts(raw)
    packet=bytearray(b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    assert packet[:len(old)]==old
    packet[:len(old)]=new
    image=bytearray(parent)
    for i,p in enumerate(PAGES[:3]):
        pos=CHR+p*1024
        image[pos:pos+1024]=packet[i*1024:i*1024+1024]
    pos=at(43,star.addr('alive'))
    before=assemble(call(12,DISPATCH),0)
    after=assemble(call(12,start),0)
    assert len(before)==len(after) and image[pos:pos+len(before)]==before
    image[pos:pos+len(after)]=after
    return bytes(image)

def raw_input():
    from coop_expanded_checks import assemble as original
    return original()[2]

def build():
    return compose(star.build(),raw_input())

def render(image,case,timer,frame=0x40,*,velocity=0,height=192,water=0,body_height=0):
    from coop_fleet_gate import FlightBus,MPU
    from coop_full_selector import PARTNERS,EXTENDED
    name,left,pad,free,retain=case
    m=FlightBus(image)
    cpu=m.cpu=MPU(memory=m)
    m[0x768]=PARTNERS.get(name,EXTENDED)
    m[0x76b]=geometry.registry(True).index(name) if name not in PARTNERS else int(name=='GB PIT')
    m[0x13c],m[0x774],m[0x5da8],m[0xe]=retain,1,timer,frame
    m[0x5d9d],m[0x5d9e],m[0x5da2],m[0x5da3]=112,192,left*64,8
    m[0xdd],m[0x5daa]=pad,1
    m[0x5d9f],m[0x5d9e],m[0x706]=velocity,height,water
    m[0x5dbc]=body_height
    m[0x6002]=0
    m[0x200:0x300]=bytes([80,199,225,112])*64
    for slot in [s for s in range(0x210,0x300,4) if (s//4)%5][:free]:
        m[slot]=248
    if free==60:
        for s in range(0x210,0x300,4):m[s]=248
    initial=bytes(m[0x200:0x300])
    cpu.pc,cpu.sp=ALIVE,244
    cpu.stPushWord(0x7fff)
    low=cpu.sp
    for _ in range(9000):
        if cpu.pc==0x8000:break
        cpu.step()
        low=min(low,cpu.sp)
    assert cpu.pc==0x8000 and cpu.sp==244 and m.maps==[254,171,206,255],(case,hex(cpu.pc),cpu.sp,m.maps)
    assert m[0x5da8]==timer
    return initial,bytes(m[0x200:0x300]),bytes(m[0x5d9c:0x5da8]+m[0x5da9:0x5dbd]+m[0x146:0x153]),low,cpu.processorCycles

ALIVE=star.addr('alive')

def cases(parent,image,*,animated=(),parent_flashes=False,changed_poses=None):
    from coop_full_selector import PARTNERS
    roster=sorted((*geometry.registry(True),*PARTNERS))
    assert len(set(roster))==len(roster)==102
    count=pieces=maxcost=0
    low=255
    for name in roster:
        visible=0
        for args in [(0,0,60,0),(1,1,24,0),(0,64,60,0),(1,0,2,0),(0,0,0,0),(0,0,60,1)]:
            case=(name,*args)
            initial,before,body,_,cost=render(parent,case,0 if animated or parent_flashes else 244)
            if name in animated:
                # New poses have their own independent geometry checks.
                _,normal,state,_,cost=render(image,case,0)
                if changed_poses and name in changed_poses and not args[3]:
                    # The new pose can publish a different sprite CHR page.
                    bank=len(body)-13+8
                    assert state[bank] in {p&255 for p in changed_poses[name]}
                    assert state[:bank]+state[bank+1:]==body[:bank]+body[bank+1:]
                    body=state
                else:
                    assert state==body
                    if not args[1]&3:assert normal==before
                before=normal
            expected=bytearray(before)
            for i in range(16,256,4):
                if initial[i]>=240 and before[i]<240 and before[i+1]&193==193 and not args[3]:
                    expected[i+2]^=3
                    visible+=1
            for timer,frame in [(0,64),(240,64),(244,65),(244,64),(255,64)]:
                _,actual,state,sp,cycles=render(image,case,timer,frame)
                assert state==body and actual==(expected if timer>240 and frame==64 else before),(case,timer,frame)
                count+=1
                low=min(low,sp)
                maxcost=max(maxcost,cycles-cost)
        assert visible,name
        pieces+=visible
    return dict(cases=count,pieces=pieces,low_sp=low,max_cost=maxcost)

def native(image,start,lead=False):
    import coop_natural as n
    import coop_rygar_pair as pair
    orig=n.route
    run=pair.native
    end=start+len(assemble(FLASH,start))-1
    def observe(text):
        return orig(text)+"""
local snapshot,attrs,flashes=nil,nil,0
emu.addMemoryCallback(guarded(function(a)
 if r(0x145)~=12 or r(0x5da8)<241 or r(0x13c)~=0 or r(14)%4~=0 then return end
 assert(not snapshot,'nested flash')
 snapshot={}
 for i=0x200,0x2fc,4 do snapshot[i]=r(i) end
end),emu.callbackType.exec,START_PC)
emu.addMemoryCallback(guarded(function(a)
 if not snapshot or r(0x145)~=12 then return end
 attrs={}
 for i=0x200,0x2fc,4 do attrs[i]=r(i+2) end
end),emu.callbackType.exec,POST_PC)
emu.addMemoryCallback(guarded(function(a)
 if not snapshot or r(0x145)~=12 then return end
 assert(attrs,'missing return')
 local changed,occupied=0,0
 for i=0x200,0x2fc,4 do
  local effect=i>=0x210 and snapshot[i]>=240 and r(i)<240 and (r(i+1)&193)==193
  assert((r(i+2)~attrs[i])==(effect and 3 or 0),'palette leakage '..i)
  if effect then changed=changed+1 end
  if snapshot[i]<240 then occupied=occupied+1 end
 end
 assert(changed>0,'no partner pieces')
 flashes=flashes+1
 qm.flash={flashes,(qm.flash and qm.flash[2] or 0)+changed,(qm.flash and qm.flash[3] or 0)+occupied}
 attrs=nil
 snapshot=nil
end),emu.callbackType.exec,END_PC)
""".replace('START_PC',str(start)).replace('POST_PC',str(start+assemble(FLASH,start).index(bytes.fromhex('20 b1 b0'))+3)).replace('END_PC',str(end))
    def test(builder,name,label):
        run(builder,name,'flash-p1' if lead else 'flash-p2')
        path=QA/('coop-rygar-flash-p1.json' if lead else 'coop-rygar-flash-p2.json')
        result=json.loads(path.read_text())
        print(result['rows'][name]['receipt']['qm'])
    with patch.object(n,'route',observe),patch.object(pair,'native',test),patch.object(star,'build',lambda:image):
        star.native(lead)

CHILD='9b58e45b3ef6b08c6978a8fd820513bbd0dd4d21ae8714f81c286205c9eaa674'

def validate():
    from coop_expanded_checks import check_mount
    from coop_expanded_gate import read
    from coop_edn8_pair import PIN
    parent=star.build()
    raw=raw_input()
    image=compose(parent,raw)
    assert H(image)==CHILD and H(parent)==read('star-gate')['candidate_SHA256']
    assert check_mount(image)==read('wall-gate')['bootstrap']
    with patch.object(geometry,'compile_worker',compact):
        renderer=geometry.check(raw,all_partners=True)
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    start=parts(raw)[2]
    assert renderer['cases']==23760 and H(packet[:start-0xa000])==renderer['compact_SHA256']
    results=cases(parent,image)
    assert results['cases']==3060 and results['low_sp']>=192
    native_tests={}
    for label,old in [('p1','star-p1'),('p2','star')]:
        proof=read('rygar-flash-'+label)
        assert proof['passed'] and proof['candidate_SHA256']==H(star.fixture(image))
        ref=read('rygar-'+old)
        assert ref['candidate_SHA256']==H(star.fixture(parent))
        assert proof['trace']==ref['trace']
        rec=proof['rows']['MARIO']['receipt']
        baseline=ref['rows']['MARIO']['receipt']
        flash=rec['qm'].get('flash',[0,0,0])
        if label=='p1':assert flash==[0,0,0]
        else:assert flash[0]==190 and flash[1]>500 and flash[2]>0
        assert rec['native_lag_NMI']<=baseline['native_lag_NMI']
        native_tests[label]=dict(pulses=flash[0],changed=flash[1],occupied=flash[2],
            frames=rec['physical_frames'],baseline=baseline['physical_frames'],lag=rec['native_lag_NMI'])
    proof=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
            assembled=results,renderer=renderer['cases'],start=hex(start),native=native_tests,
            fixture=H(star.fixture(image)))
    print(proof)
    return proof

def qualify():
    from coop_expanded_gate import read
    proof=validate()
    stage=read('flash-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('flash-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof.update(scope='102 partner renderer checks. Controller-only star fixture with Mario and Rygar. Unmodified stage transitions with brothers and three partner openings. No hardware test.')
    (QA/'coop-flash-gate.json').write_text(json.dumps(proof,indent=2)+'\n')

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('flash-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==star.CHILD and set(proof['native'])=={'p1','p2'}
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (star.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
