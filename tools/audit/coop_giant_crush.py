"""P2 Giant head and side sweep using the shared partner bump service."""
import coop_giant_mixed as base
from coop_giant_mixed import assemble, CHR, PAGES, H, at, QA, read

# Relative to the P2 anchor, 16 pixels below the original Giant anchor.
# Test the top and leading edge and mirror the side for leftward movement.
SWEEP = """
sweep:
lda $5dba
ora $0781
bne @quit
lda $0753
beq @quit
lda $04ae
cmp #$28
bcc @begin
quit:
rts
begin:
ldy #$00
probe:
lda $a7ef,y
ldx $5dbc
cpx #$04
bne @probeRow
cmp #$80
bcc @probeRow
cmp #$d8
bcc @nextProbe
probeRow:
clc
adc $5d9e
cmp #$20
bcc @nextProbe
cmp #$f0
bcs @nextProbe
and #$f0
adc #$e0
sta $05
lda $a808,y
bit $5da2
bvc @probeOffset
eor #$ff
clc
adc #$10
probeOffset:
ora #$00
bmi @backward
clc
adc $5d9d
bcs @nextProbe
bcc @local
backward:
clc
adc $5d9d
bcc @nextProbe
local:
beq @nextProbe
sta $06
clc
adc $071f
php
lsr a
lsr a
lsr a
lsr a
ora $05
tax
plp
lda $071d
adc #$00
lsr a
bcc @even
lda $03d0,x
bcs @test
even:
lda $0300,x
test:
cmp #$51
bcc @nextProbe
cmp #$5f
bcc @claim
cmp #$c0
beq @claim
cmp #$c1
beq @claim
nextProbe:
iny
cpy #$19
bcc @probe
rts
claim:
stx $5dbb
sta $5dba
; Bump adds offset+1, then carries into the camera addition. Compensate
; for that second carry on probes behind or exactly at the P2 anchor.
lda $06
sec
sbc $5d9d
sec
sbc #$01
bpl @distance
sec
sbc #$01
distance:
sta $5da5
jsr $a821
bcc @clear
lda $5daa
pha
bne @powered
lda $5dba
cmp #$c0
bcs @powered
inc $5daa
powered:
lda #$c1
sta $016c
lda #$aa
sta $016d
lda $5dba
sta $016a
lda #$ee
jsr $015a
pla
sta $5daa
clear:
lda #$00
sta $5dba
rts
"""

# The seventh-page movement bridge retired the original A7EF..A82F
# dispatch. Keep the JMP at A7EC and the following worker intact.
EXTRA = """
.hex 98989898b8d8f8a8c8e808b8d8f8a8c8e808b8d8f8a8c8e808
.hex f0000f1f000000000000000f0f0f0f0f0f0f1f1f1f1f1f1f1f
lda #$c4
sta $016c
lda #$bd
sta $016d
lda #$88
jmp $015a
"""


def compose(parent):
    assert H(parent)==base.CHILD
    src=base.SOURCE.replace('bcc @stock\nlda $075f','bcc @stock\njsr @sweep\nlda $075f')+SWEEP
    # Extend the already verified RAM12 page without rebuilding other banks.
    code = assemble(src,0xb940)
    old = assemble(base.SOURCE,0xb940)
    p = CHR+212*1024+0x140
    assert len(code)<=704, len(code)
    assert parent[p:p+704]==old.ljust(704,b'\xff')
    trial=bytearray(parent)
    a=CHR+PAGES[1]*1024+0x3ef
    b=CHR+PAGES[2]*1024
    assert trial[a-3:a]==bytes.fromhex('4c40b9')
    assert trial[a:a+17]+trial[b:b+48]==assemble(base.box.WORKER,0xa7ec)[3:]
    extra=assemble(EXTRA,0xa7ef)
    assert len(extra)<=65
    trial[a:a+17]=extra[:17]
    trial[b:b+len(extra)-17]=extra[17:]
    trial[p:p+len(code)]=code
    from hashlib import sha256
    from pathlib import Path
    meta=CHR+212*1024
    tag=at(84,0xbeec)+4
    scene=Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    body=parent[CHR+214*1024:CHR+215*1024]
    def signature(image):
        return sha256(image[meta:meta+1024]+body[:512]+bytes([255])*128+body[640:]+scene).digest()[:8]
    assert parent[tag:tag+8]==signature(parent)
    trial[tag:tag+8]=signature(trial)
    return bytes(trial)

