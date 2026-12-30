"""Pair-only Giant P2 enemy and pickup bounds. Terrain probes stay separate."""
import coop_giant_probe as giant
import coop_star as star
import coop_costume_fire as costume
from coop_guest_marios import CHR, PAGES, H, at, assemble, QA, read, g


def source():
    s = star.source()
    a = s.index('positive:', s.index('contact:'))
    b = s.index('overlap:', a)
    s = s[:a] + """positive:
ldy $5dbc
cmp @width,y
bcs @skip
lda $5d9e
adc #$0f
sec
sbc $be,x
lowSkip:
bcc @skip
cmp @height,y
bcs @skip
""" + s[b:]
    # Share the actor-state load between the walker and nonwalker paths.
    s = s.replace('cpy #$06\nbeq @walker\nlda $1f,x','lda $1f,x\ncpy #$06\nbeq @walker')
    s = s.replace('walker:\nlda $1f,x\ncmp #$02','walker:\ncmp #$02')
    # Sign of speed XOR unsigned side comparison identifies approach.
    a = s.index('lda $47,x', s.index('movingShell:'))
    b = s.index('depart:', a)
    s = s[:a] + """lda $47,x
ror a
eor $47,x
bmi @approach
""" + s[b:]
    # For a 16px enemy, use ±29 horizontal pixels and upper reach
    # of 118px standing or 54px crouched relative to the P2 anchor.
    s = s.replace('.org ac0b', """width:
.hex 0d0d0d1e
height:
.hex 1e2e2e8646
.org ac0b""")
    return s


def contact(parent):
    assert H(parent) == giant.CHILD
    out = bytearray(parent)
    old = assemble(star.source(), 0xa880)
    new = assemble(source(), 0xa880)
    assert len(old) == len(new)
    assert new[0x34c:0x38b] == old[0x34c:0x38b] == bytes([234])*63
    p = at(43,0xa880)
    for k, (a,b) in enumerate(zip(old,new)):
        if a != b:
            assert parent[p+k] == a, hex(0xa880+k)
            out[p+k] = b
    return bytes(out)

# The guest's regular movement must finish before indexing the pose. Reuse
# $5dbc, refreshed anew for every movement and consumed before P2 draw.
# The dual-body gate and contact use the same P1 ownership check.
WORKER = """
jsr $c4b9
lda $6002
bne @done
lda $730a
cmp #$09
bne @done
lda $075f
bmi @done
lda $0f
cmp #$08
bne @done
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
gate:
lda $013c
bne @end
ldx $076b
cpx #$17
bne @normal
lda $5dbc
cmp #$03
bcs @end
normal:
jmp $a009
end:
rts
"""


