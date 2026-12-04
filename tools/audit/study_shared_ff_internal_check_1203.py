"""Revised internal-only scoped checker fixture; no RAM/ROM allocation.

The initialized scope values are BF/CF, positive is80, off is00. Every call
still checks Main busy139=FF and previous audio owner!=25. The public checker
always reads the full cookie and its failed return revokes the symbolic state.
An after-positive unsignalled cookie mutation remains explicitly excluded.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import argparse
import json

import study_shared_ff_scoped_check_1203 as Base

ROOT = Base.ROOT
ROM = Base.ROM
H = lambda b: sha256(b).hexdigest()
ORIGIN, REJECT, LEASE = 0x3000, 0x3180, Base.LEASE
OFF, ARMED, POSITIVE = 0, (0xbf, 0xcf), 0x80


@lru_cache(maxsize=4)
def program(origin=ORIGIN, lease=LEASE, reject=REJECT):
    source = f'''Lease=${lease:04x}
.segment "CHECK"
Internal:
 php
 pha
 lda $0139
 cmp #$ff
 bne Disabled
 lda $727d
 cmp #25
 beq Disabled
 lda Lease
 cmp #$80
 bne Full
 lda $6002
 cmp #22
 bne Disabled
 txa
 pha
 lda $7da1
 pha
 lda #3
 sta $7da1
 sta $5116
 jmp $aa69
Disabled:
 lda #0
 sta Lease
Full:
 pla
 plp
 jsr $aa2d
 php
 pha
 bcc Finished
 lda Lease
 cmp #$bf
 beq Grant
 cmp #$cf
 bne Finished
Grant:
 lda #$80
 sta Lease
Finished:
 pla
 plp
 rts
.segment "REJECT"
Reject:
 lda #0
 sta Lease
 tsx
 lda $0104,x
 jmp $aa75
'''
    p = Base.Frozen.assemble(source, {'CHECK': (origin, 93), 'REJECT': (reject, 12)})
    assert p['used']['CHECK'] == 80 and p['used']['REJECT'] == 12
    return dict(p, source=source)


class Memory(Base.Memory):
    def __init__(self, raw, trial):
        p = program()
        super().__init__(raw, p['images']['CHECK'][:p['used']['CHECK']])
        if trial:
            assert bytearray.__getitem__(self, slice(0xaa71, 0xaa75)) == bytes.fromhex('babd0401')
            bytearray.__setitem__(self, slice(0xaa71, 0xaa75), bytes((0x4c, REJECT & 255, REJECT >> 8, 0xea)))
            bytearray.__setitem__(self, slice(REJECT, REJECT + 12), p['images']['REJECT'])
        self.template = bytes(self)


def compare(models, cookie, lease, status, owner=22, nd=255, previous=0,
            shadow=0x9c, hardware=3, corrupt=None, a=0x81, x=0x76, y=0x24, sp=0xd0,
            excluded=False, public=False):
    header = bytearray(cookie)
    if corrupt is not None:
        header[corrupt[0]] ^= corrupt[1]
    cpus, stats = [], []
    for index, memory in enumerate(models):
        memory.reset_case(bytes(header), owner, lease, shadow, hardware)
        bytearray.__setitem__(memory, 0x139, nd)
        bytearray.__setitem__(memory, 0x727d, previous)
        cpu, stat = Base.execute(memory, Base.Frozen.START if index == 0 or public else ORIGIN, a, x, y, status, sp)
        cpus.append(cpu)
        stats.append(stat)
    eligible = nd == 255 and previous != 25
    valid = owner == 22 and corrupt is None
    hit = not public and eligible and owner == 22 and lease == POSITIVE
    assert excluded == (hit and not valid)
    if not excluded:
        assert Base.registers(cpus[0]) == Base.registers(cpus[1]), ('ABI', lease, status, owner, nd, previous, corrupt)
    lm, rm = models
    for lo, hi in ((0, 0x17b), (0x200, REJECT), (REJECT + 12, 0xa000),
                   (0xc000, 65536), (0x101 + sp, 0x200)):
        assert bytearray.__getitem__(lm, slice(lo, hi)) == bytearray.__getitem__(rm, slice(lo, hi)), ('Native state', lo, hi)
    assert lm.log == [(at, value) for at, value in rm.log if at != LEASE]
    assert lm.rawtags == rm.rawtags
    assert stats[1]['full_calls'] == int(not hit)
    if hit:
        assert rm.reads == []
    else:
        assert lm.reads == rm.reads
    if public:
        after = lease if valid else OFF
    elif hit:
        after = POSITIVE
    elif not eligible or not valid:
        after = OFF
    elif lease in ARMED or lease == POSITIVE:
        after = POSITIVE
    else:
        after = lease
    assert rm.lease_state == after, ('State transition', lease, owner, nd, previous, corrupt, rm.lease_state, after)
    return tuple(s['cycles'] for s in stats), tuple(sp - s['min_SP'] for s in stats)


def qualify(raw):
    cookie, native = Base.native(raw)
    p = program()
    models = [Memory(raw, trial) for trial in (False, True)]
    groups, costs, depths = Counter(), {}, set()
    def check(group, **args):
        pair, depth = compare(models, cookie, **args)
        groups[group] += 1
        key = group + ':' + hex(args['lease'])
        costs.setdefault(key, Counter())[pair] += 1
        depths.add(depth)
    with Base.J.strict_context():
        for lease in (OFF, *ARMED, POSITIVE):
            for status in range(256):
                check('all_P', lease=lease, status=status, a=status ^ 0x83, x=status ^ 0xa5, y=status * 7 & 255)
            for owner in range(256):
                if owner != 22:
                    check('foreign', lease=lease, status=owner ^ 0x41, owner=owner)
            for value in range(256):
                check('busy_predicate', lease=lease, status=0x49, nd=value)
                check('previous_predicate', lease=lease, status=0x49, previous=value)
            for register in ('a', 'x', 'y'):
                for value in range(256):
                    check('registers', lease=lease, status=0x89, **{register: value})
            for mapping in (*range(4), *range(128, 256)):
                check('maps', lease=lease, status=0x69, shadow=mapping, hardware=mapping)
        for lease in (OFF, *ARMED):
            for index in range(16):
                for delta in range(1, 256):
                    check('all_cookie_faults', lease=lease, status=delta ^ index, corrupt=(index, delta))
        for lease in (OFF, *ARMED, POSITIVE):
            for index in range(16):
                check('public_failure_revoke', lease=lease, status=0x49, corrupt=(index, 1), public=True)
            check('public_success_full', lease=lease, status=0x49, public=True)
        excluded = []
        for index in range(16):
            pair, depth = compare(models, cookie, POSITIVE, 0x49, corrupt=(index, 1), excluded=True)
            excluded.append(dict(byte=index, costs=pair, depths=depth, equivalent=False))
    return dict(passed=True, fixture_only=True, runtime_qualified=False, RAM_allocations=0, ROM_files=0,
        parent_SHA256=H(raw), primitive_bytes=p['used']['CHECK'], public_failure_thunk_bytes=12,
        source_SHA256=H(Path(__file__).read_bytes()), base_source_SHA256=H(Path(Base.__file__).read_bytes()),
        program_source=p['source'], code=p['images']['CHECK'][:80].hex(), reject=p['images']['REJECT'].hex(),
        initialized_scope_states=list(ARMED), off=OFF, positive=POSITIVE, native=native,
        groups=dict(groups), equivalent_pairs=sum(groups.values()), max_stack_depth=sorted(depths),
        costs={key: [dict(old=q[0], new=q[1], pairs=n, saved=q[0]-q[1]) for q, n in sorted(rows.items())]
               for key, rows in sorted(costs.items())},
        public_full_reads_retained=True, public_failure_revoke=True,
        excluded_unsignalled_mid_scope_header_corruption=excluded,
        open=['Physical fragmented code allocation', 'Real declared RAM exclusion',
              'Exact initializer/clear dominance and before-Bridge header lifetime',
              'Typed alias admission and IRQ/future-stack proof', 'Whole-Main and Mesen measurements'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    proof = qualify(ROM.read_bytes())
    if args.output:
        args.output.write_text(json.dumps(proof, separators=(',', ':')) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, pairs=proof['equivalent_pairs'], primitive_bytes=80,
                         source_SHA256=proof['source_SHA256'], output=str(args.output),
                         costs=proof['costs']['all_P:0x80']), separators=(',', ':')), flush=True)
