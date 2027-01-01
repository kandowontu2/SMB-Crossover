"""Vic partner weapon integration on the private 128 KiB image."""
import coop_ship_link as prev
from coop_ship_link import H, SIZE, at, compact, assemble
from coop_expansion import call
from coop_ship_clone import HOST
from coop_ship_fraction import QA, read

PARENT = prev.CHILD
START = 0xb5ad


def worker(gear=0):
    vic = """
jsr $a135
ldx #$fd
stash:
lda $6b68,x
pha
inx
bne @stash
""" + call(13,0xa1fe,False) + """
ldx #$02
pop:
pla
sta $6c65,x
dex
bpl @pop
jsr $a3b9
lda $013c
bne @nodraw
ldx $dddc
beq @nodraw
options:
jsr $a727
dex
bne @options
nodraw:
"""
    assert gear in (0,2,3,4,5,6)
    seed = f'lda #${gear:02x}\nsta $ddda\n' if gear else ''
    return prev.worker(START,vic,seed,reuse_map=True)


def compose(parent, gear=0):
    assert H(parent) == PARENT
    image = bytearray(parent)
    offset = at(75,0xa000)
    src = image[offset:offset+SIZE]
    # Leave public entries fixed. Shorten only interior long branches.
    for begin, tail, end, leaf in (
        (0xa000,0xa135,0xa15f,PREP),
        (0xa1fe,0xa3b9,0xa410,SHOTS),
        (0xa598,0xa727,0xa790,PAINT),
        (0xa790,0xa88e,0xa8dc,SPRITE),
    ):
        code, pc, links = compact(src,begin,end)
        for entry, dst in links.items():
            image[at(75,entry+1):at(75,entry+3)] = dst.to_bytes(2,'little')
        assert pc == tail
        helper = assemble(leaf,pc)
        assert len(helper)<=end-pc,(hex(pc),len(helper),end-pc)
        image[at(75,begin):at(75,end)] = code + helper.ljust(end-pc,bytes([234]))
    entry = at(75,START)
    assert image[entry:entry+512]==prev.worker(START)
    work = worker(gear)
    assert len(work)<=prev.END-START
    image[entry:entry+len(work)] = work
    return bytes(image)


# The legacy two-slot dispatcher runs later. Match B to prevent a second
# attack and pass zero velocity to its collision/draw leaf for each actor.
PREP = """
lda $dd
and #$40
sta $5db6
lda $071f
sta $5db7
lda #$00
sta $5db4
sta $5dac
sta $5dad
sta $ddea
rts
; Option body halves share the body palette. $a8ab finds a spare slot.
sta $05
lda #$41
jsr $a8ab
lda $03
sec
jmp $a8d3
"""

SHOTS = """
lda $ddea
beq @quiet
lda #$20
ora $0105
sta $0105
quiet:
ldx #$0b
loop:
lda $dd80,x
beq @next
lda $dd40,x
sec
sbc #$04
sta $5dae
lda $dd00,x
clc
adc #$1c
sta $5db0
txa
pha
lda #$80
sta $5dac
ldx #$00
""" + call(110|128,0xa90a,False) + """
pla
tax
jsr $a727
next:
dex
cpx #$03
bcs @loop
lda #$00
sta $5dac
rts
"""


