"""Mirror two left-facing menu silhouettes within their exclusive used tiles.

Root authorized the scoped slot16/26 correction after current-pool proof.
There is no new allocation, asset regeneration, code or colored-preview edit.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json

H=lambda b:sha256(b).hexdigest()
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
CHR=1048592
STREAM_AT,STREAM_BYTES=544299,440
STREAM_SHA='01ceac2a7b466f2a071514b2d5d6386d0633299a36beb7d6e65b15e3ee1178a1'
SLOTS={16:tuple(range(151,157)),26:tuple(range(205,211))}
OLD={
151:'0707071f1f071f3f000000000705051f',152:'80e0e0f0f8fcfcfc0000000080c0d898',
153:'3f1f0f07070f0f1f1e0c010707070707',154:'fcf8f0f8fcfcfcfcd870e0c000808000',
155:'1f1f1f0f07030707080b000000000000',156:'fcf8f8f8f0f0f0f00000000000000000',
205:'000000000001071c0000000000051f11',206:'0000000000004040000000000000c0c0',
207:'1e1783510205050bd0e0fc551a040c0b',208:'000000a0f8f8f8fce0c060a008882004',
209:'05078340000000084579f9640303070f',210:'7c7cbcd878040000401880c078c49ec0'}
OLD={t:bytes.fromhex(v)for t,v in OLD.items()}
REV=bytes(int(f'{v:08b}'[::-1],2)for v in range(256))
offset=lambda tile:CHR+4096+tile*16


def nametable(raw):
    stream=raw[STREAM_AT:STREAM_AT+STREAM_BYTES]
    assert H(stream)==STREAM_SHA,'Current menu literal/repeat stream binding'
    out=bytearray();at=0
    while stream[at]:
        n=stream[at];at+=1
        assert n!=128
        if n<128:out.extend(stream[at:at+1]*n);at+=1
        else:out.extend(stream[at:at+n-128]);at+=n-128
    assert at+1==len(stream)and len(out)==1024
    return bytes(out)


def ownership(raw):
    nt=nametable(raw);rows=[]
    for slot,tiles in SLOTS.items():
        top,col=4+slot//8*4,4+slot%8*3
        cells=[(top+y)*32+col+x for y in range(3)for x in range(2)]
        assert tuple(nt[i]for i in cells)==tiles
        assert len(set(tiles))==6
        foreign={t:sum(v==t for i,v in enumerate(nt[:960])if i not in cells)for t in tiles}
        assert not any(foreign.values()),('Shared menu pattern would change',slot,foreign)
        rows.append(dict(slot=slot,nametable_cells=cells,tiles=tiles,foreign_references=foreign,
            physical_CHR_pages=sorted({4+t//64 for t in tiles})))
    return nt,rows


def program():
    new={}
    for tiles in SLOTS.values():
        for y in range(3):
            for x in range(2):new[tiles[y*2+x]]=bytes(REV[v]for v in OLD[tiles[y*2+1-x]])
    assert set(new)==set(OLD)
    return new


def transform(raw,reverse=False):
    ownership(raw);out=bytearray(raw)
    for tile,new in program().items():
        before,after=(new,OLD[tile])if reverse else(OLD[tile],new)
        at=offset(tile);actual=bytes(out[at:at+16])
        if actual==after:continue
        assert actual==before,('Exact exclusive menu tile preimage',tile,H(actual))
        out[at:at+16]=after
    return bytes(out)


def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def pixels(raw,nt,slot):
    top,col=4+slot//8*4,4+slot%8*3
    out=[]
    for y in range(24):
        row=[]
        for x in range(16):
            tile=nt[(top+y//8)*32+col+x//8];at=offset(tile)+(y&7);bit=7-(x&7)
            row.append((raw[at]>>bit&1)|((raw[at+8]>>bit&1)<<1))
        out.append(row)
    return out


def review(raw):
    nt,owners=ownership(raw);image=compose(raw)
    assert inverse(image,H(raw))==raw and compose(image)==image
    assert inverse(raw)==raw and inverse(inverse(image))==raw
    changed={i for i,(a,b)in enumerate(zip(raw,image))if a!=b}
    owned={i for t in OLD for i in range(offset(t),offset(t)+16)}
    assert changed<=owned and raw[:CHR]==image[:CHR]
    for slot in range(32):
        before,after=pixels(raw,nt,slot),pixels(image,nt,slot)
        assert after==([list(reversed(row))for row in before]if slot in SLOTS else before),('Exact menu raster',slot)
    inventory_path=Path('build/shared-attribute-render-1214/receipt.json')
    inventory=json.loads(inventory_path.read_bytes())['all_roster_palette_preview_pair_v2_1214']
    assert inventory['parent_SHA256']==H(raw)and len(inventory['rows'])==101
    changed_pages={6,7}
    assert all(not changed_pages.intersection(r['CHR_pages'])for r in inventory['rows'].values()),'Colored preview shares edited menu tiles'
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),
        root_scope_grant='Root: proceed scoped silhouette16/26 correction after exact source pool proof; no new resource allocation.',
        owners=owners,existing_pattern_bytes=192,changed_bytes=len(changed),PRG_header_WRAM_archive_and_all_other_CHR_exact=True,
        menu_stream_SHA256=STREAM_SHA,menu_stream_bytes=STREAM_BYTES,nametable_and_attributes_exact=True,
        all32_silhouette_rasters_exact_except_two_horizontal_mirrors=True,
        affected_selectors=['SMB3 MARIO','SMB3 LUIGI','SMB3 TOAD','SMB3 PEACH','SMB3 BOWSER','SMB1 BOWSER'],
        all101_colored_preview_CHR_page_domains_disjoint=True,preview_inventory_parent_SHA256=inventory['parent_SHA256'],
        preview_inventory_path=str(inventory_path),preview_inventory_source_SHA256=inventory['source_SHA256'],
        allocation=dict(new_tiles=0,new_pages=0,new_PRG=0,new_RAM=0),
        native_qualification_pending=True,scope='Exact source raster/ownership proof. Root native before/after menu check remains required; no gameplay facing or live sprite publication changed.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=review(ROM.read_bytes());path=a.output/'receipt.json';q=json.loads(path.read_bytes())
    q['Menu_right_silhouettes_1214']=result;path.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MENU_RIGHT_SILHOUETTES',result['candidate_SHA256'],result['changed_bytes'],flush=True)
