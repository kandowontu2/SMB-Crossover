"""Bounded Sonic lifecycle and public borrower controls; no ROM writer.

The sound cases are index0/two ticks per hero/kind, never an all-cue proof.
Foreign-entry contracts and their remaining static obligations are explicit.
Only an optional aggregate receipt is written; all CPU fixtures stay in RAM.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import compose_sonic_original_motion_1122 as Motion
import compose_shared_side_c1_forward_1202 as Side
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as H
import check_sonic_shared_audio_1110 as Audio
import compose_shared_nmi_admission_1130 as Gate
import inspect_shared_header_pair_1130 as Headers

P, N, W, B = J.P, J.N, J.W, J.B
ROOT = Path(__file__).resolve().parents[2]
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT = '84cf6c64c37f79eb5e08900e10470b5aaa411f1c4df5e50af0ba7f29a7bad2de'
F79 = 'f79b2e30881832f26692fc0c723798531b8d44ee8b92576135539513808dbe97'
OFFSETS = tuple(range(16))+tuple(range(0x16, 0x20))+tuple(range(0x26, 0x30))+tuple(range(0x78, 0x80))
BASE_BUS, BASE_CPU = W.ControllerBus, J.Strict.Strict
CAPTURES = None


def digest(data):
    return sha256(data).hexdigest()


def point(c):
    return (c.memory.rawtags[(c.pc-0x8000)//8192]
            if c.pc >= 0x8000 else -1, c.pc)


def valid(m):
    return all(bytes(m.ram[b][0x1FE0:0x1FF0]) == m.audit_cookie for b in (2, 3))


def invariant(m, label):
    assert N.get(m, 'SelectedCharacter') == 43, label
    assert valid(m), ('Sonic headers changed', label)
    assert all(m.ram[2][at] == m.ram[2][0x200+at] == 0 for at in OFFSETS), ('44 changed', label)


class ProbeBus(BASE_BUS):
    def __init__(self, bundle):
        super().__init__(bundle)
        raw = bundle['raw']
        self.audit_cookie = raw[Motion.COOKIE_AT:Motion.COOKIE_AT+16]
        meta = Motion.page(raw, 328)
        self.audit_main_pc = int.from_bytes(meta[0x101:0x103], 'little')
        self.audit_ctor_pc = int.from_bytes(meta[58:60], 'little')
        self.audit_phase = 'cold'
        self.audit_point = (-1, 0)
        self.audit_opcode = 0
        self.audit_isr = False
        self.audit_main = None
        self.audit_returns = []
        self.audit_ready_writes = []
        self.audit_directory_reads = Counter()
        self.audit_snapshot_reads = Counter()
        self.audit_consumers = Counter()
        self.audit_ram2_writes = Counter()
        self.audit_borrows = Counter()
        self.audit_selected = Counter()
        self.audit_foreign = False
        self.audit_foreign_writes = 0

    def __getitem__(self, at):
        value = super().__getitem__(at)
        if isinstance(at, int) and 0x8000 <= at <= 0xFFFF and hasattr(self, 'audit_phase'):
            tag = self.rawtags[(at-0x8000)//8192]
            off = at & 8191
            if tag == 2 and off in (0x103A, 0x103B):
                self.audit_directory_reads[self.audit_phase, *self.audit_point,
                    self.audit_opcode, off, valid(self)] += 1
            if tag == 2 and 0x200 <= off < 0x2B8 and self.audit_isr:
                self.audit_snapshot_reads[self.audit_phase, *self.audit_point, off] += 1
        return value


class ProbeCPU(BASE_CPU):
    def step(self):
        m, pc = self.memory, self.pc
        if not isinstance(m, ProbeBus):
            return super().step()
        here = point(self)
        m.audit_point = here
        m.audit_opcode = m[pc]
        owned = N.get(m, 'SelectedCharacter') == 43 and valid(m)
        if owned and here == (3, m.audit_main_pc):
            assert not m.audit_main, 'Unexpected nested HostMain'
            ready, epoch = m.ram[2][0x119:0x11B]
            if not ready:
                assert not epoch, 'Ready0/HaveEpoch must pair at HostMain entry'
            m.audit_main = dict(entry_Ready=ready, entry_HaveEpoch=epoch,
                stop=(m[0x101+self.sp]+256*m[0x102+self.sp]+1, self.sp+2),
                constructed=False, snapshot_stores=0, first_snapshot=None)
        if m.audit_main and (pc, self.sp) == tuple(m.audit_main['stop']):
            row = dict(m.audit_main)
            row['AXYP_SP_PC'] = [self.a, self.x, self.y, self.p, self.sp, pc]
            if row['constructed']:
                assert row['snapshot_stores'] >= 184, ('Ctor returned before full first snapshot', row)
            m.audit_returns.append(row)
            m.audit_main = None
        if owned and m.audit_isr and here in ((3, m.audit_main_pc), (3, m.audit_ctor_pc), (3, 0xBCE3)):
            m.audit_consumers[here] += 1
        if owned and CAPTURES is not None and here in ((3, 0xBF16), (3, 0xBF18), (2, 0xD58F)) and (
                here != (2, 0xD58F) or m.ram[2][0x11A] == 1):
            if here not in CAPTURES:
                CAPTURES[here] = H.clone(self)
        nw, nr = len(m.writes), len(m.ram_writes)
        header_before = valid(m)
        result = super().step()
        if m.audit_phase != 'cold':
            m.audit_selected[m.audit_phase, m[0x6002]] += 1
            for at, value in m.writes[nw:]:
                if at in (0x5115, 0x5116) and value in (2, 3):
                    m.audit_borrows[m.audit_phase, m[0x6002], *here, at, value] += 1
        for bank, at, value in m.ram_writes[nr:]:
            if bank != 2:
                continue
            if m.audit_phase != 'cold':
                m.audit_ram2_writes[m.audit_phase, m[0x6002], *here, at, value] += 1
            if m.audit_foreign and at < 0x900:
                assert not header_before, ('Foreign low-state overwrite before invalidation', here, at)
                m.audit_foreign_writes += 1
            if at in (0x119, 0x11A):
                m.audit_ready_writes.append([m.audit_phase, *here, at, value,
                    m.ram[2][0x119], m.ram[2][0x11A], valid(m)])
            if owned and at == 0x119 and value == 1:
                assert m.audit_main, ('Ctor published outside HostMain', here)
                m.audit_main['constructed'] = True
            if m.audit_main and 0x200 <= at < 0x2B8:
                m.audit_main['snapshot_stores'] += 1
                if m.audit_main['first_snapshot'] is None:
                    m.audit_main['first_snapshot'] = list(here)
        return result


@contextmanager
def context():
    with patch.object(W, 'ControllerBus', ProbeBus), patch.object(J.Strict, 'Strict', ProbeCPU), J.strict_context():
        yield


def run(c, stop, bound=500000):
    for _ in range(bound):
        if (c.pc, c.sp) == stop:
            return c
        c.step()
    raise AssertionError(('CPU bound', point(c), c.sp, stop))


def call(m, tag, target):
    m[0x16A] = 0
    m[0x16C:0x16E] = target.to_bytes(2, 'little')
    c = N.NesMPU(memory=m, pc=0x15A)
    c.a, c.x, c.y, c.p, c.sp = tag, 71, 109, 0x31, 224
    c.stPushWord(0x5AFF)
    return run(c, (0x5B00, 224), 4000000)


def public(m, row):
    return call(m, 193, 0xB08C+3*row)


def nmi(m, lag=False):
    N.put(m, NmiDisable=255 if lag else 0)
    c = N.NesMPU(memory=m, pc=0x5B00)
    c.a, c.x, c.y, c.p, c.sp = 0xAD, 23, 61, 0x31, 224
    c.nmi()
    run(c, (0x5B00, 224), 300000)
    assert (c.a, c.x, c.y, c.p, c.sp) == (0xAD, 23, 61, 0x31, 224)
    return c


def borrowers(raw):
    m = P.start(raw, 'SONIC')
    invariant(m, 'start')
    m.audit_phase = 'game_NMI'
    for lag in (False, True):
        nmi(m, lag)
        invariant(m, ('game NMI', lag))
    m.audit_phase = 'sound_menu'
    N.put(m, OperMode=0, CrossoverMenuState=8, Mirror_PPUMASK=0, DisableScreenFlag=1)
    N.invoke(m, 'SoundTestEnter')
    N.put(m, CrossoverMenuState=8)
    count = 0
    for hero in range(37):
        for kind in (0, 1):
            N.put(m, SoundTestHero=hero, SoundTestKind=kind, SoundTestIndex=0,
                  CrossoverMenuPressed=128, VRAM_Buffer1_Offset=0)
            N.invoke(m, 'SoundTestInput')
            for _ in range(2):
                P.O.Profile.normal_nmi(m)
            invariant(m, ('playing', hero, kind))
            N.put(m, CrossoverMenuPressed=16, VRAM_Buffer1_Offset=0)
            N.invoke(m, 'SoundTestInput')
            invariant(m, ('stop', hero, kind))
            count += 1
    assert not m.audit_ram2_writes, ('Borrower RAM2 writes', m.audit_ram2_writes)
    return dict(passed=True, sound_hero_kind_cases=count, sound_NMI_ticks=count*2,
        gameplay_normal_and_lag_NMIs=2, physical_RAM2_writes=0,
        temporary_selected_owners=sorted({owner for phase, owner in m.audit_selected if phase == 'sound_menu'}),
        RAM2_RAM3_mapper_borrows=[list(k)+[v] for k, v in m.audit_borrows.items()],
        scope='All37 heroes, music/SFX kind, cue index0, two ticks, then stop. Not all tracks/cues or arbitrary audio states.')


def pending_nmi(raw):
    seed = P.start(raw, 'SONIC')
    rows = []
    for previous in (0, 25):
        for lag in (False, True):
            for shadow, physical in ((2, 2), (3, 3), (2, 3), (3, 2)):
                m = N.fork(seed)
                m.audit_phase = 'pending_NMI'
                m.raw_page(2, physical)
                N.put(m, CurrentBankC=shadow)
                m[0x727D] = previous
                H.clear(m)
                c = nmi(m, lag)
                invariant(m, (previous, lag, shadow, physical))
                assert not m.ram_writes
                rows.append([previous, lag, shadow, physical, c.processorCycles])
    return dict(passed=True, cases=len(rows), rows=rows, physical_RAM2_writes=0,
        scope='Directed previous25 full-retirement and software/hardware C-map gaps; no whole-Main continuation claim.')


def lifecycle(raw):
    global CAPTURES
    CAPTURES = {}
    m = P.start(raw, 'SONIC')
    invariant(m, 'lifecycle cold')
    assert any(row['constructed'] for row in m.audit_returns)
    cold_returns = list(m.audit_returns)
    m.audit_phase = 'Fresh'
    assert m.ram[2][0x119] == m.ram[2][0x11A] == 1
    public(m, 15)
    assert m.ram[2][0x119] == m.ram[2][0x11A] == 0
    transient = [row for row in m.audit_ready_writes if row[-1] and row[5:7] == [0, 1]]
    assert transient, 'Expected adjacent Fresh stores transient'
    m.audit_phase = 'post_Fresh_Main'
    public(m, 0)
    assert m.ram[2][0x119] == 1
    assert m.audit_returns[-1]['constructed'] and m.audit_returns[-1]['snapshot_stores'] >= 184
    captures, CAPTURES = CAPTURES, None
    assert {(3, 0xBF16), (3, 0xBF18), (2, 0xD58F)} <= set(captures)
    interrupt_rows = []
    for site, seed in sorted(captures.items()):
        for kind in ('IRQ', 'NMI'):
            c = H.clone(seed)
            state = c.memory
            state.audit_phase = 'ctor_or_Fresh_ISR'
            state.audit_isr = True
            state.audit_snapshot_reads.clear()
            state.audit_consumers.clear()
            H.clear(state)
            stop = c.pc, c.sp
            before = tuple(bytes(state.ram[2][a:a+0xB8]) for a in (0, 0x200))
            old_regs = (c.a, c.x, c.y, c.p, c.sp)
            entry_nmi_disable = N.get(state, 'NmiDisable')
            if kind == 'IRQ':
                assert not c.p & 4, 'Genuine seam must admit IRQ'
                c.irq()
            else:
                assert N.get(state, 'NmiDisable') == 255 or site == (2, 0xD58F)
                c.nmi()
            run(c, stop, 300000)
            assert (c.a, c.x, c.y, c.p, c.sp) == old_regs
            assert not state.audit_snapshot_reads and not state.audit_consumers
            assert not state.ram_writes
            assert before == tuple(bytes(state.ram[2][a:a+0xB8]) for a in (0, 0x200))
            state.audit_isr = False
            if state.audit_main:
                main = state.audit_main
                run(c, tuple(main['stop']))
                assert main['constructed'] and main['snapshot_stores'] >= 184
            interrupt_rows.append(dict(site=list(site), kind=kind,
                NmiDisable_entry=entry_nmi_disable,
                NmiDisable_after=N.get(state, 'NmiDisable'),
                Snapshot_reads=0, public_or_Restore_consumers=0, private_WRAM_writes=0))
    directory_reads = [list(k)+[v] for k, v in m.audit_directory_reads.items()]
    # The actual cold readback compares these bytes; it does not fetch a ctor.
    assert all(row[0] == 'cold' and row[3] == 0xD1 and not row[5] for row in directory_reads), directory_reads
    kernel = Motion.kernel(raw)
    ctor = int.from_bytes(Motion.page(raw, 328)[58:60], 'little')
    literal = [(0xA000+i, kernel[i]) for i in range(len(kernel)-2)
        if kernel[i] in (0x20, 0x4C) and int.from_bytes(kernel[i+1:i+3], 'little') == ctor]
    assert literal == [(0xBDB8, 0x20)]
    assert kernel[0x1DBB:0x1DBE] == bytes.fromhex('ad1ac1')
    services = [int.from_bytes(Motion.page(raw, 328)[0x101+3*r:0x103+3*r], 'little') for r in range(38)]
    assert ctor not in services
    return dict(passed=True, cold_HostMain_returns=len(cold_returns),
        cold_constructed_returns=[r for r in cold_returns if r['constructed']],
        Fresh_then_Main_return=m.audit_returns[-1], valid_header_Fresh_transient=transient,
        Ready_contract='Ready0 implies HaveEpoch0 at genuine HostMain entry/Fresh return; adjacent Fresh stores have a non-consumed transient.',
        first_full_snapshot_before_constructed_HostMain_return=True,
        ISR_cuts=interrupt_rows, metadata_constructor=ctor,
        metadata_D03A_D03B_reads=directory_reads,
        kernel_literal_constructor_calls=literal,
        constructor_not_in_38_service_rows=True,
        metadata_contract='D03A/B is an offline descriptor. Observed reads are cold byte readback only; source HostMain calls BEBB literally. Literal census alone is not a complete indexed/indirect reader proof.')


def foreign_transition(raw):
    m = P.start(raw, 'SONIC')
    invariant(m, 'before foreign')
    m.audit_phase, m.audit_foreign = 'foreign_common_loader', True
    N.put(m, SelectedCharacter=37, OperMode=1, FamilyMainCommit=1,
          DisableScreenFlag=1, Mirror_PPUMASK=0, NmiDisable=255)
    call(m, 193, 0xB013)
    assert m.audit_foreign_writes and not valid(m)
    count = m.audit_foreign_writes
    m.audit_foreign = False
    N.put(m, SelectedCharacter=43, OperMode=1, FamilyMainCommit=1,
          DisableScreenFlag=1, Mirror_PPUMASK=0, NmiDisable=255)
    call(m, 193, 0xB013)
    invariant(m, 'Sonic reload')
    return dict(passed=True, directed_foreign_owner=37, low_state_writes=count,
        all_after_Sonic_header_invalidation=True, Sonic_reload_zeroes_both_domains=True,
        scope='Actual current C1:B013 forced-blank scene path; not controller-driven menu switching or every foreign loader.')


def bindings(raw):
    code = Audio.Asm.assemble(Audio.SOURCE.read_text(), {'AUDIO': (Audio.START, Audio.END-Audio.START)})['images']['AUDIO']
    assert raw[Audio.OFFSET:Audio.OFFSET+len(code)] == code
    for at, old, new, label in Gate.changes():
        assert raw[at:at+len(new)] == new
    for pc, old, new, label in Headers.changes()[0]:
        assert raw[Headers.off(65, pc):Headers.off(65, pc)+len(new)] == new
    kernel = Motion.kernel(raw)
    packet = b''.join(Motion.page(raw, page) for page in Motion.COOKIE_PAGES)
    cookie = raw[Motion.COOKIE_AT:Motion.COOKIE_AT+16]
    assert cookie == bytes.fromhex('a72b01')+sha256(packet).digest()[:13]
    paths = [Path(__file__), Path(J.__file__), Path(J.Strict.__file__), Path(P.__file__),
        Path(N.__file__), Path(P.O.UI.F.__file__), Path(H.__file__), Path(Motion.__file__),
        Path('tools/audit/arthur_cache_host_controls_v1.py'), Audio.SOURCE,
        Path(Audio.__file__), Path(Audio.Asm.__file__), Path(Gate.__file__), Path(Headers.__file__)]
    contracts = ['tools/reference/sonic_public_admission_1110.s',
        'tools/reference/sonic_sms_native_host_services_1110.py',
        'tools/reference/sonic_sms_native_frame_bridge_1110.py',
        'tools/reference/wwf_roster_native_support_v1.s',
        'tools/reference/wwf_first_hogan_owner_v2.s',
        'tools/reference/contra_force_loader_checkpoint_v1.s',
        'tools/audit/arthur_cache_loader.s', 'tools/audit/quickman_wram_loader_v4.s',
        'tools/audit/ff_wram_loader_v3.s', 'src/reset.s', 'src/sound_test.s', 'src/roster_audio.s']
    paths += [ROOT/path for path in contracts]
    candidate_source = ROOT/'tools/audit/compose_shared_sonic_snapshot_activation_1202.py'
    if candidate_source.exists():
        paths.append(candidate_source)
    for cls in BASE_CPU.__mro__:
        module = sys.modules.get(cls.__module__)
        if getattr(module, '__file__', None):
            paths.append(Path(module.__file__))
    bundle = W.Symbols.bundle()
    symbols = json.dumps(dict(syms=bundle['syms'], segs=bundle['segs']), sort_keys=True, separators=(',', ':')).encode()
    return dict(ROM_SHA256=digest(raw), kernel_SHA256=digest(kernel),
        complete13_page_packet_SHA256=digest(packet), cookie=cookie.hex(),
        linked_symbol_tables_SHA256=digest(symbols),
        source_SHA256={p.resolve().relative_to(ROOT).as_posix()
            if p.resolve().is_relative_to(ROOT) else p.resolve().as_posix(): digest(p.read_bytes()) for p in paths},
        source_contracts=contracts,
        foreign_writer_gate_contract='Selected43 public C1 admits only the Sonic full-cookie services; native D7 rejects43. Foreign motor ownership and invalidate-before-overwrite are required. Source references document CF/WF/Arthur/Quick/FF gates; this helper independently executes the common-owner foreign transition only.')



REUSED_SOURCE_SHA256 = 'c596f506f1df65be3e11fb20ea384b8ac1ea3dbffabc4d2b7af17b5300011105'
REUSED_RECEIPT_SHA256 = 'c0c4e245175936a9e2ffe8dd4fe5ea42b378eebe3ccc825c25f199e15db2477c'
REUSED_AST = {
    "top:1": "356e6775028bc09e699d8b986887aaebc5e3e8e414a507fe911e3ba7da1264d9",
    "top:2": "f0f8efc58da939cb5ff4e4496324f7833df197bbf0cff9bb8f65df2f530254f9",
    "top:3": "a510406c1fa6f159ec004f4ead0d836747696bf4154e0a5daee8abdfbd9829f0",
    "top:4": "0a2048ef5f409122b51c2989c97dd4e292aec84722c92d07265e85bb16aea7b8",
    "top:5": "211ee42757705c7e350e70e36b762987a737f5e9c268f2a343e2dbfcb8fbea75",
    "top:6": "59051b17634cdcb5a576ceb58fdc0a4e5652ed3b60d66667e92ddefd931abeca",
    "top:7": "f7252e3c1dbe1d5edf1f34c020a58a05b55f706b2c1d9479eae91f9a9d4be275",
    "top:8": "4337bb2ad9c9b8e6d80fa1b5afcef1e5d4531beaa533830f57d17fa8c1fbfed0",
    "top:9": "a625653a6e7d06922417f5350035cd4bafc2d1fa69d78566f6e2cd3ec2818878",
    "top:10": "8502e989877a1a7a83ef0e69679e74a48e6ecb04310832b736c70a51912be7e9",
    "top:11": "7979384da6fdff989222ee695a5e9fa9a43329b7d86d2b61b5aee5c0ac1bc3be",
    "top:12": "2115dab317b462cd99b00ea45a0a06aaeb074c775dd5153e2d5ba2dc7417ca7a",
    "top:13": "1cc64b06c6930514c9b22e39fe02821b6448afa4baead29e89a82355ddb9c4e8",
    "top:14": "e9e513810c17f54fb9509f3fdd3003b21678e1763f3e4e5e896c20e5ca85374d",
    "top:15": "aadd0be130352db0b8bf9f139276238ad9c1f9045380a2a3720366c9a5a8e4fd",
    "top:16": "eb67b86d8336566540b409ba0c32fef8180787e1035c7c48620cda0a25220996",
    "top:17": "54984a8c5ee3afca40c43588fccd6a196361c5bd0f3a143eae021f3097225f2c",
    "top:18": "911beb304bb9d3dd5ef1161386592714b62f2ef43e1152487f357d60c04cd08b",
    "top:19": "18109d023098274fd61968359f50b6ea8f1c191efbbf1917b9e6fc9bcd738597",
    "top:20": "fe136c5e1971317ee7cf0ded89fdeafeb0801cb5d4a37cf43b6f5c7ca4d97c25",
    "top:21": "be45b82b6d2dd2bb0f635f259faf1231c6c4af57d8d37447a8df65fb0cbe9108",
    "top:22": "bf19f6fe528f8469c7810d332f89b3a581ef355657088e485d96e170eb176001",
    "top:23": "c7bf457262f09aea41433ce9325b209a1b494dc2ec726f271257ca8223d1926a",
    "definition:digest": "21d8a89596629f71df9d71b206509064d2c15dbd466f68c9f628eeb312d0232b",
    "definition:point": "361993223a114dec7c858559ef2a6a4ef7f697fb10a487f3021a9f1368402ad5",
    "definition:valid": "f636474e40c19f4533f083d20c6d97e33b57c2a2f20305c70bd4d2d6c7334750",
    "definition:invariant": "9a39f7657027227776723f29d1005371c47c17da634cda0a6a02565361d358ba",
    "definition:ProbeBus": "601223fa22c93b9ff734d89b0ec38dd9932cfcf9fadb94a2fddacedeee9325e6",
    "definition:ProbeCPU": "2ca0d10da84526f7e1bf3c35baf8ce3503581627cc3c79df8e85f4185f4311f1",
    "definition:context": "f31eb61a6aadb55a3b9158a68287895039d8049f00d04114d2b5757e680d131c",
    "definition:run": "7fe7691a47b1ddd711c5fd8ea2ba9a12ca09fe765942b2404e39126602b10b2d",
    "definition:call": "9fc2f44697fe6366d628b8e7f0cb434f96359f90613ca39d1439d7016bd7859f",
    "definition:public": "059f43d446c52ad855dc83ba10d0ae9a5888aa2baf45288f387544cf5c903486",
    "definition:nmi": "5fa78e1a659432cc5058b714d688c02105bde9c03dc5ec33a06260d0dd982507",
    "definition:borrowers": "cad2b18b9beb9e486628d90bac1d23d811e7339a4c7a5e05dcd5f0976ea3f725",
    "definition:pending_nmi": "73d30d5f362ca0b1297ae644d6c85709adf791455938c759423a763d77d451b8",
    "definition:lifecycle": "970ccd07a482f1387f169a9a5fc2d352672269fedb8621a26f782bd2e5bc57aa",
    "definition:foreign_transition": "766e0d4363916583ab2402abd0f25d7c3571d64aaa53b8455ce98d343538bad7",
    "definition:bindings": "176ca5ebffd0694a7694c5b2bbe3216f0f484287b7fa5bb3a359896015410655"
}
REAL_SAVE_COUNTS = {
    'a72b01f3b091ef889ed6652f0b7870c1': 184,
    'a72b0198167db2c5b20c06ad40826f9f': 142,
}
REAL_COMPLETIONS = None


def real_state(main):
    main.setdefault('real_save_pending', None)
    main.setdefault('real_save_returns', [])
    main.setdefault('real_proof_recorded', False)
    return main


def require_real_save(c):
    m = c.memory
    main = m.audit_main
    if not main or (c.pc, c.sp) != tuple(main['stop']) or not main['constructed']:
        return
    real_state(main)
    assert main['real_save_pending'] is None, 'Real SaveFrame has not returned'
    completed = [row for row in main['real_save_returns'] if row['after_ctor']]
    assert completed, 'Ctor returned without a completed real BCC4 SaveFrame'
    expected = REAL_SAVE_COUNTS[m.audit_cookie.hex()]
    assert all(row['stores'] == expected and row['return_PC'] == 0xBBCC
               and row['return_SP'] == row['entry_SP']+2 for row in completed)
    if not main['real_proof_recorded']:
        real_stores = sum(row['stores'] for row in main['real_save_returns'])
        activation_stores = main['snapshot_stores']-real_stores
        assert activation_stores == (0 if expected == 184 else 184)
        REAL_COMPLETIONS.append(dict(phase=m.audit_phase, expected_stores=expected,
            activation_and_real_snapshot_stores=main['snapshot_stores'],
            activation_snapshot_stores=activation_stores, real_snapshot_stores=real_stores,
            real_SaveFrame_returns=completed))
        main['real_proof_recorded'] = True


class LifecycleCPU(ProbeCPU):
    """Extra lifecycle observations; the reused ProbeCPU stays byte/AST exact."""
    def step(self):
        m = self.memory
        if not isinstance(m, ProbeBus):
            return super().step()
        main = m.audit_main
        if main:
            real_state(main)
            here = point(self)
            if here == (3, 0xBCC4):
                assert main['real_save_pending'] is None
                ret = m[0x101+self.sp]+256*m[0x102+self.sp]+1
                assert ret == 0xBBCC, ('Sole real SaveFrame caller', hex(ret))
                main['real_save_pending'] = dict(entry_SP=self.sp, stop=(ret, self.sp+2),
                    stores=0, first_store=None, after_ctor=main['constructed'])
            pending = main['real_save_pending']
            if pending and here == (3, pending['stop'][0]) and self.sp == pending['stop'][1]:
                expected = REAL_SAVE_COUNTS[m.audit_cookie.hex()]
                assert pending['stores'] == expected, ('Real SaveFrame writes', pending, expected)
                done = dict(pending, return_PC=self.pc, return_SP=self.sp)
                done.pop('stop')
                main['real_save_returns'].append(done)
                main['real_save_pending'] = None
            require_real_save(self)
        pending = main.get('real_save_pending') if main else None
        start = len(m.ram_writes)
        store_site = point(self)
        result = super().step()
        if m.audit_main:
            real_state(m.audit_main)
        if pending:
            for bank, at, value in m.ram_writes[start:]:
                if bank == 2 and 0x200 <= at < 0x2B8:
                    pending['stores'] += 1
                    if pending['first_store'] is None:
                        pending['first_store'] = list(store_site) + [at]
        return result


def verified_lifecycle(raw):
    global REAL_COMPLETIONS
    original_run = run
    def checked_run(c, stop, bound=500000):
        result = original_run(c, stop, bound)
        if isinstance(c.memory, ProbeBus):
            require_real_save(c)
        return result
    REAL_COMPLETIONS = []
    try:
        with patch.object(N, 'NesMPU', LifecycleCPU), \
                patch.object(P.O.UI.F, 'NesMPU', LifecycleCPU), \
                patch.dict(globals(), {'run': checked_run}):
            result = lifecycle(raw)
        result.pop('first_full_snapshot_before_constructed_HostMain_return')
        result['first_real_BCC4_SaveFrame_completed_before_constructed_HostMain_return'] = True
        result['real_SaveFrame_expected_writes'] = REAL_SAVE_COUNTS[raw[Motion.COOKIE_AT:Motion.COOKIE_AT+16].hex()]
        result['real_SaveFrame_ctor_return_controls'] = REAL_COMPLETIONS
        result['activation_sync_is_not_counted_as_real_SaveFrame'] = True
        for row in result['cold_constructed_returns']+[result['Fresh_then_Main_return']]:
            row['first_snapshot_any'] = row.pop('first_snapshot')
        return result
    finally:
        REAL_COMPLETIONS = None


def validate_reuse(reuse, images):
    import ast
    assert reuse['receipt_SHA256'] == REUSED_RECEIPT_SHA256
    proof = reuse['proof']
    assert proof['passed'] and set(proof['images']) == {name for name, _ in images}
    tree = ast.parse(Path(__file__).read_text())
    current = {}
    for i, node in enumerate(tree.body):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign)):
            key = 'top:'+str(i)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            key = 'definition:'+node.name
        else:
            continue
        current[key] = digest(ast.dump(node, include_attributes=False).encode())
    assert all(current.get(key) == value for key, value in REUSED_AST.items()), 'Reused source AST changed'
    # The original23 import/constant nodes stay at their original positions.
    # New top-level declarations cannot silently rebind any old dependency.
    original_names = set()
    for i, node in enumerate(tree.body):
        if 'top:'+str(i) not in REUSED_AST:
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            original_names.update(alias.asname or alias.name.split('.')[0] for alias in node.names)
        else:
            original_names.update(child.id for child in ast.walk(node)
                                  if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store))
    for i, node in enumerate(tree.body):
        if 'top:'+str(i) in REUSED_AST:
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = {alias.asname or alias.name.split('.')[0] for alias in node.names}
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            names = {child.id for child in ast.walk(node)
                     if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store)}
        else:
            continue
        assert not names & original_names, ('New declaration rebinds reused dependency', names)
    own = Path(__file__).resolve().relative_to(ROOT).as_posix()
    for name, image in images:
        previous = proof['images'][name]['bindings']
        current_binding = bindings(image)
        assert previous['ROM_SHA256'] == digest(image)
        old_sources, new_sources = dict(previous['source_SHA256']), dict(current_binding['source_SHA256'])
        assert old_sources.pop(own) == REUSED_SOURCE_SHA256
        new_sources.pop(own)
        assert old_sources == new_sources, 'Reused dependency bytes changed'
        assert {k:v for k,v in previous.items() if k != 'source_SHA256'} == {
            k:v for k,v in current_binding.items() if k != 'source_SHA256'}
    return dict(previous_receipt_SHA256=REUSED_RECEIPT_SHA256,
        previous_checker_SHA256=REUSED_SOURCE_SHA256,
        reused_stages=['borrowers', 'pending_NMI', 'foreign_transition'],
        exact_original_function_class_and_top_level_AST=True,
        no_new_top_level_dependency_rebinding=True, all_other_dependencies_exact=True,
        original_AST_SHA256=REUSED_AST)


def qualify(raw, candidate=None, reuse=None):
    raw = bytes(raw)
    assert digest(raw) in (PARENT, F79)
    images = [('parent', raw)]
    if candidate is not None:
        images.append(('candidate', bytes(candidate)))
    reused = validate_reuse(reuse, images) if reuse is not None else None
    results = {}
    with context():
        for name, image in images:
            before = bindings(image)
            previous = reuse['proof']['images'][name] if reuse is not None else None
            results[name] = dict(bindings=before, lifecycle=verified_lifecycle(image),
                borrowers=previous['borrowers'] if previous else borrowers(image),
                pending_NMI=previous['pending_NMI'] if previous else pending_nmi(image),
                foreign_transition=previous['foreign_transition'] if previous else foreign_transition(image))
            assert bindings(image) == before, 'Proof sources changed during run'
            print('SONIC44_LIFECYCLE_IMAGE '+json.dumps(dict(image=name, ROM=digest(image), passed=True)), flush=True)
    return dict(passed=True, source_CPU_only=True, Mesen=False, ROM_copies=0, captures=0,
        images=results, strict_unknown_and_KIL_guard=True, stage_reuse=reused,
        qualified_complete_writer_invariant=False,
        unclosed_edges=[
            'Combine with the component packet indexed/indirect writer closure and independent constructor/extent ingress review.',
            'Literal constructor census and observed metadata reads alone do not prove every possible indexed/indirect reader.',
            'Foreign loader contracts are source-bound references; only the common-owner transition is independently executed here.',
            'Sound coverage is cue0/two ticks per hero/kind; no all-cue or arbitrary audio-state extrapolation.',
            'Detached/internal entries and corrupted pointer/SMC states are outside the real public ownership contract.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--with-candidate', action='store_true')
    parser.add_argument('--reuse', type=Path)
    args = parser.parse_args()
    raw = ROM.read_bytes()
    assert digest(raw) == PARENT
    candidate = None
    if args.with_candidate:
        import compose_shared_sonic_snapshot_activation_1202 as Candidate
        candidate = Candidate.compose(raw)
    reuse = None
    if args.reuse is not None:
        previous = args.reuse.read_bytes()
        reuse = dict(proof=json.loads(previous), receipt_SHA256=digest(previous))
    result = qualify(raw, candidate, reuse)
    if args.output is not None:
        output = args.output.resolve()
        assert output.is_relative_to((ROOT/'build').resolve()) and output != (ROOT/'build').resolve()
        output.mkdir(parents=True, exist_ok=True)
        path = output/'receipt.json'
        assert not path.exists() or args.reuse is not None and path.resolve() == args.reuse.resolve()
        path.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print('SONIC44_LIFECYCLE_PROOF '+json.dumps(dict(passed=True,
        images={name: row['bindings']['ROM_SHA256'] for name, row in result['images'].items()},
        checker_SHA256=digest(Path(__file__).read_bytes()),
        qualified_complete_writer_invariant=False), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
