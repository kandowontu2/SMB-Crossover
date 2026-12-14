"""Recover CV3 body pages by sharing horizontal reflections across poses."""
from pathlib import Path
from hashlib import sha256
import json
from component_cv3_dmc_1214 import ROM,ROOT,player,overlay,encode
PARENT='8c8f558b77fe6f399f44579c15b69769d720f7c23b8a26fa7c4be2f927b5530e'
CHR=1048592
START=CHR+476*1024
END=CHR+494*1024
H=lambda b:sha256(b).hexdigest()
import re
src=(ROOT/'src/cv3_art.inc').read_text()
def records(prg):
 for v in (1,2,3):
  b=83 if v<3 else 85
  data=prg[b*8192:b*8192+8192]
  key=b''.join(bytes(map(int,re.search(f'Cv3V{v}Chr{t}:\\s+.byte ([0-9,]+)',src)[1].split(','))) for t in ('RLo','RUpper','LLo','LUpper'))
  a=data.find(key)
  n=len(key)//4
  assert a>=0,(v,n,prg.find(key))
  for j in range(2*n):
   t=a-4*n+j//n*2*n+j%n
   pos=data[t]+data[t+n]*256-0xc000
   page=data[t+4*n]+256*data[t+5*n]
   assert 0<=pos<8192 and data[pos]%4==0
   yield v,j,page,b*8192+t+4*n,[b*8192+i for i in range(pos+1,pos+1+data[pos],4)]
REV=bytes(int(f'{i:08b}'[::-1],2)for i in range(256))
def flip(b,f):
 if f&64:b=b.translate(REV)
 return b
def item(prg,chr0,page,k):
 x=prg[k]
 assert x<64 and x%2==0
 at=page*1024+x*16
 b=chr0[at:at+32]
 return min((flip(b,f),f) for f in (0,64))
def pack(sets,limit=32):
 pools=[]
 order=sorted(range(len(sets)),key=lambda i:-len(sets[i]))
 while order:
  pool=set()
  group=[]
  while order:
   fits=[i for i in order if len(pool|sets[i])<=limit]
   if not fits:break
   i=max(fits,key=lambda i:(len(pool&sets[i]),len(sets[i])))
   pool.update(sets[i])
   group.append(i)
   order.remove(i)
  pools.append((pool,group))
 return pools

def pixels(rom,page,k):
    # Independent NES bitplane decoder in displayed pixel order.
    x,attr,yoff,xoff=rom[k+16:k+20]
    assert x%2==0 and x<64
    base=CHR+page*1024+x*16
    return (attr&63,yoff,xoff,bytes(
        ((rom[at]>>bit)&1)+2*((rom[at+8]>>bit)&1)
        for y in range(16)
        for line in [15-y if attr&128 else y]
        for at in [base+(line//8)*16+line%8]
        for bit in (range(8) if attr&64 else range(7,-1,-1))))

def build(raw,archive):
    assert H(raw)==PARENT and len(archive)<=END-START
    prg=raw[16:CHR]
    chr0=raw[CHR:]
    assert chr0[460*1024:494*1024]==(ROOT/'chr/characters/cv3.chr').read_bytes()[:34*1024]
    rs=list(records(prg))
    assert len(rs)==236 and {p for _,_,p,_,_ in rs}==set(range(460,494))
    cells=[k for *_,ks in rs for k in ks]
    assert len(cells)==len(set(cells))==1328
    sets=[{item(prg,chr0,page,k)[0]for k in ks}for _,_,page,_,ks in rs]
    pools=pack(sets,31)
    assert len(pools)==16
    out=bytearray(raw)
    allowed=set()
    for page,(pool,group) in enumerate(pools,460):
        tiles=sorted(pool)
        at=CHR+page*1024
        out[at:at+1024]=b''.join(tiles).ljust(1024,b'\0')
        for i in group:
            v,j,old,t,ks=rs[i]
            out[16+t]=page-256
            allowed.add(16+t)
            for k in ks:
                tile,flags=item(prg,chr0,old,k)
                out[16+k]=2*tiles.index(tile)
                out[17+k]^=flags
                allowed.update((16+k,17+k))
    out[START:END]=archive.ljust(END-START,b'\0')
    assert all(a in allowed or CHR+460*1024<=a<END for a,(x,y) in enumerate(zip(raw,out,strict=True)) if x!=y)
    checked=[0,0,0]
    for v,j,old,t,ks in rs:
        page=256+out[16+t]
        assert 460<=page<476
        for k in ks:
            assert pixels(raw,old,k)==pixels(out,page,k),(v,j,k)
            checked[v-1]+=1
    return bytes(out),dict(poses=len(rs),sprites=checked,tiles=[len(pool)for pool,_ in pools],
        bytes_used=len(archive),free=END-START-len(archive),parent=H(raw),pages=[476,493],
        scope='CV3 body records in both directions. Does not qualify other consumers, menu or mapper routing.')

def archive():
    groups=json.loads((ROOT/'docs/qa/cv3-layout-1214.json').read_bytes())['playlists']
    banks=[]
    for row in groups:
        core,score,_=player(row['cues'])
        if not banks:banks.append(core)
        assert core==banks[0]
        banks.append(score)
    parts=[encode(bytes(b)) for b in banks]
    return banks,parts

if __name__=='__main__':
    banks,parts=archive()
    image,receipt=build(ROM.read_bytes(),b''.join(parts))
    receipt.update(parts=list(map(len,parts)),candidate=H(overlay(image)))
    print(receipt)
    out=ROOT/'build/cv3-pages-1214'
    out.mkdir(exist_ok=True)
    (out/'proof.json').write_text(json.dumps(receipt,indent=2)+'\n')
