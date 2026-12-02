"""Read-only source/alias review of the two D9 typed-side funding tails.

This supplements the owning component's CPU proof. It changes no cartridge,
does not repeat its ABI matrices, and writes no build output.
"""
from hashlib import sha256
from pathlib import Path

import prince_cold_header_compact_1130 as Header
import check_shared_tail_residency_1130 as Residency

ROOT = Path(__file__).resolve().parents[2]
PARENTS = frozenset((
    '9bcdafeb9d210eb1a70846075fe3de37212b897faa1d8122f22795e730d31754',
    'f79b2e30881832f26692fc0c723798531b8d44ee8b92576135539513808dbe97'))
TAILS = ((0xA9C7, bytes.fromhex('a9f08d6c01a9a88d6d01a9cf4c5a01')),
         (0xAA02, bytes.fromhex('a9438d6c01a9a88d6d01a9cf4c5a01')))
SOURCES = (
    'src/tmnt_dispatch.s', 'src/nmi_vram_fast.s', 'src/reset.s',
    'smb1base-mmc5-expanded.cfg', 'build/generated/guest-audio/metroid5.inc',
    'audio/expanded/playlist-0f.bin', 'audio/expanded/playlist-10.bin')


def H(data):
    return sha256(data).hexdigest()


def off(bank, pc):
    return 16 + (bank & 127)*8192 + (pc & 8191)


