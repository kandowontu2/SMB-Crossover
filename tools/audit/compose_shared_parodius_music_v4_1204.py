"""Private v3 plus a mapped-stream tail for each deferred ordered Tick.

Manual ED removed the only new-image reference to the old23B OldRest. Its
first bytes now map the initialized source A stream, then run frozen Tick.
"""
from functools import lru_cache
import compose_shared_parodius_music_v3_1204 as V3

Old=V3.Old;V2=V3.V2;ROOT=V3.ROOT;PARENT=V3.PARENT;ROM=V3.ROM
H=V3.H;off=V3.off;Data=V3.Data;Helpers=V3.Helpers
CANDIDATE=None;QUALIFIED=False


@lru_cache(None)
def stream_map():
    core=Data.actual_program()[0];symbols=core['symbols']
    source=f'''XgAudioBank=${symbols['XgAudioBank']:04x}
OM23Tick=${symbols['OM23Tick']:04x}
.segment "OM27_STREAM_MAP"
lda XgAudioBank
ora #$80
sta $5115
jmp OM23Tick
'''
    p=Helpers.Phase.Core.assemble(source,{'OM27_STREAM_MAP':(0xfdf7,23)})
    call=symbols['OM23StableTick']+4
    before=bytes((0x20,symbols['OM23Tick']&255,symbols['OM23Tick']>>8))
    assert len(p['images']['OM27_STREAM_MAP'])<=23
    return dict(p,call=call,old_call=before,new_call=bytes.fromhex('20f7fd'))


def helper_extents():
    rows=V3.helper_extents();p=stream_map();core=Data.actual_program()[0]
    wrapper=next(row for row in core['fragments']if row['name']=='OM23_MAP_WRAPPERS')
    i=p['call']-wrapper['CPU'];assert wrapper['data'][i:i+3]==p['old_call']
    oldrest=Data.actual_program()[1]['images']['OM23_MIRROR_OLD_REST']
    code=p['images']['OM27_STREAM_MAP']
    rows.extend((dict(offset=off(43,p['call']),before=p['old_call'],after=p['new_call'],
        role='OM27_STABLE_TICK_MAPPED_CALL',bank=43,PC=p['call']),
        dict(offset=off(43,0xfdf7),before=oldrest[:len(code)],after=code,
        role='OM27_STREAM_MAP',bank=43,PC=0xfdf7)))
    rows.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return rows


def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    placed,_,data=Data.construction(raw);image=bytearray(placed);rows=helper_extents()
    for row in rows:
        at=row['offset'];assert placed[at:at+len(row['before'])]==row['before'],row['role']
        image[at:at+len(row['after'])]=row['after']
    image=bytes(image)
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
    assert H(placed)==Data.CANDIDATE
    raw=Data.inverse(placed,expected_parent=expected_parent)
    assert compose(raw)==image
    return raw


def describe(raw):
    image,journal=construction(raw)
    q=V3.describe(raw);q['candidate_SHA256']=H(image)
    q['journal']=[dict(offset=r['offset'],bank=r['bank'],PC=r['PC'],role=r['role'],
        bytes=len(r['after']),old_hex=r['before'].hex(),new_hex=r['after'].hex())for r in journal['helpers']]
    q['deferred_Tick_maps_initialized_source_stream']=True
    q['former_OldRest_unreachable_under_manual_ED']=True
    return q
