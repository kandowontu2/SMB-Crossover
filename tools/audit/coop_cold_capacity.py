"""Fresh six-page source exclusion on installed and composed co-op bytes.

Stdout only. Run through the bounded runner with --resume, output
build/coop-capacity, max-files1. No ROM output, emulator or allocation.
Only the existing co-op composer creates an in-memory comparison image.
"""
from collections import Counter
from hashlib import sha256
import inspect
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home() / 'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
PIN = '4eab0d8393ca9ccc43f1454e3aaab0e39b9ac7efc59534f51962ec18d1b53bbe'
TARGET = {990, 993, 1015, 1016, 1017, 1018}
CHR = 1048592
H = lambda b: sha256(b).hexdigest()
OFF = lambda bank, pc: 16 + bank * 8192 + (pc & 8191)


def cold_readers(raw):
    """Use the installed139B worker, retaining the old descriptor ABI proof."""
    import inventory_cold_storage_current_1215 as I
    import compose_common_cold_verify_pair_1215 as Current
    import study_common_cold_verify_pair_1215 as CurrentSource
    Lease = I.Actors.Lease
    old, new = Current.images()
    assert raw[Current.AT:Current.AT + 139] == new
    _, exact, program, fit = CurrentSource.program()
    assert exact == new
    bindings = []

    def bind_current(code, bank, stale, segment):
        if segment == 'BB_COLD_PROPOSAL':
            assert bank == 123 and code[Current.AT:Current.AT + 139] == exact
            bindings.append(dict(segment=segment, bank=bank, start=0xaf40,
                bytes=139, SHA256=H(exact), source_reassembled=True))
            return
        assert segment == 'BB_COLD_MAP'
        assert program['images'][segment] == stale['images'][segment]
        instructions = [r for r in program['instructions'] if r['segment'] == segment]
        assert instructions
        for row in instructions:
            pc = row['pc']
            size = CurrentSource.Common.B.SIZES[row['mode']]
            want = program['images'][segment][pc - 0xb9d6:pc - 0xb9d6 + size]
            assert raw[OFF(bank, pc):OFF(bank, pc) + size] == want
        bindings.append(dict(segment=segment, bank=bank, start=0xb9d6,
                             instruction_count=len(instructions), source_reassembled=True))

    source = inspect.getsource(Lease.descriptors)
    old_assert = "assert at(raw,123,pc,len(blob))==blob,(name,'Current compact worker source mismatch')"
    assert source.count(old_assert) == 1
    source = source.replace(old_assert, 'bind_current(raw,123,program,name)')
    scope = dict(vars(Lease), TAIL=TARGET, bind_current=bind_current)
    exec(compile(source, __file__ + '::current_descriptors', 'exec'), scope)
    descriptors = scope['descriptors'](raw)
    with patch.object(Lease, 'TAIL', TARGET):
        mappers = Lease.bounded_mappers(raw)
    assert descriptors['passed'] and mappers['passed']
    observed = set(descriptors['all_observed_pages'])
    for row in mappers['actual_mappers']:
        observed.update(row['pages'])
    assert not TARGET & observed
    return dict(passed=True, worker_bindings=bindings,
        registered_selector_cases=descriptors['registered_owner_selector_CPU_cases'],
        common_mapper_cases=descriptors['actual_mapper_cases'],
        other_mapper_cases=sum(r['actual_CPU_cases'] for r in mappers['actual_mappers']),
        registered_descriptors=descriptors['owners37_43'],
        staged_descriptors=descriptors['staged_typed_descriptors'],
        observed_source_pages=sorted(observed), target_intersections=[],
        source_files={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())
                      for m in (Current, CurrentSource, Lease)},
        scope='Existing initialized seven-owner registry, staged Jay/Steve/MegaGiant descriptors, and bounded9/12-row native cold mappers. No arbitrary descriptor admission.')


