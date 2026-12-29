"""Private P2 Kamikaze B-button gate for the ordinary two-shot path."""
from itertools import product
import coop_guest_marios as base
from coop_guest_marios import g, at, assemble, CHR, PAGES, H

# Simulate an already-held B until P2 has a Fire Flower. The regular
# firing routine still samples the live button and advances existing shots.
CODE = base.CODE.replace('mario:\n', '''mario:
lda $5daa
cmp #$02
beq @armed
lda #$40
sta $5db6
armed:
''')


def compose(parent):
    assert H(parent) == base.CHILD
    p = CHR + PAGES[1]*1024 + base.START - 0xa400
    old = assemble(base.CODE, base.START)
    new = assemble(CODE, base.START)
    assert len(old) < len(new) <= 0xa800 - base.START
    assert parent[p:p+len(new)] == old.ljust(len(new), b'\xea')
    return parent[:p] + new + parent[p+len(new):]


def build():
    return compose(base.build())


def transitions(image):
    pos = at(110, 0xa000)
    count = 0
    for before, after, lead, water, direction in product(range(3), range(3), range(3), range(2), (0, 1, 2)):
        m = g.FlightBus(image)
        m[0x768], m[0x76b] = 35, base.NAMES.index(base.KAMIKAZE)
        m[0x75b], m[0x706] = lead, water
        held = False
        for frame in range(8):
            pad = direction | (0 if frame in (2, 6) else 64)
            tier = before if frame < 4 else after
            m[0xdd], m[0x5daa] = pad, tier
            m[0x5d9c:0x5da0] = [194, 112, 160, 0]
            m[0x5dac] = m[0x5dad] = 0
            g.tick(m)
            m[0xa000:0xc000] = image[pos:pos+8192]
            g.tick(m, 0xa880)
            fire = tier == 2 and bool(pad & 64) and not held
            assert bool(m[0x5dad]) == fire, (before, after, lead, water, direction, frame, fire)
            assert m[0x75b] == lead and m[0x5daa] == tier
            held = bool(pad & 64)
            count += 1
    return count

CHILD = 'e5cc9baeba3e59079666e3176a0a6169a5fc1bc9a17f3d47f441ffdd3b6daf4c'


def observe(image, tag):
    def track(text, marker):
        return base.route('costume')(text, marker).replace('r(0x75b)})', 'r(0x75b),r(0x5dac),r(0x5dad)})')
    base.runs.mini.observe(image, base.KAMIKAZE, 'costume-' + tag, mirror=True, transform=track)
    t = base.read('costume-' + tag)['checks']['motion']
    print(tag, [r for r in t if 151 <= r[0] <= 154], flush=True)


def qualify():
    import json
    from coop_expanded_checks import check_mount
    from coop_edn8_pair import PIN
    read = base.read
    image = build()
    assert H(image) == CHILD and read('guestsmb-gate')['candidate_SHA256'] == base.CHILD
    assert check_mount(image) == read('wall-gate')['bootstrap']
    assert transitions(image) == 1296 and base.giant_checks(image) == 540
    assert in_flight(image) == 504
    old, new = [read('costume-' + tag) for tag in ('before', 'after')]
    for row, digest in ((old, base.CHILD), (new, CHILD)):
        assert row['candidate_SHA256'] == digest and row['name'] == base.KAMIKAZE
        assert row['checks']['readback'] == 6144 and row['checks']['cookie'] == 165
    before, after = old['checks']['motion'], new['checks']['motion']
    assert len(before) == len(after) == 157
    assert any(r[0] == 152 and r[2] == 65 and r[14] == 0 and r[-1] == 4 for r in before)
    for a, b in zip(before, after):
        assert a[:16] == b[:16] and b[16:] == [0, 0], (a, b)
    for pose in ('standing', 'duck'):
        row = read('rygar-costume-' + pose)
        assert row['candidate_SHA256'] == CHILD and row['passed']
        assert row['trace'] == read('rygar-guestsmb-' + pose)['trace']
    stage = read('costume-stage')
    assert stage['candidate_SHA256'] == CHILD and stage['passed']
    for name in ('MARIO', 'LUIGI'):
        q = stage['rows'][name]['receipt']['qm']
        assert q['pole'] < q['finished'] and q['route'][-1][9] == 194
    opening = read('costume-opening')
    assert opening['candidate_SHA256'] == CHILD and set(opening['rows']) == {'QUICK MAN', 'VIC VIPER', 'DONKEY KONG'}
    proof = dict(candidate_SHA256=CHILD, parent_SHA256=base.CHILD, private_only=True,
                 mapper_SHA256=PIN, transition_ticks=1296, movement_samples=157, contact_cases=540,
                 scope='Kamikaze P2 fire tier gate. Mesen unpowered run and CPU tier changes. Shared shot trajectory unchanged.')
    (base.QA / 'coop-costume-gate.json').write_text(json.dumps(proof, indent=2) + '\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image = qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes()) == PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes()) == base.read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent == Path.cwd() / 'build' / 'coop-physics'
    assert H(TARGET.read_bytes()) in (base.CHILD, CHILD)
    if TARGET.read_bytes() != image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes() == image
    print(TARGET, H(image))


def in_flight(image):
    """Two live shots must finish after damage, without an unpowered refill."""
    pos = at(110, 0xa000)
    checks = 0
    for lead, direction in product(range(3), (1, 2)):
        m = g.FlightBus(image)
        m[0x768], m[0x76b] = 35, base.NAMES.index(base.KAMIKAZE)
        m[0x75b] = lead
        step = 4 if direction == 1 else -4
        m[0x5da2] = 0 if direction == 1 else 64
        origins = {}
        for frame in range(42):
            m[0xdd] = direction | (64 if frame % 2 == 0 else 0)
            tier = 2 if frame < 5 else 1
            m[0x5daa] = tier
            m[0x5d9c:0x5da0] = [194, 112, 160, 0]
            g.tick(m)
            m[0xa000:0xc000] = image[pos:pos+8192]
            g.tick(m, 0xa880)
            for slot, spawn in enumerate((2, 0)):
                if frame == spawn:
                    origins[slot] = m[0x5d9d] + 4
                x = origins.get(slot, 0) + step*(frame - spawn + 1)
                live = frame >= spawn and 0 <= x < 248
                expected = step % 256 if live else 0
                assert m[0x5dac+slot] == expected, (direction, frame, slot, m[0x5dac+slot], expected)
                if live:
                    assert m[0x5dae+slot] == x, (direction, frame, slot, x, m[0x5dae+slot])
                checks += 1
            assert m[0x75b] == lead and m[0x5daa] == tier
    return checks
