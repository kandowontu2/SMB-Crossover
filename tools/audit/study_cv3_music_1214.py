"""Pair the supplied US cartridge driver and the project's CV3 NSF in memory."""
from pathlib import Path
from hashlib import sha256
from struct import pack
from collections import Counter
import json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/cv3-music-1214'
n=(ROOT/'reference/new-roster-audio/cv3/crossover.nsf').read_bytes()
cart=Path("C:/NES/Castlevania III - Dracula's Curse (USA).nes").read_bytes()
r=cart[16:16+cart[4]*16384]
p=n[128:]
from py65.devices.mpu6502 import MPU
class Mem:
 def __init__(self):
  self.ram=bytearray(32768)
  self.banks=list(n[112:120])
  self.reads=set();self.pcs=set();self.writes=set();self.hw=[];self.data=set()
 def __getitem__(self,a):
  if a<32768:
   self.reads.add(a)
   return self.ram[a]
  j=self.banks[(a>>12)-8]*4096+(a&4095)
  self.data.add(j)
  return p[j]
 def __setitem__(self,a,v):
  if 0x5ff8<=a<=0x5fff:self.banks[a-0x5ff8]=v;return
  self.writes.add(a)
  if 0x4000<=a<=0x4017:self.hw.append((a,v))
  assert a<32768
  self.ram[a]=v
def call(m,pc,a=0):
 c=MPU(memory=m,pc=pc)
 c.a=a
 c.stPushWord(0x5fff)
 while c.pc!=0x6000:
  m.pcs.add(c.pc)
  assert c.processorCycles<20000 and c.pc>=32768,(hex(c.pc),c.processorCycles)
  c.step()
 return c.processorCycles

class Original(Mem):
 def __init__(self):
  super().__init__()
  self.banks=[0x30,0x31,0x32,0x33,14,15,62,63]
 def __getitem__(self,a):
  if a<32768:return super().__getitem__(a)
  j=self.banks[(a>>12)-8]*4096+(a&4095)
  self.data.add(j)
  return r[j]
 def __setitem__(self,a,v):
  if a==0x5115:
   self.banks[:4]=list(range((v&126)*2,(v&126)*2+4))
   return
  super().__setitem__(a,v)

def ranges(values):
 result=[]
 for value in sorted(values):
  if not result or value>result[-1][1]:result.append([value,value+1])
  else:result[-1][1]=value+1
 return result
def pair(index,ticks):
 m=Original()
 q=Mem()
 m.ram[0x21]=0x98
 request=p[0xcf80+index]
 call(m,0xe227)
 call(m,0xe25f,request)
 call(q,0xffe0,index)
 assert m.hw==q.hw
 digest=sha256()
 samples=set()
 triggers=Counter()
 writes=peak=0
 first=last=None
 address=size=None
 for tick in range(ticks):
  peak=max(peak,call(m,0xe24e))
  call(q,0xe24e)
  assert m.hw==q.hw,(index,tick,m.hw,q.hw)
  digest.update(pack('<H',len(m.hw)))
  for reg,value in m.hw:
   digest.update(pack('<HB',reg,value))
   if reg in (0x4002,0x4006,0x400a):
    if first is None:first=tick
    last=tick
   if reg==0x4012:address=0xc000+value*64
   if reg==0x4013:size=1+value*16
   if reg==0x4015 and value&16:
    assert address and size and address+size<=0xe000,(address,size)
    offset=address-0xc000
    assert r[0xe000+offset:0xe000+offset+size]==p[0xb000+offset:0xb000+offset+size]
    samples.update(range(address,address+size))
    triggers[(address,size)]+=1
  writes+=len(m.hw)
  m.hw.clear()
  q.hw.clear()
 return dict(index=index,request=request,ticks=ticks,writes=writes,peak=peak,
    first_pitch=first,last_pitch=last,SHA256=digest.hexdigest(),
    starts=[[*k,v] for k,v in sorted(triggers.items())],DMC=ranges(samples),
    PRG_pages={str(j):sum(x//4096==j for x in m.data) for j in sorted(set(x//4096 for x in m.data))},
    RAM=ranges(x for x in m.writes if x<0x800)),m.data,samples
def main():
 assert len(r)==0x40000 and n[8:14]==bytes.fromhex('0080e0ff4ee2')
 rows=[];data=set();samples=set()
 for index in range(28):
  row,used,pcm=pair(index,3600)
  print(index,row['writes'],row['last_pitch'],len(used),len(pcm),flush=True)
  rows.append(row)
  data.update(used)
  samples.update(pcm)
 result=dict(passed=True,source=sha256(cart).hexdigest(),nsf=sha256(n).hexdigest(),
  ticks=sum(row['ticks'] for row in rows),PRG_bytes=len(data),DMC_bytes=len(samples),sample_ranges=ranges(samples),
  rows=rows,scope='Paired register writes and triggered sample data. Static APU register readback model. One minute per cue with no guarantee of complete loops or storage ownership.')
 OUT.mkdir(exist_ok=True)
 (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
