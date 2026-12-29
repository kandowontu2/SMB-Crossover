"""Bounded in-memory CPU checks for the private exhausted-lead prototype."""
from hashlib import sha256
from itertools import product

from py65.devices.mpu6502 import MPU

import coop_lead_spectator as S
from coop_pose_checks import Bus


def machine(image, a_bank=62, c_bank=147):
    m = Bus(image, a_bank, c_bank)
    c = MPU(memory=m)
    m.cpu = c
    m[0x767], m[0x5d9c] = 194, 194
    m[0x5d9d], m[0x5d9e] = 120, 192
    m[0x75f], m[0x766] = 0, 0
    m[0xf], m[0x753], m[0x754] = 6, 1, 0
    m[0x771], m[0x773] = 1, 3
    m[0x75], m[0x5c], m[0xbd], m[0xa4] = 40, 0, 240, 6
    m[0x3b0:0x3c0] = bytes([0x51])*16
    m[0x480:0x490] = bytes([0x51])*16
    m[0x200:0x300] = bytes([248])*256
    return c


def far(c, bank, pc):
    m = c.memory
    m[0x16a], m[0x16c], m[0x16d] = c.a, pc & 255, pc >> 8
    c.pc, c.sp, c.a = 0x15a, 255, bank | 128
    c.stPushWord(0x7fff)


def execute(c, stop=None, bound=10000):
    minimum, start = c.sp, c.processorCycles
    for _ in range(bound):
        if c.pc == 0x8000:
            assert c.sp == 255
            return dict(minimum_SP=minimum, cycles=c.processorCycles-start, returned=True)
        if stop and stop(c):
            return dict(minimum_SP=minimum, cycles=c.processorCycles-start, returned=False)
        assert c.memory[c.pc] != 0, ('unexpected BRK', hex(c.pc))
        c.step()
        minimum = min(minimum, c.sp)
    raise AssertionError(('bounded CPU', hex(c.pc), c.sp))


def debit_matrix(image):
    page = image[S.offset(78, 0xc000):S.offset(78, 0xc000)+8192]
    signature = bytes.fromhex('bd5f07f0073018de5f07100db95f07')
    assert page.count(signature) == 1
    entry = 0xc000 + page.index(signature)
    c = machine(image, 43, 206)
    m = c.memory
    cases = 0
    for victim, own, other, pad in product((0, 7), (*range(128), 255), (*range(128), 255), (0, 16)):
        m[0x75f+victim], m[0x766-victim], m[0xdc] = own, other, pad
        c.pc, c.sp, c.x, c.y = entry, 255, victim, 7-victim
        c.stPushWord(0x7fff)
        execute(c, bound=40)
        borrow = own == 0 and 0 < other < 128
        remaining = own-1 if 0 < own < 128 else 0 if borrow else 255
        continued = victim == 0 and remaining == 255 and pad & 16
        if continued:
            remaining, expected_a = 2, 2
        else:
            expected_a = 255 if remaining == 255 else 90
        assert (m[0x75f+victim], m[0x766-victim]) == (remaining, other-int(borrow))
        assert (c.a, c.x, c.y) == (expected_a, victim, 7-victim)
        cases += 1
    return cases


def gates(image):
    cases = 0
    for own, marker, y, x, scroll in product((0, 1, 2, 127, 255), (0, 1, 2, 3, 194),
                                           (0, 192, 223, 224, 255), (0, 112, 113, 118, 240), (0, 254)):
        c = machine(image)
        m = c.memory
        m[0x75f], m[0x767], m[0x5d9e], m[0x5d9d] = own, marker, y, x
        m[0x71d], m[0x71f] = 3, scroll
        m[0x6e1] = 41
        far(c, 1, 0xa021)  # Real GameRoutines -> real JumpEngine -> table6.
        result = execute(c, lambda q: q.memory.maps[1] == 129 and q.pc == 0xa26d)
        spectator = own == 255 and marker == 194 and y < 224
        if spectator:
            assert result['returned']
            step = min(5, max(0, x-112))
            assert m[0x71d]*256+m[0x71f] == 768+scroll+step
            assert m[0x75f] == 255 and m[0x6e1] == 0
            assert m[0xf] == 6 and m[0x775] == 0
            assert m[0x145] == m[0x5115] == 190 and m[0x7da1] == m[0x5116] == 147
        else:
            assert not result['returned']
            assert m[0x75f] == (0 if own == 255 and marker == 194 else own)
            assert m[0x71d]*256+m[0x71f] == 768+scroll
        cases += 1
    return cases


