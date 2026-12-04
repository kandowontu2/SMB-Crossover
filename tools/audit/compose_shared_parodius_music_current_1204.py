"""Unqualified, private memory-only complete Parodius hero-theme integration.

Strict delivered b278 input. No ROM writer, allocation, installation, release
or emulator API. F0 remains conditional on the independent old-tag proof.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import compose_shared_parodius_music_placement_1203 as Data
import link_parodius_music_helpers_1204 as Helpers

ROOT=Data.ROOT;PARENT=Data.PARENT;CURRENT_PARENT=PARENT
CANDIDATE=None
QUALIFIED=False
OWNER_TAG=0xf0
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda data:sha256(data).hexdigest()
off=Data.off
PINS={
 'tools/audit/compose_shared_parodius_music_placement_1203.py':'85b25191a88a30ea865169ede520e8e128963add4ec706e25be17b1976fd216c',
 'tools/audit/link_parodius_music_helpers_1204.py':'46b86e0d5285070124df0e267c6a97153ea88231967ddbed9720bb158542c588'}

UNIVERSAL='''
.segment "OM24_UNIVERSAL_AUDIO"
OM24UniversalAudio:
php
lda $6f37
eor #OM24OwnerTag
bne OM24UnownedView
lda $6002
cmp #18
bne OM24UniversalRelease
lda $5fea
beq OM24UniversalRelease
cmp #4
bcs OM24UniversalRelease
lda $0771
cmp #1
bne OM24UniversalRelease
plp
lda #$e0
jmp $f063
OM24UniversalRelease:
lda $72e5
and #15
sta $72e5
lda $72e6
and #15
sta $72e6
sta $4015
lda #0
sta $731f
sta $6f3b
sta $4011
lda #$ff
sta $5117
sta $6f37
plp
lda #$e0
jmp $f063
OM24UnownedView:
lda #$ff
sta $5117
plp
lda #$e0
jmp $f063
'''

HOOKS={
 'OM24_VG_RESIDENT':(38,0xdfe8,bytes.fromhex('ad0260c912d00dadea5fd008a9fa8d15514c00a04cfe99')),
 'OM24_RESET_RESIDENT':(29,0xbfc3,bytes.fromhex('0820dabfad0b7cc903f005a9008d5d71a90020e1fe2860')),
 'OM24_SOUND_RESIDENT':(99,0xa4da,bytes.fromhex('a9008d15408d15508d11408d01018d02018d05018d0401')),
 'OM24_PAUSE_DAC_GATE':(29,0xa920,b'\xea'*13)}


@lru_cache(None)
def program():
    for name,digest in PINS.items():assert H((ROOT/name).read_bytes())==digest,name
    bundle=Data.Producer.Phase.Core.Readers.C.Study.T.W.Symbols.bundle()
    p=Helpers.program(bundle,owner_tag=OWNER_TAG)
    assert int(bundle['syms']['XgAudioStatus']['val'],0)==0x7320
    assert int(bundle['syms']['XgAudioEvent']['val'],0)==0x6f3c
    # Use actual allocated symbols, not guessed adjacent fields.
    source=UNIVERSAL.replace('$731f','$7320').replace('$6f3b','$6f3c')
    u=Helpers.Phase.Core.assemble(f'OM24OwnerTag=${OWNER_TAG:02x}\n'+source,
                                 {'OM24_UNIVERSAL_AUDIO':(0xbcb9,0xc000-0xbcb9)})
    return dict(helpers=p,universal=u)


def source_music_slice(at,size):
    """Reconstruct the exact post-data preimage from retained source assets."""
    before=bytearray(Data.Storage.source_bytes(at,at+size))
    for start,old,new in Data.Storage.static_extents():
        lo=max(at,start);hi=min(at+size,start+len(new))
        if lo<hi:before[lo-at:hi-at]=new[lo-start:hi-start]
    return bytes(before)


def helper_extents():
    p=program();h=p['helpers'];u=p['universal'];rows=[]
    for name,bank,pc in(('OM24_PRE',103,0xb812),('OM24_STATUS',51,0xb400),('OM24_RESETS',51,0xb4b6)):
        code=h['images'][name];rows.append(dict(offset=off(bank,pc),before=source_music_slice(off(bank,pc),len(code)),after=code,role=name,bank=bank,PC=pc))
    code=u['images']['OM24_UNIVERSAL_AUDIO']
    rows.append(dict(offset=off(42,0xbcb9),before=source_music_slice(off(42,0xbcb9),len(code)),after=code,role='OM24_UNIVERSAL_AUDIO',bank=42,PC=0xbcb9))
    for name,(bank,pc,before)in HOOKS.items():
        code=h['images'][name];assert len(code)==len(before)
        rows.append(dict(offset=off(bank,pc),before=before,after=code,role=name,bank=bank,PC=pc))
    rows.append(dict(offset=off(29,0xa4fd),before=bytes.fromhex('8d1140'),after=bytes.fromhex('2020a9'),role='PauseDACNearHook',bank=29,PC=0xa4fd))
    # Newmirror only. All other oldE views remain exactly unmodified.
    rows.append(dict(offset=off(43,0xf062),before=b'\xe0',after=b'\xaa',role='NewMirrorUniversalAudioBank',bank=43,PC=0xf062))
    rows.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return rows


def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    placed,parts,data_journal=Data.construction(raw);image=bytearray(placed)
    rows=helper_extents()
    for row in rows:
        at=row['offset'];assert placed[at:at+len(row['before'])]==row['before'],('Actual linked preimage',row['role'])
        image[at:at+len(row['after'])]=row['after']
    image=bytes(image)
    assert image[:16]==raw[:16] and image[16+1048576:]==raw[16+1048576:]
    for bank in(119,120,125,127):
        at=off(bank,0xe000);assert image[at:at+8192]==raw[at:at+8192]
    assert image[off(43,0xf05d):off(43,0xf05d)+18]==bytes.fromhex('ad450148a9aa8d15514cb9bc20eca44ccef0')
    assert image[off(29,0xbfda):off(29,0xbfda)+38]==raw[off(29,0xbfda):off(29,0xbfda)+38]
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image,dict(data=data_journal,helpers=rows)


def compose(raw):return construction(raw)[0]


def inverse(image,expected_parent=PARENT):
    image=bytes(image)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    placed=bytearray(image)
    for row in helper_extents():
        at=row['offset'];assert placed[at:at+len(row['after'])]==row['after'],row['role']
        placed[at:at+len(row['before'])]=row['before']
    assert H(placed)==Data.CANDIDATE
    raw=Data.inverse(placed,expected_parent=expected_parent)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def static_extents(raw):
    image,_=construction(raw);rows=[];at=0
    while at<len(raw):
        if raw[at]==image[at]:at+=1;continue
        lo=at
        while at<len(raw)and raw[at]!=image[at]:at+=1
        rows.append((lo,raw[lo:at],image[lo:at]))
    return rows


def describe(raw):
    image,journal=construction(raw)
    return dict(parent_SHA256=PARENT,candidate_SHA256=H(image),unqualified=True,
        data_component_SHA256=Data.CANDIDATE,
        journal=[dict(offset=row['offset'],bank=row['bank'],PC=row['PC'],role=row['role'],
                      bytes=len(row['after']),old_hex=row['before'].hex(),new_hex=row['after'].hex())for row in journal['helpers']],
        source_banks_are_decimal=True,new_RAM=0,owner_tag_conditional=OWNER_TAG,
        old_E_aliases_literal=True,ROM_files=0,Mesen=False)
