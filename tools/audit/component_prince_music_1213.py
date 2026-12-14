"""Prince of Persia supplied original seven-cue music-only source component."""
from pathlib import Path
from hashlib import sha256
import argparse,json,sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_dk_music_1213 as Common
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
SOURCE=Path('C:/NES/Prince of Persia (USA).nes')
SHA='5f14d4d31cc588ddcdfb2b4d46eb7051b06d02655c9208037ef7ae137c4740e4'
STATE=tuple(range(7))+tuple(range(0x780,0x800))
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,GuestNativeDirty=0x72aa,
 GuestNativeStatusSTA=0xeceb,GuestNativeStoreSTA00Y=0xec14,GuestNativeStoreSTA01Y=0xec33,
 GuestNativeStoreSTA02Y=0xec49,GuestNativeStoreSTA03Y=0xec68)
LAYOUT=dict(PR_CORE=(0xa000,4984))
H=lambda b:sha256(b).hexdigest()

def original():
 r=SOURCE.read_bytes();assert H(r)==SHA;return r[16+6*16384:16+7*16384]

def cfg():
 p=original();b=lambda a:p[a-0x8000];w=lambda a:b(a)|b(a+1)<<8
 handlers=[b(0xacf3+i)|b(0xacee+i)<<8 for i in range(5)];todo=[0xaa19,0xaa1c,*handlers];code={}
 while todo:
  pc=todo.pop()
  if pc in code:continue
  assert 0xaa19<=pc<0xae0e and not 0xacee<=pc<0xacf8,('Code domain',hex(pc))
  name,mode=MPU.disassemble[b(pc)];assert name not in('BRK','???'),('Code opcode',hex(pc))
  size=Common.SIZE[mode];value=b(pc+1)if size==2 else w(pc+1)if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,value=value,size=size)
  if mode=='rel':todo.extend((value,pc+size))
  elif name in('JSR','JMP'):
   if mode=='ind':assert pc==0xad09 and value==0x7e1
   else:todo.append(value)
   if name=='JSR':todo.append(pc+size)
  elif name!='RTS':todo.append(pc+size)
 return p,code,handlers

