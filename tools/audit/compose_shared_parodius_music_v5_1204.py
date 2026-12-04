"""Private v4 with exact two-byte initialized 2KiB history-wrap correction.

Frozen simple-assembler precedence made >History+8 equal74. The intended
upper page is7C; no code length, label, descriptor or stream moves.
"""
from functools import lru_cache
import compose_shared_parodius_music_v4_1204 as V4

Old=V4.Old;V3=V4.V3;V2=V4.V2;ROOT=V4.ROOT;PARENT=V4.PARENT;ROM=V4.ROM
H=V4.H;off=V4.off;Data=V4.Data;Helpers=V4.Helpers
CANDIDATE=None;QUALIFIED=False
V4_CANDIDATE='faa184547b3ada51d1209bb071a61f2a57ca872da1ecd81d3963d3b171018b5a'


@lru_cache(None)
def program():
    core=Data.actual_program()[0]
    assert core['symbols']['XgLzHistory']==0x7400
    source=core['source'];old='cmp #>XgLzHistory+8'
    assert source.count(old)==2
    source=source.replace(old,'cmp #$7c')
    layout={r['name']:(r['CPU'],len(r['data']))for r in core['fragments']
            if r['name']!='OM23_THREE_HERO_TABLES'}
    p=Helpers.Phase.Core.assemble(source,layout);changes=[]
    for row in core['fragments']:
        if row['name']not in layout:continue
        new=p['images'][row['name']];assert len(new)==len(row['data'])
        for i,(a,b)in enumerate(zip(row['data'],new)):
            if a!=b:
                assert row['name']=='OM23_BACKEND'and(a,b)==(0x74,0x7c)
                assert row['data'][i-1]==0xc9
                changes.append(dict(PC=row['CPU']+i,before=bytes([a]),after=bytes([b])))
    assert len(changes)==2 and p['symbols']==core['symbols']
    return dict(p,changes=changes)


def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    image,journal=V4.construction(raw);assert H(image)==V4_CANDIDATE
    image=bytearray(image)
    for row in program()['changes']:
        at=off(43,row['PC']);assert image[at:at+1]==row['before']
        image[at:at+1]=row['after']
    image=bytes(image)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image,journal


def compose(raw):return construction(raw)[0]


def inverse(image,expected_parent=PARENT):
    image=bytes(image);old=bytearray(image)
    for row in program()['changes']:
        at=off(43,row['PC']);assert old[at:at+1]==row['after']
        old[at:at+1]=row['before']
    assert H(old)==V4_CANDIDATE
    raw=V4.inverse(old,expected_parent=expected_parent);assert compose(raw)==image
    return raw


def describe(raw):
    image,_=construction(raw);q=V4.describe(raw);q['candidate_SHA256']=H(image)
    q['v4_ring_correction']=[dict(physical_bank=43,PC=r['PC'],before=r['before'].hex(),after=r['after'].hex())
        for r in program()['changes']]
    q['history_domain']=[0x7400,0x7c00]
    return q
