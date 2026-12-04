"""Unqualified in-memory music construction with private audio transports.

Neither public reset receives an SFC wrapper. Status uses its actual manual
hardware-map ABI; the Vg path protects every mutable foreground SFC operand.
No new RAM, ROM writer, emulator, installer or global E-alias edit.
"""
from functools import lru_cache
from pathlib import Path

import compose_shared_parodius_music_v2_1204 as V2

Old=V2.Old;ROOT=Old.ROOT;PARENT=Old.PARENT;ROM=Old.ROM;off=Old.off;H=Old.H
Data=Old.Data;Helpers=Old.Helpers
CANDIDATE=None;QUALIFIED=False

STATUS_DISPATCH='''.segment "OM26_STATUS_DISPATCH"
pha
lda $0145
pha
lda #$b3
sta $0145
sta $5115
jmp $b400
OM26StatusReturn:
pla
sta $0145
lda #$9d
sta $5115
pla
rts
nop
'''

PRE_ENVELOPE='''
OM26PreEnvelope:
lda $0145
pha
lda $0162
pha
lda $016a
pha
lda $016c
pha
lda $016d
pha
lda $0179
pha
lda #$aa
sta $0145
lda #18
sta $016a
lda #$12
sta $016c
lda #$b8
sta $016d
lda #$e7
jsr $015a
pla
sta $0179
pla
sta $016d
pla
sta $016c
pla
sta $016a
pla
sta $0162
pla
sta $0145
rts
'''


@lru_cache(None)
def program():
    original=Old.program()['helpers'];source=original['source']
    # The manual ED entry puts original statusA below saved logical A. Its
    # temporary A=B3 and N/Z are dead after loading the original A here.
    head='''OM23ScopedStatus:
php
pha
txa
pha
tya
pha'''
    assert source.count(head)==1
    source=source.replace(head,head+'''
tsx
lda $0106,x
sta $0103,x''')
    old='''lda $0107,x
cmp #$9d
bne OM23StatusOnly
lda $0108,x
cmp #$74
bne OM23StatusOnly
lda $0109,x
cmp #$a5'''
    new='''lda $0107,x
cmp #$74
bne OM23StatusOnly
lda $0108,x
cmp #$a5'''
    assert source.count(old)==1;source=source.replace(old,new)
    lo=source.index('.segment "OM24_STATUS"');hi=source.index('.segment "OM24_RESETS"',lo)
    status=source[lo:hi];assert status.count('rts')==3
    status=status.replace('rts','jmp OM26StatusExit')+'''
OM26StatusExit:
pha
txa
pha
tsx
lda $0102,x
sta $0104,x
pla
tax
pla
jmp $ed1a
'''
    source=source[:lo]+status+source[hi:]
    # Both reset resident fragments remain assembled as historical producer
    # inputs, but are deliberately not mounted into the current image.
    layout=dict(original['layout']);layout['OM24_STATUS']=(0xb400,208)
    layout['OM24_RESETS']=(0xb4d0,124)
    h=Old.Helpers.Phase.Core.assemble(source,layout)
    assert len(h['images']['OM24_STATUS'])==204
    dispatch=Old.Helpers.Phase.Core.assemble(STATUS_DISPATCH,{'OM26_STATUS_DISPATCH':(0xed0a,28)})
    assert dispatch['symbols']['OM26StatusReturn']==0xed1a
    assert len(dispatch['images']['OM26_STATUS_DISPATCH'])==28
    # Extend the already source-owned A42 helper with a pure-stack envelope.
    universal=V2.program()['universal']['source']+PRE_ENVELOPE
    u=Old.Helpers.Phase.Core.assemble(universal,{'OM24_UNIVERSAL_AUDIO':(0xbcb9,0xc000-0xbcb9)})
    entry=u['symbols']['OM26PreEnvelope']
    resident=f'''.segment "OM26_VG_RESIDENT"
lda $6002
cmp #18
bne OM26VgLegacy
lda #$aa
sta $5115
jmp ${entry:04x}
OM26VgLegacy:
jmp $99fe
nop
nop
nop
nop
nop
'''
    vg=Old.Helpers.Phase.Core.assemble(resident,{'OM26_VG_RESIDENT':(0xdfe8,23)})
    assert len(vg['images']['OM26_VG_RESIDENT'])==23
    return dict(helpers=h,guard=dispatch,universal=u,vg=vg)


