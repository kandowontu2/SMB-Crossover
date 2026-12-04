"""Private memory-only revision of the rejected e44 music construction.

Fixes hardware/software A-bank divergence at the fixed-E status callback.
No ROM writer, allocation, emulator or qualified installation entry exists.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import compose_shared_parodius_music_current_1204 as Old

ROOT=Old.ROOT;PARENT=Old.PARENT;ROM=Old.ROM;off=Old.off
H=lambda b:sha256(b).hexdigest()
CANDIDATE=None;QUALIFIED=False;OWNER_TAG=0xf0
OLD_COMPOSER_SHA='e1212d10f10f793c57899fd44ca8b8224001c617fdf50867a8115b1331b34beb'
OLD_CANDIDATE='e44ea836795b9b9453c3dbc1c751531be1ef46d22a05780f9ad6193f521f1ab9'


@lru_cache(None)
def program():
    assert H(Path(Old.__file__).read_bytes())==OLD_COMPOSER_SHA
    p=Old.program();h=p['helpers'];source=h['source']
    obsolete='''lda $0107,x
cmp #$9d
bne OM23StatusOnly
lda $0108,x
cmp #$74
bne OM23StatusOnly
lda $0109,x
cmp #$a5'''
    replacement='''lda $010a,x
cmp #$74
bne OM23StatusOnly
lda $010b,x
cmp #$a5'''
    assert source.count(obsolete)==1
    source=source.replace(obsolete,replacement)
    linked=Old.Helpers.Phase.Core.assemble(source,h['layout'])
    status=linked['images']['OM24_STATUS']
    assert len(status)==175
    assert all(linked['images'][name]==data for name,data in h['images'].items()
               if name!='OM24_STATUS')
    # JSR returns to E, which remains mapped throughout the call. The original
    # logical A shadow is restored by SFC. This shim restores hardware 9D only,
    # then the existing 0178 LDA ReturnA / RTS returns to the real A caller.
    dispatch='''.segment "OM25_STATUS_DISPATCH"
sta $016a
lda #0
sta $016c
lda #$b4
sta $016d
lda #$b3
jsr $015a
OM25StatusReturn:
lda #$9d
jmp $0175
.byte $ea,$ea,$ea,$ea,$ea
'''
    guard=Old.Helpers.Phase.Core.assemble(dispatch,{'OM25_STATUS_DISPATCH':(0xed0a,28)})
    assert guard['symbols']['OM25StatusReturn']==0xed1c
    assert len(guard['images']['OM25_STATUS_DISPATCH'])==28
    # All executions of this body are in the newly owned E view. An owner
    # already cleared by a foreground reset is still stopped before E changes;
    # its character value and vanilla queues are left for the legacy handler.
    universal=Old.UNIVERSAL.replace('$731f','$7320').replace('$6f3b','$6f3c')
    release='''OM24UnownedView:
lda $72e5
and #15
sta $72e5
lda $72e6
and #15
sta $72e6
sta $4015
lda #0
sta $7c0b
sta $715d
lda #$ff
sta $5117'''
    assert universal.count('OM24UnownedView:\nlda #$ff\nsta $5117')==1
    universal=universal.replace('OM24UnownedView:\nlda #$ff\nsta $5117',release)
    u=Old.Helpers.Phase.Core.assemble(f'OM24OwnerTag=${OWNER_TAG:02x}\n'+universal,
        {'OM24_UNIVERSAL_AUDIO':(0xbcb9,0xc000-0xbcb9)})
    return dict(helpers=linked,guard=guard,universal=u)


def helper_extents():
    p=program();rows=[]
    for row in Old.helper_extents():
        row=dict(row)
        # This original near routine executes under deliberate hardware A=9D /
        # logical-shadow!=9D audio ancestry. Its original body stays literal.
        if row['role']=='OM24_RESET_RESIDENT':continue
        if row['role']=='OM24_STATUS':
            row['after']=p['helpers']['images']['OM24_STATUS']
            row['before']=row['before'][:len(row['after'])]
        elif row['role']=='OM24_UNIVERSAL_AUDIO':
            row['after']=p['universal']['images']['OM24_UNIVERSAL_AUDIO']
            row['before']=Old.source_music_slice(row['offset'],len(row['after']))
        rows.append(row)
    before=Old.Data.actual_program()[1]['images']['OM23_MIRROR_STATUS']
    assert len(before)==28
    rows.append(dict(offset=off(43,0xed0a),before=before,
        after=p['guard']['images']['OM25_STATUS_DISPATCH'],role='OM25_STATUS_DISPATCH',bank=43,PC=0xed0a))
    rows.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return rows


def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    placed,_,data=Old.Data.construction(raw);image=bytearray(placed)
    rows=helper_extents()
    for row in rows:
        at=row['offset'];assert placed[at:at+len(row['before'])]==row['before'],row['role']
        image[at:at+len(row['after'])]=row['after']
    image=bytes(image)
    assert image[off(29,0xbfc3):off(29,0xc000)]==raw[off(29,0xbfc3):off(29,0xc000)]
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
        negative_predecessor_SHA256=OLD_CANDIDATE,
        journal=[dict(offset=r['offset'],bank=r['bank'],PC=r['PC'],role=r['role'],
            bytes=len(r['after']),old_hex=r['before'].hex(),new_hex=r['after'].hex())for r in journal['helpers']],
        status_nested_fixed_E_return=True,status_original_caller_offsets=[10,11],
        original_global_Cv3_reset_literal=True,unowned_view_stops_DMC_before_E_restore=True,
        old_E_aliases_literal=True,new_RAM=0,ROM_files=0,Mesen=False)
