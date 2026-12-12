"""FF1 class playlists in the mounted driver bank. No standalone ROM output."""
from functools import lru_cache
import json
import compose_darkwing_joint_host_v3_1211 as Parent

ROOT, H, off, Joint, FF = Parent.ROOT, Parent.H, Parent.off, Parent.Joint, Parent.FF
Core = FF.Compact.Core
CORE_BANK, SCORE_BANK, CORE_TAG, SCORE_TAG = 47, 48, 0xaf, 0xb0
PARENT = 'c3baa9a4dca418dd47deede61682484ad99a563925013885f3aa304f12fda260'
ROLES = ('ground','water','underground','castle','bonus','intro','star')
NAMES = tuple(Core.IDENTITIES)
# Bank 0D requests are the zero-based index plus $41.
# Track names from https://github.com/FiendsOfTheElements/FF1Randomizer/blob/master/FF1Lib/Music.cs
TRACKS = {
    0x41:'Crystal', 0x44:'Overworld', 0x45:'Ship', 0x46:'Airship', 0x47:'Town',
    0x48:'Castle', 0x49:'Earth Cave', 0x4a:'Dwarf Cave', 0x4b:'Marsh Cave',
    0x4c:'Temple of Fiends', 0x4d:'Sky Palace', 0x4e:'Temple of Fiends revisited',
    0x4f:'Shop', 0x50:'Battle', 0x51:'Menu',
}
AREAS = (
    (0x44,0x45,0x4b,0x48,0x4f,0x41,0x46),
    (0x47,0x41,0x4a,0x4d,0x46,0x44,0x45),
    (0x4a,0x4d,0x49,0x4e,0x47,0x4c,0x41),
    (0x46,0x47,0x4c,0x49,0x51,0x45,0x44),
)
assert all(len(set(row)) == len(ROLES) for row in AREAS)
assert all(len(set(column)) == len(NAMES) for column in zip(*AREAS))


def track(variant, role):
    assert 1 <= role <= 12
    if role > 7:
        return FF.program()['tracks'][role-1]
    return AREAS[variant if 0 <= variant <= 3 else 0][role-1]


@lru_cache(None)
def program():
    # Only mode 4 enters the selector. Play still enters FfPB000 directly.
    p = dict(FF.program())
    assert list(AREAS[0]) == p['tracks'][:7]
    core = p['core']
    symbols = core['symbols']
    fields = Joint.symbols()
    variant = Joint.Old.T.W.address(Joint.Old.T.W.Symbols.bundle(), 'FfVariant')
    assert variant == 0x5fef
    data = ','.join('$%02x'%v for row in AREAS for v in (*row,0))
    code = '''
.setcpu "6502"
.segment "FF_CLASS"
FfClassSelect:
 php
 ldx $%04x
 beq FfClassOriginal
 cpx #8
 bcs FfClassOriginal
 lda $%04x
 cmp #4
 bcc FfClassValid
 lda #0
FfClassValid:
 asl a
 asl a
 asl a
 ora $%04x
 tax
 lda FfAreaTable-1,x
FfClassOriginal:
 ldx #0
 plp
 jmp $%04x
FfAreaTable:
 .byte %s
''' % (fields['RgAudioSong'],variant,fields['RgAudioSong'],symbols['FfNativeInit'],data)
    pc = 0xc000 + len(core['images']['FF_CORE'])
    addon = Core.assemble(code, {'FF_CLASS':(pc, 0xc800-pc)})
    assert pc == addon['symbols']['FfClassSelect']
    p.update(selector=addon, selector_pc=pc)
    return p


@lru_cache(None)
def plan():
    receipt = ROOT/'docs/qa/darkwing-music-delivery-1211.json'
    assert H(receipt.read_bytes()) == 'cd3478a529b22706bc54236785417d4f7f0005528b1130454dd4d44bb26a49e9'
    proof = json.loads(receipt.read_bytes())
    assert proof['passed'] and proof['candidate_SHA256'] == PARENT
    pool = Parent.authority()['packing']['remaining_free_fragments']
    p = program()
    s = p['core']['symbols']
    dispatch = p['core']['images']['FF_DISPATCH']
    pc = p['selector_pc']
    blob = p['selector']['images']['FF_CLASS']
    at = off(CORE_BANK, pc)
    assert any(r['span'][0] <= at < at+len(blob) <= r['span'][1] for r in pool)
    for layer in (Joint, FF, Parent):
        for r in layer.plan():
            assert r['offset'] + len(r['after']) <= at or r['offset'] >= at+len(blob)
    rows = [(at, Joint.source_music(at, len(blob)), blob)]
    for label, shift in [('FfCallLo',0), ('FfCallHi',8)]:
        dest = s[label]+4
        orig = ((s['FfNativeInit']-1) >> shift) & 255
        assert dispatch[dest-s['FfHostDispatch']] == orig
        rows.append((off(CORE_BANK, dest), bytes([orig]), bytes([((pc-1)>>shift)&255])))
    assert all((offset-16)//8192 == CORE_BANK and len(old)==len(new) for offset,old,new in rows)
    return tuple(rows)


def compose(raw):
    assert H(raw) == PARENT
    image = bytearray(raw)
    for at, old, new in plan():
        assert image[at:at+len(old)] == old, ('FF class preimage', at)
        image[at:at+len(new)] = new
    return bytes(image)


def inverse(image):
    raw = bytearray(image)
    for at, old, new in plan():
        assert raw[at:at+len(new)] == new
        raw[at:at+len(old)] = old
    assert H(raw) == PARENT and compose(raw) == image
    return bytes(raw)


def parent():
    raw = Joint.ROM.read_bytes()
    return raw if H(raw) == PARENT else inverse(raw)
