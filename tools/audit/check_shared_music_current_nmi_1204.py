"""Current MMC5 music bridge: complete normal/lag NMI and live IRQ checks.

Genuine initialized worlds and registered cue writes; source CPU only. The
precise codec/cursor ledger comes from the separate full-Update supplement.
No capture, ROM writer, installer, or blanket application-state masking.
"""
import argparse
from collections import Counter
import copy
import json
from pathlib import Path

import compose_shared_music_current_1204 as C
import check_shared_music_long_match_tick_1204 as K
import check_shared_header_pair_1130 as Clone

T, ROOT, H = K.T, C.ROOT, C.H
OUT = ROOT / 'build/music-current-nmi-1204/receipt.json'


class Bus(K.TickBus):
    def __getitem__(self, key):
        value = super().__getitem__(key)
        if isinstance(key, int) and getattr(self, 'audit_fetch', None):
            if getattr(self, 'audio_irq_guard', False):
                if key == 0x5204:
                    self.irq_mapper_reads.append((key, value))
                assert not any(lo <= key < hi for lo, hi in
                    ((0xde, 0xec), (0x730c, 0x7382), (0x7400, 0x7c00))), ('IRQ audio reader', key)
            address = key & 0x7ff
            if key < 0x2000 and address in getattr(self, 'retired', set()):
                raise AssertionError(('Retired stack read before overwrite', key, self.audit_fetch))
        return value

    def __setitem__(self, key, value):
        if isinstance(key, int) and getattr(self, 'audio_irq_guard', False):
            assert not any(lo <= key < hi for lo, hi in
                ((0xde, 0xec), (0x730c, 0x7382), (0x7400, 0x7c00))), ('IRQ audio writer', key)
        if isinstance(key, int) and key < 0x2000:
            getattr(self, 'retired', set()).discard(key & 0x7ff)
        return super().__setitem__(key, value)


def models(raw, image, name, area):
    source = T.Q.P.start(raw, name)
    result = K.new_pair(source, raw, image, area)
    for m in result:
        m.__class__ = Bus
        m.retired = set()
    return result


def clear(m):
    T.clear(m)
    m.tick_bytes = []
    m.tick_byte_entries = []
    m.tick_raw_return = m.tick_join_return = None
    m.tick_dec_abs = 0
    m.tick_normal_io = []
    m.tick_raw_crossings = 0


def compare(pair, label, ends, sp):
    a, b = pair
    assert ends[0] == ends[1], (label, 'Complete AXYP/SP/PC', ends)
    assert K.state(a) == K.state(b), (label, 'Complete typed application/private/peripheral state')
    assert a.tick_bytes == b.tick_bytes, (label, 'Every decoded/macro byte')
    assert a.tick_normal_io == b.tick_normal_io, (label, 'Ordered source-bound hardware writes')
    assert a.joint_reads == b.joint_reads, (label, 'Ordered hardware reads')
    assert a.ram_writes == b.ram_writes, (label, 'Ordered private WRAM writes')
    assert a.joint_oam_dma == b.joint_oam_dma and a.ppu_log == b.ppu_log, (label, 'OAM/PPU')
    assert T.peek(a, 0x101 + sp, 0x200) == T.peek(b, 0x101 + sp, 0x200), (label, 'Actual live stack')
    dead = {at for at in range(0x17b, 0x101 + sp)
            if list.__getitem__(a, at) != list.__getitem__(b, at)}
    for m in pair:
        m.retired.update(dead)
        assert not m.blocked and not m.code_data_reads
    return dead


def clone(cpu):
    old = cpu.memory
    # The generic fork deep-copies every bus attribute separately. Exclude
    # this explicit back-reference while forking, then bind the copied ledger
    # to the actual copied bus below. Never recursively copy a second world.
    original_tracker = old.__dict__.pop('tick_tracker')
    try:
        result = Clone.clone(cpu)
    finally:
        old.tick_tracker = original_tracker
    m = result.memory
    result.__class__ = K.TickCPU
    m.__class__ = Bus
    m.retired = set(old.retired)
    tracker = copy.copy(old.tick_tracker)
    tracker.m = m
    for field in ('model', 'pending', 'visited', 'pub', 'pending_store'):
        setattr(tracker, field, copy.deepcopy(getattr(tracker, field)))
    m.tick_tracker = tracker
    for field in ('tick_bytes', 'tick_byte_entries', 'tick_normal_io'):
        setattr(m, field, copy.deepcopy(getattr(old, field)))
    return result