def component(layout=None,fields=None):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}));prg,code,handlers=cfg()
 projection={a:fields['RgAudioRam']+i for i,a in enumerate(STATE)};tmp=fields['RgAudioRam']+len(STATE)
 def ram(a):assert a in projection,('RAM operand',hex(a));return projection[a]
 def data(a):
  if 0xae0e<=a<0xbc3a:return f'PrData+{a-0xae0e}'
  if 0xacee<=a<0xacf8:return f'PrNativeDispatch+{a-0xacee}'
  if 0xbc3e<=a<0xbc42:return f'PrChannelBits+{a-0xbc3e}'
  raise AssertionError(('ROM operand',hex(a)))
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),'.segment "PR_CORE"']
 for pc,q in sorted(code.items()):
  name,mode,value,size=(q[k]for k in('name','mode','value','size'));lines.append(f'PrP{pc:04X}:')
  if name in Common.BRANCH or name in('JSR','JMP'):
   line='jmp PrDispatch'if mode=='ind'else f'{name.lower()} PrP{value:04X}'
  elif mode in('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':
   assert value in(0,2)and name in('LDA','ORA');line=f'jsr PrRead{value}'if name=='LDA'else'jsr PrOra0'
  elif value<0x2000:
   suffix=',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else'';line=f'{name.lower()} ${ram(value):04x}{suffix}'
  elif value==0x4015:
   assert mode=='abs'and name in('STA','ORA');line='jsr GuestNativeStatusSTA'if name=='STA'else'ora $4015'
  elif 0x4000<=value<0x4010:
   assert name=='STA'and mode in('abs','aby')
   if mode=='abs':assert value in(0x4001,0x4005);line=f'jsr PrSweep{value-0x4000}'
   else:assert value in(0x4000,0x4002,0x4003);line=f'jsr GuestNativeStoreSTA0{value-0x4000}Y'
  else:
   assert mode in('abs','abx','aby');suffix=',x'if mode=='abx'else',y'if mode=='aby'else'';line=f'{name.lower()} {data(value)}{suffix}'
  lines.append(' '+line)
 lines+=['PrRead0:',' php',f' lda ${ram(0):04x}',' sta $03',f' lda ${ram(1):04x}',' jmp PrReadTail',
  'PrRead2:',' php',f' lda ${ram(2):04x}',' sta $03',f' lda ${ram(3):04x}',
  'PrReadTail:',' pha',' lda $03',' clc',' adc #<(PrData-$ae0e)',' sta $03',' pla',
  ' adc #>(PrData-$ae0e)',' sta $04',' plp',' lda ($03),y',' rts',
  'PrOra0:',' php',' pha',' jsr PrRead0',f' sta ${tmp:04x}',' pla',' plp',f' ora ${tmp:04x}',' rts',
  'PrDispatch:',' php',' pha',' tya',' pha',' lda PrTargetLo,y',' sta $03',' lda PrTargetHi,y',' sta $04',
  ' pla',' tay',' pla',' plp',' jmp ($03)','PrTargetLo:','.byte '+','.join(f'<PrP{a:04X}'for a in handlers),
  'PrTargetHi:','.byte '+','.join(f'>PrP{a:04X}'for a in handlers)]
 for reg in(1,5):
  lines.extend((f'PrSweep{reg}:',' php',f' sty ${tmp:04x}',f' ldy #{reg}',' jsr GuestNativeStoreSTA00Y',
                f' ldy ${tmp:04x}',' plp',' rts'))
 def public(name,body):
  lines.extend((name+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
   ' lda $04',' sta RgAudioCpuZp+1',' clc',*body,' lda RgAudioCpuZp',' sta $03',' lda RgAudioCpuZp+1',' sta $04',
   ' pla',' tay',' pla',' tax',' pla',' plp',' rts'))
 public('PrMusicInit',[' ldx #0',' lda #0','PrClear:',' sta RgAudioRam,x',' inx',f' cpx #{len(STATE)+1}',
                      ' bne PrClear',' lda #$80',' jsr PrPAA19'])
 public('PrMusicCue',[' lda RgAudioCpuZp+2',' jsr PrPAA19']);at=lines.index('PrMusicCue:');lines[at+1:at+1]=[' sta RgAudioCpuZp+2']
 public('PrMusicTick',[' jsr PrPAA1C'])
 for lo,hi,label in((0xae0e,0xbc3a,'PrData'),(0xacee,0xacf8,'PrNativeDispatch'),(0xbc3e,0xbc42,'PrChannelBits')):
  lines.extend((label+':','.byte '+','.join(map(str,prg[lo-0x8000:hi-0x8000]))))
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f" {opposite[q['op']].lower()} PrSkip{serial}\n jmp {q['operand']}\nPrSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 return dict(program,layout=layout,fields=fields,projection=projection,private_bytes=len(STATE)+1,source_code=code,
  status_callback=fields['GuestNativeStatusSTA'],write_callbacks={fields[f'GuestNativeStoreSTA0{i}Y']:i for i in range(4)})

class SourceBus(list):
 def __init__(self):
  super().__init__([0]*65536);list.__setitem__(self,slice(0x8000,0xc000),original())
  self.events=[];self.reads=set();self.writes=set();self.heads=set();self.indirect_reads=set()
 def __getitem__(self,a):
  if isinstance(a,int):self.reads.add(a)
  return list.__getitem__(self,a)
 def __setitem__(self,a,v):
  assert isinstance(a,int)and a<0x8000,('Source ROM write',a,v)
  if 0x4000<=a<=0x4017:self.events.append((a,v))
  self.writes.add(a);return list.__setitem__(self,a,v)

def call(cpu,entry,a=0):
 m=cpu.memory;cpu.a=a;cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd;cpu.stPushWord(0x7eff);cpu.pc=entry;m.events=[]
 for _ in range(50000):
  if cpu.pc==0x7f00:break
  assert m[cpu.pc]!=0,('BRK',hex(cpu.pc));m.heads.add(cpu.pc)
  if m[cpu.pc]in(0xb1,0x11):
   z=m[cpu.pc+1];m.indirect_reads.add(((m[z]|m[(z+1)&255]<<8)+cpu.y)&65535)
  cpu.step()
 else:raise AssertionError(('Call bound',hex(entry),hex(cpu.pc)))
 assert cpu.sp==0xfd;return list(m.events)

