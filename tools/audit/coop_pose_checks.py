"""In-memory 6502 checks for the private co-op native-reader packing.

The real ROM FarCallCommon is copied to its native RAM address. Mapper
writes change the executed/read PRG windows; no call/return is intercepted.
This is source CPU evidence, not native interrupt or delivery qualification.
"""
from collections import Counter
from hashlib import sha256
from itertools import product

from py65.devices.mpu6502 import MPU


SMC = bytes.fromhex(
    '8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
OPERANDS = {0x162, 0x16a, 0x16c, 0x16d, 0x179}


class Bus(list):
    """MMC5 mode-3 ROM windows and tracked CPU RAM, without I/O stubs."""
    def __init__(self, image, a_bank, c_tag):
        super().__init__([0] * 65536)
        self.image = image
        self.maps = [254, a_bank | 128, c_tag, 255]
        self.cpu = None
        self.writes = []
        self.reads = []
        for index, tag in enumerate(self.maps):
            self.map(index, tag)
        list.__setitem__(self, slice(0x15a, 0x17b), SMC)
        list.__setitem__(self, 0x145, self.maps[1])
        list.__setitem__(self, 0x7da1, c_tag)

    def map(self, index, tag):
        assert tag & 128, ('unexpected RAM mapping', index, tag)
        start = 16 + (tag & 127) * 8192
        assert start + 8192 <= len(self.image)
        list.__setitem__(self, slice(0x8000 + index*8192,
                                    0xa000 + index*8192),
                         self.image[start:start+8192])
        self.maps[index] = tag
        list.__setitem__(self, 0x5114 + index, tag)

    def __getitem__(self, address):
        if isinstance(address, int) and address in (4, 6):
            self.reads.append((self.cpu.pc if self.cpu else None,
                               address, list.__getitem__(self, address)))
        return list.__getitem__(self, address)

    def __setitem__(self, address, value):
        if isinstance(address, slice):
            return list.__setitem__(self, address, value)
        pc = self.cpu.pc if self.cpu else None
        self.writes.append((pc, address, value))
        assert address < 0x8000, ('ROM write', pc, address, value)
        list.__setitem__(self, address, value)
        if 0x5114 <= address <= 0x5117:
            self.map(address-0x5114, value)


def _run(image, case, *, trace=False):
    packed = image[16+109*8192+0xc55] == 0xb1
    route, hero, form, pose, left, x, y, free, retained, c_tag, flags = case
    bank, entry = {'Pit': (109, 0xab92), 'Mega': (119, 0xa980),
                   'Native': (120, 0xac37), 'Turtle': (125, 0xac16),
                   'Ice': (125, 0xac16), 'SMB2': (120, 0xaab3)}[route]
    m = Bus(image, 62, c_tag)
    cpu = MPU(memory=m)
    m.cpu = cpu
    # Seed caller-owned scratch and the genuine page-1 stack distinctly.
    m[:0x100] = bytes((i*29+17) & 255 for i in range(256))
    m[0x100:0x15a] = bytes((i*37+53) & 255 for i in range(90))
    m[0x17b:0x200] = bytes((i*37+53) & 255 for i in range(133))
    m[0x145] = 190
    m[4], m[5], m[6] = 213, 214, 0x5a
    m[0x768], m[0x13c], m[0x774] = hero, retained, 1
    m[0x5d9d], m[0x5d9e], m[0x5da2] = x, y, left*64
    m[0x5d9f] = 252 if pose == 4 else 0
    m[0x5da3] = ((pose if route in ('Pit', 'Ice', 'SMB2') else pose-1) * 4) & 255
    timer = (12, 6, 3)[pose-5] if route == 'Ice' and pose >= 5 else 12 if pose == 5 else 0
    m[0x5daa], m[0x5dac], m[0x5dab] = form, timer, 0
    m[0xdd] = ((8, 9, 5)[pose-7] if route == 'Native' and pose >= 7
               else 64 if pose >= 5 else int(pose in (1, 2, 3)))
    m[0x200:0x300] = bytes([42]) * 256
    for slot in [s for s in range(0x210, 0x300, 4) if (s//4)%5][:free]:
        m[slot] = 248
    # Real outer FarCall frame, including its actual saved A-window bank.
    m[0x16a] = hero
    m[0x16c], m[0x16d] = entry & 255, entry >> 8
    cpu.a, cpu.x, cpu.y, cpu.p = bank | 128, min(pose, 6), 0x69, flags
    cpu.pc, cpu.sp = 0x15a, 255
    cpu.stPushWord(0x7fff)
    m.writes.clear()
    m.reads.clear()
    paths, common, minimum, pcs = [], [], cpu.sp, []
    saved_c, c_stores, scratch_after = None, [], None
    for _ in range(10000):
        if cpu.pc == 0x8000:
            break
        if cpu.pc == 0x15a:
            paths.append((cpu.a, m[0x16c] + 256*m[0x16d]))
        if packed and m.maps[1] == 237 and cpu.pc == 0xac55:
            common.append((m.maps[2], m[4], m[6], cpu.sp,
                           m[9] + 256*m[10], cpu.y))
            # The original caller's saved C tag sits below every nested
            # FarCall frame and must stay literal until the final PLA.
            assert saved_c is not None and m[saved_c] == c_tag
        if packed and m.maps[1] == 237 and cpu.pc == 0xacb6 and common:
            assert m[cpu.pc] == 0x60
            scratch_after = len(m.reads)
        if trace:
            pcs.append((m.maps[1], cpu.pc, cpu.sp))
        previous_writes = len(m.writes)
        cpu.step()
        for pc, address, value in m.writes[previous_writes:]:
            if address == 0x7da1:
                c_stores.append(value)
                if saved_c is None:
                    saved_c = 0x101 + cpu.sp
                    assert m[saved_c] == c_tag, (case, hex(saved_c), m[saved_c])
        minimum = min(minimum, cpu.sp)
    else:
        raise AssertionError(('timeout', case, m.maps, hex(cpu.pc)))
    assert cpu.pc == 0x8000 and cpu.sp == 255, (case, cpu.pc, cpu.sp)
    assert m[0x145] == m[0x5115] == 190, (case, m.maps)
    assert m[0x7da1] == m[0x5116] == c_tag, (case, m.maps)
    assert m.maps == [254, 190, c_tag, 255]
    if common:
        assert len(c_stores) == 2 and c_stores[-1] == c_tag, (case, c_stores)
        assert scratch_after is not None
        assert not m.reads[scratch_after:], (case, m.reads[scratch_after:])
    assert bytes(m[0x15a+i] for i in range(33)
                 if 0x15a+i not in OPERANDS) == bytes(
                     value for i, value in enumerate(SMC)
                     if 0x15a+i not in OPERANDS)
    return dict(cpu=(cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp), memory=m,
                farcalls=paths, common=common, minimum_SP=minimum,
                C_stores=c_stores, scratch_suffix_reads=0,
                trace=pcs, cycles=cpu.processorCycles)


def _cases():
    # Actual retained/pose callers and genuine source records. Boundary X/Y
    # and OAM pressure exercise both horizontal clipping directions and scan
    # exhaustion, with both initial V and C values.
    routes = [('Pit', 9, 0), ('Mega', 1, 0), ('Mega', 1, 1),
              ('Mega', 3, 0), ('Mega', 11, 0), ('Mega', 17, 0),
              ('Mega', 49, 0), ('Mega', 81, 0),
              *[('Native', h, 0) for h in (129, 131, 133, 135, 137, 139, 141, 143, 21)],
              *[('Turtle', h, 0) for h in (53, 55, 61, 63)],
              ('Ice', 29, 0), ('Ice', 31, 0),
              *[('SMB2', h, 0) for h in range(209, 224, 2)]]
    for index, (route, hero, form) in enumerate(routes):
        poses = (10 if hero in (131, 133) else 8 if hero == 135 else 7) if route == 'Native' else 8 if route == 'Ice' else 7 if route == 'Mega' else 6
        for pose, left, free in product(range(poses), (0, 1), (0, 3, 60)):
            if route == 'SMB2':
                if pose >= 3:
                    continue
                pose = (0, 1, 4)[pose]
            x = (0, 1, 120, 248, 255)[(pose+free+index) % 5]
            y = (16, 128, 192, 240)[(pose+index) % 4]
            yield (route, hero, form, pose, left, x, y, free, 0,
                   (147, 190, 161)[(pose+index) % 3],
                   0x30 | ((pose+left) & 1) | (0x40 if (pose+index) & 1 else 0))
    for route, hero in (('Pit', 9), ('Turtle', 53), ('Ice', 29), ('SMB2', 209)):
        for left in (0, 1):
            yield (route, hero, 0, 0, left, 120, 192, 60, 1, 190, 0x71)
    # The sole patched Pit JSR must preserve its original foreign-hero reject.
    yield ('Pit', 13, 0, 0, 1, 120, 192, 60, 0, 190, 0x71)


def check(old_image, *, expanded=False):
    """Install only on a local bytearray and return an aggregate CPU receipt."""
    from coop_pose_space import install
    before = bytes(old_image)
    assert before[8208:8241] == SMC, 'Native FarCallCommon source changed'
    candidate = bytearray(before)
    if expanded:
        from coop_partner_extension import install as extend
        installation = extend(candidate)['shared']
    else:
        installation = install(candidate)
    counts, differences, flag_changes, paths = Counter(), Counter(), Counter(), {}
    minimum, cases, maximum_extra_cycles = 255, 0, 0
    # Only the actually reached retired stack area and the five documented
    # FarCall SMC operands differ. Page1 publication fields ($0146/$014E),
    # actual caller state, and all other executable RAM remain compared.
    ignored = set(range(0x1f0, 0x200)) | OPERANDS | {4, 6}
    compare = [i for i in range(0x8000) if i not in ignored]
    for case in _cases():
        old, new = _run(before, case), _run(candidate, case)
        route = case[0]
        a, b = old['memory'], new['memory']
        bad = [(i, a[i], b[i]) for i in compare if a[i] != b[i]]
        assert not bad, (case, bad[:20])
        # BIT policy changes V internally, but the coordinate ADC overwrites
        # it before a rendered return. Full OAM never reaches BIT policy.
        assert old['cpu'] == new['cpu'], (case, old['cpu'], new['cpu'])
        if old['cpu'][3] != new['cpu'][3]:
            flag_changes[route] += 1
        assert old['C_stores'] == new['C_stores'], (case, old['C_stores'], new['C_stores'])
        for address in (4, 6):
            if a[address] != b[address]:
                differences[f'{route}:${address:02X}'] += 1
        if not new['common']:
            assert case[8] or route == 'Pit' and case[1] != 9, ('shared reader not reached', case)
        for tag, origin, policy, sp, pointer, cursor in new['common']:
            assert origin in (16, 24) and policy in (0, 1, 2, 129), (case, new['common'])
            assert 0xc000 <= pointer < 0xe000 and cursor == 0
            assert sp < 253, ('missing real FarCall stack', case, sp)
        minimum = min(minimum, old['minimum_SP'], new['minimum_SP'])
        assert minimum >= 239, ('stack reached an unmasked page1 byte', case, minimum)
        maximum_extra_cycles = max(maximum_extra_cycles, new['cycles']-old['cycles'])
        paths.setdefault(route, new['farcalls'])
        counts[route] += 1
        cases += 1
    assert bytes(old_image) == before, 'check mutated caller input'
    return dict(passed=True, cases=cases, routes=dict(counts),
                parent_SHA256=sha256(before).hexdigest(),
                candidate_SHA256=sha256(candidate).hexdigest(),
                released_bytes=installation['released_bytes'], minimum_SP=minimum,
                maximum_extra_cycles=maximum_extra_cycles,
                FarCallCommon_ROM_bytes=33, FarCallCommon_RAM='015A..<017B',
                representative_genuine_farcall_paths=paths,
                scratch_boundary_differences=dict(differences),
                V_boundary_differences=dict(flag_changes),
                compared='Full RAM except actually retired stack $01F0..<$0200, five declared FarCall SMC operands, and $04/$06 temporaries; exact page1 publication fields and A/X/Y/P/SP; exact final mapper tuple/CurrentBank/C; native source pointers and genuine FarCall execution.',
                scratch_lifetime='No $04/$06 read after the common reader returns through the exercised actual caller continuations. Their differing final values are foreground scratch, not preserved output.',
                saved_C='Actual PHA saves the original C tag below nested genuine FarCall frames; literal until original PLA; original C write sequence and final mapping exact.',
                limitations=['The harness ends at the genuine outer FarCall return. Subsequent arbitrary callers and concurrent foreground reuse are outside this typed scratch-lifetime scope.',
                             'No IRQ/NMI injection or native emulator qualification. FarCall SMC, foreground scratch and the saved C frame are not reentrant without the real interrupt save/restore contract.'],
                native_qualification=False, source_only=True)