def nmi(m, flag, cuts=None, cut_limit=-1):
    clear(m)
    T.N.put(m, NmiDisable=flag)
    c = K.TickCPU(memory=m, pc=0x5b00)
    c.a, c.x, c.y, c.p, c.sp = 0xa7, 23, 61, 0x31, 224
    before = T.regs(c)
    c.nmi()
    changed = set(C.Music.program()['mapping'].values())
    minimum = c.sp
    for _ in range(500000):
        if (c.pc, c.sp) == (0x5b00, 224):
            break
        minimum = min(minimum, c.sp)
        if cuts is not None and T.point(c)[0] == 0xa6 and c.pc in changed:
            key = (c.pc, c.p & 4, c.sp)
            if key not in cuts and (cut_limit < 0 or len(cuts) < cut_limit):
                cuts[key] = clone(c)
        c.step()
    else:
        raise AssertionError(('Complete NMI bound', T.point(c)))
    assert T.regs(c) == before, ('Complete NMI RTI', flag, T.regs(c), before)
    assert m.tick_tracker.pending is None
    assert tuple(m[a] for a in K.STRUCTURAL) == m.tick_tracker.last_work, (
        'Native borrowers restore exact encoded workspace', flag)
    m.tick_tracker.pointer()
    return c, dict(cycles=c.processorCycles + 3 * m.tick_dec_abs,
                   decoded=len(m.tick_bytes), minimum_SP=minimum)


def interrupt(cut, pending, reference):
    c = clone(cut)
    m = c.memory
    if c.p & 4:
        return dict(masked=True)
    list.__setitem__(m, 0x5204, pending)
    before = T.regs(c)
    native = T.peek(m, 0, 0x17b)
    live = T.peek(m, 0x101+c.sp, 0x200)
    private = tuple(map(bytes, m.ram))
    maps = tuple(m.rawtags)
    display = lambda bus: (tuple(bus.chr_latches), bytes(bus.vram), bus.ppuctrl,
        bus.ppu_addr, bus.toggle, bus.buffer, bus.ppu_reads, bus.upper, bus.lastset,
        tuple(bus.protection))
    before_display = display(m)
    logs = ('joint_io_writes', 'joint_reads', 'tick_normal_io', 'ppu_log', 'joint_oam_dma', 'ram_writes')
    prior = {name: len(getattr(m, name)) for name in logs}
    m.audio_irq_guard = True
    m.irq_mapper_reads = []
    try:
        c.irq()
        T.execute(c, (before[5], before[4]))
    finally:
        m.audio_irq_guard = False
    assert T.regs(c) == before, ('IRQ exact RTI', pending, before, T.regs(c))
    assert T.peek(m, 0, 0x17b) == native, 'IRQ native RAM/page1/33SMC'
    assert T.peek(m, 0x101+c.sp, 0x200) == live, 'IRQ live frame'
    assert tuple(map(bytes, m.ram)) == private and tuple(m.rawtags) == maps, 'IRQ private code/data/maps'
    added = {name: list(getattr(m, name)[prior[name]:]) for name in logs}
    ports = {at for at, value in added['joint_io_writes']}
    assert ports <= {0x2000, 0x2005, 0x2006, 0x5128, 0x5203, 0x5204}, ('IRQ source ports', ports)
    assert not added['joint_reads'], ('IRQ has no PPU/APU/controller reads', added['joint_reads'])
    assert m.irq_mapper_reads == [(0x5204, pending)], ('IRQ mapper acknowledgment read', m.irq_mapper_reads)
    assert not added['ram_writes'] and not added['joint_oam_dma'], 'IRQ owns no audio/private/OAM writes'
    irq_display = display(m)
    # Remove only this independently checked vector's exact event slice.
    # Physical latches remain in the bus and the continuation really resumes.
    for name in logs:
        del getattr(m, name)[prior[name]:]
    T.execute(c, (0x5b00, 224))
    ref = reference.memory
    assert display(ref) == before_display, 'Uninterrupted audio continuation has no display writes'
    assert display(m) == irq_display, 'Only actual IRQ writes account for display effects'
    assert T.regs(c) == T.regs(reference), 'Interrupted complete NMI AXYP/PC/SP'
    assert m.tick_bytes == ref.tick_bytes and m.tick_normal_io == ref.tick_normal_io
    assert m.joint_reads == ref.joint_reads and m.ram_writes == ref.ram_writes
    assert m.joint_oam_dma == ref.joint_oam_dma
    assert tuple(map(bytes, m.ram)) == tuple(map(bytes, ref.ram))
    assert tuple(m.rawtags) == tuple(ref.rawtags) and m.banks == ref.banks
    differences = [(at, list.__getitem__(ref, at), list.__getitem__(m, at))
        for at in range(0x8000) if not 0x17b <= at < 0x1e1
        and list.__getitem__(ref, at) != list.__getitem__(m, at)]
    assert all(at in ports | {0x5204} for at, a, b in differences), ('IRQ continuation RAM', differences)
    assert T.peek(m, 0x1e1, 0x200) == T.peek(ref, 0x1e1, 0x200)
    return dict(masked=False, pending=pending, ports=sorted(ports),
                physical_latch_differences=differences)