def census(frames=32768):
 reads=set();heads=set();writes=set();rows=[]
 for cue in range(7):
  m=SourceBus();c=NesMPU(memory=m);call(c,0xaa19,0x80);call(c,0xaa19,cue);seen={};repeat=None;inactive=None
  for frame in range(frames):
   call(c,0xaa1c);state=bytes(m[a]for a in STATE)
   if repeat is None and state in seen:repeat=dict(first=seen[state],repeat=frame+1,period=frame+1-seen[state])
   seen[state]=frame+1
   if inactive is None and not any(m[a]&1 for a in range(0x7c8,0x7cc)):inactive=frame+1
   if frame+1>=8192 and(repeat is not None or inactive is not None and frame+1>=inactive+128):break
  reads.update(m.reads);heads.update(m.heads);writes.update(m.writes)
  rows.append(dict(cue=cue,frames=frame+1,repeat=repeat,inactive=inactive))
 gaps=[];at=0xae0e
 while at<0xbc3a:
  if at in reads:at+=1;continue
  end=at+1
  while end<0xbc3a and end not in reads:end+=1
  gaps.append((hex(at),hex(end),end-at));at=end
 return dict(rows=rows,gaps=gaps,heads=len(heads),writes=sorted(a for a in writes if a<0x100),reads=len(reads))

class PortBus(list):
 def __init__(self,p):
  super().__init__([0]*65536);self.program=p;self.events=[];self.writes=set();self.heads=set()
  for key,blob in p['images'].items():
   at=p['layout'][key][0];list.__setitem__(self,slice(at,at+len(blob)),blob)
 def __setitem__(self,a,v):
  p=self.program;f=p['fields'];assert isinstance(a,int)
  assert (0x100<=a<0x200 or a in(3,4)or f['RgAudioRam']<=a<f['RgAudioRam']+p['private_bytes']
   or f['RgAudioCpuZp']<=a<f['RgAudioCpuZp']+3 or f['GuestNativeApu']<=a<f['GuestNativeApu']+16
   or f['GuestNativeDirty']<=a<f['GuestNativeDirty']+16),('Unowned write',hex(a),v)
  if f['GuestNativeApu']<=a<f['GuestNativeApu']+16:self.events.append((0x4000+a-f['GuestNativeApu'],v))
  self.writes.add(a);return list.__setitem__(self,a,v)

def invoke(cpu,entry,a=0,x=0,y=0,flags=0x24):
 m=cpu.memory;p=m.program;cpu.a,cpu.x,cpu.y,cpu.p=a,x,y,flags;cpu.sp=0xfd;cpu.stPushWord(0x7eff)
 cpu.pc=p['symbols'][entry];m.events=[];borrowed=bytes(m[3:5]);before=cpu.processorCycles
 for _ in range(50000):
  if cpu.pc==0x7f00:break
  if cpu.pc==p['status_callback']:
   m.events.append((0x4015,cpu.a));list.__setitem__(m,0x4015,cpu.a)
   cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  if cpu.pc in p['write_callbacks']:
   offset=p['write_callbacks'][cpu.pc]+cpu.y;assert 0<=offset<16,('Writer ABI extent',offset)
   m[p['fields']['GuestNativeApu']+offset]=cpu.a;at=p['fields']['GuestNativeDirty']+offset;m[at]=(m[at]+1)&255
   cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  assert m[cpu.pc]!=0,('BRK',entry,hex(cpu.pc));m.heads.add(cpu.pc);cpu.step()
 else:raise AssertionError(('Public call bound',entry,hex(cpu.pc)))
 assert cpu.sp==0xfd and(cpu.a,cpu.x,cpu.y)==(a,x,y)and not((cpu.p^flags)&0xcf),('Physical AXYP/SP',entry)
 assert bytes(m[3:5])==borrowed,('Foreground pointer',entry)
 return cpu.processorCycles-before,list(m.events)