def dispatch(image, x=128, scroll=0, page=0, left=False, tile=0x51, y=192, tier=0, crouch=False, column=None, row=144, budget=0, busy=0, protected=False):
    from coop_mario_kernel import MPU
    bus=base.MixedBus(image)
    bus.map(1,12)
    bus[0x145]=12
    bus[0x768],bus[0x76b],bus[0x5dbc]=35,23,4 if crouch else 3
    bus[0x5daa],bus[0x5d9d],bus[0x5d9e],bus[0x5da2]=tier,x,y,int(left)*64
    bus[0x753],bus[0x71d],bus[0x71f],bus[0x4ae],bus[0x781]=1,page,scroll,budget,busy
    bus[0x200:0x300]=bytes((248,0,0,0))*64
    bus[0xb930]=0xef
    if protected:
        bus[0x27]=bus[0x28]=0x11
    if column is None:column=x+(-16 if left else 31)
    world=page*256+scroll+column
    ptr=0x300+208*((world>>8)&1)+(world//16)%16
    bus[ptr+row-32]=tile
    cpu=bus.cpu=MPU(memory=bus,pc=0xa000)
    cpu.sp=244
    cpu.stPushWord(0x7ffe)
    result=[]
    for _ in range(8000):
        if cpu.pc==0x7fff:break
        if cpu.pc==0x9ef5:
            result.append((cpu.a,bus[0x75]+256*bus[0x5c],bus[5],bus[9]+256*bus[10],bus[0x759],bus[0x75b]))
            cpu.pc=cpu.stPopWord()+1
            continue
        cpu.step()
    assert cpu.pc==0x7fff and cpu.sp==244 and bus.maps[1]==bus[0x145]==12,hex(cpu.pc)
    assert bus[0x5daa]==tier and bus[0x5dba]==0
    if result:
        assert result[0][:4]==(tile,world&0xfff0,row-32,ptr), (result,world,row,ptr)
    return result

def encounter(image, tag='giantcrush-contact'):
    def track(text,marker):
        text=text.replace('>=186','>=620').replace('#audio.frames<=700','#audio.frames<=1500')
        begin=text.index(' emu.setInput({right=(n>=50')
        end=text.index(' if n%10==0 then',begin)
        text=text[:begin]+"""
 local x=r(0x5d9d)+r(0x71f)+256*r(0x71d)
 local lead=r(0x75)+256*r(0x5c)
 emu.setInput({right=n>=35 and lead<212},0,0)
 emu.setInput({right=n>=30 and x<414,a=n>=80 and n<93},1,1)
"""+text[end:]
        text=text.replace(marker,marker+"""
   qm.motion=qm.motion or {}
   if update%10==0 or qm.newCell then
    table.insert(qm.motion,{update,r(0x75)+256*r(0x5c),r(0x5d9d)+r(0x71f)+256*r(0x71d),r(0x5d9e),r(0x5daa),r(0x75b),r(0x440),r(0x444),r(0x445),r(0x446),r(0x447),r(0x448),qm.newCell or -1,qm.restores or 0})
    qm.newCell=nil
   end
""")
        return text+"""
local saved
emu.addMemoryCallback(guarded(function(_,v)
 if qm.stage_Main_costs and qm.motion and #qm.stage_Main_costs>230 and #qm.stage_Main_costs<360 then
  table.insert(qm.motion,{#qm.stage_Main_costs,v,emu.getState()['cpu.pc'],r(0x5be),r(0x27),r(0x28),r(0x5b6),r(0x5b7),r(0x5b8),r(0x5b9),r(5),r(9),-2,r(10)})
 end
end),emu.callbackType.write,0x446)
emu.addMemoryCallback(guarded(function(_,v)
 if not qm.stage_Main_costs then return end
 local state={}
 for _,a in ipairs({0x75,0x5c,0xbd,0x8e,0x759,0x75b,0x717,0x0d,0x5daa}) do state[#state+1]=r(a) end
 if v~=0 then saved=state
 elseif saved then
  for i=1,#state do assert(state[i]==saved[i],'P1 or P2 context leaked '..i) end
  saved=nil
  qm.restores=(qm.restores or 0)+1
 end
end),emu.callbackType.write,0x5dba)
emu.addMemoryCallback(guarded(function()
 if r(0x5dba)~=0 then
  qm.newCell=r(0x75)+256*r(0x5c)
  table.insert(qm.motion,{#qm.stage_Main_costs,r(0x5dba),r(0x759),r(0x5be),r(0x27),r(0x28),r(0x5b6),r(0x5b7),r(0x5b8),r(0x5b9),r(5),r(9),-3,r(10)})
 end
end),emu.callbackType.exec,0x9ef5)
"""
    base.box.giant.guest.runs.mini.observe(image,base.box.giant.guest.GIANT,tag,mirror=False,
        transform=track,expected_pages=[18,170,174,178,182,190,202])

CHILD='4e8aa2f2006f047f6658a72db42c9bdd1d2b7526e10f1526c312dd28a6fe704b'


def sweep_cases(image):
    from itertools import product
    count=0
    for left,scroll,page,tier in product((False,True),range(0,256,15),(0,1),range(3)):
        hits=dispatch(image,left=left,scroll=scroll,page=page,tier=tier)
        assert len(hits)==1 and hits[0][4:]==(0,max(1,tier)),(left,scroll,page,tier,hits)
        count+=1
    for tile in range(256):
        hits=dispatch(image,tile=tile)
        assert len(hits)==int(0x51<=tile<=0x5e or tile in (0xc0,0xc1)),tile
        count+=1
    assert not dispatch(image,crouch=True,row=80)
    assert dispatch(image,row=80)
    assert not dispatch(image,budget=40)
    assert dispatch(image,budget=39)
    assert not dispatch(image,busy=1)
    assert not dispatch(image,protected=True)
    return count+6


def build():
    return compose(base.build())


def qualify():
    import json
    from coop_motion_checks import check_bump
    parent=base.build()
    image=compose(parent)
    assert H(parent)==read('mixedgiant-gate')['candidate_SHA256'] and H(image)==CHILD
    report=base.verify_pair(parent,image,'giantcrush','mixedgiant',mixed_parent=True)
    assert check_bump(image)==4096 and sweep_cases(image)==478
    row=read('giantcrush-contact')
    assert row['candidate_SHA256']==CHILD and row['name']==base.box.giant.guest.GIANT
    motion=row['checks']['motion']
    events=[r for r in motion if r[12]==-3]
    normal=[r for r in motion if r[12]>=-1]
    assert [r[1] for r in events]==[192,81,193,192,81,192,81]
    assert [r[10] for r in events]==[112,112,112,48,112,112,112]
    assert [r[11] for r in events]==[208,212,213,214,214,215,216]
    xs=[r[12] for r in normal if r[12]>=0]
    assert xs==[256,320,336,352,352,368,384]
    assert all(r[5]==0 for r in normal)
    assert normal[-1][4:]==[1,0,196,0,196,0,196,0,-1,7]
    report.update(sweep_cases=478,bump_cases=4096,world_x=xs,restores=7,
        scope='Controller-driven Mario and P2 Giant in 1-1. Mirrored probes tested on CPU. Terrain footprint unchanged. No hardware test.')
    (QA/'coop-giantcrush-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (base.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