def qualify_funding(raw):
    import re
    assert H(raw) in PARENTS
    for pc, old in TAILS:
        assert raw[off(89, pc):off(89, pc)+len(old)] == old
    emitter = bytes.fromhex('8d6c01a9a88d6d01a9cf4c5a01')
    assert raw[off(89, 0xA991):off(89, 0xA991)+len(emitter)] == emitter
    inside = lambda a: any(pc < a < pc+len(old) for pc, old in TAILS)
    alias = lambda a: inside(0xA000+(a & 8191))
    near, relative, far, triples, readers, indexed = [], [], [], [], [], []
    c_near, e_near = [], []
    reader_ops = {0xAD,0xAE,0xAC,0x2C,0x6D,0x2D,0x0D,0x4D,
                  0xED,0xCD,0xEC,0xCC,0x8D,0x8E,0x8C}
    for bank in range(128):
        q = raw[off(bank, 0xA000):off(bank, 0xA000)+8192]
        for i in range(8190):
            target = q[i+1] | q[i+2] << 8
            if q[i] in (0x20,0x4C,0x6C):
                if bank in (89,126,127) and inside(target):
                    near.append((bank,i,q[i],target))
                if 0xC000 <= target < 0xE000 and alias(target):
                    c_near.append((bank,i,q[i],target))
                if target >= 0xE000 and alias(target):
                    e_near.append((bank,i,q[i],target))
            if bank == 89 and q[i] in (0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
                target2 = 0xA000+i+2+(q[i+1] if q[i+1] < 128 else q[i+1]-256)
                if inside(target2):relative.append((i,target2,q[i]))
            if q[i+2] == 0xD9 and inside(q[i] | q[i+1] << 8):
                triples.append((bank,i,q[i:i+3].hex()))
            if bank in (89,126,127) and q[i] in reader_ops and inside(target):
                readers.append((bank,i,q[i],target))
            if bank == 89 and q[i] in (0xBD,0xB9,0xBC,0xBE,0x1D,0x19,
                    0x3D,0x39,0x5D,0x59,0x7D,0x79,0xDD,0xD9,0xFD,0xF9):
                if 0xA000 <= target < 0xE000 and any((target & 8191) <= (pc & 8191)+len(old)-1
                        and (target & 8191)+255 >= (pc & 8191)+1 for pc,old in TAILS):
                    indexed.append((i,q[i],target))
        for i in range(8180):
            if (q[i] == q[i+5] == q[i+10] == 0xA9
                    and q[i+2:i+5] == bytes.fromhex('8d6c01')
                    and q[i+7:i+10] == bytes.fromhex('8d6d01') and q[i+11] == 0xD9
                    and inside(q[i+1] | q[i+6] << 8)):
                far.append((bank,i))
    assert not near and not relative and not far, (near,relative,far)
    assert readers == [(126,0xB51,0xCC,0xA9C8)], readers
    assert raw[off(126,0x8B50):off(126,0x8B50)+5] == bytes.fromhex('10ccc8a9ff')
    assert triples == [(18,0x1D5,'d2a9d9'),(54,0x1384,'09aad9'),
                       (89,0x967,'d3a9d9'),(116,0xDDE,'cea9d9')]
    assert indexed == [(0x125,0x59,0xC95C),(0x1C8F,0xF9,0xC9AA)], indexed
    assert raw[off(89,0xA124):off(89,0xA124)+3] == bytes.fromhex('9d595c')
    assert raw[off(89,0xBC8E):off(89,0xBC8E)+3] == bytes.fromhex('4cf9aa')
    assert raw[off(89,0xA966):off(89,0xA966)+4] == bytes.fromhex('d0d3a9d9')
    assert raw[off(116,0xCDDC):off(116,0xCDDC)+5] == bytes.fromhex('4c60cea9d9')

    # All literal-C control leads stay in their already executing C bank;
    # the three bank55 patterns are also exact immutable playlist data.
    assert c_near == [(38,0x9C7,0x4C,0xC9D1),(55,0x111D,0x20,0xC9D5),
                      (55,0x11AD,0x20,0xC9D4),(55,0x16EE,0x20,0xC9D5)]
    assert e_near == [(116,0x4B,0x20,0xEA0E)]
    assert raw[off(116,0xC049):off(116,0xC049)+6] == bytes.fromhex('8d00200eea07')
    for bank,path in ((54,SOURCES[-2]),(55,SOURCES[-1])):
        assert raw[off(bank,0xA000):off(bank,0xA000)+8192] == (ROOT/path).read_bytes()
    source = (ROOT/SOURCES[4]).read_text()
    prefix = []
    for line in source.splitlines():
        if '.word' in line:break
        if '.byte' in line:
            prefix.extend(int(v,16) for v in re.findall(r'\$([0-9a-fA-F]{2})',line))
    assert len(prefix) == 4892
    assert raw[off(18,0xA000):off(18,0xA000)+len(prefix)] == bytes(prefix)

    rda = []
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            if raw[bo+i]&127 == 89 and any(
                    ((pc&8191)+j)>>8 == (raw[ho+i]&31)
                    for pc,old in TAILS for j in range(len(old))):rda.append((kind,i))
    assert not rda
    public = raw[off(79,0xA000):off(79,0xA000)+8192]
    for row in range(144):
        index = public[0x1975+row]
        target = public[0x18E5+row] | public[0x1A05+index] << 8
        assert not (public[0x1A33+index] == 0xD9 and inside(target))
    chunks = Header.extract(raw)[0]
    for q in chunks:
        assert not any(q[i+2] == 0xD9 and inside(q[i] | q[i+1] << 8)
                       for i in range(len(q)-2))

    # AA04 calls are A-window65 VRAM readback helpers after MapC2/3.
    # No direct/far/public/private entry reaches their fictitious C aliases.
    assert raw[off(65,0xA94B):off(65,0xA94B)+8] == bytes.fromhex('a90320c2802004aa')
    assert raw[off(65,0xA969):off(65,0xA969)+3] == bytes.fromhex('2004aa')
    assert raw[off(65,0xA829):off(65,0xA829)+5] == bytes.fromhex('ad6c01c9b6')
    for bank in range(128):
        q = raw[off(bank,0xA000):off(bank,0xA000)+8192]
        assert not any(q[i] in (0x20,0x4C,0x6C)
                       and (q[i+1] | q[i+2]<<8) in (0xC950,0xC969)
                       for i in range(8190))
        assert bytes.fromhex('50c9c1') not in q and bytes.fromhex('69c9c1') not in q
    for q in chunks:
        assert bytes.fromhex('50c9c1') not in q and bytes.fromhex('69c9c1') not in q
    # Broader raw C908/C1 pointer pattern is a BEQ displacement followed by CMP#C1.
    assert chunks[3][0x729:0x72D] == bytes.fromhex('f008c9c1')
    # The fixed-8000 alias is an unchanged NMI transfer into physical116.
    assert raw[off(126,0x806B):off(126,0x806B)+3] == bytes.fromhex('4c99c9')
    assert raw[off(116,0xC999)] == 0xB0
    assert 'jmp FastNmiVramCopy' in (ROOT/'src/reset.s').read_text()
    cfg = (ROOT/'smb1base-mmc5-expanded.cfg').read_text()
    assert 'NMI_VRAM_FAST:load=X5_NEW_74' in cfg.replace(' ','')
    assert 'TMNT_COMBAT:load=X5_NEW_59' in cfg.replace(' ','')
    dispatch = (ROOT/'src/tmnt_dispatch.s').read_text()
    for name,foreign,owner in (('TnDrawDispatch','CdNewDrawDispatch','TnDraw'),
                               ('TnInjuryStatusDispatch','CdInjuryStatusDispatch','TnInjuryStatus')):
        body = dispatch.split('.proc '+name+'\n')[1].split('.endproc')[0]
        assert 'cmp #CHARACTER_TMNT' in body and 'farcall '+foreign+',jmp' in body
        assert 'Native:jmp '+owner in body
    paths = (*SOURCES,'tools/audit/prince_cold_header_compact_1130.py',
             'tools/audit/check_shared_tail_residency_1130.py',
             'tools/audit/check_shared_side_c1_funding_1202.py')
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),
        funding=[dict(tag=0xD9,pc=pc,length=len(old)) for pc,old in TAILS],
        shared_emitter_A991=emitter.hex(),foreign_funder_added_cycles={'Draw':3,'InjuryStatus':4},
        native_near_relative_far_read_interiors=[],public144_and_private4_interiors=[],
        fixed_raw_reader_alias='FE:8B51 CC is BPL displacement, followed by INY/LDA#FF',
        RDA224_changed_byte_page_overlaps=[],indexed_operand_aliases=indexed,
        tagged_literal_aliases=triples,Metroid5_exact_prefix_bytes=len(prefix),
        Metroid5_prefix_SHA256=H(bytes(prefix)),C_window_raw_control_patterns=c_near,
        alias_closure=['Other A-window banks retain their own same-bank targets.',
            'C38 audio jump stays in its same C bank; C55 patterns are exact music data.',
            'Native65 AA04 calls execute from A65 after mapping C2/3; C950/C969 have no direct or tagged entry.',
            'C829 apparent JMP(C901) is an LDA016C operand; private C908/C1 spans BEQ/CMP.',
            'Fixed806B C999 is FastNmiVramCopy in already-owned C116; E literal is an operand alias.'],
        preserved_source_public_entries=['D9:A9BD TnDrawDispatch','D9:A9F8 TnInjuryStatusDispatch',
                                        'D9:A9D6 nativeDraw','D9:AA11 nativeInjuryStatus'],
        emitter_contract='Retained LDA#F0/#43 makes BNE unconditional; shared STA016C/LDA#A8/STA016D/LDA#CF/JMP015A preserves A/P and ordered writes. Owning ABI matrices belong to the component checker.',
        bindings={p:H((ROOT/p).read_bytes()) for p in paths},files_written=0,
        scope='Exact current source/native/public/private pointer domains; no arbitrary corrupt indirect pointers or new reader/mapper contracts.')


qualify = qualify_funding
