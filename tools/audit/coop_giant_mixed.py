"""Mixed-lead P2 Giant rendering on the private 128 KiB mapper."""
from hashlib import sha256
from pathlib import Path
import coop_giant_contact as box
import coop_expansion as expansion
from coop_guest_marios import CHR, PAGES, H, at, assemble, QA, read

# At reset copy one more CHR page into bank 12. X remains the page index,
# $06 goes from 0 to FF for the compare pass, and BIT preserves the byte.
# Leave the native PPU dummy read and both complete passes intact.
def loader():
    import coop_ram_mount as mount
    src = mount.body_source('C')
    src = src.replace(' sta $05',' tax').replace(' lda #3\n sta $5130\n ldx $05',
        ' cpx #6\n lda #3\n bcc High\n lda #0\nHigh:\n sta $5130')
    src = src.replace(' lda #0\n sta $2006\n lda $2007\n ldy #0',
                      ' ldy #0\n sty $2006\n lda $2007')
    src = src.replace(' ldx $06\n bne Compare',' bit $06\n bmi Compare')
    src = src.replace(' inc $05\n lda $05\n cmp #6',' inx\n cpx #7')
    src = src.replace(' inc $06',' dec $06').rstrip()+',212\n'
    binary = mount.assemble(src,{'BODY':(0xaa9a,256)})['images']['BODY']
    return binary


def mount(parent):
    assert H(parent) == box.CHILD
    old = expansion.bootstrap()[2]
    new = loader()
    p = at(125,0xaa9a)
    assert parent[p:p+len(old)] == old and len(new)<=len(old)
    return parent[:p]+new.ljust(len(old),b'\xea')+parent[p+len(old):]

# B800..B81F belongs to the menu. B8A0 contains the 13 original pose
# records copied past that live buffer. Private draw scratch B930..B93F.
SOURCE = """
move:
jsr $c4b9
lda $0f
cmp #$08
bne @done
lda $075f
bmi @mixed
lda $6002
bne @mixed
lda $730a
cmp #$09
beq @size
mixed:
; A character already using window 6 keeps it. Window 7 is the
; established partner window. Do not change the lead's tile mapping.
lda $013c
beq @check
lda $b93f
cmp #$a5
beq @size
bne @done
check:
lda #$00
sta $b93f
ldx #$00
ldy #$00
scan:
lda $0200,x
cmp #$f0
bcc @live
cpx #$10
bcc @next
iny
bne @next
live:
lda $0201,x
and #$c1
cmp #$81
beq @done
next:
inx
inx
inx
inx
bne @scan
cpy #$08
bcc @done
tya
lsr a
lsr a
lsr a
tay
lda @masks,y
sta $b930
lda #$a5
sta $b93f
size:
ldy #$03
lda $5d9f
bne @save
lda $dd
and #$04
beq @save
iny
save:
sty $5dbc
done:
clc
rts
masks:
.hex 0001112555ad77ef
gate:
lda $013c
bne @end
ldx $076b
cpx #$17
bne @stock
lda $5dbc
cmp #$03
bcc @stock
lda $075f
bmi @draw
lda $6002
bne @draw
lda $730a
cmp #$09
beq @end
bne @draw
stock:
jmp $a009
end:
rts
draw:
lda $5d9f
bmi @jump
bne @fall
lda $dd
and #$07
beq @idle
cmp #$04
bcs @duck
lda $5da3
lsr a
lsr a
and #$03
tax
lda @walk,x
bne @pose
fall:
lda #$0a
bne @pose
jump:
lda #$32
bne @pose
duck:
lda #$6e
bne @pose
idle:
lda #$00
pose:
tay
lda $b8a0,y
sta $014d
lda $b8a1,y
sta $014e
lda #$80
sta $73e6
sta $73e7
lda #$01
sta $73ee
inc $0146
sty $04
lda $5da2
and #$40
ora #$01
sta $05
lda #$00
sta $06
ldx #$00
column:
lda @offset,x
bit $5da2
bvc @right
eor #$ff
clc
adc #$09
right:
; BIT takes N from the facing byte, so restore the signed offset flags.
ora #$00
clc
bmi @negative
adc $5d9d
bcs @hide
bcc @show
negative:
adc $5d9d
bcc @hide
show:
sec
bcs @saveCol
hide:
clc
saveCol:
ror $06
sta $b931,x
inx
cpx #$08
bne @column
lda $5d9e
sec
sbc #$70
sta $07
lda #$00
sbc #$00
sta $08
lda $b930
inc $b939
ldy $b939
sty $09
ldy #$81
sty $0a
ldx #$10
sta $0b
lda $09
and #$07
tay
beq @row
phase:
asl $0b
bcc @rotated
inc $0b
rotated:
dey
bne @phase
row:
asl $0b
bcc @clip
inc $0b
clip:
lda $08
bne @advance
lda $07
cmp #$f0
bcs @advance
ldy $04
lda $b8a2,y
and $06
and $0b
beq @advance
sta $09
ldy #$00
bitloop:
lsr $09
bcc @nextCell
vacant:
lda $0200,x
cmp #$f0
bcs @write
inx
inx
inx
inx
bne @vacant
rts
write:
lda $07
sta $0200,x
tya
asl a
ora $0a
sta $0201,x
lda $05
sta $0202,x
lda $b931,y
sta $0203,x
inx
inx
inx
inx
beq @finish
nextCell:
iny
lda $09
bne @bitloop
advance:
inc $04
lda $07
clc
adc #$10
sta $07
bcc @nextRow
inc $08
nextRow:
lda $0a
clc
adc #$10
sta $0a
bcc @row
finish:
rts
walk:
.hex 0a141e0a
offset:
.hex e8f0f80008101820
"""


