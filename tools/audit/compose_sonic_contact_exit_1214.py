"""Rebind the stateless Sonic contact return to current initialized producers.

The full header/epoch predicates remain unchanged. Existing owned DA-AF code
and38 trailing FF bytes hold the shorter general frame and row14 return.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import study_shared_sonic_contact_exit_1204 as Original
import study_cf_main_hot_lag_1214 as Cache
Packet = Original.Old.Snapshot
Main = Cache.Main
T, N = Main.T, Main.T.N
H = lambda data: sha256(data).hexdigest()
PARENT_PACKET = 'b920062bad7db3ede20703d637ab458f47c0585406eef06607a08116c6b2a5fb'
WORKER_SHA = 'bf1d67c5e374ecf492e8a7764711a467b0a5f6ded0b26a8054d113af4be33bda'
ORIGIN, AT = 0xDAAF, Packet.CHR + 334 * 1024 + 0x2AF
RESTORE = bytes.fromhex('688d7901688d6d01688d6c01688d6a01688d6201688da17d8d165168a868aa682860')


def program():
    p = Original.program()
    assert len(p['image']) == 186 and H(p['image']) == WORKER_SHA
    return p


def transform(raw, reverse=False):
    p = program(); old = Original.Old.program()['images']['EXIT'] + b'\xff' * 38
    normalized = bytearray(raw)
    assert raw[AT:AT + 186] == (p['image'] if reverse else old)
    normalized[AT:AT + 186] = old
    assert H(Packet.payload(normalized)) == PARENT_PACKET
    cookie = b'\xa7\x2b\x01' + sha256(Packet.payload(raw)).digest()[:13]
    assert raw[Packet.COOKIE_AT:Packet.COOKIE_AT + 16] == cookie
    lo = 16 + 65 * 8192 + (0xAB4F & 8191)
    assert raw[lo:lo + len(RESTORE)] == RESTORE
    # The row14's real engine predicate, query/filter and direct-X0 endpoint.
    meta = Packet.page(raw, 328)
    assert meta[0x12A:0x12D] == bytes.fromhex('4cf5d2')
    assert meta[0x2F5:0x301] == bytes.fromhex('a50fc908f0034c8b954cabd1')
    assert meta[0x1CA:0x1CF] == bytes.fromhex('a900090060')
    image = bytearray(raw); image[AT:AT + 186] = old if reverse else p['image']
    image[Packet.COOKIE_AT:Packet.COOKIE_AT + 16] = b'\xa7\x2b\x01' + sha256(Packet.payload(image)).digest()[:13]
    return bytes(image)


def compose(raw):
    if raw[AT:AT + 186] == program()['image']:
        assert transform(transform(raw, True)) == raw
        return bytes(raw)
    return transform(raw)


def inverse(image, expected_parent=None):
    raw = transform(image, True); assert compose(raw) == image
    if expected_parent is not None: assert H(raw) == expected_parent
    return raw


def normalized(m, image):
    value = list(T.J.state(m)); banks = list(value[3])
    if image:
        r = bytearray(banks[2]); assert r[ORIGIN - 0xC000:ORIGIN - 0xC000 + 186] == program()['image']
        r[ORIGIN - 0xC000:ORIGIN - 0xC000 + 186] = Original.Old.program()['images']['EXIT'] + b'\xff' * 38
        banks[2] = bytes(r)
        old_cookie = b'\xa7\x2b\x01' + bytes.fromhex(PARENT_PACKET)[:13]
        expected = m.bundle['raw'][Packet.COOKIE_AT:Packet.COOKIE_AT + 16]
        for bank in (2, 3):
            r = bytearray(banks[bank]); assert bytes(r[0x1FE0:0x1FF0]) == expected
            r[0x1FE0:0x1FF0] = old_cookie; banks[bank] = bytes(r)
        value[3] = tuple(banks)
    return tuple(value), T.peek(m, 0x100, 0x140)


def equal(pair, traces, label):
    assert traces[0].end == traces[1].end, (label, 'AXYP/SP/PC', traces[0].end, traces[1].end)
    left, right = normalized(pair[0], False), normalized(pair[1], True)
    assert left == right, (label, 'Complete current state', [i for i, (a, b) in enumerate(zip(left[0], right[0])) if a != b])
    sp = traces[0].end[4]
    assert T.peek(pair[0], 0x101 + sp, 0x200) == T.peek(pair[1], 0x101 + sp, 0x200)
    for field in ('joint_reads', 'joint_io_writes', 'joint_oam_dma', 'ppu_log', 'ram_writes'):
        assert getattr(pair[0], field) == getattr(pair[1], field), (label, field)


def nmi_cut(c, kind):
    m = N.fork(c.memory); q = N.NesMPU(memory=m, pc=c.pc)
    q.a, q.x, q.y, q.p, q.sp = c.a, c.x, c.y, c.p, c.sp
    # Architectural/live-frame preservation is independent of the native
    # audio state tick, which legitimately advances during busy NMI.
    def view():
        return ((q.a, q.x, q.y, q.p & 0xEF, q.sp, q.pc),
            T.peek(m, 0x101 + q.sp, 0x200), T.peek(m, 0x15A, 0x17B),
            tuple(m.rawtags), m.low_bank, tuple(map(bytes, m.ram[1:4])))
    before = view(); resume = q.pc, q.sp; minimum = q.sp
    assert m[0x139] & 128, ('Actual busy NMI predicate', m[0x139])
    q.nmi() if kind == 'busyNMI' else q.irq()
    for _ in range(200000):
        if (q.pc, q.sp) == resume: break
        minimum = min(minimum, q.sp)
        assert m[q.pc], (kind, 'Current interrupt BRK', T.point(q))
        q.step()
    else: raise AssertionError((kind, 'Current interrupt bound', T.point(q)))
    pending = False
    if view() != before:
        # The established mapper transaction stores the truthful shadow
        # immediately before its port. NMI restores that shadow into hardware,
        # so a cut between the two can complete the port early. Execute the
        # actual pending store in both continuations before comparing maps.
        changed = [i for i, (a, b) in enumerate(zip(view(), before)) if a != b]
        assert kind == 'busyNMI' and changed == [3], (kind, 'Current interrupt live frame', T.point(c), changed)
        assert bytes(m[q.pc + i] for i in range(3)) == bytes.fromhex('8d1551') and q.a == m[0x145], (hex(q.pc), bytes(m[q.pc + i] for i in range(3)).hex(), q.a, m[0x145])
        baseline = N.fork(c.memory); r = N.NesMPU(memory=baseline, pc=c.pc)
        r.a, r.x, r.y, r.p, r.sp = c.a, c.x, c.y, c.p, c.sp
        r.step(); q.step()
        expected = ((r.a, r.x, r.y, r.p & 0xEF, r.sp, r.pc),
            T.peek(baseline, 0x101 + r.sp, 0x200), T.peek(baseline, 0x15A, 0x17B),
            tuple(baseline.rawtags), baseline.low_bank, tuple(map(bytes, baseline.ram[1:4])))
        assert view() == expected, ('Actual pending port continuation', T.point(c))
        pending = True
    return minimum, pending


def qualify(raw, image):
    p = program(); cohorts = []; hist = Counter(); cuts = Counter(); heads = set(); minimum = 255
    with T.context(), patch.object(T.W, 'ControllerBus', Cache.Bus64), \
            patch.object(T.B.Profile, 'normal_nmi', Cache.normal_nmi):
        for name in ('SONIC', 'SUPER SONIC'):
            pair = [T.Q.P.start(code, name) for code in (raw, image)]
            row_counts = Counter()
            for phase, pad, count in (('warm', 0, 4), ('idle', 0, 8), ('walk', 1, 8), ('B+A', 192, 8), ('left', 2, 8)):
                for index in range(count):
                    traces, costs = [], []
                    for version, m in enumerate(pair):
                        class Trace(T.Trace):
                            def run(self, cpu, stop):
                                def watch(q):
                                    nonlocal minimum
                                    if T.point(q)[0] == 2 and ORIGIN <= q.pc < ORIGIN + (186 if version else 148):
                                        key = name, version, q.pc, q.sp, q.p & 4
                                        if key not in heads:
                                            heads.add(key)
                                            low, pending = nmi_cut(q, 'busyNMI')
                                            minimum = min(minimum, low); cuts['busyNMI'] += 1
                                            cuts['pending_A_port_continuations'] += pending
                                            if not q.p & 4:
                                                low, pending = nmi_cut(q, 'IRQ')
                                                minimum = min(minimum, low); cuts['IRQ'] += 1
                                T.execute(cpu, stop, watch); self.end = T.regs(cpu)
                                cpu.memory.joint_last_Main = self.end
                        T.clear(m); trace = Trace(); costs.append(T.B.main_step(m, pad, trace)[0]); traces.append(trace)
                    equal(pair, traces, (name, phase, index))
                    hist[costs[0] - costs[1]] += 1; row_counts[phase] += 1
            cohorts.append(dict(name=name, actual_separate_current_cold=True, complete_Main_pairs=dict(row_counts)))
            print('SONIC_CONTACT_CURRENT ' + json.dumps(cohorts[-1]), flush=True)
    return dict(passed=True, cohorts=cohorts, saving_histogram=dict(hist),
        actual_interrupt_cuts=dict(cuts), unique_reached_cut_heads=len(heads), minimum_interrupt_SP=minimum,
        all8_actual_music_banks=True, original_auth_checks_unchanged=True,
        full_state_AXYP_live_stack_and_ordered_IO_exact=True,
        scope='Two separately source-cold-constructed current forms and36 complete Main pairs each. Actual IRQ/busyNMI at all reached old/new worker heads preserves architectural/live caller/SMC/maps/actorWRAM; current music state may tick. No native cadence, earned positive terrain or arbitrary interior/stack-wrap claim.')


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); raw = T.ROM.read_bytes(); image = compose(raw)
    assert inverse(image, H(raw)) == raw and compose(image) == image
    result = dict(parent_SHA256=H(raw), candidate_SHA256=H(image), source_SHA256=H(Path(__file__).read_bytes()),
        changed_worker=[2, ORIGIN, ORIGIN + 186], extra_owned_FF_bytes=38,
        old_payload_SHA256=PARENT_PACKET, new_payload_SHA256=H(Packet.payload(image)),
        cookie=image[Packet.COOKIE_AT:Packet.COOKIE_AT + 16].hex(), proof=qualify(raw, image),
        native=False, installed=False, ROM_files=0)
    path = args.output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['Sonic_contact_exit_1214'] = result
    path.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps({key: result[key] for key in ('parent_SHA256', 'candidate_SHA256')}))


if __name__ == '__main__': main()
