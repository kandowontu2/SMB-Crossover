"""Bounded native-only Karnov soundtrack footprint census; no ROM outputs."""
from pathlib import Path
from hashlib import sha256
import json
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_dk_music_1213 as C
ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path('C:/NES/Karnov (USA).nes')
SHA='0d49c1120fc13ead1efe4429f7cbb4f01b90e2486c66661c46e922dda6dc830a'

class Bus(list):
 def __init__(self):
  r=SOURCE.read_bytes();assert sha256(r).hexdigest()==SHA
  super().__init__([0]*65536);list.__setitem__(self,slice(0xa000,0xc000),r[16+13*8192:16+14*8192])
  self.reads=set();self.heads=set();self.writes=set();self.events=[]
 def __getitem__(self,a):
  if isinstance(a,int):self.reads.add(a)
  return list.__getitem__(self,a)
 def __setitem__(self,a,v):
  assert isinstance(a,int)and a<0x8000,('Write domain',hex(a),v)
  self.writes.add(a)
  if 0x4000<=a<=0x4017:self.events.append((a,v))
  return list.__setitem__(self,a,v)

def call(c,pc,a=0):
 m=c.memory;c.a=a;c.x=c.y=0;c.p=0x24;c.sp=0xfd;c.stPushWord(0x7eff);c.pc=pc;m.events=[]
 for _ in range(50000):
  if c.pc==0x7f00:break
  assert 0xa000<=c.pc<0xa95e,('PC domain',hex(c.pc));assert m[c.pc]!=0,('BRK',hex(c.pc))
  m.heads.add(c.pc);c.step()
 else:raise AssertionError(('Call bound',hex(c.pc)))
 assert c.sp==0xfd;return m.events

def census():
 rows=[];cohorts={}
 for cue in range(27,36):
  m=Bus();c=NesMPU(memory=m);call(c,0xa000);call(c,0xa003,cue);seen={};repeat=None;inactive=None;apu=set();stores=0
  for frame in range(16384):
   events=call(c,0xa006);stores+=len(events);apu.update(a for a,v in events)
   state=bytes(m[0xf0:0x100])+bytes(m[0x300:0x400])
   if repeat is None and state in seen:repeat=dict(first=seen[state],repeat=frame+1,period=frame+1-seen[state])
   seen[state]=frame+1
   if inactive is None and m[0x30a]==0:inactive=frame+1
   if frame+1>=2048 and(repeat is not None or inactive is not None and frame+1>=inactive+128):break
  code=set()
  for pc in m.heads:code.update(range(pc,pc+C.SIZE[MPU.disassemble[m[pc]][1]]))
  data={a for a in m.reads if a>=0xa000 and a not in code}
  rows.append(dict(cue=cue,frames=frame+1,ordered_APU_intents=stores,active_music_mask=m[0x30a],
   first_inactive=inactive,repeat=repeat,executed_code_bytes=len(code),read_ROM_data_bytes=len(data),
   trace_native_code_and_data_lower_bound=len(code|data),DPCM_DAC_writes=bool(apu.intersection(range(0x4010,0x4014)))))
  cohorts[cue]=dict(code=code,data=data,writes=m.writes)
 groups=[]
 for cues in((31,),(31,32),(31,32,33),(31,32,33,34),(30,31,32,33,34)):
  code=set.union(*(cohorts[i]['code']for i in cues));data=set.union(*(cohorts[i]['data']for i in cues));writes=set.union(*(cohorts[i]['writes']for i in cues))
  groups.append(dict(cues=cues,executed_code_bytes=len(code),ROM_data_bytes=len(data-code),native_trace_union_lower_bound=len(code|data),
   source_RAM_writes=sorted(a for a in writes if a<0x100 or 0x300<=a<0x400)))
 return dict(passed=True,source_ROM_SHA256=SHA,music=rows,groups=groups,
  scope='Native source finite reachability lower bounds only. Excludes projected-code growth, handlers outside sampled paths, host and source-indirect RAM translation; not an assembled component or final fit claim.')

if __name__=='__main__':
 q=census();out=ROOT/'build/karnov-tiny-music-1213';out.mkdir(exist_ok=True)
 (out/'component.json').write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(dict(music=q['music'],groups=[{k:v for k,v in g.items()if k!='source_RAM_writes'}for g in q['groups']])))
