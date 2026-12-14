"""Separate original DK Jr Nintendo one-shot engine, FD-only source API.

Logical candidate placement only. Root owns the actual PRG and mapper lease.
The common generator does not substitute the original DK engine or scores.
"""
from pathlib import Path
from hashlib import sha256
import json
import component_dk_music_1213 as DK
from verify_native_relocation import NesMPU

ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path('C:/NES/Donkey Kong Jr. (World) (Rev 1).nes')
SHA='1bc7fdc98c29b2c51438c3ce92ca37fac61b939a7cf100c644fed37206cf2cf6'
STATE=(0,0xf0,0xf7,0xf8,0xf9,0xfa,0xfb,0xfc,0xfd,0xfe,0xff,
       0x682,0x68d,0x691,0x695,0x696,0x698,0x6a1,0x6a2,0x6b2,0x6b6,0x6c0,0x6d1,0x6f1)
MASKS=(1,2,4,8,16,32,64,128)
LAYOUT=dict(DK_CORE=(0xdaaa,758),DK_HELPERS=(0xb575,283),
            DK_TABLES=(0xb6d6,152),DK_DATA1=(0xb36e,402))
H=lambda data:sha256(data).hexdigest()

def original():
 raw=SOURCE.read_bytes();assert H(raw)==SHA and len(raw)==24592
 return raw[16:16400]

class Bus(list):
 def __init__(self,prg):
  super().__init__([0]*65536);list.__setitem__(self,slice(0x8000,0x10000),prg*2)
  self.events=[];self.reads=set();self.writes=set();self.heads=set()
 def __getitem__(self,a):
  if isinstance(a,int):self.reads.add(a)
  return list.__getitem__(self,a)
 def __setitem__(self,a,v):
  assert isinstance(a,int)and a<0x8000,('Original ROM store',a,v)
  self.writes.add(a)
  if 0x4000<=a<=0x4017:self.events.append((a,v))
  return list.__setitem__(self,a,v)

def call(cpu):
 cpu.a,cpu.x,cpu.y,cpu.p=0x1e,2,0,0x24
 cpu.sp=0xfd;cpu.stPushWord(0x7eff);cpu.pc=0xf91f;cpu.memory.events=[]
 before=cpu.processorCycles
 for _ in range(8000):
  if cpu.pc==0x7f00:break
  assert cpu.memory[cpu.pc]!=0,('Original BRK',hex(cpu.pc))
  cpu.memory.heads.add(cpu.pc);cpu.step()
 else:raise AssertionError(('Original call bound',hex(cpu.pc)))
 assert cpu.sp==0xfd
 return cpu.processorCycles-before,list(cpu.memory.events)

def heads(prg):
 allheads=set();ram=set()
 for mask in (0,*MASKS):
  memory=Bus(prg);cpu=NesMPU(memory=memory);memory[0xfd]=mask
  for frame in range(2500):
   call(cpu)
   if not memory[0x6a2]and frame>=63:break
  else:raise AssertionError(('Original cue bound',mask))
  allheads|=memory.heads
  ram|={a for a in memory.reads|memory.writes if a<0x2000 and not 0x100<=a<0x200}
 assert ram==set(STATE),('Original state census',ram^set(STATE))
 return sorted(allheads),bytes(len(STATE))

def component(layout=None,fields=None):
 spec=dict(original=original,source_heads=heads,state=STATE,entry=0xf91f,
           frame_pc=0xf921,tables=(0xfa00,0xfa6e),data=(0xfe51,0xffb7),
           descriptors=(0xfe59,8),initial_tail=[],data_segment='DK_DATA1',
           tables_segment='DK_TABLES',split_pc=0xfde3,dac_address=0x6f56)
 p=DK.component(layout=LAYOUT if layout is None else layout,fields=fields,spec=spec)
 for suffix in ('Init','Cue','Tick'):p['symbols']['JrMusic'+suffix]=p['symbols']['DkMusic'+suffix]
 p['original_ROM_SHA256']=SHA
 return p

