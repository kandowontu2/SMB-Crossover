"""Original Excitebike music-only Nintendo engine; no ROM/mapper writer.

Init and source FB one-hot commands are the complete admitted API. Original
engine, motor and crash queues stay zero. Its music has eight one-shots;
the host may repeat a cue after the original current-music flag reaches0.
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

SOURCE=Path('C:/NES/Excitebike (Japan, USA) (En).nes')
SHA='4eac85fdf79ffb931103d910d6f9ae3b0db0affd1df833d5e2511055a5698489'
STATE=(0xf0,0xf1,0xf2,0xf3,0xf4,0xf8,0xf9,0xfa,0xfb,0xfc,0xfd,0xfe,0xff,
       0x7e0,0x7e1,0x7e4,0x7e5,0x7e9,0x7ec,0x7ed,0x7f0,0x7fb,0x7ff)
MASKS=(1,2,4,8,16,32,64,128)
LAYOUT=dict(EB_CORE=(0xa000,2048),EB_SCORE=(0xc000,1024))
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,GuestNativeDirty=0x72aa)
H=lambda b:sha256(b).hexdigest()

def original():
 raw=SOURCE.read_bytes();assert H(raw)==SHA and len(raw)==24592
 return raw[16:16400]

@lru_cache(None)
def profile():
 prg=original();heads=set();ram=set()
 for left in (0,*MASKS):
  for right in MASKS:
   memory=Ice.Bus(prg=prg);cpu=NesMPU(memory=memory);memory[0xfb]=left
   for frame in range(37):Ice.call(cpu,0xf844)
   memory[0xfb]=right
   for frame in range(600):Ice.call(cpu,0xf844)
   heads|=memory.heads
   ram|={a for a in memory.reads|memory.touched if a<0x2000 and not 0x100<=a<0x200}
 assert ram==set(STATE),('Source RAM closure',ram^set(STATE))
 return tuple(sorted(heads))

def component(layout=None,fields=None,*,host_only=False):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}))
 prg=original();heads=profile();projection={a:fields['RgAudioRam']+i for i,a in enumerate(STATE)}
 code={}
 for pc in heads:
  op=prg[(pc-0x8000)&0x3fff];name,mode=MPU.disassemble[op];assert name not in ('???','BRK')
  size=Common.SIZE[mode]
  value=prg[(pc+1-0x8000)&0x3fff]if size==2 else int.from_bytes(prg[(pc+1-0x8000)&0x3fff:(pc+3-0x8000)&0x3fff],'little')if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,value=value,size=size)
 data={at:f'EbData{at:04X}'for a,z in ((0xfdd3,0xff53),(0xff64,0xfffa))for at in range(a,z)}
 tables={at:f'EbData{at:04X}'for at in range(0xfc89,0xfc8d)}
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),'.segment "EB_CORE"']
 def target(at):
  if at in code:return f'EbP{at:04X}'
  if at in data:return data[at]
  if at in tables:return tables[at]
  return 'EbForbidden'
 for pc,q in code.items():
  name,mode,value,size=(q[k]for k in ('name','mode','value','size'))
  lines.append(f'EbP{pc:04X}:')
  if name in Common.BRANCH or name in ('JSR','JMP'):
   assert mode in ('rel','abs');line=f'{name.lower()} {target(value)}'
  elif mode in ('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':
   assert name=='LDA'and value==0xf8;line='lda ($03),y'
  elif value<0x2000:
   assert value in projection,('Source RAM operand',hex(pc),hex(value))
   suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
   line=f'{name.lower()} ${projection[value]:04x}{suffix}'
   if name=='STA'and value in (0xf8,0xf9):line+=f'\n sta ${3+value-0xf8:02x}'
  elif 0x4000<=value<=0x4017:
   assert name in ('STA','STX','STY')
   if value==0x4017:
    assert pc==0xf846;line='nop'
   else:
    offset=value-0x4000;assert 0<=offset<16,('Unadmitted original audio output',hex(pc),hex(value))
    suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
    line=f'{name.lower()} GuestNativeApu+{offset}{suffix}\n php\n inc GuestNativeDirty+{offset}{suffix}\n plp'
  else:
   assert mode in ('abs','abx','aby')
   suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   operand='EbDataFDD3-1'if pc==0xfc9e else target(value)
   assert operand!='EbForbidden',('Source data operand',hex(pc),hex(value))
   line=f'{name.lower()} {operand}{suffix}'
  lines.append(' '+line)
  if name not in ('RTS','JMP')and pc+size not in code:lines.append(' jmp EbForbidden')
 lines.extend(('EbForbidden:',' brk'))
 for at,label in tables.items():lines.extend((label+':',f'.byte {prg[(at-0x8000)&0x3fff]}'))
 if not host_only:
  lines+=['EbMusicInit:',' php',' pha',' txa',' pha',f' ldx #{len(STATE)-1}',' lda #0','EbClear:',
          ' sta RgAudioRam,x',' dex',' bpl EbClear',' pla',' tax',' pla',' plp',' rts',
          'EbMusicCue:',f' sta ${projection[0xfb]:04x}',' rts']
 lines+=['EbMusicTick:',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
         ' lda $04',' sta RgAudioCpuZp+1',f' lda ${projection[0xf8]:04x}',' sta $03',
         f' lda ${projection[0xf9]:04x}',' sta $04',' jsr EbPF844',' lda RgAudioCpuZp',' sta $03',
         ' lda RgAudioCpuZp+1',' sta $04',' pla',' tay',' pla',' tax',' pla',' plp',' rts',
         '.segment "EB_SCORE"']
 pointers=(0xfddc,0xfde2,0xfde8,0xfded,0xfdf2,0xfdf7)
 for at,label in data.items():
  value=prg[(at-0x8000)&0x3fff];pointer=next((p for p in pointers if at in (p,p+1)),None)
  if pointer is not None:
   old=int.from_bytes(prg[(pointer-0x8000)&0x3fff:(pointer+2-0x8000)&0x3fff],'little');assert old in data
   value=('>'if at==pointer+1 else'<')+data[old]
  lines.extend((label+':',f'.byte {value}'))
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f" {opposite[q['op']].lower()} EbSkip{serial}\n jmp {q['operand']}\nEbSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 for suffix in ('Init','Cue','Tick'):
  if'EbMusic'+suffix in program['symbols']:program['symbols']['DkMusic'+suffix]=program['symbols']['EbMusic'+suffix]
 return dict(program,layout=layout,fields=fields,projection=projection,private_bytes=len(STATE),dac_address=None,
             data_mapping={at:program['symbols'][label]for at,label in data.items()},host_only=host_only,source_code=code)

def qualify(p):
 prg=original();ticks=0;rows=[];writes=set()
 def pair():
  source=Ice.Bus(prg=prg);cpu=NesMPU(memory=source);port=Common.PortBus(p);pc=NesMPU(memory=port)
  if not p['host_only']:Common.port_call(pc,'DkMusicInit')
  return source,cpu,port,pc
 def cue(source,cpu,port,pc,mask):
  source[0xfb]=mask
  if p['host_only']:port[p['projection'][0xfb]]=mask
  else:Common.port_call(pc,'DkMusicCue',a=mask)
 def step(source,cpu,port,pc):
  nonlocal ticks
  _,expected=Ice.call(cpu,0xf844)
  list.__setitem__(port,3,(ticks*19)&255);list.__setitem__(port,4,(ticks*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7]
  cycles,actual=Common.port_call(pc,'DkMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,pflags=flags)
  assert actual==[(a,v)for a,v in expected if a!=0x4017],('Original ordered audio',ticks,expected,actual)
  for at in STATE:
   if at in (0xf8,0xf9):continue
   assert source[at]==port[p['projection'][at]],('Original RAM',ticks,hex(at),source[at],port[p['projection'][at]])
  old=source[0xf8]|source[0xf9]<<8;new=port[p['projection'][0xf8]]|port[p['projection'][0xf9]]<<8
  assert p['data_mapping'].get(old,0)==new,('Original pointer',ticks,hex(old),hex(new))
  writes.update(port.touched);ticks+=1;return cycles,actual
 for mask in MASKS:
  source,cpu,port,pc=pair();cue(source,cpu,port,pc,mask);digest=sha256();stores=0;peak=0
  for frame in range(2400):
   cycles,events=step(source,cpu,port,pc);peak=max(peak,cycles);stores+=len(events)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   if not source[0xf4]:break
  else:raise AssertionError(('Original cue bound',mask))
  for i in range(64):step(source,cpu,port,pc);assert not source[0xf4]
  rows.append(dict(mask=mask,ticks=frame+1,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),peak_component_cycles=peak))
 for left in MASKS:
  for right in MASKS:
   source,cpu,port,pc=pair();cue(source,cpu,port,pc,left)
   for frame in range(37):step(source,cpu,port,pc)
   cue(source,cpu,port,pc,right)
   for frame in range(600):step(source,cpu,port,pc)
 source,cpu,port,pc=pair()
 for n in range(264):
  cue(source,cpu,port,pc,MASKS[n&7])
  for frame in range(17):step(source,cpu,port,pc)
 return dict(passed=True,paired_ticks=ticks,music=rows,all64_mid_song_transitions=True,
   more_than256_acquisitions_cover_original_counter_wrap=True,
   complete_source_state_and_ordered_APU_intents_exact=True,original_source4017_host_owned=True,
   physical_public_AXYP_SP_and_foreground_pointer_restored=True,
   write_extent=Common.write_extent(p,writes),no_DPCM_or_DAC_output_in_admitted_music=True)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--size-only',action='store_true');parser.add_argument('--host-only',action='store_true');parser.add_argument('--ram-score',action='store_true');args=parser.parse_args()
 layout=dict(LAYOUT)
 if args.ram_score:layout['EB_SCORE']=(0x6f60,534)
 p=component(layout=layout,host_only=args.host_only)
 q=dict(source_ROM_SHA256=SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),
  layout={n:dict(start=p['layout'][n][0],bytes=len(data),SHA256=H(data))for n,data in p['images'].items()},
  total_bytes=sum(map(len,p['images'].values())),state_bytes=p['private_bytes'],host_only=args.host_only,
  score_in_private_RAM=args.ram_score,
  pending_byte=p['projection'][0xfb],active_byte=p['projection'][0xf4],
  exports={n:v for n,v in p['symbols'].items()if n.startswith('EbMusic')})
 if not args.size_only:
  q.update(passed=True,qualification=qualify(p),scope='Initialized FB music-only API. No motor/crash/sfx queues, mapper, IRQ, current-ROM mount or native claim.',
   helper_bindings={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())for m in (Ice,Common)})
  out=ROOT/'build/excite-music-1213';out.mkdir(parents=True,exist_ok=True)
  (out/'component.json').write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(q))

if __name__=='__main__':main()
