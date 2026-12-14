"""Original CPU-only Contra Force footprint census; no driver/ROM writer."""
from pathlib import Path
from hashlib import sha256
import json,re,zipfile
from verify_native_relocation import NesMPU
from py65.devices.mpu6502 import MPU
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/cf-music-1213/census.json'
SOURCE=Path('C:/NES/Contra Force (USA).nes')
SOURCE_SHA='ba5337367a2140c72ae40826ff4fb9b86a38798ed129edc9bd519aec8818abfa'
CHECKPOINT=ROOT/'docs/qa/checkpoints/2026-10-30/contra-force-initial-source/source-only.zip'
SOURCE_ASM='build/contra-force-source-v1/source/bank_08.asm'
ASM_SHA='06feb51679ca29cd83ce2e4619d9a15f30ea660d451493482e02416b72e3f099'
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
TRACKS=[(0x74,'stage1-ground'),(0x7c,'stage2-water'),(0x80,'stage3-underground'),
        (0x84,'stage4-castle'),(0x88,'stage5-sky'),(0x90,'boss-hurry'),
        (0x70,'player-select-star'),(0x67,'pause'),(0x9c,'stage-clear'),
        (0xa4,'game-over'),(0xa0,'dialog'),(0x5d,'death')]
H=lambda data:sha256(data).hexdigest()

def ranges(values):
 result=[]
 for at in sorted(values):
  if result and result[-1][1]==at:result[-1][1]+=1
  else:result.append([at,at+1])
 return result

class Bus(list):
 def __init__(self,raw):
  super().__init__([0]*65536)
  list.__setitem__(self,slice(0x8000,0xc000),raw[0x10010:0x14010])
  list.__setitem__(self,slice(0xc000,0x10000),raw[0x18010:0x1c010])
  self.events=[];self.reads=set();self.writes=set();self.heads=set()
 def __getitem__(self,a):
  if isinstance(a,int)and a>=0x8000:self.reads.add(a)
  return list.__getitem__(self,a)
 def __setitem__(self,a,v):
  assert isinstance(a,int)and a<0x8000,('ROM store',a,v)
  self.writes.add(a)
  if 0x4000<=a<=0x4017:self.events.append((a,v))
  return list.__setitem__(self,a,v)

def call(cpu,pc,code):
 memory=cpu.memory;cpu.pc=pc;cpu.sp=0xfd
 list.__setitem__(memory,0x1fe,0xff);list.__setitem__(memory,0x1ff,0x7e)
 before=cpu.processorCycles
 for _ in range(50000):
  if cpu.pc==0x7f00:break
  memory.heads.add(cpu.pc)
  assert cpu.pc in code,('Outside annotated original audio code',hex(cpu.pc))
  cpu.step()
 else:raise AssertionError(('Call bound',hex(cpu.pc)))
 assert cpu.sp==0xff
 return cpu.processorCycles-before

def main():
 raw=SOURCE.read_bytes();assert H(raw)==SOURCE_SHA
 with zipfile.ZipFile(CHECKPOINT)as archive:text=archive.read(SOURCE_ASM).decode()
 assert H(text.encode())==ASM_SHA
 code={}
 for line in text.splitlines():
  match=re.search(r'0x([0-9A-F]{6}) 04:([0-9A-F]{4}): (?:[0-9A-F]{2} ){1,3} +([A-Z]{3})\b',line)
  if match and int(match[2],16)<0xb400:
   pc=int(match[2],16);name,mode=MPU.disassemble[raw[int(match[1],16)]]
   assert name==match[3];code[pc]=(name,mode,SIZES[mode])
 allreads=set();allwrites=set();allheads=set();samples=set();rows=[]
 for request,name in TRACKS:
  memory=Bus(raw);cpu=NesMPU(memory=memory)
  call(cpu,0xb3d6,code);memory[0xee]=request;call(cpu,0xb286,code)
  seen={};digest=sha256();writes=0;lo=100000;hi=0;cycle=None;ended=None
  for frame in range(8192):
   memory.events=[];cost=call(cpu,0xaa0f,code);lo=min(lo,cost);hi=max(hi,cost)
   digest.update(bytes(v for a,v in memory.events));writes+=len(memory.events)
   for a,v in memory.events:
    if a==0x4015 and v&0x10:
     start=0xc000+list.__getitem__(memory,0x4012)*64
     length=list.__getitem__(memory,0x4013)*16+1;samples.update(range(start,start+length))
   state=bytes(list.__getitem__(memory,slice(0x540,0x600))+list.__getitem__(memory,slice(0x32f,0x335)))
   if not any(list.__getitem__(memory,slice(0x546,0x54c))):ended=frame+1;break
   if state in seen:cycle=[seen[state],frame+1-seen[state]];break
   seen[state]=frame+1
  allreads|=memory.reads;allwrites|=memory.writes;allheads|=memory.heads
  rows.append(dict(request=request,name=name,frames=frame+1,ordered_APU_writes=writes,
   ordered_values_SHA256=digest.hexdigest(),code_heads=len(memory.heads),original_cycles=[lo,hi],
   ROM_read_bytes=len(memory.reads),exact_state_cycle=cycle,ended_at=ended))
 codebytes={a for pc,(_,_,n)in code.items()for a in range(pc,pc+n)}
 executed={a for pc in allheads for a in range(pc,pc+code[pc][2])}
 result=dict(passed=True,scope='Original in-memory CPU census only. No relocated component, current host, ROM or Mesen claim.',
  source_ROM_SHA256=SOURCE_SHA,source_bank08_SHA256=ASM_SHA,identities=['BURNS','SMITH','IRON','BEANS'],
  tracks=rows,bank08_literal_bytes=16384,static_audio_code_bytes=len(codebytes),executed_code_bytes=len(executed),
  sampled_noncode_bytes=len(allreads-codebytes),sampled_read_union_bytes=len(allreads),sampled_read_ranges=ranges(allreads),
  source_RAM_write_ranges=ranges(a for a in allwrites if a<0x4000),DPCM_source_bytes=len(samples),DPCM_source_ranges=ranges(samples),
  native_integration_qualified=False,storage_granted=False,source_recipe=str(Path(__file__).relative_to(ROOT)),
  source_recipe_SHA256=H(Path(__file__).read_bytes()))
 OUT.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items()if k not in ('tracks','sampled_read_ranges')}))

if __name__=='__main__':main()