def music_readers(raw):
    """Execute complete current public cold loads0..17, guarding every fetch.

    Publisher stubs are inherited from the existing CPU adapter. They do not
    replace any compressed source reader. Available-vblank execution has no
    native visibility, interrupt, cadence or musical-fidelity implication.
    """
    import qualify_deferred_music_boot_1226 as Q
    from py65.devices.mpu6502 import MPU
    Base = Q.Bus
    buses = []

    class GuardBus(Base):
        def __init__(self, *args, **kwargs):
            self.source_reads = Counter()
            self.target_reads = []
            super().__init__(*args, **kwargs)
            buses.append(self)

        def __getitem__(self, address):
            if isinstance(address, int) and address == 0x2007:
                page = self.page
                self.source_reads[page] += 1
                if page in TARGET:
                    self.target_reads.append((page, self.ppu_address & 1023))
                    raise AssertionError(('Candidate page fetched', page, self.ppu_address & 1023))
            return super().__getitem__(address)

    with patch.object(Q, 'Bus', GuardBus):
        ready, reset = Q.execute(raw)
    prefix = raw[Q.C.PREFIX[0]:Q.C.PREFIX[1]]
    mounted = bytes(ready.ram[4][0x1800:0x1c00])
    # The actual initializer changes its copy STA to CMP for independent
    # readback.  Retain that one genuine SMC change in the prepared prefix.
    differences = [(0xd800+i, before, after) for i,(before,after)
                   in enumerate(zip(prefix,mounted)) if before != after]
    assert differences == [(0xdb43,0x91,0xd1)]
    assert reset['PPUDATA_reads'] == 2064 and reset['DB00_entries'] == 1
    assert bytes(ready.ram[4][0x1ff0:0x1ff4]) == Q.C.PREFIX_READY
    rows = []
    for target in range(18):
        m = GuardBus(raw, Q.C.PREFIX_READY, 0xa5, 0x71, True)
        m.ram[4][0x1800:0x1c00] = ready.ram[4][0x1800:0x1c00]
        m.ram[4][0x1ff0:0x1ff4] = Q.C.PREFIX_READY
        m.tags[1] = m[0x145] = 0x8e
        m[0x7307], m[0x771], m[0x139] = 8, 0, 255
        m.mask = 30
        m[0], m[1], m[2], m[3] = 0x37, 0x49, 0x63, 0x85
        c = MPU(memory=m, pc=0xa3e5)
        c.a, c.x, c.y, c.p, c.sp = target, 0x39, 0x67, 0x71, 0xd7
        c.stPushWord(0x5aff)
        stubs = Counter()
        for steps in range(5000000):
            if (c.pc, c.sp) == (0x5b00, 0xd7):
                break
            if c.pc in (0x8092, 0x809a, 0xa03d):
                if c.pc == 0xa03d:
                    assert m.tags[1] == 0xbe
                stubs[c.pc] += 1
                c.pc = (c.stPopWord() + 1) & 65535
                c.processorCycles += 6
                continue
            assert m[c.pc], ('Music BRK', target, hex(c.pc), m.tags)
            c.step()
        else:
            raise AssertionError(('Music source bound', target, hex(c.pc)))
        assert (c.a, c.x, c.y, c.sp) == (target, 0x39, 0x67, 0xd7)
        assert m.tags == [0xfe, 0x8e, 0xe1, 0xff] and m.low == 0
        header = bytes(m.ram[4][0x1ff0:0x1ff4])
        assert header[1:3] == bytes.fromhex('590b')
        if target in (0, 17):
            assert header == bytes.fromhex('53590b81')
        elif target == 16:
            assert header[3] == 0x82 and not c.p & 1
        else:
            assert header[0] != 0 and header[3] == 0x80
        written = {bank:len(m.written[bank]) for bank in range(4, 8)}
        assert target == 16 or written[5] == 8192
        assert sum(m.source_reads.values()) > 1024
        rows.append(dict(tag=target, source_pages=sorted(m.source_reads),
            PPUDATA_reads=sum(m.source_reads.values()), completed_steps=steps,
            output_written_bytes=written, header=header.hex(),
            publisher_stubs={f'{k:04X}':v for k,v in stubs.items()}, target_intersections=[]))
        print('COOP_COLD_MUSIC_ROUTE', H(raw)[:8], target,
              sum(m.source_reads.values()), flush=True)
    union = sorted({p for m in buses for p in m.source_reads})
    assert not TARGET.intersection(union)
    # Each candidate is deliberately injected into the read-only bus selector
    # as an observer negative. None is admitted as a valid source tuple.
    negative = 0
    for page in sorted(TARGET):
        m = GuardBus(raw, Q.C.PREFIX_READY, 0xa5, 0x71, True)
        m.page = page
        try:
            m[0x2007]
        except AssertionError:
            negative += 1
        else:
            raise AssertionError('Candidate read observer missed its negative')
    assert negative == 6
    return dict(passed=True, reset_verified_prefix_bytes=1024,
        reset_source_pages=sorted(ready.source_reads), reset_SMC=differences, routes=rows,
        complete_public_cold_targets=list(range(18)), source_page_union=union,
        observer_rejection_controls=negative, target_intersections=[],
        source_files={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())
                      for m in (Q, Q.C)},
        scope='Complete actual initialized cold0..17 loaders and all their consumed compressed input; mapper tuples, return and readiness checked. Warm paths omit these immutable-source reads. This is source-domain evidence, not music playback or IRQ/NMI qualification.')