def qualify(raw, image, name='BASS', frames=4, flags=(0, 255), vector_limit=0, main=False):
    rows = []
    retired = set()
    for flag in flags:
        pair = models(raw, image, name, 2)
        counts = Counter()
        costs = [[], []]
        # Retain at most one compact source frame's instruction cuts.
        cuts = {}
        vector_rows = []
        for frame in range(frames):
            actual = [nmi(m, flag, cuts if side == 1 and frame == 0 and vector_limit else None, vector_limit)
                      for side, m in enumerate(pair)]
            ends = [T.regs(row[0]) for row in actual]
            retired.update(compare(pair, (name, flag, frame), ends, 224))
            if frame == 0 and vector_limit:
                selected = list(cuts.items())
                if vector_limit > 0:
                    selected = selected[:vector_limit]
                for key, cut in selected:
                    for pending in (0, 128):
                        vector_rows.append(dict(cut=key, result=interrupt(cut, pending, actual[1][0])))
            for side, (_, stats) in enumerate(actual):
                costs[side].append(stats['cycles'])
            counts['NMI_pairs'] += 1
            if main:
                ends = []
                for m in pair:
                    clear(m)
                    c, stop = T.B.cpu_main(m)
                    c.__class__ = K.TickCPU
                    T.execute(c, stop)
                    ends.append(T.regs(c))
                    assert tuple(m[a] for a in K.STRUCTURAL) == m.tick_tracker.last_work
                    m.tick_tracker.pointer()
                retired.update(compare(pair, (name, flag, frame, 'scheduled Main'), ends, ends[0][4]))
                counts['Main_pairs'] += 1
        delta = [a-b for a, b in zip(*costs)]
        rows.append(dict(flag=flag, NMI_pairs=frames,
            old_cycles_peak=max(costs[0]), new_cycles_peak=max(costs[1]),
            saved_histogram=dict(Counter(delta)), reached_instruction_cuts=len(cuts),
            visited_records=sorted(pair[0].tick_tracker.visited | pair[1].tick_tracker.visited),
            Main_pairs=counts['Main_pairs'], IRQ_checked=bool(vector_limit), IRQ_vectors=vector_rows,
            unread_retired_cells=[sorted(m.retired) for m in pair]))
    return dict(passed=True, source_CPU_only=True, Mesen=False,
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
        character=name, rows=rows, retired_cells=sorted(retired),
        retired_first_read_watch_enabled=True, full_future_lifetime_qualified=False,
        IRQ_qualified=False, runtime_mount_qualified=False, ROM_files=0,
        scope='Complete native normal/lag NMI from genuine initialized world, registered ground cue; precise decoder/cursor/source-A ledger. Prefix only; no all-song timing, IRQ or native-FPS claim.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', default='BASS')
    ap.add_argument('--names', nargs='+')
    ap.add_argument('--frames', type=int, default=4)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--vectors', type=int, default=0,
                    help='0 disables; positive limits a smoke; -1 tests every reached first-frame cut')
    ap.add_argument('--main', action='store_true')
    args = ap.parse_args()
    raw = C.Sonic.ROM.read_bytes()
    image, bridge = C.construction(raw)
    with T.context():
        for name in args.names or [args.name]:
            result = qualify(raw, image, name, args.frames, vector_limit=args.vectors, main=args.main)
            result['bridge'] = bridge
            result['source_SHA256'] = H(Path(__file__).read_bytes())
            if args.write:
                from check_shared_sonic_point_main_1204 import bindings
                data = json.loads(OUT.read_bytes()) if OUT.exists() else dict(passed=False, stages={})
                current = bindings()
                for path, digest in data.get('bindings', {}).items():
                    assert current.get(path, digest) == digest, ('Changed NMI stage binding', path)
                key = name+'_'+str(args.frames)+'_'+str(args.vectors)+'_'+str(args.main)
                assert key not in data['stages'], ('Duplicate NMI stage', key)
                data['stages'][key] = result
                data.update(parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
                    bindings=current, source_CPU_only=True, Mesen=False, ROM_files=0,
                    runtime_mount_qualified=False)
                OUT.parent.mkdir(parents=True, exist_ok=True)
                OUT.write_text(json.dumps(data, separators=(',', ':'))+'\n')
            print('MUSIC_CURRENT_NMI '+json.dumps(dict(character=name, passed=True,
                rows=[{k:r[k] for k in ('flag','NMI_pairs','Main_pairs','saved_histogram',
                    'reached_instruction_cuts','visited_records')} for r in result['rows']],
                retired=result['retired_cells'], IRQ_vectors=sum(len(r['IRQ_vectors']) for r in result['rows']),
                receipt_SHA256=H(OUT.read_bytes()) if args.write else None), separators=(',', ':')), flush=True)