def ordinary_controls(before, after):
    """Compare both complete actual P2 SOURCE/renderer callers after packing."""
    cases, extra, minimum = 0, 0, 255
    for own, spare, dead, charged, owner, pad in product((0, 1, 2, 255), (0, 1, 2, 255),
                                                       (False, True), (0, 1), (0, 8, 33), (0, 1, 128)):
        rows, cycles = [], []
        # A P1 Start is tested separately; these controls must be literal in
        # the final caller, including dead-path X differences killed by it.
        for image in (before, after):
            c = machine(image)
            m = c.memory
            m[0x75f], m[0x766], m[0x768] = own, spare, owner
            m[0xdc], m[0xdd], m[0x5db9] = 0, pad, charged
            if dead:
                m[0x5d9e], m[0x5da8] = 224, 0
            # Keep SOURCE's alive, waiting, debit and restore paths in scope.
            far(c, 43, 0xa880)
            report = execute(c)
            cycles.append(report['cycles'])
            minimum = min(minimum, report['minimum_SP'])
            selected = (*range(0x100), *range(0x200, 0x800), *range(0x5c00, 0x8000))
            memory = bytes(m[i] for i in selected)
            rows.append((c.a, c.y, c.p, c.sp, memory, tuple(m.maps)))
        assert rows[0] == rows[1], (own, spare, dead, charged, owner, pad, 'actual caller state changed')
        extra = max(extra, cycles[1]-cycles[0])
        cases += 1
    return dict(cases=cases, minimum_SP=minimum, maximum_extra_cycles=extra,
                X_scope='Dead-path worker X is a transport temporary; unchanged actual caller continuation uses no X before its next initialization. Full RAM/A/Y/P/SP/maps compare.')


def spectator_and_rejoin(image):
    rows, minimum = [], 255
    for partner, p1_pad, scroll in product((0, 8, 33), (16, 17, 144), (0, 254)):
        c = machine(image)
        m = c.memory
        m[0x768], m[0x71f], m[0x71d] = partner, scroll, 3
        m[0x5da1], m[0x5db7], m[0xdd] = scroll, scroll, 1
        # P1's last life expires, with P2 still on its last active life.
        far(c, 43, 0xa880)
        execute(c)
        assert (m[0x75f], m[0x766], m[0xf]) == (255, 0, 6)
        origin = m[0x71d]*256 + m[0x71f] + m[0x5d9d]
        for tick in range(35):
            m[0x200:0x300] = bytes([248])*256
            far(c, 1, 0xa021)
            execute(c)
            far(c, 43, 0xa880)
            report = execute(c)
            minimum = min(minimum, report['minimum_SP'])
            assert (m[0x75f], m[0x766], m[0xf]) == (255, 0, 6)
            assert m[0x775] == 0 and m[0x771] == 1
            assert m[0x5d9e] < 224
        traveled = m[0x71d]*256+m[0x71f]+m[0x5d9d]-origin
        assert traveled > 20
        # Read Start only from controller1. Stop before P2 moves so that the
        # original lead reset's exact beside-P2 world placement is observable.
        m[0xdc], m[0xdd] = p1_pad, 0
        # Actual GameLoop runs pause before actor simulation. This call must
        # leave the physical Start available without setting the pause bit.
        m[0x777], m[0x778] = 0, 0
        far(c, 26, 0xb0f0)
        execute(c)
        assert (m[0x777], m[0x778], m[0xdc]) == (0, 0, p1_pad)
        p2_world = m[0x71d]*256+m[0x71f]+m[0x5d9d]
        expected_x = p2_world + (10 if m[0x5d9d] <= 230 else -10)
        far(c, 43, 0xa880)
        execute(c, lambda q: q.memory.maps[2] == 206 and q.pc == 0xca05)
        assert (m[0x75f], m[0x766], m[0xf]) == (2, 0, 8)
        assert m[0x75]+256*m[0x5c] == expected_x
        assert m[0xbd]+16 == m[0x5d9e] and m[0xa4] == m[0x759] == 1
        assert m[0x79b] == 12
        assert all(m[i] == 0 for i in (0x46, 0x8e, 0x1e, 0x74a, 0x715, 0x726, 0x75b))
        execute(c)
        # A held Start cannot repeatedly refill an active P1.
        far(c, 43, 0xa880)
        execute(c)
        assert (m[0x75f], m[0x766], m[0xf]) == (2, 0, 8)
        rows.append(dict(partner=partner, pad=p1_pad, initial_scroll=scroll, traveled=traveled))
    return dict(cases=len(rows), minimum_SP=minimum, rows=rows)


def hidden_lead(image):
    """Actual brother graphics and whole native draw reject the absent body."""
    count = 0
    for lead, high, y in product((0, 8), (2, 6, 255), (0, 128, 240)):
        c = machine(image)
        m = c.memory
        m[0x6002], m[0x75f], m[0xa4], m[0xbd] = lead, 255, high, y
        far(c, 1, 0xa021)
        execute(c)
        far(c, 1, 0xa2cd)  # Real PlayerGfxHandler can publish a pose again.
        execute(c)
        far(c, 4, 0xa000)  # Real complete native world/player OAM draw.
        execute(c, bound=40000)
        assert all(m[at] >= 240 for at in range(0x200, 0x300, 4)), (lead, high, y)
        far(c, 43, 0xa880)  # Actual co-op append still makes P2 visible.
        execute(c)
        assert any(m[at] < 240 for at in range(0x200, 0x300, 4)), (lead, high, y, 'missing partner')
        count += 1
    return count


