"""Repack both facings of Chip and Dale without changing sprite order."""
import re,json
from compact_cv3_music_pages_1214 import ROOT,ROM,CHR,H,pack,item,pixels
PARENT='87bf42bb7d06086724018d4ed848dd32b01adc244ac3303920738fcd33f5c865'
START=CHR+421*1024+416
END=CHR+425*1024
def records(prg):
    src=(ROOT/'src/chip_dale_art.inc').read_text()
    key=bytes(int(x)&255 for x in re.findall(r'lobyte\((\d+)\)',src.split('CdPoseChrLo:')[1].split('CdPoseChrHi:')[0]))
    a=prg.index(key)
    n=len(key)
    assert n==60 and a==658364 and prg.count(key)==1
    for j in range(n):
        cells=[]
        for side in (0,2):
            t=a-4*n+j+side*n
            pos=prg[t]+256*prg[t+n]-0xc000
            assert 0<=pos<8192
            pos+=80*8192
            assert prg[pos]%4==0
            cells.extend(range(pos+1,pos+prg[pos]+1,4))
        yield 256+key[j],a+j,cells
def build(raw,payload=b''):
    assert H(raw)==PARENT and len(payload)<=END-START
    prg=raw[16:CHR]
    chr0=raw[CHR:]
    assert chr0[412*1024:426*1024]==(ROOT/'chr/characters/chip-dale.chr').read_bytes()
    rows=list(records(prg))
    sets=[{item(prg,chr0,p,k)[0]for k in ks}for p,t,ks in rows]
    pools=pack(sets)
    assert len(pools)==10 and len(pools[-1][0])==13
    seen={}
    out=bytearray(raw)
    for page,(pool,group) in enumerate(pools,412):
        base=CHR+page*1024
        tiles=sorted(pool)
        out[base:base+1024]=b''.join(tiles).ljust(1024,b'\0')
        for i in group:
            p,t,ks=rows[i]
            out[16+t]=page-256
            for k in ks:
                tile,f=item(prg,chr0,p,k)
                pair=(2*tiles.index(tile),prg[k+1]^f)
                assert seen.setdefault(k,pair)==pair
                out[16+k:18+k]=bytes(pair)
    out[START:END]=payload.ljust(END-START,b'\0')
    for p,t,ks in rows:
        for k in ks:
            assert pixels(raw,p,k)==pixels(out,256+out[16+t],k)
    assert out[END:]==raw[END:]
    return bytes(out),dict(parent=PARENT,poses=120,cells=len(seen),available=END-START,
        counts=[len(pool)for pool,_ in pools],scope='Independent pixel comparison per sprite in original OAM order')
if __name__=='__main__':print(build(ROM.read_bytes(),b'\xff'*(END-START))[1])