def observe(image, *, natural=False, gear=0):
    from unittest.mock import patch
    import coop_mini_walk as mini
    import coop_ship_clone as clone
    original = mini.observe
    evidence = {}
    def redirect(rom, name, key, transform, **kwargs):
        def target(text, marker):
            t = transform(text, marker)
            # Read the actual live actor pool instead of the retired lanes.
            t = t.replace('if r(0x6dac)~=0 and r(0x6dad)~=0 then',
                'if ship(0x1d83)~=0 or ship(0x1d86)~=0 then')
            t = t.replace('r(0x6dac),r(0x6dad)', 'ship(0x1d83),ship(0x1d86)')
            t = t.replace('r(0x5dad)~=0 and r(0x5dac)~=0', 'ship(0x1d83)~=0 and ship(0x1d86)~=0')
            if gear:
                t=t.replace(' emu.setInput(pad,0,0)',' pad.b=n>=36 and n<39\n emu.setInput(pad,0,0)')
            t = t.replace(' local update=#qm.stage_Main_costs', """
 local update=#qm.stage_Main_costs
 if update>=35 then
  local drawn,active=0,0
  for i=3,11 do
   if ship(0x1d80+i)~=0 then
    active=active+1
    local kind=ship(0x1d80+i)
    local tile=({[6]=193,[7]=197,[8]=199,[10]=203,[36]=207})[kind]
    local x=ship(0x1d40+i)+(kind==36 and 8 or 0)
    local y=ship(0x1d00+i)+(kind<=7 and 39 or 32)
    for k=0x210,0x2fc,4 do
     if r(k)==y and r(k+1)==tile and r(k+3)==x then drawn=drawn+1;break end
    end
   end
  end
  qm.pool=qm.pool or {0,0,0,0,0,0,0,0,0,0,0,0,0}
  for k=0x210,0x2fc,4 do
   if r(k)<240 and (r(k+1)==211 or r(k+1)==215) then qm.pool[13]=qm.pool[13]+1 end
  end
  if r(0x13c)~=0 then qm.pool[5]=qm.pool[5]+active
  else qm.pool[6]=qm.pool[6]+active-drawn end
  if ship(0x1d86)==36 then qm.pool[7]=qm.pool[7]+1 end
  if ship(0x1d83)==7 then qm.pool[8]=qm.pool[8]+1 end
  if ship(0x1d84)~=0 then qm.pool[9]=qm.pool[9]+1 end
  qm.pool[10]=ship(0x1ddd)
  if r(0x6002)==18 then
   assert(r(0x5dd9)==0 and r(0x5ddb)==0 and r(0x5ddc)==0 and r(0x5ddd)==0,'Lead acquired P2 upgrade')
   if active>0 and (r(0x5d83)~=0 or r(0x5d86)~=0) then qm.pool[11]=qm.pool[11]+1 end
  end
  if ship(0x1dda)~=0 then qm.pool[12]=qm.pool[12]+1 end
  qm.pool[1]=qm.pool[1]+active
  qm.pool[2]=qm.pool[2]+drawn
  qm.pool[3]=math.max(qm.pool[3],active)
  if ship(0x1d89)~=0 then qm.pool[4]=qm.pool[4]+1 end
 end
""")
            return 'local function ship(o) return emu.read(13*8192+o,emu.memType.nesWorkRam) end\n'+t
        import coop_expansion_native as engine
        verify = engine.verify
        def stats(*a,**kw):
            rec=verify(*a,**kw)
            print('Projectile samples',rec['pool'],flush=True)
            evidence['pool']=rec['pool']
            evidence['script']=rec['script']
            evidence['emulator']=rec['emulator']
            evidence['candidate_SHA256']=H(rom)
            return rec
        with patch.object(engine,'verify',stats):
            return original(rom,name,key,transform=target,**kwargs)
    with patch.object(mini,'observe',redirect):
        if natural:
            clone.natural_test(image,image)
        else:
            prev.matching(image,0)
    if not natural and gear:
        print('Gear',gear,evidence,flush=True)
    return evidence


# Each Vic body page carries the same shot tiles at offsets $00..$19.
# Reuse the first slot allocated by the collision leaf. Reserve an extra
# layer only if a free OAM entry remains. Never claim slots 0..3.
PAINT = """
cpx #$03
bcc @position
lda $5dac
bne @alive
sta $dd80,x
rts
alive:
lda $013c
bne @done
cpy #$10
bcc @done
position:
lda $dd40,x
sta $03
lda $dd00,x
clc
adc #$20
sta $04
lda $dd80,x
cmp #$06
bcc @option
beq @single
cmp #$07
beq @laser
cmp #$0a
beq @missile
bcc @flat
lda $03
clc
adc #$08
sta $03
lda #$cf
bne @pair
missile:
lda #$cb
bne @pair
flat:
lda #$c7
bne @pair
laser:
lda #$c5
bne @raise
single:
lda #$c1
raise:
pha
lda $04
clc
adc #$07
sta $04
pla
pair:
jmp $a88e
option:
asl a
asl a
adc #$c3
jmp $a151
done:
rts
"""

SPRITE = """
sta $05
lda #$01
jsr @emit
lda $05
cmp #$c5
bne @layer
lda $03
adc #$07
sta $03
lda #$01
bne @find
layer:
inc $05
inc $05
lda #$03
find:
pha
ldy #$fc
seek:
lda $0200,y
cmp #$f0
bcs @found
dey
dey
dey
dey
cpy #$10
bcs @seek
pla
rts
found:
pla
emit:
sta $0202,y
lda $05
sta $0201,y
lda $03
sta $0203,y
lda $04
sta $0200,y
rts
.org a8d3
sbc #$08
sta $03
lda #$01
jmp $a8ab
"""


