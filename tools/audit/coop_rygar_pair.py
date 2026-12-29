"""P2 Rygar motion and disc check with a turtle lead."""
import json
from unittest.mock import patch
import coop_survivor_warp as warp
from coop_expanded_gate import QA
from coop_survivor_pipe import H,at,assemble

def route(text):
    a=text.index(" assert(r(0x7309)==0,'P1 input during P2 selection')")
    b=text.index(' qm.pair_selection=',a)
    text=text[:a]+"""
 local function edge(k)
  pairPad=k
  for j=1,4 do coroutine.yield() end
  pairPad=0
  for j=1,15 do coroutine.yield() end
 end
 for i=1,12 do
  local s=r(0x7309)
  if s==7 then break end
  edge(s>=8 and 8 or 1)
 end
 assert(r(0x7309)==7 and r(0x6002)==7,'P2 Rygar '..r(0x7309))
"""+text[b:]
    text=text.replace('start=p==16,select=p==32','start=p==16,select=p==32,right=p==1,up=p==8')
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    return text[:a]+"""
 emu.setInput({b=n>=35 and n<39 or n>=75 and n<80},0,0)
 emu.setInput({b=n>=35 and n<39 or n>=115 and n<119 or n>=144 and n<149,right=n>=45 and n<80,left=n>=98 and n<=124,a=n>=135 and n<145},1,1)
 if n>=28 and n<=180 and (n%3==0 or n==35) and qm.last~=n then
  qm.last=n
  local o={}
  for i=0x210,0x2fc,4 do
   if r(i)<224 and r(i)>32 then table.insert(o,{r(i),r(i+1),r(i+2),r(i+3)}) end
  end
  local p={}
  for i=0x3f10,0x3f1f do table.insert(p,emu.read(i,emu.memType.nesPpuDebug)) end
  qm.test=qm.test or {}
  table.insert(qm.test,{n,r(0x6002),r(0x768),r(0x5d9d),r(0x5d9e),r(0x5dad),r(0x5daf),r(0x5db1),r(0x14e),p,o})
 end
"""+text[b:]

def native(builder=warp.build,lead='LEONARDO',label='before'):
    import coop_private_probe as probe
    import coop_natural as n
    import coop_body_coins
    from coop_fleet_gate import compact
    image=builder()
    original=probe.native.verify_game
    path=QA/('coop-rygar-'+label+'.json')
    def launch(parent,**kw):
        assert H(parent)==coop_body_coins.CHILD
        kw.update(names=(lead,),receipt_name=path.name)
        return original(image,**kw)
    def check(result):
        assert result['passed'] and result['candidate_SHA256']==H(image)
        trace=result['rows'][lead]['receipt']['qm']['test']
        print(trace[0],trace[6])
        compact(result)
        result['trace']=trace
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
    with patch.object(n,'route',route),patch.object(n,'check',check),patch.object(probe.native,'verify_game',launch):
        probe.run(natural=True,expansion=True,fleet='body')

def merge(parts):
    pool=sorted(set(parts))
    pool=[p for p in pool if not any(p!=q and p in q for q in pool)]
    while len(pool)>1:
        n,i,j=max((n,i,j) for i,a in enumerate(pool) for j,b in enumerate(pool) if i!=j
                  for n in [next((k for k in range(min(len(a),len(b)),0,-1) if a[-k:]==b[:k]),0)])
        if not n:break
        if j>i:pool[i]+=pool.pop(j)[n:]
        if j<i:
            pool[i]+=pool[j][n:]
            pool.pop(j)
    result=b''.join(pool)
    assert all(p in result for p in parts)
    return result

from functools import partial
import coop_body_compact as geometry
module=partial(geometry.compile_worker,shared_counts=True,merge_axes=merge)
def verify_layout():
    from coop_expanded_checks import assemble as original
    raw=original()[2]
    with patch.object(geometry,'compile_worker',module):
        return geometry.check(raw,all_partners=True)