def pause_controls(before, after):
    cpus = []
    for image in (before, after):
        c = MPU(memory=bytearray(65536))
        c.memory[0xa000:0xc000] = image[S.offset(26, 0xa000):S.offset(26, 0xa000)+8192]
        cpus.append(c)
    cases, different_a, different_c = 0, 0, 0
    modes = ((0, 0), (1, 0), (1, 2), (1, 3), (2, 0), (2, 3), (3, 0), (3, 1))
    for (mode, task), status, timer, pad, flags in product(modes, (0, 1, 128, 129),
                                                        (0, 1, 2, 43), range(256), (0x30, 0x31, 0x70, 0x71)):
        rows = []
        for c in cpus:
            m = c.memory
            m[0x771], m[0x773], m[0x777], m[0x778], m[0xdc] = mode, task, status, timer, pad
            m[0x75f], m[0x100] = 0, 93  # Last active life, ordinary pause still works.
            c.pc, c.sp, c.a, c.x, c.y, c.p = 0xb0f0, 255, 53, 21, 91, flags
            c.stPushWord(0x7fff)
            execute(c, bound=100)
            # Genuine outer FarCall's final LDA normalizes N/Z from A.
            public_p = (c.p & ~0x82) | (c.a & 128) | (2 if c.a == 0 else 0)
            rows.append((m[0x777], m[0x778], m[0x100], m[0xdc], c.x, c.y, c.a, public_p))
        assert rows[0][:6] == rows[1][:6], (mode, task, status, timer, pad, 'pause effect')
        assert rows[0][7] & ~0x83 == rows[1][7] & ~0x83, (mode, task, status, timer, pad, 'unexpected flag')
        if rows[0][6] != rows[1][6]:
            assert mode == 3 or status == 129 and timer == 0 and pad & 16
            different_a += 1
        if (rows[0][7] ^ rows[1][7]) & 1:
            assert mode in (2, 3)
            different_c += 1
        cases += 1
    return dict(cases=cases, persistent_pause_input_SFX_and_XY_exact=True,
                normal_return_A_differences=different_a, normal_return_C_differences=different_c,
                limit='Returned A/C are not equated: ordinary GameLoop/UI continuation still needs typed caller qualification. No effect differences within initialized mode/task/status domain.')


def native_loss_debit(image):
    count = 0
    for own, other, y in product((0, 1, 2, 255), (0, 1, 255), (224, 255)):
        c = machine(image)
        m = c.memory
        m[0x75f], m[0x766], m[0x5d9e] = own, other, y
        far(c, 1, 0xa021)
        # Execute the genuine A1 loss FarCall and exact A66 native prefix,
        # stopping immediately after its original DEC NumberofLives.
        execute(c, lambda q: q.memory.maps[1] == 194 and q.pc == 0xb6b1)
        assert m[0x75f] == (255 if own == 255 else (own-1) & 255)
        assert m[0x766] == other
        assert (m[0x775], m[0x725], m[0x102]) == (1, 0, 128)
        count += 1
    return count


def check(parent):
    before = bytes(parent)
    image = bytearray(before)
    installation = S.install(image)
    gate_cases = gates(image)
    matrix = debit_matrix(image)
    controls = ordinary_controls(before, image)
    playable = spectator_and_rejoin(image)
    hidden = hidden_lead(image)
    losses = native_loss_debit(image)
    from coop_rejoin import check_worker
    existing = check_worker(image)
    pause = pause_controls(before, image)
    # Exact compact inverse in memory; no source or ROM backup is emitted.
    for record in reversed(installation['journal']):
        at = record['offset']
        after = bytes.fromhex(record['after'])
        assert image[at:at+len(after)] == after
        image[at:at+len(after)] = bytes.fromhex(record['before'])
    assert image == before and bytes(parent) == before
    return dict(passed=True, parent_SHA256=sha256(before).hexdigest(),
                candidate_SHA256=installation['candidate_SHA256'],
                GameRoutines_table6_cases=gate_cases, debit_cases=matrix,
                existing_rejoin_controls=existing, actual_SOURCE_controls=controls,
                spectator_Start_routes=playable, exact_inverse=True,
                native_brother_hide_and_P2_append_cases=hidden,
                native_loss_debit_cases=losses,
                pause_controls=pause,
                new_RAM_bytes=0, source_only=True, native_qualification=False,
                limitations=installation['limitations'])