def ice_repacking(raw, installed):
    """Current co-op repacks one formerly literal ledger table, IcPosePage."""
    import coop_ice as Ice
    import coop_turtles as Turtles
    from coop_mario_kernel import assemble
    from py65.devices.mpu6502 import MPU
    a = OFF(70,0xc380)
    old = installed[a:a+180]
    tables = bytearray()
    for offset in (0,60,120):
        assert old[offset:offset+30] == old[offset+30:offset+60]
        tables.extend(old[offset:offset+30])
    gateway = Turtles.publication_address()
    normal = assemble(Ice.NORMALIZE,0xc3da)
    render = assemble(Ice.RENDER.replace('PUBLICATION',f'${gateway:04x}'),0xc3e6)
    assert raw[a:a+180] == tables+normal+render.ljust(78,b'\xea')
    hook = bytes.fromhex('20dac3bd80c38d066bbd9ec38d076bbdbcc3')
    assert raw[OFF(62,0xa8fd):OFF(62,0xa8fd)+18] == hook
    mem = bytearray(65536)
    mem[0xa000:0xc000] = raw[OFF(62,0xa000):OFF(63,0xa000)]
    mem[0xc000:0xe000] = raw[OFF(70,0xc000):OFF(71,0xc000)]
    c = MPU(memory=mem)
    native = 0
    for pose in range(60):
        mem[0x5c0b] = pose
        c.pc,c.sp,c.p = 0xa8fd,0xd7,0x71
        for _ in range(30):
            if c.pc == 0xa90f:
                break
            c.step()
        else:
            raise AssertionError('Ice native remapped table bound')
        assert (mem[0x6b06],mem[0x6b07],c.a) == (old[pose],old[60+pose],old[120+pose])
        native += 1
    pages, indices = set(),set()
    partner = 0
    # Counter is used only after LSR/AND6, so its complete period is16.
    for identity in (29,31):
        mem[0x768] = identity
        for attack in range(256):
            mem[0x5dac] = attack
            for counter in range(16):
                mem[0x5da3] = counter
                for pad in range(4):
                    mem[0xdd] = pad
                    for speed in (0,0xff):
                        mem[0x5d9f] = speed
                        for direction in (0,0x40):
                            mem[0x5da2] = direction
                            c.pc,c.sp,c.p,c.x = 0xc3e6,0xd7,0x71,identity
                            for _ in range(50):
                                if c.pc == gateway:
                                    break
                                c.step()
                            else:
                                raise AssertionError('Ice partner table bound')
                            assert c.x < 30
                            assert (mem[9],mem[10]) == (tables[c.x],tables[30+c.x])
                            page = 512+c.a
                            assert page == 712+tables[60+c.x]
                            pages.add(page);indices.add(c.x);partner += 1
    native_pages = {712+v for v in old[120:180]}
    assert native_pages == {712,713,714,715}
    assert pages and pages <= native_pages and not TARGET.intersection(native_pages)
    return dict(passed=True, ledger_table='IcPosePage', old_offset=OFF(70,0xc3f8),
        new_offset=OFF(70,0xc3bc), old_rows=60, new_rows=30,
        exact_source_reassembly=True, current_native_cases=native,
        current_partner_cases=partner, partner_pose_indices=sorted(indices),
        physical_pages=sorted(native_pages), partner_physical_pages=sorted(pages), target_intersections=[],
        source_files={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())
                      for m in (Ice,Turtles)})