START=0xa91f
DISC="""
lda $5dad
bne @active
; The common hit/terrain handler stops the lane. Recover the disc on
; the following tick, only for a live marked throw near its owner.
lda $5db3
bpl @ready
lda $5daf
sec
sbc $5d9d
clc
adc #$60
cmp #$c0
bcs @catch
lda #$8c
sta $5db3
bne @active
ready:
; One lane only. A fresh press launches from the current hand.
lda $dd
and #$40
beq @done
lda $5db6
bne @done
lda #$04
bit $5da2
bvc @start
lda #$fc
start:
sta $5dad
lda $5d9d
clc
adc #$04
sta $5daf
lda #$00
sta $5db5
lda #$80
sta $5db3
lda $0105
ora #$20
sta $0105
active:
lda #$40
sta $5db6
lda $5d9e
sec
sbc #$08
sta $5db1
lda $5db3
cmp #$8c
bcs @return
inc $5db3
bne @draw
return:
lda $5daf
sec
sbc $5d9d
bcc @right
cmp #$09
bcc @catch
lda #$fc
bne @set
right:
lda #$04
set:
sta $5dad
bne @draw
catch:
lda #$00
sta $5dad
sta $5db3
done:
rts
draw:
lda $013c
bne @done
; Anticipate the horizontal and camera step of the common hit routine.
lda $5daf
clc
adc $5dad
clc
adc $5db7
sec
sbc $071f
cmp #$04
bcc @done
cmp #$f4
bcs @done
sta $03
lda $5db1
sta $04
lda $5da3
and #$02
ora #$c1
sta $05
ldx #$fc
lda $03
sec
sbc #$04
ldy #$82
jsr @piece
lda $03
clc
adc #$04
ldy #$42
jsr @piece
; Place one chain link twelve pixels behind the disc center.
lda #$c5
sta $05
lda $04
sec
sbc #$06
sta $04
lda $03
sec
sbc $5d9d
bcc @left
cmp #$14
bcc @done
lda $03
sec
sbc #$0c
ldy #$82
bne @piece
left:
cmp #$f5
bcs @done
lda $03
clc
adc #$0c
ldy #$c2
piece:
sta $06
scan:
cpx #$10
bcc @done
lda $0200,x
cmp #$f0
bcs @write
dex
dex
dex
dex
bne @scan
rts
write:
lda $04
sta $0200,x
lda $05
sta $0201,x
tya
sta $0202,x
lda $06
sta $0203,x
rts
"""

