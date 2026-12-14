"""Original supplied Kung Fu music for Thomas, isolated CPU component.

Only initialized one-hot source FB music requests are admitted. The game's
independent FD/FE/FF effects and FC sampled-voice queues remain zero, so no
DPCM mirror or sample allocation is needed by this component.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json,sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_ice_music_1213 as Ice
import component_dk_music_1213 as Common
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
SOURCE=Path('C:/NES/Kung Fu (Japan, USA) (En).nes')
SHA='2275213352411a23df7428496ad03991348ddee3034ac6db83d2d16f0d1f8554'
STATE=(0xf0,0xf1,0xf2,0xf3,0xf4,0xf5,0xf7,0xf8,0xf9,0xfa,0xfb,0xfc,0xfd,0xfe,0xff,
       0x7c0,0x7c2,0x7c3,0x7c6,0x7c8,0x7ca,0x7d8,0x7d9,0x7dc,0x7dd,0x7df,0x7e8)
MASKS=(1,2,4,8,16,32,64,128)
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,GuestNativeDirty=0x72aa)
LAYOUT=dict(TH_CORE=(0xa000,2048),TH_SCORE=(0xc000,1024))
H=lambda b:sha256(b).hexdigest()

def original():
 raw=SOURCE.read_bytes();assert H(raw)==SHA and len(raw)==40976
 return raw[16:32784]

class SourceBus(Ice.Bus):
 def __init__(self,prg):
  super().__init__(prg=bytes(16384));list.__setitem__(self,slice(0x8000,0x10000),prg)

@lru_cache(None)
def profile():
 prg=original();heads=set();ram=set()
 for left in (0,*MASKS):
  for right in MASKS:
   memory=SourceBus(prg);cpu=NesMPU(memory=memory);memory[0xfb]=left
   for frame in range(37):Ice.call(cpu,0xf831)
   memory[0xfb]=right
   for frame in range(2048):Ice.call(cpu,0xf831)
   heads|=memory.heads
   ram|={a for a in memory.reads|memory.touched if a<0x2000 and not 0x100<=a<0x200}
 assert ram==set(STATE),('Source RAM closure',ram^set(STATE))
 return tuple(sorted(heads))

def component(layout=None,fields=None,*,host_only=False):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}))
 prg=original();heads=profile();projection={a:fields['RgAudioRam']+i for i,a in enumerate(STATE)}
 code={}
 for pc in heads:
  name,mode=MPU.disassemble[prg[pc-0x8000]];assert name not in ('???','BRK');size=Common.SIZE[mode]
  value=prg[pc+1-0x8000]if size==2 else int.from_bytes(prg[pc+1-0x8000:pc+3-0x8000],'little')if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,value=value,size=size)
 data={at:f'ThData{at:04X}'for at in range(0xfce9,0xffce)}
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),'.segment "TH_CORE"']
 def target(at):
  if at in code:return f'ThP{at:04X}'
  if at in data:return data[at]
  return 'ThForbidden'
 for pc,q in code.items():
  name,mode,value,size=(q[k]for k in ('name','mode','value','size'));lines.append(f'ThP{pc:04X}:')
  if name in Common.BRANCH or name in ('JSR','JMP'):
   assert mode in ('rel','abs');line=f'{name.lower()} {target(value)}'
  elif mode in ('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':
   assert name=='LDA'and value==0xf9;line='lda ($03),y'
  elif value<0x2000:
   assert value in projection,('Source RAM operand',hex(pc),hex(value))
   suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
   line=f'{name.lower()} ${projection[value]:04x}{suffix}'
   if name=='STA'and value in (0xf9,0xfa):line+=f'\n sta ${3+value-0xf9:02x}'
  elif 0x4000<=value<=0x4017:
   assert name in ('STA','STX','STY')
   if value==0x4017:
    assert pc==0xf833;line='nop'
   else:
    offset=value-0x4000;assert 0<=offset<16,('Voice/sample path outside music API',hex(pc),hex(value))
    suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
    line=f'{name.lower()} GuestNativeApu+{offset}{suffix}\n php\n inc GuestNativeDirty+{offset}{suffix}\n plp'
  else:
   assert mode in ('abs','abx','aby');suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   operand='ThDataFCE9-1'if pc==0xfb70 else target(value)
   assert operand!='ThForbidden',('Source data operand',hex(pc),hex(value))
   line=f'{name.lower()} {operand}{suffix}'
  lines.append(' '+line)
  if name not in ('RTS','JMP')and pc+size not in code:lines.append(' jmp ThForbidden')
 lines.extend(('ThForbidden:',' brk'))
 if not host_only:
  lines+=['ThMusicInit:',' php',' pha',' txa',' pha',f' ldx #{len(STATE)-1}',' lda #0','ThClear:',
          ' sta RgAudioRam,x',' dex',' bpl ThClear',' pla',' tax',' pla',' plp',' rts',
          'ThMusicCue:',f' sta ${projection[0xfb]:04x}',' rts']
 lines+=['ThMusicTick:',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
         ' lda $04',' sta RgAudioCpuZp+1',f' lda ${projection[0xf9]:04x}',' sta $03',
         f' lda ${projection[0xfa]:04x}',' sta $04',' jsr ThPF831',' lda RgAudioCpuZp',' sta $03',
         ' lda RgAudioCpuZp+1',' sta $04',' pla',' tay',' pla',' tax',' pla',' plp',' rts',
         '.segment "TH_SCORE"']
 pointers=tuple(sorted({0xfcea+prg[a-0x8000]for a in range(0xfce9,0xfcfb)}))
 for at,label in data.items():
  value=prg[at-0x8000];pointer=next((p for p in pointers if at in (p,p+1)),None)
  if pointer is not None:
   old=int.from_bytes(prg[pointer-0x8000:pointer+2-0x8000],'little');assert old in data
   value=('>'if at==pointer+1 else'<')+data[old]
  lines.extend((label+':',f'.byte {value}'))
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f" {opposite[q['op']].lower()} ThSkip{serial}\n jmp {q['operand']}\nThSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 for suffix in ('Init','Cue','Tick'):
  if'ThMusic'+suffix in program['symbols']:program['symbols']['DkMusic'+suffix]=program['symbols']['ThMusic'+suffix]
 return dict(program,layout=layout,fields=fields,projection=projection,private_bytes=len(STATE),dac_address=None,
             data_mapping={at:program['symbols'][label]for at,label in data.items()},host_only=host_only,source_code=code)

def qualify(p):
 prg=original();ticks=0;rows=[];writes=set()
 def pair():
  source=SourceBus(prg);cpu=NesMPU(memory=source);port=Common.PortBus(p);pc=NesMPU(memory=port)
  if not p['host_only']:Common.port_call(pc,'DkMusicInit')
  return source,cpu,port,pc
 def cue(source,cpu,port,pc,mask):
  source[0xfb]=mask
  if p['host_only']:port[p['projection'][0xfb]]=mask
  else:Common.port_call(pc,'DkMusicCue',a=mask)
 def step(source,cpu,port,pc):
  nonlocal ticks
  _,expected=Ice.call(cpu,0xf831)
  list.__setitem__(port,3,(ticks*19)&255);list.__setitem__(port,4,(ticks*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7]
  cycles,actual=Common.port_call(pc,'DkMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,pflags=flags)
  assert actual==[(a,v)for a,v in expected if a!=0x4017],('Original audio',ticks,expected,actual)
  for at in STATE:
   if at in (0xf9,0xfa):continue
   assert source[at]==port[p['projection'][at]],('Original state',ticks,hex(at),source[at],port[p['projection'][at]])
  old=source[0xf9]|source[0xfa]<<8;new=port[p['projection'][0xf9]]|port[p['projection'][0xfa]]<<8
  assert p['data_mapping'].get(old,0)==new,('Original pointer',ticks,hex(old),hex(new))
  assert all(not(a==0x4015 and v&16)for a,v in expected),('Unexpected voice',ticks)
  writes.update(port.touched);ticks+=1;return cycles,actual
 for mask in MASKS:
  source,cpu,port,pc=pair();cue(source,cpu,port,pc,mask);digest=sha256();stores=0;peak=0;seen={};end=None;cycle=None
  for frame in range(8192):
   cycles,events=step(source,cpu,port,pc);peak=max(peak,cycles);stores+=len(events)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   state=bytes(source[a]for a in STATE)
   if end is None and state in seen:
    cycle=[seen[state],frame+1-seen[state]];end=frame+1+max(64,2*cycle[1])
   seen[state]=frame+1
   if end is not None and frame+1>=end:break
  else:raise AssertionError(('Original music bound',mask))
  rows.append(dict(mask=mask,ticks=frame+1,source_cycle=cycle,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),peak_component_cycles=peak))
 for left in MASKS:
  for right in MASKS:
   source,cpu,port,pc=pair();cue(source,cpu,port,pc,left)
   for frame in range(37):step(source,cpu,port,pc)
   cue(source,cpu,port,pc,right)
   for frame in range(2048):step(source,cpu,port,pc)
 return dict(passed=True,paired_ticks=ticks,music=rows,all64_mid_song_transitions=True,
   complete_source_state_and_ordered_APU_intents_exact=True,original_source4017_host_owned=True,
   physical_public_AXYP_SP_and_foreground_pointer_restored=True,
   write_extent=Common.write_extent(p,writes),no_DPCM_DAC_or_voice_output_in_admitted_music=True)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--size-only',action='store_true');parser.add_argument('--host-only',action='store_true');args=parser.parse_args()
 p=component(host_only=args.host_only)
 q=dict(source_ROM_SHA256=SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),
  layout={n:dict(start=p['layout'][n][0],bytes=len(data),SHA256=H(data))for n,data in p['images'].items()},
  total_bytes=sum(map(len,p['images'].values())),state_bytes=p['private_bytes'],host_only=args.host_only,
  pending_byte=p['projection'][0xfb],active_byte=p['projection'][0xf5],
  exports={n:v for n,v in p['symbols'].items()if n.startswith('ThMusic')})
 if not args.size_only:
  q.update(passed=True,qualification=qualify(p),scope='Initialized source FB music-only. Independent sampled voice and effect queues excluded; no mapper/current-ROM/native claim.',
   helper_bindings={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())for m in (Ice,Common)})
  out=ROOT/'build/thomas-music-1213';out.mkdir(parents=True,exist_ok=True)
  (out/'component.json').write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(q))

if __name__=='__main__':main()
