"""Compare pitch-class prefixes in the supplied GB tracker data and installed NES sound engine."""
from pathlib import Path
from struct import unpack_from
from hashlib import sha256
import json
ROOT=Path(__file__).resolve().parents[2]
r=(Path.home()/'Downloads/SuperMarioBrosMini.gb').read_bytes()
H=lambda x:sha256(x).hexdigest()
assert H(r)=='837d39a438f85c5b3ef32c4e41c6c4403147046a7e93bdeac039a09a4a202c81'
songs={}
for i in range(len(r)-22):
 if not 1<=r[i]<=16 or not 64<=r[i+2]<128:continue
 a=unpack_from('<10H',r,i+1)
 if not all(0x4000<=v<0x8000 for v in a[:8]):continue
 b=(i//16384-1)*16384
 n=r[b+a[0]]
 if not (0<n<=128 and n%2==0 and a[2]-a[1]==a[3]-a[2]==a[4]-a[3]==n):continue
 def notes(ptr):
  out=[]
  for p in unpack_from('<%dH'%(n//2),r,b+ptr):
   out.extend(r[b+p:b+p+192:3])
  return out
 ch=[notes(x) for x in a[1:5]]

 songs[i]=[[x%12 for x in seq if x<90] for seq in ch[:3]]
assert len(songs)==23
import math

import check_mario_native_music_1211 as A
d=A.W.Symbols.bundle()['syms']
raw=A.C.ROM.read_bytes()
def native(area,event):
 m=A.Flat(raw)
 m[40960:49152]=raw[40976:49168]
 m[0x771]=1
 m[int(d['AreaMusicQueue']['val'],0)]=area
 m[int(d['EventMusicQueue']['val'],0)]=event
 tracks=[[],[],[]]
 for tick in range(1100):
  A.flat_call(m,0xaa23,{})
  for addr,v in m.writes:
   if addr in (0x4003,0x4007,0x400b):
    ch=(addr-0x4003)//4
    period=(v&7)*256+m[addr-1]
    tracks[ch].append(round(69+12*math.log2(1789773/(16*(period+1)*440)))%12)
 return tracks

assert raw[40976+0xa23:40976+0xa2c]==bytes.fromhex('ad7107d0044c9fb7ea')
# GB header candidates, NES and GB channels, required opening length.
refs=dict(ground=(0x21f17,2,2,21),water=(0x3aa41,1,0,21),
 underground=(0xd6875,1,0,21),castle=(0xb7fc7,2,2,10),
 intro=(0xd5cf9,2,2,7),star=(0xf5989,2,2,10),bonus=(0xf5989,2,2,10),
 die=(0x14852,2,2,8),game_over=(0xe1d62,1,0,10),
 win=(0xe5ffe,0,0,16),win_castle=(0x5554,1,0,21),hurry=(0xea535,0,0,14))
results={}
for role,cue in A.ROLES.items():
 addr,x,y,n=refs[role]
 src=songs[addr]
 dst=native(*cue)
 assert len(dst[x])>=n and src[y][:n]==dst[x][:n],role
 results[role]=dict(header=hex(addr),NES_channel=x,GB_channel=y,matching_notes=n,
   differences_in_first_16=[sum(a!=b for a,b in zip(src[j][:16],dst[k][:16])) for j,k in ((0,1),(1,0),(2,2))])
assert len(results)==12 and results['ground']['differences_in_first_16'][0]>0
out=dict(passed=True,GB=H(r),nightly=H(raw),headers=len(songs),roles=results,
 scope='Opening pitch classes only. Bonus and star share a comparison. GB cue routing, rhythm, instrumentation and complete songs are unverified. Native SMB1 arrangements remain in use.')
p=ROOT/'build/mini-music-1214/proof.json'
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps(out,indent=2)+'\n')
print(out['nightly'],len(results))