def build():
    from coop_pair_shots import SHOTS
    from coop_second_guest import DISC as old_disc
    from coop_expansion import call
    from coop_expanded_checks import assemble as original
    from coop_survivor_pipe import CHR,PAGES
    base=warp.build()
    out=bytearray(base)
    def edit(bank,pc,old,new):
        pos=at(bank,pc)
        assert out[pos:pos+len(old)]==old,(bank,hex(pc))
        assert len(new)<=len(old),(bank,hex(pc),len(new),len(old))
        out[pos:pos+len(old)]=new.ljust(len(old),b'\xea')
    raw=original()[2]
    packet=bytearray(b''.join(base[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES))
    assert packet[:2639]==warp.pipe.module(raw,all_partners=True)['blob']
    body=module(raw,all_partners=True)['blob']
    assert len(body)==START-0xa000
    code=assemble(DISC,START)
    assert len(code)<=304
    packet[:2639]=body+code.ljust(304,b'\xea')
    for i,p in enumerate(PAGES[:3]):
        pos=CHR+p*1024
        out[pos:pos+1024]=packet[i*1024:i*1024+1024]
    # Only the $A0 graphics bank uses Rygar's origin. Retain the ordinary
    # 24-pixel offset for every other selector and the native color policy.
    extra=assemble(call(12,START)+"""
.org ab9f
jsr $ac0b
lda #$18
cpy #$a0
bne @store
lda $5dad
beq @idle
ldx #$28
idle:
lda #$12
cpx #$24
bne @store
sbc #$01
store:
sta $04
rts
.org abba
lda #$81
ldx $0768
cpx #$89
bne @policy
lda #$02
policy:
sta $06
rts
""",0xab90)
    edit(120,0xab90,assemble(old_disc,0xab90),extra)
    edit(120,0xac43,bytes.fromhex('200bac a918 8504 d032'),assemble('jsr $ab9f\njmp $ac7e',0xac43))
    edit(120,0xac8e,bytes.fromhex('a9818506'),assemble('jsr $abba',0xac8e))
    # Keep the signed screen-edge rejection and original collision branches.
    # Carry survives LDA/STA. The two tile callers consume Z only.
    shots=SHOTS.replace('slot:\nlda $5db0,x','slot:\nlda $0768\ncmp #$89\nbeq @return\nlsr a\nlda $5db0,x')
    shots=shots.replace('sta $0203,y\nlda $0768\nlsr a\nbcc @ball','sta $0203,y\nbcc @ball')
    shots=shots.replace('lda $03d0,y\njmp @filter','lda $03d0,y\nbcs @filter')
    shots=shots.replace('bne @active\nrts\nactive:', 'beq @inactive').replace('sta $5db7\nrts','sta $5db7\ninactive:\nrts')
    shots=shots.replace('cmp #$c2\nbeq @solid\ncmp #$c3','and #$fe\ncmp #$c2')
    old,new=assemble(SHOTS,0xa880),assemble(shots,0xa880)
    assert new[744:]==old[744:]
    edit(110,0xa880,old[:744],new[:744])
    return bytes(out)

CHILD='3da46a3dc5a7848d00384d93cf2e7f01a12800b8be5cf57306a6ce0dd5fc2557'

def throws(image):
    from py65.devices.mpu6502 import MPU
    from itertools import product
    from coop_survivor_pipe import CHR,PAGES
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    count=0
    for face,kind,hold in product((-1,1),('enemy','brick','air'),(False,True)):
        m=bytearray(65536)
        cpu=MPU(memory=m)
        m[0x768]=137
        m[0x5d9d],m[0x5d9e],m[0x5da2]=128,192,64 if face<0 else 0
        target=132+32*face
        if kind=='brick':m[0x3a0+(target+4)//16]=0x51
        if kind=='enemy':
            m[0x10],m[0x17],m[0xa5],m[0x76],m[0xbe]=1,6,1,target,192
        # Count native damage ingress and remove the struck enemy.
        m[0x9a8f:0x9a94]=bytes.fromhex('e6 01 c6 10 60')
        def run(blob,entry):
            m[0xa000:0xa000+len(blob)]=blob
            cpu.pc,cpu.sp=entry,255
            cpu.stPushWord(0x7fff)
            for _ in range(1500):
                if cpu.pc==0x8000:
                    assert cpu.sp==255
                    return
                cpu.step()
            raise AssertionError(hex(cpu.pc))
        travel=[]
        for frame in range(40):
            m[0x200:0x300:4]=bytes([248])*64
            m[0xdd]=64 if hold or not frame else 0
            run(packet,START)
            run(image[at(110,0xa000):at(110,0xa000)+8192],0xa880)
            assert not m[0x5dac]
            travel.append((m[0x5daf]-132)*face)
        assert m[1]==int(kind=='enemy'),(kind,face,travel)
        assert max(travel)==48 if kind=='air' else 12<=max(travel)<48,(kind,travel)
        assert travel[-1]<=4 and not m[0x5dad] and not m[0x5db3],travel
        assert travel.count(8)==2,travel
        count+=1
    return count

def samples():
    from coop_expanded_gate import read
    prior=read('rygar-before')
    assert prior['candidate_SHA256']==warp.CHILD
    assert max(y for y,t,a,x in prior['trace'][0][10] if t>=199)==186
    assert any(t==88 for row in prior['trace'] for y,t,a,x in row[10])
    results={}
    for label,lead in [('leo','LEONARDO'),('mario','MARIO'),('double','RYGAR')]:
        result=read('rygar-'+label)
        assert result['candidate_SHA256']==CHILD and result['passed'] and lead in result['rows']
        trace=result['trace']
        assert all(row[2]==137 for row in trace)
        assert max(y for y,t,a,x in trace[0][10] if t>=199)==192
        assert trace[0][9][9:12]==[22,48,39]
        previous=0
        for lo,hi,d in [(35,70,4),(115,144,252),(144,181,252)]:
            flight=[row for row in trace if lo<=row[0]<hi and row[5]]
            assert flight[0][5]==d and flight[-1][5]==256-d
            assert any(row[5]==0 and flight[-1][0]<row[0]<hi for row in trace)
            assert any(t==197 for row in flight for y,t,a,x in row[10])
            for row in flight:
                assert row[7]==row[4]-8 and row[8]==220
                pieces=row[10]
                assert not any(t==88 for y,t,a,x in pieces)
                assert {207,209,211,213,215}<={t for y,t,a,x in pieces if a&3==2}
                halves=sorted((x,y) for y,t,a,x in pieces if t in (193,195))
                # Input polling can see the previous OAM during a lag frame.
                center=halves[0][0]+4
                assert halves==[(center-4,row[7]),(center+4,row[7])],row
                if center!=row[6]:
                    assert center==row[6]-(4 if row[5]==4 else -4) and row[4]==192,row
                    previous+=1
        results[lead]=dict(throws=3,previous_position_samples=previous,attack_samples=sum(bool(row[5]) for row in trace))
    return results

def qualify():
    from coop_expanded_gate import read
    from coop_expanded_checks import check_mount
    from coop_survivor_pipe import CHR,PAGES
    from coop_motion_checks import check_bump
    from coop_contact_checks import check
    from coop_edn8_pair import PIN
    leads=samples()
    image=build()
    assert H(image)==CHILD
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    renderer=verify_layout()
    assert H(packet[:START-0xa000])==renderer['compact_SHA256'] and renderer['cases']==23760
    assert image[CHR+130*1024:CHR+130*1024+96]==image[CHR+131*1024:CHR+131*1024+96]
    assert check_mount(image)==read('wall-gate')['bootstrap']
    assert warp.pipe.tile_tests(image)==1028 and check_bump(image)==4096
    assert warp.simulate(image)==(66564,5120)
    combat=check(image)
    assert throws(image)==12
    opening=read('rygar-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    stage=read('rygar-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    proof=dict(candidate_SHA256=CHILD,parent_SHA256=warp.CHILD,private_only=True,
        mapper_SHA256=PIN,renderer_cases=renderer['cases'],combat=combat,throws=12,
        motion_tiles=1028,block_cases=4096,debits=66564,camera=5120,leads=leads,
        scope='Mesen P2 Rygar opening, moving and airborne throws. CPU contact tests stub native reward. Brothers 1-1 regression. No hardware test or P2 weapon upgrades.')
    (QA/'coop-rygar-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('rygar-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==warp.CHILD and proof['leads']==samples()
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (warp.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