def qualify(p,frames=32768):
 ticks=0;rows=[];writes=set();heads=set();indirect=set();apu=set()
 def compare(s,b):
  for at in STATE:assert s[at]==b[p['projection'][at]],('Source state',ticks,hex(at),s[at],b[p['projection'][at]])
 def pair(dirty=0):
  s=SourceBus();c=NesMPU(memory=s);b=PortBus(p);d=NesMPU(memory=b)
  if dirty:
   for i in range(p['private_bytes']):list.__setitem__(b,p['fields']['RgAudioRam']+i,(dirty+i*73)&255)
  expected=call(c,0xaa19,0x80);_,actual=invoke(d,'PrMusicInit',a=dirty&255,x=(dirty*17)&255,y=(dirty*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[dirty&7])
  assert actual==expected,('Init ordered APU',expected,actual);compare(s,b);return s,c,b,d
 def cue(s,c,b,d,value):
  expected=call(c,0xaa19,value);_,actual=invoke(d,'PrMusicCue',a=value,x=(value*17)&255,y=(value*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[value&7])
  assert actual==expected,('Cue ordered APU',value,expected,actual);compare(s,b)
 def step(s,c,b,d):
  nonlocal ticks
  expected=call(c,0xaa1c);list.__setitem__(b,3,(ticks*19)&255);list.__setitem__(b,4,(ticks*23)&255)
  cycles,actual=invoke(d,'PrMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7])
  assert actual==expected,('Frame ordered APU',ticks,expected,actual);compare(s,b)
  writes.update(b.writes);heads.update(s.heads);indirect.update(s.indirect_reads);apu.update(at for at,v in actual);ticks+=1
  return cycles,actual
 for dirty in range(1,257):pair(dirty)
 for value in range(7):
  s,c,b,d=pair();cue(s,c,b,d,value);digest=sha256();stores=0;peak=0;inactive=None;seen={};repeat=None
  for frame in range(frames):
   cycles,events=step(s,c,b,d);peak=max(peak,cycles);stores+=len(events)
   for at,v in events:digest.update(bytes((at-0x4000,v)))
   if inactive is None and not any(s[a]&1 for a in range(0x7c8,0x7cc)):inactive=frame+1
   state=bytes(s[a]for a in STATE)
   if repeat is None and state in seen:repeat=dict(first=seen[state],repeat=frame+1,period=frame+1-seen[state])
   seen[state]=frame+1
   if frame+1>=min(8192,frames)and(repeat is not None or inactive is not None and frame+1>=inactive+128):break
  rows.append(dict(cue=value,frames=frame+1,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),
   first_inactive_frame=inactive,first135byte_state_repeat=repeat,peak_component_model_cycles=peak))
 for first in range(7):
  for second in range(7):
   s,c,b,d=pair();cue(s,c,b,d,first)
   for frame in range(64):step(s,c,b,d)
   cue(s,c,b,d,second)
   for frame in range(128):step(s,c,b,d)
   cue(s,c,b,d,0x80)
   for frame in range(32):step(s,c,b,d)
 assert all(0xae0e<=at<0xbc3a for at in indirect),('Source indirect domain',sorted(at for at in indirect if not 0xae0e<=at<0xbc3a))
 assert not apu.intersection(range(0x4010,0x4014))
 return dict(passed=True,paired_ticks=ticks,music=rows,directed_music_transitions=49,dirty_RAM_constructors=256,
  source_state_bytes=len(STATE),source_state_and_ordered_APU_exact=True,physical_AXYP_SP_and_foreground_pointer_preserved=True,
  source_heads=len(heads),source_indirect_ROM_bytes=len(indirect),strict_write_extent=dict(
   private=[p['fields']['RgAudioRam'],p['fields']['RgAudioRam']+p['private_bytes']],
   cpu_scratch=[p['fields']['RgAudioCpuZp'],p['fields']['RgAudioCpuZp']+3],
   APU=[p['fields']['GuestNativeApu'],p['fields']['GuestNativeApu']+16],dirty=[p['fields']['GuestNativeDirty'],p['fields']['GuestNativeDirty']+16]),
  DPCM_DAC_writes=False,status_read='The retained ORA4015 result is overwritten by LDY0/LDA(pointer),Y before use.',
  callbacks='Typed AXYP-preserving status/buffer CPU models only; current mapper/mixer/IRQ/native playback remain caller-owned.')

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--census',action='store_true');ap.add_argument('--size-only',action='store_true');ap.add_argument('--frames',type=int,default=32768);args=ap.parse_args()
 if args.census:print(json.dumps(census()))
 else:
  p=component();q=dict(source_ROM_SHA256=SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),
   layout={name:dict(start=p['layout'][name][0],bytes=len(blob),SHA256=H(blob))for name,blob in p['images'].items()},
   exports={k:v for k,v in p['symbols'].items()if k.startswith('PrMusic')},private_bytes=p['private_bytes'],
   live_flags=[p['projection'][a]for a in range(0x7c8,0x7cc)],live_mask=1,stop_command=128)
  if not args.size_only:
   print('Assembled',json.dumps(q),flush=True)
   q.update(passed=True,qualification=qualify(p,args.frames));out=ROOT/'build/prince-music-1213';out.mkdir(exist_ok=True)
   (out/'component.json').write_text(json.dumps(q,indent=2)+'\n')
  print(json.dumps(q))
