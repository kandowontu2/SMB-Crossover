"""Repack the existing Zelda II poses into two MMC5 pages for a music archive."""
from pathlib import Path
from hashlib import sha256
import json
ROOT=Path(__file__).resolve().parents[2]
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
OUT=ROOT/'build/z2-pages-1214'
SHA='ae7eca3d789bebb6898babe71e090487d3df12e17cca729f69ba57524339c4e6'
H=lambda x:sha256(x).hexdigest()
TABLE=574138
CHR=1048592
START=CHR+308*1024
END=CHR+319*1024
def pose(raw,i):
    return 256+raw[TABLE+i]
def records(raw,i):
    for at in (TABLE-54,TABLE-108):
        ptr=raw[at+i]+256*raw[at+27+i]
        start=16+70*8192+ptr-0xc000
        n=raw[start]
        assert 0xc000<=ptr<0xc23f and n in (4,16,20,24)
        yield range(start+1,start+n+1,4)
def pair(raw,page,k):
    assert k<64 and k%2==0
    at=CHR+1024*page+16*k
    return raw[at:at+32]
def build(raw,archive):
    assert H(raw)==SHA and len(archive)==END-START
    assert [pose(raw,i) for i in range(27)]==[*range(308,319),*([319,320]*8)]
    assert raw[TABLE+27:TABLE+54]==bytes([1])*27
    out=bytearray(raw)
    out[START:END]=archive
    tiles=[[],[]]
    seen=set()
    for i in [11,12,3,*[j for j in range(11) if j!=3],*range(13,27)]:
        cells=[k for r in records(raw,i) for k in r]
        assert seen.isdisjoint(cells)
        seen.update(cells)
        pixels=[pair(raw,pose(raw,i),raw[k]) for k in cells]
        def rank(j):
            added=len(set(pixels).difference(tiles[j]))
            count=added+len(tiles[j])
            return (count>31,added,count,j)
        page=(i-11)%2 if i>=11 else min(range(2),key=rank)
        out[TABLE+i]=319+page-256
        for k,tile in zip(cells,pixels):
            if tile not in tiles[page]:tiles[page].append(tile)
            out[k]=2*tiles[page].index(tile)
    for page,ts in enumerate(tiles):
        assert len(ts)<=31
        a=END+page*1024
        out[a:a+1024]=b''.join(ts).ljust(1024,b'\0')
    for i in range(27):
        for before,after in zip(records(raw,i),records(out,i),strict=True):
            assert before==after
            for k in before:
                assert raw[k+1:k+4]==out[k+1:k+4]
                assert pair(raw,pose(raw,i),raw[k])==pair(out,pose(out,i),out[k])
    assert all(a in seen or TABLE<=a<TABLE+27 or START<=a<END+2048
               for a,(x,y) in enumerate(zip(raw,out)) if x!=y)
    return bytes(out),dict(pairs=list(map(len,tiles)),sprites=len(seen),poses=27,facings=2,
        pages=[pose(out,i) for i in range(27)],archive_bytes=len(archive),parent=SHA,
        scope='Bound metasprite records and both 8x8 halves of each 8x16 pattern. No general CHR grant.')
def sample():
    return build(ROM.read_bytes(),bytes([0xaa,0x55])*((END-START)//2))
if __name__=='__main__':
    data,q=sample()
    q['test_sha']=H(data)
    print(q)
    OUT.mkdir(exist_ok=True)
    (OUT/'geometry.json').write_text(json.dumps(q,indent=2)+'\n')
