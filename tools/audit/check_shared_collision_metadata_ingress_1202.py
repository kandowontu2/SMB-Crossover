"""Independent source/ingress review of the collision metadata prefix.

No ROM, receipt or fixture writer. This supplements the primary finite,
callback, dead-stack continuation and IRQ/NMI checker; it does not replace it.
The source-valid mapper/pointer contracts are retained, not arbitrary pointers.
"""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_collision_metadata_1202 as C
import compose_shared_empty_sfx_mix_current_1202 as Audio
import check_shared_callback_joint_1130 as J
import check_shared_nmi_admission_1130 as Nmi
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Header
import profile_current_cpu_pages_1130 as P

ROOT = Path(__file__).resolve().parents[2]
COMPOSER = 'de0f6a71f6b2a45a2b249ef1ed1690e070e1bdb100e164fb6d2a55ee6455c3b9'
H = lambda data: sha256(data).hexdigest()
off = lambda bank, pc: 16+(bank & 127)*8192+(pc & 8191)


def qualify(raw, candidate=None):
    raw = bytes(raw)
    assert H(Path(C.__file__).read_bytes()) == COMPOSER
    assert H(raw) in (C.PARENT, C.CURRENT_PARENT)
    image = C.compose(raw) if candidate is None else bytes(candidate)
    assert image == C.transform(raw) and C.inverse(image, raw) == raw
    C.ownership(raw)  # Includes the FULL skipped FC bank, not just its veneer.
    bundle = J.W.Symbols.bundle()
    inside = lambda t: C.START < t < C.END
    changed = lambda t: C.START <= t < C.END or C.BOX_HOOK <= t < C.BOX_HOOK+3
    near, relative, far, literals, readers, indexed, aliases = [], [], [], [], [], [], []
    fixed = (119, 120, 125, 126, 127)
    rdops = (0xad,0xae,0xac,0x2c,0xcd,0xec,0xcc,0x6d,0x2d,0x0d,0x4d,0xed,0x8d,0x8e,0x8c)
    ixops = (0xbd,0xb9,0xbc,0xbe,0xdd,0xd9,0x1d,0x19,0x3d,0x39,0x5d,0x59,0x7d,0x79,0xfd,0xf9,0x9d,0x99)
    for bank in range(128):
        q = raw[off(bank, 0xa000):off(bank, 0xa000)+8192]
        origin = 0x8000 if bank == 126 else 0xe000 if bank in (119,120,125,127) else 0xa000
        for i in range(8190):
            t = q[i+1] | q[i+2] << 8
            if bank in (66,*fixed) and q[i] in (0x20,0x4c,0x6c) and changed(t):
                near.append((bank,origin+i,q[i],t))
            if bank == 66 and q[i] in (0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                dest = origin+i+2+int.from_bytes(q[i+1:i+2], 'little', signed=True)
                if inside(dest) and not C.START <= origin+i < C.END:
                    relative.append((origin+i,dest))
            if q[i+2] == 0xc2 and inside(q[i] | q[i+1] << 8):
                literals.append((bank,i))
            if bank in (66,*fixed) and q[i] in rdops and changed(t):
                readers.append((bank,origin+i,q[i],t))
            if bank in (66,*fixed) and q[i] in ixops and any(
                    t <= lo+n-1 and t+255 >= lo for lo,n in ((C.START,219),(C.BOX_HOOK,3))):
                indexed.append((bank,origin+i,q[i],t))
            if q[i] in (0x20,0x4c,0x6c) and 0xc000 <= t < 0xe000 and changed(0xa000+(t & 8191)):
                aliases.append((bank,origin+i,q[i],t))
        for i in range(8177):
            if (q[i] == q[i+5] == q[i+10] == 0xa9 and q[i+2:i+5] == bytes.fromhex('8d6c01')
                    and q[i+7:i+10] == bytes.fromhex('8d6d01') and q[i+11] == 0xc2
                    and changed(q[i+1] | q[i+6] << 8)):
                far.append((bank,i))
    assert near == [(66,0xb235,0x4c,0xb2d3),(66,0xb23c,0x4c,0xb2d3)]
    assert not relative and not far and not literals
    assert readers == [(66,0xacf1,0xad,0xb29d)]
    assert raw[off(66,0xacef):off(66,0xacef)+6] == bytes.fromhex('b907ad9db204')
    assert indexed == [(66,0xaef2,0xb9,0xb224),(66,0xbbe1,0x3d,0xb1bd),
        (66,0xbc51,0x79,0xb1bd),(66,0xbcbc,0xbc,0xb1bd),
        (66,0xbda0,0xbc,0xb1bd),(66,0xbdea,0xbd,0xb1bd),
        (125,0xfdf9,0xd9,0xb14a),(126,0x806c,0x99,0xb1c9),(127,0xfdf9,0xd9,0xb14a)]
    for pc in (0xbbe1,0xbc51,0xbcbc,0xbda0,0xbdea):
        assert raw[off(66,pc+1):off(66,pc+4)] == bytes.fromhex('bdb104')
    assert raw[off(126,0x806b):off(126,0x806b)+3] == bytes.fromhex('4c99c9')
    # Named data regions, not decoded instructions. Their exact current bytes
    # are bound by the complete parent hash; no historical asset rebuild claim.
    assert J.W.address(bundle,'SelectNameTable') == 0xae1b
    assert J.W.location(bundle,'SelectNameTable') == off(66,0xae1b)
    assert J.W.address(bundle,'BassWaterDpcm') <= 0xfdf9 < J.W.address(bundle,'BassWaterDpcmEnd')
    assert '.incbin "chr/raw/roster-expansion-menu.bin"' in (ROOT/'src/character_select.s').read_text()
    assert '.incbin "audio/bass/water-shield.dmc"' in (ROOT/'src/bass_source_sfx.s').read_text()

    # Complete the C-window lookalikes by their existing source domains.
    assert {q[0] for q in aliases} == {1,26,53,54,55,63,67,81,85,91,112,113}
    for bank,path in ((53,'audio/expanded/playlist-0e.bin'),(54,'audio/expanded/playlist-0f.bin'),
                      (55,'audio/expanded/playlist-10.bin'),(112,'audio/full-roster/full-0c.bin'),
                      (113,'audio/full-roster/full-0d.bin')):
        assert raw[off(bank,0xa000):off(bank,0xa000)+8192] == (ROOT/path).read_bytes()
    assert raw[off(67,0xa945):off(67,0xa945)+5] == bytes.fromhex('bb6ca9d299')
    assert raw[off(81,0xaa22):off(81,0xaa22)+5] == bytes.fromhex('f06c20d2ac')
    assert J.W.address(bundle,'MmFrictionY::ProductLo') <= 0xb0d2 < J.W.address(bundle,'MmFrictionY::ProductLo')+256
    for name,bank,pc in (('ArHostEnsure',63,0xd229),('DpAdmissionDispatch',85,0xd100),
                         ('MbPeachVelocityEnd',91,0xd118)):
        assert J.W.address(bundle,name) == pc and J.W.location(bundle,name) == off(bank,pc)

    # The real current caller is the four-row Quick guest bridge. Its foreign
    # descriptors include only the TWO public Hot entries, never interiors.
    q = raw[off(98,0xaf58):off(98,0xaf68)]
    assert q == bytes.fromhex('000c0d0a180ce783b8b2b2bccec2c2d9')
    bridge = (ROOT/'tools/audit/prepare_current_quick_cold_v7.py').read_text()
    for kind,name in enumerate(('QwMovementGate','QwAdderGate','QwBoxProfileGate','QwHeadGate')):
        pc = 0xaefc+kind*8
        expected = bytes.fromhex('089848a0')+bytes((kind,))+bytes.fromhex('4c1caf')
        assert raw[off(98,pc):off(98,pc)+8] == expected
        assert f'{name}:php' in bridge
    assert 'Genuine SFC-only indexed bridge' in bridge and 'jmp NextBank_SMC' in bridge
    assert raw[off(98,0xaf4d):off(98,0xaf4d)+11] == bytes.fromhex('8d620168a82868684c6101')
    public = raw[off(79,0xa000):off(79,0xa000)+8192]
    for row in range(144):
        ix = public[0x1975+row]
        t = public[0x18e5+row] | public[0x1a05+ix] << 8
        assert not (public[0x1a33+ix] == 0xc2 and changed(t))
    chunks = Header.extract(raw)[0]
    for chunk in chunks:
        assert not any(chunk[i+2] == 0xc2 and inside(chunk[i] | chunk[i+1] << 8)
                       for i in range(len(chunk)-2))
    for _,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            assert not (raw[bo+i] & 127 == 66 and any(
                ((lo+j) & 8191) >> 8 == (raw[ho+i] & 31)
                for lo,n in ((C.START,219),(C.BOX_HOOK,3)) for j in range(n)))

    # Source-selected stability: IRQ has no owner write; SoundTest's only
    # NMI-reachable publication restores the original owner before its RTS.
    irq = raw[off(126,0x8000):off(126,0x8000)+68]
    assert H(irq) == '8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    nmi_ingress = Nmi.ingress(raw)
    sound = (ROOT/'src/sound_test.s').read_text().split('.proc SoundTestAudioTick\n')[1].split('.endproc')[0]
    assert 'lda SelectedCharacter\n pha' in sound
    assert sound.count('sta SelectedCharacter') == 2
    assert 'pla\n sta SelectedCharacter\n pla\n sta OperMode' in sound

    class Witness:
        def __init__(self): self.rows=[]
        def run(self,cpu,stop):
            last=deque(maxlen=16);m=cpu.memory
            for _ in range(2500000):
                if (cpu.pc,cpu.sp) == stop: return
                tag,pc=J.Strict.point(cpu)
                if (tag,pc) in ((0xc2,C.START),(0xc2,C.BOX)):
                    assert J.Strict.peek(m,0x101+cpu.sp,0x103+cpu.sp) == bytes.fromhex('6d01')
                    assert list.__getitem__(m,0x145) == m.rawtags[1] == 0xc2
                    assert cpu.a == list.__getitem__(m,0x6002) == 29
                    self.rows.append(dict(PC=pc,SP=cpu.sp,AXYP=[cpu.a,cpu.x,cpu.y,cpu.p],
                        live=J.Strict.peek(m,0x101+cpu.sp,0x200).hex(),caller=list(last)))
                last.append((tag,pc,cpu.sp));cpu.step()
            raise AssertionError('Independent actual caller witness bound')
    with J.strict_context(),patch.object(J.W,'ControllerBus',J.ObservedBus):
        model=P.start(raw,'HULK HOGAN');witness=Witness();P.B.main_step(model,0,witness)
    assert [(r['PC'],r['SP']) for r in witness.rows] == [(C.BOX,235),(C.START,230)]

    paths=(__file__,C.__file__,J.__file__,Nmi.__file__,Residency.__file__,Header.__file__,
        P.__file__,J.N.__file__,J.W.__file__,J.B.__file__,J.Strict.__file__,
        P.O.UI.__file__,P.O.UI.F.__file__,
        'src/hot_collision_gate.s','src/new_roster_dispatch.s','src/roll_dispatch.s',
        'src/sound_test.s','src/reset.s','src/character_select.s','src/menu_vram_budget.s',
        'src/megaman_physics.s','src/darkwing_weapons.s','src/river_city_combat.s',
        'src/bass_source_sfx.s','tools/reference/smb3plus_peach_float_1031_v3.s',
        'tools/audit/prepare_current_quick_cold_v7.py',
        'audio/expanded/playlist-0e.bin','audio/expanded/playlist-0f.bin',
        'audio/expanded/playlist-10.bin','audio/full-roster/full-0c.bin',
        'audio/full-roster/full-0d.bin')
    bindings={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes()) for p in paths}
    return dict(passed=True,source_CPU_only=True,Mesen=False,files_written=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),bindings=bindings,
        symbol_SHA256=H(json.dumps(bundle['syms'],sort_keys=True).encode()),
        segments_SHA256=H(json.dumps(bundle['segs'],sort_keys=True).encode()),
        full_skipped_FC_guard=True,seven_suffixes_same_STA_low_hi_bank_and_tail=True,
        FF22='Exact-ID only; prior Nr/Roll/Mac/low-owner selectors reject22; unchanged CF12/13 remains owning/auth entry.',
        native_external_interiors=[],native_internal_old_jumps=near,
        public144_private4_RDA224_interiors=[],absolute_reader_operand_alias=readers,
        indexed_leads=indexed,C_window_leads=aliases,actual_caller=witness.rows,
        owner_stability='IRQ writes no6002. SoundTest voice substitution is nested within NMI and restores owner before foreground resumes; no ordinary foreground writer runs concurrently.',
        C_alias_contract='ProductLo/menu/music/DPCM data and operand overlaps; Arthur hosts use their owned C63 view, Dragon C85 and Peach C91 retain same-C calls. No arbitrary corrupt pointer/mapper admission.',
        dead_stack='No blanket page1 mask:0100..013F are native globals;0140..017A transport; true live stack includes Main marker01F9/FA at the observed SPs. Dropped retired prefix history is below CF-entry SP. Full callback/next-Main/IRQ/NMI liveness belongs to the primary checker, not this source review.',
        mirror_watch_requirement='Primary liveness observers must normalize native RAM0..1FFF read/write keys with &7FF, or establish the narrower actual reachable operand/indirect domain. This review does not turn the flat model into a hardware-mirror proof.',
        limitations=['No duplicate finite/whole-callback/ISR matrix was run here.',
            'Linked data/mapper domains are used; historical menu/DPCM assets were not freshly rebuilt.',
            'Existing non-nested audio/NMI contract retained.'])


if __name__ == '__main__':
    raw=Audio.ROM.read_bytes()
    print('METADATA_INDEPENDENT_REVIEW '+json.dumps(qualify(raw),separators=(',',':')),flush=True)