def qualify(p):
 prg=original();rows=[];ticks=0;write_union=set()
 def pair():
  memory=Bus(prg);cpu=NesMPU(memory=memory);port=DK.PortBus(p);pc=NesMPU(memory=port)
  DK.port_call(pc,'DkMusicInit');return memory,cpu,port,pc
 def step(memory,cpu,port,pc):
  nonlocal ticks
  _,expected=call(cpu)
  list.__setitem__(port,3,(ticks*19)&255);list.__setitem__(port,4,(ticks*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7]
  cycles,actual=DK.port_call(pc,'DkMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,pflags=flags)
  write_union.update(port.touched)
  assert actual==[(a,v)for a,v in expected if a!=0x4017],('Original ordered APU',ticks,expected,actual)
  for at in STATE:
   if at in (0xf7,0xf8):continue
   assert memory[at]==port[p['projection'][at]],('Original state',ticks,hex(at),memory[at],port[p['projection'][at]])
  old=memory[0xf7]|memory[0xf8]<<8;new=port[p['projection'][0xf7]]|port[p['projection'][0xf8]]<<8
  assert p['data_mapping'].get(old,0)==new
  ticks+=1;return cycles,actual
 for mask in MASKS:
  memory,cpu,port,pc=pair();memory[0xfd]=mask;DK.port_call(pc,'DkMusicCue',a=mask)
  digest=sha256();stores=0;peak=0
  for frame in range(2500):
   cycles,actual=step(memory,cpu,port,pc);peak=max(peak,cycles);stores+=len(actual)
   for a,v in actual:digest.update(bytes((a-0x4000,v)))
   if not memory[0x6a2]:break
  else:raise AssertionError(('Jr cue did not stop',mask))
  for i in range(64):
   step(memory,cpu,port,pc);assert not memory[0x6a2]and not port[p['projection'][0x6a2]]
  rows.append(dict(mask=mask,ticks=frame+1,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),maximum_component_cycles=peak))
 memory,cpu,port,pc=pair()
 for mask in range(256):
  memory[0xfd]=mask;DK.port_call(pc,'DkMusicCue',a=mask)
  for i in range(16):step(memory,cpu,port,pc)
 for left in MASKS:
  for right in MASKS:
   memory,cpu,port,pc=pair();memory[0xfd]=left;DK.port_call(pc,'DkMusicCue',a=left)
   for i in range(37):step(memory,cpu,port,pc)
   memory[0xfd]=right;DK.port_call(pc,'DkMusicCue',a=right)
   for frame in range(2500):
    step(memory,cpu,port,pc)
    if not memory[0x6a2]:break
   else:raise AssertionError(('Jr transition did not stop',left,right))
 return dict(passed=True,rows=rows,paired_ticks=ticks,eight_complete_cues_and64quiet_tails=True,
             exact_write_extent=DK.write_extent(p,write_union),
             all256_numeric_masks=True,all64_mid_song_transitions=True,ordered_original_APU_and_state_exact=True,
             public_physical_AXYP_SP_and_foreground_ZP_restored=True,original4017_intent_suppressed_for_host_frame_control=True)

def main():
 p=component();q=qualify(p);out=ROOT/'build/cf-music-1213'
 record=dict(passed=True,source_ROM_SHA256=SHA,source_file_SHA256=H(Path(__file__).read_bytes()),
  generator_SHA256=H(Path(DK.__file__).read_bytes()),
  layout={name:dict(start=p['layout'][name][0],bytes=len(data),limit=p['layout'][name][0]+p['layout'][name][1],SHA256=H(data))for name,data in p['images'].items()},
  exports={name:p['symbols'][name]for name in ('JrMusicInit','JrMusicCue','JrMusicTick')},
  active_byte=p['projection'][0x6a2],pending_byte=p['projection'][0xfd],private_state=p['projection'],state_bytes=p['private_bytes'],
  fields=p['fields'],virtual_DAC_private_byte=p['dac_address'],APU_and_dirty_buffer_bytes=16,
  qualification=q,scope='FD-only original DK Jr CPU component. Logical DAC4011 private at6F56; no physical DAC. C48 placement conditional; no mapper/native proof.')
 (out/'dkjr-receipt.json').write_text(json.dumps(record,indent=2)+'\n')
 (out/'dkjr-source.s').write_text(p['source'])
 print(json.dumps(record,indent=2))

if __name__=='__main__':main()