def compose(parent):
    trial = bytearray(mount(parent))
    meta = CHR+212*1024
    assert trial[meta+146:meta+1024] == bytes([255])*878
    trial[meta+160:meta+290] = parent[meta+16:meta+146]
    src = SOURCE
    code = assemble(src,0xb940)
    assert len(code) <= 0x2c0
    trial[meta+0x140:meta+0x140+len(code)] = code
    gate = assemble(src+'\njmp @gate',0xb940)[-2:]
    tag = 16+84*8192+0x1eec+4
    scene = Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    body = trial[CHR+214*1024:CHR+215*1024]
    def signature(d):
        return sha256(d[meta:meta+1024]+body[:512]+bytes([255])*128+body[640:]+scene).digest()[:8]
    assert parent[tag:tag+8] == signature(parent)
    trial[tag:tag+8] = signature(trial)
    entry = CHR+PAGES[0]*1024
    assert trial[entry:entry+3] == bytes.fromhex('4c19a8')
    trial[entry+1:entry+3] = gate
    bridge = CHR+PAGES[2]*1024
    old = assemble(box.WORKER, 0xa830-68)
    p = CHR+PAGES[1]*1024+0x3ec
    assert trial[p:p+20]+trial[bridge:bridge+48] == old
    trial[p:p+3] = assemble('jmp $b940',0xa7ec)
    return bytes(trial)


def observe(image, name='MARIO', tag='mixedgiant'):
    def track(text, marker):
        text = text.replace("qm.readback=6144", """
 for j=32,1023 do
  local expected=emu.read(212*1024+j,emu.memType.nesChrRom)
  assert(r(0xb800+j)==expected,'Giant body byte '..j)
 end
 qm.readback=6144""")
        return text.replace(marker, marker+"""
   qm.motion=qm.motion or {}
   local top,lower,lead=0,0,0
   for j=0x210,0x2fc,4 do
    if r(j)<240 then
     local slot=r(j+1)&193
     if slot==129 then top=top+1 elseif slot==193 then lower=lower+1
     else lead=lead+1 end
    end
   end
   table.insert(qm.motion,{update,lead,top,lower,r(0x14d),r(0x14e),r(0x5dbc),r(0x5d9e),r(0xdd)})
""")
    same = name == box.giant.guest.GIANT
    box.giant.guest.runs.mini.observe(image,box.giant.guest.GIANT,tag,mirror=same,
                                    lead=None if same or name=='MARIO' else name,
                                    transform=track,expected_pages=[18,170,174,178,182,190,202])

