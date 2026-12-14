"""Original River City Ransom audio, projected into the A14/C18 lease.

Only the source audio APIs8000/8003 are relocated. Unrelated game entries
8006..8012 and original B800..BFFF game/menu code are excluded. Source
script addresses and RAM writer bytes remain original numeric values;
typed helpers translate data reads and the two executable dispatch seams.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_dk_music_1213 as Common
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
SOURCE=Path('C:/NES/River City Ransom (USA).nes')
SHA='276c1a1a37685717c0d808490100874a949ea79b68bdef0fcaeeab4586a72f62'
STATE=tuple(range(5))+tuple(range(0x738,0x800))
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,
            GuestNativeDirty=0x72aa,GuestNativeStatusSTA=0xeceb,
            GuestNativeStoreSTA00Y=0xec14,GuestNativeStoreSTA01Y=0xec33,
            GuestNativeStoreSTA02Y=0xec49,GuestNativeStoreSTA03Y=0xec68)
LAYOUT=dict(RCR_CORE=(0xd800,2048),RCR_HELPERS=(0xa180,128),RCR_API=(0xa200,182),
            RCR_DATA_A=(0xa2b6,0x1d4a),RCR_DATA_C=(0xc000,0x1800))
MUSIC=(*range(1,20),63)
CONTROLS=(0,0xfd,0xfe,0xff)
H=lambda b:sha256(b).hexdigest()

def original():
 raw=SOURCE.read_bytes();assert H(raw)==SHA and len(raw)==262160
 return raw[16+10*8192:16+12*8192]

def cfg(prg):
 byte=lambda at:prg[at-0x8000]
 word=lambda at:byte(at)|byte(at+1)<<8
 handlers=[byte(0x82b6+i)|byte(0x82d1+i)<<8 for i in range(27)]
 todo=[0x8000,0x8003,*handlers];code={}
 while todo:
  pc=todo.pop()
  if pc in code:continue
  assert 0x8000<=pc<0x877b and not 0x82b6<=pc<0x82ec,('Code domain',hex(pc))
  name,mode=MPU.disassemble[byte(pc)];assert name not in ('BRK','???'),('Code opcode',hex(pc),byte(pc))
  size=Common.SIZE[mode];value=byte(pc+1)if size==2 else word(pc+1)if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,value=value,size=size)
  if name in Common.BRANCH:todo.extend((value,pc+size))
  elif name in ('JSR','JMP'):
   if mode=='ind':assert pc==0x82b3 and value==2
   elif value!=0x7f8:todo.append(value)
   else:assert pc==0x874f and name=='JMP'
   if name=='JSR':todo.append(pc+size)
  elif name not in ('RTS','RTI'):todo.append(pc+size)
 assert not any(q['name']in ('RTI','TSX','TXS')for q in code.values())
 return code,handlers

def component(layout=None,fields=None):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}))
 prg=original();code,handlers=cfg(prg)
 projection={a:fields['RgAudioRam']+i for i,a in enumerate(STATE)}
 tmp_y=fields['RgAudioRam']+len(STATE);dispatch_index=tmp_y+1
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),'.segment "RCR_CORE"']
 def ram(a):
  assert a in projection,('Unclassified source RAM',hex(a));return projection[a]
 for pc,q in sorted(code.items()):
  name,mode,value,size=(q[k]for k in ('name','mode','value','size'));lines.append(f'RcP{pc:04X}:')
  if name in Common.BRANCH or name in ('JSR','JMP'):
   if mode=='ind':line='jmp RcDispatch'
   elif value==0x7f8:line='jmp RcStoreSTA'
   else:assert value in code;line=f'{name.lower()} RcP{value:04X}'
  elif mode in ('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':
   assert name=='LDA'and value in(0,2),('Source indirect operation',hex(pc),name,mode,value);line=f'jsr RcRead{value}'
  elif value<0x2000:
   suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
   line=f'{name.lower()} ${ram(value):04x}{suffix}'
  elif value==0x4015:
   assert name=='STA'and mode=='abs';line='jsr GuestNativeStatusSTA'
  elif 0x4000<=value<=0x400f:
   assert name=='STA'and mode=='aby'and value<=0x4003
   line=f'jsr GuestNativeStoreSTA0{value-0x4000}Y'
  else:
   assert mode in ('abs','abx','aby')and 0x82b6<=value<0xb800,('Unclassified ROM operand',hex(pc),name,mode,hex(value))
   suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   line=f'{name.lower()} ${value+0x2000:04x}{suffix}'
  lines.append(' '+line)
  if pc==0x82a1:lines.append(f' stx ${dispatch_index:04x}')
  if name not in ('JMP','RTS'):assert pc+size in code,('Source fallthrough',hex(pc),q)
 lines+=['RcReadTranslated:',' cmp #0',' bne RcReadROM',' lda $03',' clc',
         ' adc #<RgAudioRam',' sta $03',' lda #>RgAudioRam',' adc #0',' jmp RcReadAddress',
         'RcReadROM:',' clc',' adc #$20','RcReadAddress:',' sta $04',' plp',' lda ($03),y',' rts',
         '.segment "RCR_HELPERS"','RcRead0:',' php',f' lda ${ram(0):04x}',' sta $03',
         f' lda ${ram(1):04x}',' jmp RcReadTail','RcRead2:',' php',f' lda ${ram(2):04x}',
         ' sta $03',f' lda ${ram(3):04x}','RcReadTail:',' jmp RcReadTranslated',
         'RcStoreSTA:',' php',f' sty ${tmp_y:04x}',f' ldy ${ram(0x7f9):04x}',
         ' jsr GuestNativeStoreSTA00Y',f' ldy ${tmp_y:04x}',' plp',' rts',
         'RcDispatch:',' php',' pha',' tya',' pha',f' ldy ${dispatch_index:04x}',
         ' lda RcTargetLo,y',' sta $03',' lda RcTargetHi,y',' sta $04',
         ' pla',' tay',' pla',' plp',' jmp ($03)',
         'RcTargetLo:','.byte '+','.join(f'<RcP{at:04X}'for at in handlers),
         'RcTargetHi:','.byte '+','.join(f'>RcP{at:04X}'for at in handlers),'.segment "RCR_API"']
 def public(name,body):
  lines.extend((name+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
   ' lda $04',' sta RgAudioCpuZp+1',*body[:-1],' lda #0',' tax',' tay',' clc',body[-1],
   ' lda RgAudioCpuZp',' sta $03',' lda RgAudioCpuZp+1',' sta $04',
   ' pla',' tay',' pla',' tax',' pla',' plp',' rts'))
 public('RcrMusicInit',[' ldx #0',' lda #0','RcClear:',
   ' sta RgAudioRam,x',' inx',f' cpx #{len(STATE)+2}',' bne RcClear',' jsr RcP8000'])
 public('RcrMusicCue',[f' lda RgAudioCpuZp+2',f' sta ${ram(0x7ff):04x}',' jsr RcP8000'])
 # The cue argument must be captured before the preserving wrapper uses A.
 index=lines.index('RcrMusicCue:');lines[index+1:index+1]=[' sta RgAudioCpuZp+2']
 public('RcrMusicTick',[' jsr RcP8003'])
 for segment,a,z in [('RCR_DATA_A',0x82b6,0xa000),('RCR_DATA_C',0xa000,0xb800)]:
  lines.extend((f'.segment "{segment}"','.byte '+','.join(map(str,prg[a-0x8000:z-0x8000]))))
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f" {opposite[q['op']].lower()} RcSkip{serial}\n jmp {q['operand']}\nRcSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 return dict(program,layout=layout,fields=fields,projection=projection,private_bytes=len(STATE)+2,
             handlers=handlers,source_code=code,status_callback=fields['GuestNativeStatusSTA'],
             write_callbacks={fields[f'GuestNativeStoreSTA0{i}Y']:i for i in range(4)})

class SourceBus(list):
 def __init__(self):
  super().__init__([0]*65536);list.__setitem__(self,slice(0x8000,0xc000),original())
  self.events=[];self.touched=set();self.heads=set();self.indirect_reads=set()
 def __setitem__(self,a,v):
  assert isinstance(a,int)and a<0x8000,('Source ROM write',a,v)
  if 0x4000<=a<=0x4017:self.events.append((a,v))
  self.touched.add(a);return list.__setitem__(self,a,v)

class PortBus(list):
 def __init__(self,p):
  super().__init__([0]*65536);self.program=p;self.events=[];self.touched=set();self.heads=set()
  for name,image in p['images'].items():
   at=p['layout'][name][0];list.__setitem__(self,slice(at,at+len(image)),image)
 def __setitem__(self,a,v):
  p=self.program;f=p['fields'];assert isinstance(a,int)
  allowed=(0x100<=a<0x200 or a in(3,4)or f['RgAudioRam']<=a<f['RgAudioRam']+p['private_bytes']
   or f['RgAudioCpuZp']<=a<f['RgAudioCpuZp']+3 or f['GuestNativeApu']<=a<f['GuestNativeApu']+16
   or f['GuestNativeDirty']<=a<f['GuestNativeDirty']+16)
  assert allowed,('Port write outside owned fields',hex(a),v)
  if f['GuestNativeApu']<=a<f['GuestNativeApu']+16:self.events.append((0x4000+a-f['GuestNativeApu'],v))
  self.touched.add(a);return list.__setitem__(self,a,v)

def call(cpu,entry,a=0,x=0,y=0,flags=0x24):
 m=cpu.memory;p=getattr(m,'program',None)
 cpu.a,cpu.x,cpu.y,cpu.p=a,x,y,flags;cpu.sp=0xfd;cpu.stPushWord(0x7eff)
 cpu.pc=p['symbols'][entry]if p is not None else entry;m.events=[];borrowed=bytes(m[3:5]);before=cpu.processorCycles
 for _ in range(50000):
  if cpu.pc==0x7f00:break
  if p is not None and cpu.pc==p['status_callback']:
   m.events.append((0x4015,cpu.a));cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  if p is not None and cpu.pc in p['write_callbacks']:
   offset=p['write_callbacks'][cpu.pc]+cpu.y;assert 0<=offset<16,('Writer ABI extent',offset)
   m[p['fields']['GuestNativeApu']+offset]=cpu.a
   at=p['fields']['GuestNativeDirty']+offset;m[at]=(m[at]+1)&255
   cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  if p is None and m[cpu.pc]==0xb1:
   pointer=m[cpu.pc+1];at=((m[pointer]|m[(pointer+1)&255]<<8)+cpu.y)&65535
   assert 0x82b6<=at<0xb800 or at in range(5),('Unclassified source indirect read',hex(cpu.pc),hex(at))
   m.indirect_reads.add(at)
  assert m[cpu.pc]!=0,('BRK',hex(cpu.pc),entry);m.heads.add(cpu.pc);cpu.step()
 else:raise AssertionError(('Call bound',entry,hex(cpu.pc)))
 assert cpu.sp==0xfd
 if p is not None:
  assert(cpu.a,cpu.x,cpu.y)==(a,x,y)and not((cpu.p^flags)&0xcf),('Public physical registers',entry)
  assert bytes(m[3:5])==borrowed
 return cpu.processorCycles-before,list(m.events)

def qualify(p,frames=16384):
 ticks=0;writes=set();rows=[];indirect_reads=set()
 def pair(dirty=0):
  source=SourceBus();cpu=NesMPU(memory=source);port=PortBus(p);pc=NesMPU(memory=port)
  if dirty:
   for i in range(p['private_bytes']):list.__setitem__(port,p['fields']['RgAudioRam']+i,(dirty+i*73)&255)
  call(cpu,0x8000);_,actual=call(pc,'RcrMusicInit',a=dirty&255,x=(dirty*17)&255,y=(dirty*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[dirty&7]);assert actual==source.events
  compare(source,port)
  return source,cpu,port,pc
 def compare(source,port):
  for a in STATE:assert source[a]==port[p['projection'][a]],('Source state',ticks,hex(a),source[a],port[p['projection'][a]])
 def command(source,cpu,port,pc,value):
  source[0x7ff]=value;_,expected=call(cpu,0x8000)
  _,actual=call(pc,'RcrMusicCue',a=value,x=(value*17)&255,y=(value*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[value&7])
  assert actual==expected,('Command ordered APU',value,expected,actual);compare(source,port)
 def step(source,cpu,port,pc):
  nonlocal ticks
  _,expected=call(cpu,0x8003)
  list.__setitem__(port,3,(ticks*19)&255);list.__setitem__(port,4,(ticks*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7]
  cycles,actual=call(pc,'RcrMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,flags=flags)
  assert actual==expected,('Frame ordered APU',ticks,expected,actual);compare(source,port)
  writes.update(port.touched);ticks+=1;return cycles,actual
 for dirty in range(1,257):pair(dirty)
 for music in MUSIC:
  source,cpu,port,pc=pair();command(source,cpu,port,pc,music);digest=sha256();stores=0;peak=0
  seen={bytes(source[a]for a in STATE):0};repeat=None;inactive=None
  for frame in range(frames):
   cycles,events=step(source,cpu,port,pc);peak=max(peak,cycles);stores+=len(events)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   state=bytes(source[a]for a in STATE)
   if repeat is None and state in seen:repeat=dict(first=seen[state],repeat=frame+1,period=frame+1-seen[state])
   if inactive is None and not source[0x7fe]&2:inactive=frame+1
   seen[state]=frame+1
   if frame+1>=min(2048,frames)and(repeat is not None or inactive is not None and frame+1>=inactive+128):break
  indirect_reads.update(source.indirect_reads)
  rows.append(dict(command=music,frames=frame+1,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),
                   first_music_inactive_frame=inactive,first205byte_state_repeat=repeat,
                   final_music_flags=source[0x7fe],peak_component_cycles=peak))
 source,cpu,port,pc=pair()
 for music in MUSIC:
  command(source,cpu,port,pc,music)
  for control in CONTROLS:
   command(source,cpu,port,pc,control)
   for frame in range(32):step(source,cpu,port,pc)
   if control==0:command(source,cpu,port,pc,music)
 for first in MUSIC:
  source,cpu,port,pc=pair();command(source,cpu,port,pc,first)
  for frame in range(16):step(source,cpu,port,pc)
  for second in MUSIC:
   command(source,cpu,port,pc,second)
   for frame in range(16):step(source,cpu,port,pc)
 return dict(passed=True,paired_ticks=ticks,music=rows,all_native_music_1_to19_and63=True,
   directed_music_transitions=400,
   reset_pause_halt_resume_controls=True,all205_source_state_bytes_and_ordered_APU_intents_exact=True,
   dirty_private_RAM_constructors=256,
   indirect_RAM_read_domain=sorted(at for at in indirect_reads if at<0x8000),
   indirect_ROM_read_bytes=len(indirect_reads)-sum(at<0x8000 for at in indirect_reads),
   original_RAM_writer_bytes_retained_but_not_executed=True,physical_public_AXYP_SP_and_foreground_pointer_preserved=True,
   write_extent=dict(strict_store_whitelist=True,APU_buffer=[p['fields']['GuestNativeApu'],p['fields']['GuestNativeApu']+16],
     dirty_buffer=[p['fields']['GuestNativeDirty'],p['fields']['GuestNativeDirty']+16]),
   status_callback='Typed flag/AXY-preserving GuestNativeStatusSTA model only; actual current mixer remains caller-owned.')

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--size-only',action='store_true');parser.add_argument('--frames',type=int,default=16384);args=parser.parse_args()
 p=component();q=dict(source_ROM_SHA256=SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),
  layout={name:dict(start=p['layout'][name][0],bytes=len(data),SHA256=H(data))for name,data in p['images'].items()},
  total_bytes=sum(map(len,p['images'].values())),private_bytes=p['private_bytes'],
  exports={name:pc for name,pc in p['symbols'].items()if name.startswith('RcrMusic')},
  last_track=p['projection'][0x7fc],saved_track=p['projection'][0x7fd],music_flags=p['projection'][0x7fe],last_command=p['projection'][0x7ff])
 if not args.size_only:
  q.update(passed=True,qualification=qualify(p,args.frames),scope='Original RCR music source component only. Current source placement granted; mapper/current mixer/IRQ/native qualification not supplied.')
  (ROOT/'build/rcr-music-1213/component.json').write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(q))

if __name__=='__main__':main()