def helper_extents():
    p=program();rows=[]
    for name,bank,pc,code in(
        ('OM24_PRE',103,0xb812,p['helpers']['images']['OM24_PRE']),
        ('OM24_STATUS',51,0xb400,p['helpers']['images']['OM24_STATUS']),
        ('OM24_RESETS',51,0xb4d0,p['helpers']['images']['OM24_RESETS']),
        ('OM24_UNIVERSAL_AUDIO',42,0xbcb9,p['universal']['images']['OM24_UNIVERSAL_AUDIO'])):
        rows.append(dict(offset=off(bank,pc),before=Old.source_music_slice(off(bank,pc),len(code)),
            after=code,role=name,bank=bank,PC=pc))
    for name,(bank,pc,before)in Old.HOOKS.items():
        if name in('OM24_RESET_RESIDENT','OM24_SOUND_RESIDENT'):continue
        code=p['vg']['images']['OM26_VG_RESIDENT']if name=='OM24_VG_RESIDENT'else p['helpers']['images'][name]
        assert len(code)==len(before)
        rows.append(dict(offset=off(bank,pc),before=before,after=code,role=name,bank=bank,PC=pc))
    rows.extend((
        dict(offset=off(29,0xa4fd),before=bytes.fromhex('8d1140'),after=bytes.fromhex('2020a9'),role='PauseDACNearHook',bank=29,PC=0xa4fd),
        dict(offset=off(43,0xf062),before=b'\xe0',after=b'\xaa',role='NewMirrorUniversalAudioBank',bank=43,PC=0xf062),
        dict(offset=off(43,0xed0a),before=Old.Data.actual_program()[1]['images']['OM23_MIRROR_STATUS'],
             after=p['guard']['images']['OM26_STATUS_DISPATCH'],role='OM26_STATUS_DISPATCH',bank=43,PC=0xed0a)))
    rows.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return rows


def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    placed,_,data=Old.Data.construction(raw);image=bytearray(placed);rows=helper_extents()
    for row in rows:
        at=row['offset'];assert placed[at:at+len(row['before'])]==row['before'],row['role']
        image[at:at+len(row['after'])]=row['after']
    image=bytes(image)
    for bank,pc,n in((29,0xbfc3,61),(99,0xa4da,23)):
        at=off(bank,pc);assert image[at:at+n]==raw[at:at+n]
    for bank in(119,120,125,127):
        at=off(bank,0xe000);assert image[at:at+8192]==raw[at:at+8192]
    assert image[:16]==raw[:16]and image[16+1048576:]==raw[16+1048576:]
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image,dict(data=data,helpers=rows)


def compose(raw):return construction(raw)[0]


def inverse(image,expected_parent=PARENT):
    image=bytes(image);placed=bytearray(image)
    for row in helper_extents():
        at=row['offset'];assert placed[at:at+len(row['after'])]==row['after'],row['role']
        placed[at:at+len(row['before'])]=row['before']
    assert H(placed)==Old.Data.CANDIDATE
    raw=Old.Data.inverse(placed,expected_parent=expected_parent)
    assert compose(raw)==image
    return raw


def describe(raw):
    image,journal=construction(raw)
    return dict(parent_SHA256=PARENT,candidate_SHA256=H(image),unqualified=True,
        journal=[dict(offset=r['offset'],bank=r['bank'],PC=r['PC'],role=r['role'],
            bytes=len(r['after']),old_hex=r['before'].hex(),new_hex=r['after'].hex())for r in journal['helpers']],
        private_Vg_purestack_SMC_envelope=[0x162,0x16a,0x16c,0x16d,0x179],
        status_has_no_shared_SFC=True,status_original_caller_offsets=[7,8],
        original_global_Cv3_and_SoundTest_reset_literal=True,
        old_E_aliases_literal=True,new_RAM=0,ROM_files=0,Mesen=False)