def compose(parent):
    out = bytearray(contact(parent))
    packet = bytearray(b''.join(parent[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES[:3]))
    assert packet[0x7ad:0x7ef] == assemble(costume.CODE, 0xa7ad)
    src = 'cpx #$17\nbeq @giant\n' + costume.CODE.split('costume:')[1]
    src += 'giant:\nlda #$f4\nsta $5da8\n' + WORKER
    code = assemble(src, 0xa7ad)
    assert len(code)<=131, len(code)
    gate = assemble(src+'\njmp @gate', 0xa7ad)[-2:]
    assert packet[:3] == bytes.fromhex('4c00a8')
    packet[1:3] = gate
    packet[0x7ad:0x830] = code.ljust(131, b'\xea')
    for k,p in enumerate(PAGES[:3]):
        out[CHR+p*1024:CHR+(p+1)*1024] = packet[k*1024:(k+1)*1024]
    return bytes(out)

def boundaries(image):
    from itertools import product
    from coop_mario_kernel import MPU
    m = bytearray(65536)
    start = at(43,0xa000)
    m[0xa000:0xc000] = image[start:start+8192]
    cpu = MPU(memory=m)
    m[0x768],m[0x76b] = 35,23
    entry = star.addr('contact')
    count = 0
    for size,slot,item in product(range(5), range(6), (False,True)):
        radius = 29 if size >= 3 else 12
        high = (14,30,30,118,54)[size]
        m[0x10:0x16] = bytes(6)
        m[0x10+slot],m[0x17+slot] = 1,46 if item else 6
        m[0x1f+slot],m[0xa5+slot] = 128 if item else 0,1
        for dx,dy in product((-radius-1,-radius,0,radius,radius+1),
                             (-high-1,-high,0,15,16)):
            m[0x76+slot],m[0xbe+slot] = 104+dx,192+dy
            m[0x5d9d],m[0x5d9e],m[0x5dbc] = 104,192,size
            m[0x5da8],m[0x5dab],m[0x5daa] = 244,0,0
            cpu.pc,cpu.sp,cpu.p = entry,244,32
            cpu.stPushWord(0x7fff)
            for _ in range(512):
                if cpu.pc in (0x8000,0x9af5):
                    break
                cpu.step()
            hit = abs(dx)<=radius and -high<=dy<=15
            assert cpu.pc == (0x9af5 if hit and not item else 0x8000), (size,slot,item,dx,dy,hex(cpu.pc))
            assert m[0x5dab] == (slot+1 if hit and item else 0)
            assert m[0x5daa] == int(hit and item)
            count += 1
    return count


def movement(parent, image):
    from itertools import product
    from coop_full_selector import PARTNERS
    names = giant.guest.NAMES
    buses = g.FlightBus(parent),g.FlightBus(image)
    count = 0
    for key,pad,tier,kind in product((*names,*PARTNERS), (0,1,2,4,65,129,132,255), range(3), ('floor','water','air','mixed')):
        results = []
        for bus in buses:
            bus[0:256] = bytes(256)
            bus[0x200:0x800] = bytes(1536)
            bus[0x145] = 171
            bus[0x5d9c:0x5dbd] = bytes(33)
            bus[0x768] = PARTNERS.get(key,35)
            bus[0x76b] = names.index(key) if key in names else int(key=='GB PIT')
            bus[0x6002],bus[0x730a] = 0,0 if kind=='mixed' else 9
            bus[0x5daa],bus[0xdd],bus[0xdc],bus[15] = tier,pad,pad^255,8
            bus[0x5d9c:0x5da0] = [194,80,192,3 if kind=='air' else 0]
            if kind!='air':
                bus[0x3b0:0x3c0] = [84]*16
                bus[0x706] = int(kind=='water')
            carry,_ = g.tick(bus)
            state = bytearray(bus[0x5d9c:0x5dbd])
            if bus is buses[0] and key==giant.guest.GIANT and kind!='mixed':
                state[-1] = 4 if (pad&4 and not state[3]) else 3
            assert state[-1] <= 4, (key,state[-1])
            results.append((state,carry))
        assert results[0]==results[1], (key,pad,tier,kind,results)
        count += 1
    return count

def encounter(image):
    def track(text,marker):
        route = giant.guest.route('giant')(text,marker)
        route = route.replace('n<113','n<156').replace('n<217','n<276')
        route = route.replace('if update<=186 or update%4==0 then','if update<=365 then')
        return route.replace('r(0x75b)})','r(0x75b),r(0x5dbc)})').replace('#audio.frames<=900','#audio.frames<=1400')
    giant.guest.runs.mini.observe(image, giant.guest.GIANT, 'giantbox-contact', mirror=True,
                                transform=track, expected_pages=[170,174,178,182,190,202])

CHILD = 'b63941fe651a4f5da16dc56805cc8e15dbe85af54fdd20f18ac531994e96ea16'


def build():
    return compose(giant.build())


def qualify():
    import json
    from coop_contact_checks import check
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    parent = giant.build()
    image = compose(parent)
    assert H(parent) == read('dualgiant-gate')['candidate_SHA256'] and H(image) == CHILD
    assert check_mount(image) == read('wall-gate')['bootstrap']
    assert movement(parent,image) == 9792 and boundaries(image) == 1500
    assert giant.guest.giant_checks(image) == 540 and star.timers(image) == (16320,594)
    assert costume.transitions(image) == 1296 and costume.in_flight(image) == 504
    combat = check(image, contact_pc=star.addr('contact'), contact_only=True)
    assert combat == dict(contacts=576,melee=7920)
    # Current projectile banks are literal, including the newer Bass aiming.
    p = at(110,0xa000)
    assert parent[p:p+8192] == image[p:p+8192]
    def trace(tag):
        row = read('giantbox'+tag)
        assert row['candidate_SHA256']==CHILD and row['name']==giant.guest.GIANT
        q = row['checks']
        assert q['readback']==6144 and q['cookie']==165
        return q['motion']
    assert trace('') == read('dual-giant')['checks']['motion']
    full = trace('-contact')
    index = next(k for k,r in enumerate(full) if r[13]==34)
    prev,hit = full[index-1:index+1]
    assert prev[13]==0 and prev[12]-prev[4]>29
    assert hit[12]-hit[4]==29 and hit[12]-hit[3]>90 and hit[16]==3
    assert hit[9] in (244,245) and hit[10]==2
    mixed = trace('-mixed')
    assert any(r[13]==34 and r[10]==2 for r in mixed)
    for pose in ('standing','duck'):
        row=read('rygar-giantbox-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-dualgiant-'+pose)['trace']
    stage=read('giantbox-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('giantbox-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
                private_only=True,combat=combat,movement=9792,enemy_and_item_boundaries=1500,
                first_goomba=dict(update=hit[0],enemy_x=hit[12],lead_x=hit[3],partner_x=hit[4]),
                scope='Dual Giant P2 contact only. Crouch and pickups checked on CPU. Ordinary 1-1 Goomba in Mesen. Terrain, mixed lead art and giant demolition remain separate.')
    (QA/'coop-giantbox-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image = qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes()) == PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes()) == read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent == Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (giant.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
