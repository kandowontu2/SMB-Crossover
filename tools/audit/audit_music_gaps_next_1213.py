"""Current source-gap screen and literal-SFX packing sizing, one receipt only.

No ROM, assembler-output, emulator, capture or Git writes.  This is a storage
screen, not an allocator grant or a replacement audio implementation.
"""
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch
import json
import re

import check_metroid_reclaim_1213 as Base
import review_tmnt_extra_lease_current_1212 as Lease
import component_turtle_scores_1213 as Scores
from study_sunny_music_archive_codec_1212 import encode
from audit_music_driver_duplicates_1213 import unpack

ROOT, H, OFF, ROM, W = Base.ROOT, Base.H, Base.OFF, Base.ROM, Base.W
OUT = ROOT/'build/music-gap-next-1213/receipt.json'
PARENT = 'e958fa4d37d55601a73145e65d6dbcb4176c57747a3008209181e1e112a454e5'


def intervals(values):
    rows=[]
    for value in sorted(values):
        if rows and rows[-1][1]==value:rows[-1][1]+=1
        else:rows.append([value,value+1])
    return rows


def linked_gaps(b,raw):
    occupied=defaultdict(set)
    for seg in b['segs'].values():
        if 'ooffs' not in seg:continue
        a=int(seg['ooffs'],0);z=a+int(seg['size'],0)
        for bank in range(max(0,(a-16)//8192),min(127,(z-17)//8192)+1):
            occupied[bank].update(range(max(a,OFF(bank,0xa000)),min(z,OFF(bank,0xa000)+8192)))
    gaps=[]
    for bank in range(128):
        a=OFF(bank,0xa000)
        for lo,hi in intervals(set(range(a,a+8192))-occupied[bank]):
            gaps.append(dict(bank=bank,offset=lo-a,bytes=hi-lo))
    ff=[]
    for bank in range(128):
        image=raw[OFF(bank,0xa000):OFF(bank,0xa000)+8192]
        ff.extend((len(m.group()),bank,m.start())for m in re.finditer(b'\xff+',image))
    return dict(largest_declared_holes=sorted(gaps,key=lambda v:-v['bytes'])[:8],
        maximum_FF_run=dict(zip(('bytes','bank','offset'),max(ff))),
        warning='The frozen link omits delivered overlays. A declared hole or FF run is not a grant.',
        rejected_apparent_tails=[
            dict(bank=25,CPU=[0xb299,0xc000],owners=['BILL_COLD 1299..1CB9','RYU_COLD 1CB9..1F9E']),
            dict(bank=122,CPU=[0xb725,0xc000],owners=['GIMMICK_MOVE 1740..1FF3']),
            dict(bank=58,offset=[0x1871,0x2000],owners=['SOPHIA_BODY_COLD 1871..1FAA']),
            dict(bank=125,owners=['Live cloned fixed E/IRQ/DMC bank; debug link omission']),
            dict(bank=11,owners=['Delivered Prince A000..B349 and host B400..B500; foreign B378..B400 retained'])])


def kirby_tmnt(raw):
    slots={(bank,a) for bank,lo,hi in Lease.Holes.SLOTS for a in range(lo,hi)}
    actual=Lease.Packed.plan()[1]
    used=set()
    original=Lease.Packed.M.T.original()[2]
    for a,v in actual.items():
        if a>=0xc000:continue
        bank=104 if a<0xa000 else 107
        norm=0xa000+(a&8191)
        assert (bank,norm) in slots
        assert raw[OFF(bank,a)]==original[v-0x8000],('TMNT retained byte',bank,hex(a))
        used.add((bank,norm))
    extra={(bank,0xa000+(a&8191))for bank,lo,hi in Scores.SPANS for a in range(lo,hi)}
    assert extra<=slots and used.isdisjoint(extra)
    quick_path=ROOT/'docs/qa/quick-score-1213.json'
    quick=json.loads(quick_path.read_bytes());assert quick['passed']
    quick_data=b''.join(raw[OFF(104,a):OFF(104,a)+z-a]for row in quick['storage']for a,z in (row['CPU'],))
    assert H(quick_data)==quick['rows'][-1]['sha256']
    quick_used={(104,0xa000+(a&8191))for row in quick['storage']for a in range(*row['CPU'])}
    irq_used={(104,a)for a in range(0xa000,0xa044)}
    assert raw[OFF(104,0x8000):OFF(104,0x8000)+68]==raw[OFF(126,0x8000):OFF(126,0x8000)+68]
    assert len(quick_used)==841 and len(irq_used)==68
    remaining=slots-used-extra-quick_used-irq_used
    spans=tuple((bank,a,z)for bank in (104,107)
        for a,z in intervals({a for b,a in remaining if b==bank}))
    src=Lease.Holes.C.Kirby.V1.source()[0][128:]
    for bank,a,z in spans:
        at=(bank-104)*8192+(a&8191)
        assert raw[OFF(bank,a):OFF(bank,a)+z-a]==src[at:at+z-a],('New overlay in residual slot',bank,hex(a))
    Lease.Holes.sites(raw)
    assert all(raw[OFF(38,0xc0fc)+i]&127 not in (104,107)for i in range(66))
    with patch.object(Lease,'SPANS',spans):keeper=Lease.keeper_review(raw)
    return dict(original_pool_bytes=len(slots),retained_Tmnt_bytes=len(used),
        additional_turtle_score_grant_bytes=len(extra),remaining_bytes=len(remaining),
        Quick_Man_score_bytes=len(quick_used),Quick_Man_receipt_SHA256=H(quick_path.read_bytes()),
        live_IRQ_clone_bytes=len(irq_used),
        largest_span=max(z-a for _,a,z in spans),remaining_spans=spans,
        current_remaining_bytes_equal_original_Kirby=True,
        current_Kirby_static_and_registered_recurrence_rebound=keeper['passed'],
        Kirby_tracks=keeper['current_registered_tracks'],
        public144_RDA224_and_legacy66_exclude_banks=True,
        allocation_granted=False,scope='Normal initialized registered keepers; fragmented residual pool only.')


def sfx(raw,b):
    paths=[ROOT/'audio'/n for n in ('remaining-source-sfx.inc','bass-source-sfx.inc','sophia-land-sfx.inc')]
    excluded={'AvSfxMasks','AvSfxLo','AvSfxHi','BassSfxRequests','BassSfxMasks','BassSfxPriorities','BassSfxLo','BassSfxHi'}
    parts=[]
    for path in paths:
        label=None;data=bytearray()
        def flush():
            if not data:return
            at=W.location(b,label)
            assert raw[at:at+len(data)]==data,('Literal source mismatch',label)
            parts.append((label,bytes(data)))
        for line in path.read_text().splitlines():
            line=line.split(';')[0].strip()
            match=re.fullmatch(r'(\w+):',line)
            if match:
                flush();data=bytearray();name=match[1]
                label=name if name.startswith(('AvSfx','BassSfx'))and name not in excluded else None
            elif line.startswith('.byte')and label:
                for token in line[5:].split(','):
                    token=token.strip()
                    if token[:1]in ('<','>'):
                        v=int(b['syms'][token[1:]]['val'],0)
                        data.append((v if token[0]=='<'else v>>8)&255)
                    else:data.append(int(token,0))
        flush()
    # RefillLoopPoint is an internal pointer target, not another public effect.
    effects=[]
    for name,data in parts:
        if name=='BassSfxRefillLoopPoint':
            assert effects[-1][0]=='BassSfxGetEnergyLoop'
            effects[-1]=(effects[-1][0],effects[-1][1]+data)
        else:effects.append((name,data))
    corpus=b''.join(data for _,data in effects);packed=encode(corpus)
    assert unpack(packed,len(corpus))==corpus
    independent=[]
    for name,data in effects:
        p=encode(data);assert unpack(p,len(data))==data
        independent.append(len(p))
    return dict(effects=len(effects),literal_label_chunks=len(parts),literal_bytes=len(corpus),
        literal_SHA256=H(corpus),all_current_source_bytes_bound=True,
        whole_LZ_dictionary_bytes=len(packed),whole_gross_saving=len(corpus)-len(packed),
        independent_LZ_bytes=sum(independent),independent_gross_saving=len(corpus)-sum(independent),
        all_bytes_roundtrip=True,source_bindings={str(p.relative_to(ROOT)):H(p.read_bytes())for p in paths},
        limitations=['Gross storage sizing only; no replacement parser, cache, directory or runtime decoder implemented.',
            'Whole corpus requires a new admitted decode/cache lifetime; no WRAM lease assumed.',
            'DMC sample bytes and metadata tables excluded. Decoder and directory cost still to subtract.'])


def main():
    raw=ROM.read_bytes();assert H(raw)==PARENT,H(raw)
    b=W.Symbols.bundle()
    q=dict(passed=True,source_only=True,current_SHA256=H(raw),ROM_writes=0,Mesen=False,
        linked_source_screen=linked_gaps(b,raw),Kirby_Tmnt=kirby_tmnt(raw),literal_SFX=sfx(raw,b),
        result='No new source-qualified 3072-byte extent or net packing recovery established.',
        exclusions=['Metroid A17 A48B..B000 explicitly excluded.',
            'Prior MM3/Proto recovery already occupied by delivered Prince.',
            'Rogue Dawn rough holes are not source-closed and are not counted as free storage.'],
        source_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_GAPS',H(OUT.read_bytes()),q['Kirby_Tmnt']['remaining_bytes'],q['literal_SFX']['whole_gross_saving'])


if __name__=='__main__':main()
