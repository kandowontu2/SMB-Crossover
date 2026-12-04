"""Actual 45-byte GameCore initializer fixture. No RAM/ROM allocation.

Both native branches initialize a symbolic state before GameRoutines; their
distinct bank bytes BF/CF are armed values, and 80 is reserved for success.
Consumer dominance, scope end and interruptions remain separate obligations.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import compose_shared_ff_four_lane_auth_1202 as Asm
import check_shared_callback_joint_1130 as J

ROOT = Path(__file__).resolve().parents[2]
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT = 'ddfd9faae3921f72f1f1027df7abc594b6fb17bbf05eb5c9d82404000567d4c0'
H = lambda b: sha256(b).hexdigest()
LEASE = 0xffff
E_BANKS = (119, 120, 125, 127)
OLD = bytes.fromhex('ad1c6f0dfb7ff0128d6a01a9f58d6c01a9bd8d6d01a9cf4c5a01'
                    '8d6a01a9218d6c01a9ad8d6d01a9bf4c5a01ea')
off = lambda bank, pc: 16 + bank * 8192 + (pc & 8191)


@lru_cache(maxsize=4)
def program(lease=LEASE):
    source = f'''Lease=${lease:04x}
.segment "BRIDGE"
Bridge:
 lda $6f1c
 ora $7ffb
 sta $016a
 beq Normal
 lda #$f5
 sta $016c
 lda #$bd
 sta $016d
 lda #$cf
 bne Dispatch
Normal:
 lda #$21
 sta $016c
 lda #$ad
 sta $016d
 lda #$bf
Dispatch:
 sta Lease
 jmp $015a
'''
    p = Asm.assemble(source, {'BRIDGE': (0xe02b, 45)})
    assert p['used']['BRIDGE'] == 43 and len(OLD) == 45
    return dict(p, source=source)


def edits(raw, lease=LEASE):
    assert H(raw) == PARENT
    p = program(lease)
    code = p['images']['BRIDGE'][:p['used']['BRIDGE']] + b'\xea\xea'
    assert len(code) == 45
    changes = []
    for bank in E_BANKS:
        at = off(bank, 0xe02b)
        assert raw[at:at + 45] == OLD, ('Actual current E bridge alias', bank)
        changes.append((at, OLD, code))
    return changes


class Memory(bytearray):
    def __init__(self, raw, changes, trial):
        super().__init__((i * 37 + 11) & 255 for i in range(65536))
        image = bytearray(raw)
        if trial:
            for at, old, new in changes:
                image[at:at + len(new)] = new
        for bank, pc in ((126, 0x8000), (62, 0xa000), (127, 0xe000)):
            bytearray.__setitem__(self, slice(pc, pc + 8192), image[off(bank, pc):off(bank, pc) + 8192])
        self.template = bytes(self)
        self.rawtags = [0xfe, 0xbe, 3, 0xff]
        self.lease = 0
        self.log = []

    def __setitem__(self, key, value):
        if isinstance(key, int):
            value &= 255
            if key == LEASE:
                self.lease = value
                self.log.append((key, value))
                return
            assert key in (0x16a, 0x16c, 0x16d), ('Unexpected bridge write', key)
            self.log.append((key, value))
        bytearray.__setitem__(self, key, value)

    def __getitem__(self, key):
        if key == LEASE:
            return self.lease
        return bytearray.__getitem__(self, key)


def qualify(raw):
    changes = edits(raw)
    p = program()
    memories = [Memory(raw, changes, trial) for trial in (False, True)]
    costs, cases = set(), 0
    for status in range(256):
        for hurt, cheat in ((0, 0), (1, 0), (0, 1), (4, 1)):
            cpus = []
            for memory in memories:
                bytearray.__setitem__(memory, slice(None), memory.template)
                bytearray.__setitem__(memory, 0x6f1c, hurt)
                bytearray.__setitem__(memory, 0x7ffb, cheat)
                memory.lease = status
                memory.log = []
                c = J.Strict.Strict(memory=memory, pc=0xe02b)
                c.a, c.x, c.y, c.p, c.sp = status ^ 0x83, status ^ 0xa5, (status * 7 + 3) & 255, status, 0xd8
                for _ in range(30):
                    if c.pc == 0x015a:
                        break
                    c.step()
                else:
                    raise AssertionError(('Bridge did not terminate', c.pc))
                cpus.append(c)
            state = lambda c: (c.a, c.x, c.y, c.p, c.sp, c.pc)
            assert state(cpus[0]) == state(cpus[1]), ('ABI', status, hurt, cheat)
            assert memories[1].lease == (0xcf if hurt or cheat else 0xbf)
            for lo, hi in ((0, 0xe02b), (0xe058, 0xffff)):
                assert bytearray.__getitem__(memories[0], slice(lo, hi)) == bytearray.__getitem__(memories[1], slice(lo, hi))
            assert memories[0].log == [row for row in memories[1].log if row[0] != LEASE]
            costs.add((bool(hurt or cheat), cpus[1].processorCycles - cpus[0].processorCycles))
            cases += 1
    return dict(passed=True, fixture_only=True, runtime_qualified=False, source_CPU_only=True,
        pairs=cases, parent_SHA256=H(raw), bridge_bytes=45, factored_core_bytes=40,
        initializer_bytes=3, remaining_bytes=2, scope_initializer_values=[0xbf, 0xcf], positive_value=0x80,
        inherited_E_aliases=list(E_BANKS), exact_AXYP_native_storage_live_and_retired_stack=True,
        ordered_old_SMC_writes_preserved=True, extra_cycles=sorted(costs),
        edits=[dict(offset=at, bytes=len(old), old=old.hex(), new=new.hex()) for at, old, new in changes],
        source=p['source'], source_SHA256=H(Path(__file__).read_bytes()), RAM_allocations=0, ROM_files=0,
        unresolved=['New declared state allocation', 'Initializer dominates every cached internal consumer',
                    'Before-Bridge GameRoutines/header lifetime whitelist', 'Main-end revoke before ready publication',
                    'E-alias reader ingress and IRQ/NMI instruction cuts'])


if __name__ == '__main__':
    print(json.dumps(qualify(ROM.read_bytes()), separators=(',', ':')), flush=True)
