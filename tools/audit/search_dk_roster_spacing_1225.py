"""Finite source-only row-layout search inside the existing menu stream.

Every source portrait tile and its palette are preserved. No CPU execution,
new allocation, ROM output, rendering test or installation is performed.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import propose_dk_roster_spacing_1225 as Frozen

ROOT=Path(__file__).resolve().parents[2]
KEY='DK_roster_spacing_funded_search_1225'
H=lambda b:sha256(b).hexdigest()
FROZEN_SOURCE='210deba553c0d4dfe2c53be70feca7ac9a56c445eed50dcf7cf1ccb233c0f372'


def layout(raw,old,top,left):
    new=bytearray(old);source=set();targets=set();moves=[]
    for slot in range(24,32):
        width=3 if slot==27 else 2;col=4+(slot-24)*3
        source.update(y*32+x for y in range(16,19)for x in range(col,col+width))
    for i in source:new[i]=36
    for slot in range(24,32):
        index=slot-24;width=3 if slot==27 else 2;oldcol=4+index*3
        col=left+index*3+(index>=4)
        assert 1<=col and col+width<=32
        for dy in range(3):
            for dx in range(width):
                src=(16+dy)*32+oldcol+dx;dst=(top+dy)*32+col+dx
                assert dst not in targets and (dst in source or old[dst]==36)
                assert Frozen.attr(old,16+dy,oldcol+dx)==Frozen.attr(old,top+dy,col+dx)
                new[dst]=old[src];targets.add(dst)
        moves.append(dict(slot=slot,old_top=16,old_left=oldcol,new_top=top,new_left=col,
            width_tiles=width,height_tiles=3,delta_x_pixels=(col-oldcol)*8,delta_y_pixels=(top-16)*8))
    assert new[960:]==old[960:]
    assert all(i in source|targets for i,(a,b)in enumerate(zip(old,new))if a!=b)
    lows=bytes(((top+1)*32+m['new_left']-1)&255 for m in moves)
    geometry=bytearray(raw);geometry[Frozen.LOW_AT+24:Frozen.LOW_AT+32]=lows
    cursors=Frozen.cursor_rows(geometry,new)
    assert len({r['address']for r in cursors})==33
    assert all(r['tile']==36 for r in cursors)
    for m in moves:
        for dy in range(3):
            for dx in range(m['width_tiles']):
                assert new[(top+dy)*32+m['new_left']+dx]==old[(16+dy)*32+m['old_left']+dx]
    return bytes(new),lows,moves,cursors


def plan(raw):
    assert H(raw)==Frozen.PIN and H(Path(Frozen.__file__).read_bytes())==FROZEN_SOURCE
    # Run the frozen exact current source/reader assertions. Its held443B
    # failure is an input constraint, not a reason to expand the envelope.
    _,parent=Frozen.records(raw);assert not parent['passed']and parent['minimum_stream_bytes']==443
    before=raw[Frozen.STREAM_AT:Frozen.STREAM_AT+440];old,_=Frozen.decode(before)
    cases=[];options=[]
    for top in (16,15,17):
        for left in range(1,7):
            try:new,lows,moves,cursors=layout(raw,old,top,left)
            except AssertionError:
                cases.append(dict(top=top,left=left,valid=False,reason='Collision, palette, bounds or distinct blank cursor constraint'))
                continue
            stream,_=Frozen.encode_minimum(new)
            # Prefer the smallest aggregate portrait displacement, then the
            # least compressed bytes. Vertical row shifts carry a tie cost.
            displacement=sum(abs(m['delta_x_pixels'])+abs(m['delta_y_pixels'])for m in moves)
            score=(displacement,len(stream),abs(top-16),left)
            cases.append(dict(top=top,left=left,valid=True,encoded_bytes=len(stream),fits=len(stream)<=440,
                aggregate_translation_pixels=displacement,NT_SHA256=H(new),cursor_lows=lows.hex()))
            if len(stream)<=440:options.append((score,new,lows,moves,cursors,stream))
    result=dict(source_only=True,CPU=False,Mesen=False,ROM_files=0,new_allocation=False,installed=False,qualified=False,
        source_SHA256=H(Path(__file__).read_bytes()),frozen_constraint_source_SHA256=FROZEN_SOURCE,
        parent_SHA256=Frozen.PIN,capacity=440,search_cases=cases,passed=False,
        algorithm='Exhaustive18 coherent row layouts; exact DP shortest literal/repeat encoding for each valid1024-byte NT.',
        preserved='Every source portrait tile, source/destination palette equality, all attributes, foreignNT, allCHR and header; all33 actual cursor cells blank and distinct.')
    if not options:
        result['blocker']='No valid layout in this finite family fits440.';return [],result
    score,new,lows,moves,cursors,stream=min(options,key=lambda r:r[0])
    records=[dict(offset=Frozen.STREAM_AT,before=before,after=stream.ljust(440,b'\0'),role='Existing440B NT stream'),
        dict(offset=Frozen.LOW_AT+24,before=raw[Frozen.LOW_AT+24:Frozen.LOW_AT+32],after=lows,role='Existing last-row cursor lows')]
    image=bytearray(raw);allowed=set()
    for row in records:
        at=row['offset'];assert image[at:at+len(row['before'])]==row['before']
        image[at:at+len(row['after'])]=row['after'];allowed.update(range(at,at+len(row['after'])))
    assert all(i in allowed for i,(a,b)in enumerate(zip(raw,image))if a!=b)
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    assert Frozen.decode(image[Frozen.STREAM_AT:Frozen.STREAM_AT+440])==(new,len(stream))
    inverse=bytearray(image)
    for row in reversed(records):inverse[row['offset']:row['offset']+len(row['before'])]=row['before']
    assert inverse==raw
    result.update(passed=True,candidate_SHA256=H(image),exact_inverse_SHA256=H(inverse),
        selected=dict(top=moves[0]['new_top'],left=moves[0]['new_left'],score=score,stream_bytes=len(stream),
            reserved_padding_bytes=440-len(stream),NT_SHA256=H(new),stream_SHA256=H(stream),moves=moves),
        all33_cursor_cells=cursors,all33_blank_and_distinct=True,all_CHR_literal=True,attributes_literal=True,
        initializer_code_literal=True,foreign_NT_bytes_literal=True,source_reader_bindings=parent['source_reader_contract'],
        cursor_reader_bindings=parent['cursor_reader_contract'],source_bindings=parent['source_bindings'],
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in records],
        remaining=['Root exact source layout/reader review','Actual initialized constructor/caller/IRQ/NMI and navigation qualification','Root native lifecycle/display checks'])
    return records,result


def save(path,value):
    old=path.read_bytes();text=old.decode();assert KEY not in json.loads(old)
    end=text.rfind('}');addition=(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(value,separators=(',',':'))
    new=text[:end]+addition+text[end:];assert new[:end]==text[:end]and new[end+len(addition):]==text[end:]
    temp=path.with_name('receipt.dk-search.tmp');temp.write_bytes(new.encode());assert path.read_bytes()==old;temp.replace(path)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();_,q=plan(raw);save(a.output/'receipt.json',q)
    print('DK_SPACING_SEARCH',q['passed'],q.get('candidate_SHA256'),q.get('selected'),H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