def image_review(raw, label, installed):
    import inventory_cold_storage_current_1215 as I
    if raw == installed:
        actors = I.current_tables(raw)
        ice = None
    else:
        ice = ice_repacking(raw,installed)
        # The old ledger's literal60-row check is replaced by the exact
        # representation-aware30-row/native/P2 proof above. No image bytes
        # are changed or projected. All other old binding checks still run.
        original = inspect.getsource
        function = I.Actors.Keepers.current_writers
        source = original(function)
        needle = "if sha256(raw[row['offset']:row['offset']+row['bytes']]).hexdigest()==row['SHA256']"
        assert source.count(needle) == 1
        source = source.replace(needle,"if row['name']=='IcPosePage' or "+needle[3:])
        old_roll = 'assert current==[(0,body),(6,body+2 if pool<4 else 21),(7,367 if pool<4 else 21)]'
        new_roll = 'assert current==[(0,body),(4,body+2 if pool<4 else 21),(5,367 if pool<4 else 21)]'
        assert source.count(old_roll) == 1
        source = source.replace(old_roll,new_roll)
        def equivalent_source(obj):
            return source if obj is function else original(obj)
        with patch.object(inspect,'getsource',equivalent_source):
            actors = I.current_tables(raw)
    assert not actors['other_inherited_actor_domain_intersections']
    remapper = actors['current_Toad_Peach_remapper']
    assert set(remapper['emitted_pages']) == set(range(969, 990)) | set(range(994, 1015))
    assert actors['prior_SMB3_tail_already_reused_by_DK'] == [991, 992]
    return dict(label=label, SHA256=H(raw),
        actors=dict(passed=True, current_table_count=actors['current_table_count'],
            Toad_Peach_cases=remapper['cases'], emitted_pages=remapper['emitted_pages'],
            DK_cold_pages=[991,992], target_intersections=[],
            Roll_current_publication_windows=([0,4,5] if ice else [0,6,7]),
            Roll_all6_pools_actual_publishers_executed=True,
            source_SHA256=H(Path(I.__file__).read_bytes())),
        Ice_repacked_table=ice, cold=cold_readers(raw), music=music_readers(raw))


def run():
    import coop_mario_kernel as K
    import coop_pair_menu as M
    raw = ROM.read_bytes()
    assert H(raw) == PIN
    # Existing authorized pure composition; neither image is written to disk.
    pair = M.compose(K.probe(raw))
    pages = []
    for page in sorted(TARGET):
        at = CHR + page * 1024
        assert raw[at:at + 1024] == pair[at:at + 1024]
        pages.append(dict(page=page, file_half_open=[at,at+1024],
                          bytes=1024, exact_preimage_SHA256=H(raw[at:at+1024])))
    reviews = [image_review(code, label, raw) for code,label in
               ((raw,'installed'),(pair,'current private co-op'))]
    assert ROM.read_bytes() == raw
    return dict(passed=True, source_only=True, current_PIN=PIN,
        private_coop_SHA256=H(pair), pages=pages, candidate_bytes=6144,
        reviews=reviews, allocated_pages=[], ROM_files=0, emulator_runs=0,
        cold_worker_revision='Current139B paired-verify source, not obsolete A902 worker.',
        music_revision='Actual current reset/public0..17 code; no inverse to obsolete generic fetch.',
        storage_conclusion='Six source-retirement candidates exclude the rebound actor/cold/music domains on both images. No storage or executable mount is granted.',
        remaining_gates=[
            'Root review of this exact six-page scope, present owners and exact preimages before granting any source bytes.',
            'Co-op-specific direct CHR publication and native PPU-fetch closure beyond inherited solo publisher domains; the current46 partner code is new and was not added to the old actor-table ledger.',
            'Native combined physical PPU-read census including gameplay poses, all initialized producers, scene changes and interrupts before installation.',
            'A newly funded worker needs its own verified copy/readback, exclusive executable WRAM allocation, failure/interrupt/mapper/stack proof and native qualification.',
            '128KiB WRAM or any new mount remains separate; no new RAM follows from this source exclusion.',
            'Corrupt/raw descriptor tuples and old savestates remain outside the inherited initialized API contract.'])


if __name__ == '__main__':
    print(json.dumps(run(), separators=(',', ':')))