CHILD='d785fd419ffd2b3399396804cdf61e473692c1f50f91ad04531cbfa9c2f5fe57'


def openings(parent):
    import json
    image=compose(parent)
    assert H(image)==CHILD
    result=dict(candidate_SHA256=CHILD,private_only=True,
                fields='active, first tile in OAM, peak, missile, busy, missing on redraw, diagonal, laser, option shot, shield charges, joint shots, meter updates, option tiles',
                scope='Gear 2 through 6 start with a meter selection in a temporary fixture. Both press B. Only P2 owns a selection. Stock Mario route and unarmed two-Vic route have no fixture.',
                runs={})
    for g in (2,3,4,5,6,0):
        data=observe(compose(parent,g),gear=g)
        result['runs'][str(g)]=data
    result['runs']['mario']=observe(image,natural=True)
    (QA/'coop-vic-weapons-openings.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def scratch_tests(image):
    """Make the farcall dirty all three shared terrain coordinates."""
    from coop_ship_clone import run
    packet = image[at(75,START):at(75,prev.END)]
    start = packet.index(bytes.fromhex('a2fdbd686b48e8d0'))
    stop = packet.index(bytes.fromhex('20b9a3'),start)
    mem = bytearray(65536)
    mem[START:START+len(packet)] = packet
    mem[START+stop] = 0x60
    dirty = assemble("""
lda #$00
sta $6c65
sta $6c66
sta $6c67
ldx #$ff
rts
""",0x15a)
    mem[0x15a:0x15a+len(dirty)] = dirty
    for n in range(256):
        before = bytes([n,n^171,n^251])
        mem[0x6c65:0x6c68] = before
        run(mem, START+start, 90)
        assert mem[0x6c65:0x6c68] == before
    return 256


def build():
    image = compose(prev.build())
    assert H(image) == CHILD
    return image


def qualify(base):
    import json
    from coop_ship_clone import qualify as cpu, check_natural
    from coop_edn8_pair import PIN
    parent = prev.compose(base)
    image = compose(parent)
    assert H(image)==CHILD
    report = read('vic-weapons-openings')
    assert report['candidate_SHA256']==CHILD
    for gear in (2,3,4,5,6,0,'mario'):
        row = report['runs'][str(gear)]
        assert row['candidate_SHA256']==(CHILD if gear=='mario' else H(compose(parent,gear)))
        p = row['pool']
        assert p[0] and p[1] and p[0] == p[1]+p[4]+p[5]
        if gear!='mario':
            assert p[10] and p[5]==0
            assert bool(p[11]) == bool(gear)
            if gear:
                assert p[{2:3,3:6,4:7,5:8,6:9}[gear]] > 0
                if gear==5:
                    assert p[12]>0
    compare = cpu(base,linked=image)
    compare.pop('source_only')
    proof = dict(private_only=True, candidate_SHA256=CHILD,parent_SHA256=PARENT,mapper_SHA256=PIN,
                 paired_cpu=compare, alias_cases=prev.alias_checks(image), scratch_cases=scratch_tests(image),
                 first_block=check_natural(image), same_pairs={},
                 scope='Vic native shot slots, co-op contact and sprite entries. CPU map callback uses empty terrain. No pixel or hardware signoff.',
                 remaining=['P2 meter display','Enemy drops','Shield damage','Parodius projectiles','Block effects','Full stage'])
    for n in range(4):
        item = read('shipmotion-link'+str(n))
        assert item['candidate_SHA256'] == CHILD
        rows = item['checks']['motion']
        assert len(rows)==78 and all(r[1]==r[2] and r[5]-r[3]==16 and r[6]-r[4]==40 for r in rows)
        assert any(r[-1] or r[-2] for r in rows)
        if n:
            assert all(r[10:12]==r[12:14] for r in rows)
        proof['same_pairs'][item['name']]=len(rows)
    (QA/'coop-vic-fire-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_ship_fraction import build as base
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image = qualify(base())
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert H(TARGET.read_bytes()) in (PARENT,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET, H(image))