def check_draw(image):
    from coop_mario_kernel import MPU
    from itertools import product
    m = bytearray(65536)
    cpu = MPU(memory=m)
    m[0xa000:0xbc00] = b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in (*PAGES,212))
    m[0xc4b9] = 0x60  # Position is supplied after movement.
    m[0x76b],m[0x768],m[0x6002],m[15] = 23,35,19,8
    m[0xb800:0xb820] = bytes(range(32))
    count = peak = 0

    def run(pc):
        cpu.pc,cpu.sp,cpu.p = pc,244,32
        cpu.stPushWord(0x7fff)
        for _ in range(7000):
            if cpu.pc == 0x8000:
                assert cpu.sp == 244
                return
            cpu.step()
        raise AssertionError(hex(cpu.pc))

    for phase,free,left,(x,y),(pad,vy,pose) in product(
            range(8), (8,16,24,32,40,48,56,60), (0,1),
            ((0,192),(105,192),(240,95)),
            ((0,0,0),(4,0,11),(1,0,None),(4,254,5),(2,3,1))):
        if pose is None:
            pose = (1,2,3,1)[phase//2]
        m[0x5d9d:0x5da0]=bytes((x,y,vy))
        m[0x5da2],m[0x5da3],m[0xdd] = 64*left,phase*2,pad
        m[0xb939] = (phase-1)&255
        m[0x200:0x300] = bytes((129,3,2,30))*64
        holes = sorted((k*17)%60+4 for k in range(free))
        for slot in holes:
            m[0x200+4*slot]=248
        expected = bytearray(m[0x200:0x300])
        start = cpu.processorCycles
        run(0xb940)
        assert m[0x5dbc] == (4 if pose==11 else 3)
        run(0xa000)
        peak = max(peak,cpu.processorCycles-start)
        # The first two records overlap the parked selector, so use
        # the original physical metadata as the independent reference.
        record = CHR+212*1024+16+10*pose
        assert m[0x14d:0x14f] == image[record:record+2]
        assert m[0x73e6:0x73e8] == bytes((128,128))
        mask = (0,1,17,37,85,173,119,239)[free//8]
        pieces = 0
        for row in range(8):
            shift = (phase+row+1)%8
            visible = ((mask<<shift)|(mask>>(8-shift))) & image[record+2+row]
            for col in range(8):
                sx = x+(32-8*col if left else 8*col-24)
                sy = y-112+16*row
                if visible & (1<<col) and 0<=sx<256 and 0<=sy<240:
                    off = 4*holes[pieces]
                    expected[off:off+4] = bytes((sy,129+16*row+2*col,1+64*left,sx))
                    pieces += 1
        assert m[0x200:0x300] == expected,(phase,free,left,x,y,pad,vy,m[0xb930:0xb93a].hex(),
            [(k,m[512+k],v) for k,v in enumerate(expected) if m[512+k]!=v][:12])
        assert m[0xb800:0xb820] == bytes(range(32))
        count += 1
    for slot in range(64):
        m[0x200:0x300] = bytes((248,0,0,0))*64
        index = 0x200+4*slot
        m[index:index+4] = bytes((100,129,1,96))
        m[0x14d],m[0x73e6],m[0x5dbc] = 244,131,0
        run(0xb940)
        run(0xa000)
        assert m[0x5dbc]==0 and m[0x14d]==244 and m[0x73e6]==131
        assert m[index:index+4] == bytes((100,129,1,96))
    return count,peak

CHILD = '5d9532c918ef8a108caf00c54c308c5a90fd1b6c8f81a2eb93ea6c316898162a'
LEADS = (('MARIO',''),('LEONARDO','-leo'),('RYGAR','-rygar'),
         ('MEGA GIANT MARIO','-double'),('QUICK MAN','-quick'))


def native(parent):
    j=compose(parent)
    assert H(j)==CHILD
    for lead,suffix in LEADS:
        observe(j,lead,'mixedgiant'+suffix)
    box.giant.guest.runs.mini.aim.rapid.base.rygar(j,'mixedgiant')
    w=box.giant.guest.walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:j,prefix='mixedgiant')
    w.wall.partners(builder=lambda:j,digest=H(j),receipt='coop-mixedgiant-opening.json')

class MixedBus(box.g.FlightBus):
    """Keep the private per-draw scratch across genuine FarCall remaps."""
    def __init__(self, image):
        self.extra = bytearray(image[CHR+212*1024:CHR+213*1024])
        super().__init__(image)

    def map(self, index, tag):
        super().map(index, tag)
        if tag==12:
            list.__setitem__(self,slice(0xb800,0xbc00),self.extra)

    def __setitem__(self, address, value):
        if isinstance(address,int) and 0xb930<=address<0xb940 and self.maps[1]==12:
            self.extra[address-0xb800] = value
            return list.__setitem__(self,address,value)
        return super().__setitem__(address,value)


def movement(parent, image, *, mixed_parent=False):
    from itertools import product
    from coop_full_selector import PARTNERS
    names = box.giant.guest.NAMES
    old, new = (MixedBus if mixed_parent else box.g.FlightBus)(parent),MixedBus(image)
    count = 0
    for key,pad,tier,kind in product((*names,*PARTNERS), (0,1,2,4,65,129,132,255), range(3), ('floor','water','air','pair')):
        results = []
        for bus in (old,new):
            bus[0:256] = bytes(256)
            bus[0x200:0x800] = bytes(1536)
            bus[0x200:0x300] = bytes((248,0,0,0))*64
            bus[0x145] = 171
            bus[0x5d9c:0x5dbd] = bytes(33)
            bus[0x768] = PARTNERS.get(key,35)
            bus[0x76b] = names.index(key) if key in names else int(key=='GB PIT')
            bus[0x6002],bus[0x730a] = 0,9 if kind=='pair' else 0
            bus[0x5daa],bus[0xdd],bus[0xdc],bus[15] = tier,pad,pad^255,8
            bus[0x5d9c:0x5da0] = [194,80,192,3 if kind=='air' else 0]
            if kind!='air':
                bus[0x3b0:0x3c0] = [84]*16
                bus[0x706] = int(kind=='water')
            carry,_ = box.g.tick(bus)
            state = bytearray(bus[0x5d9c:0x5dbd])
            if not mixed_parent and bus is old and key==box.giant.guest.GIANT and kind!='pair':
                state[-1] = 4 if (pad&4 and not state[3]) else 3
            results.append((state,carry))
        assert results[0]==results[1], (key,pad,tier,kind,results)
        count += 1
    return count

def build():
    return compose(box.build())


def qualify():
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    import json
    parent = box.build()
    image = compose(parent)
    assert H(parent)==read('giantbox-gate')['candidate_SHA256'] and H(image)==CHILD
    report=verify_pair(parent,image,'mixedgiant','giantbox',mixed_parent=False)
    report['scope']='Mixed P2 Giant poses and reach. CPU verifies 7 KiB, Mesen compares 6144 plus 992 bytes outside the parked selector. No hardware or scanline test. Uses small fallback when slot 6 is busy or fewer than 8 OAM slots remain. No terrain demolition.'
    (QA/'coop-mixedgiant-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def verify_pair(parent,image,prefix,previous,*,mixed_parent):
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    digest=H(image)
    bootstrap=check_mount(image,extra_page=212)
    cases,peak = check_draw(image)
    assert cases==1920 and movement(parent,image,mixed_parent=mixed_parent)==9792
    assert box.boundaries(image)==1500
    pairs = {}
    for lead, suffix in LEADS:
        row = read(prefix+suffix)
        assert row['candidate_SHA256']==digest and row['name']==box.giant.guest.GIANT
        q = row['checks']
        assert q['cookie']==165 and q['readback']==6144
        motion=q['motion']
        assert len(motion)==q['bodyChecks']>=70
        assert all(r[2] and r[3] and r[6] in (3,4) for r in motion)
        assert {(r[4],r[5]) for r in motion}=={(168,170),(172,174),(176,178),(180,182),(188,190)}
        pairs[lead] = dict(redraws=len(motion),top_min=min(r[2] for r in motion),
                           lower_min=min(r[3] for r in motion))
    for pose in ('standing','duck'):
        row=read('rygar-'+prefix+'-'+pose)
        assert row['passed'] and row['candidate_SHA256']==digest
        assert row['trace']==read('rygar-'+previous+'-'+pose)['trace']
    stage=read(prefix+'-stage')
    assert stage['passed'] and stage['candidate_SHA256']==digest
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read(prefix+'-opening')
    assert opening['candidate_SHA256']==digest and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    return dict(candidate_SHA256=digest,parent_SHA256=H(parent),mapper_SHA256=PIN,
                private_only=True,bootstrap=bootstrap,packet_bytes=7168,
                pairs=pairs,draw_cases=cases,peak_cycles=peak,occupied_window_cases=64,
                movement=9792,enemy_item_boundaries=1500)


def install():
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image = qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes()) == PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes()) == read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent == Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (box.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
