"""Supplied Bubble Bobble original audio census and compact-player study."""
from pathlib import Path
from hashlib import sha256
import argparse,json,sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_dk_music_1213 as Common
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
SOURCE=Path('C:/NES/Bubble Bobble (USA).nes')
SHA='e34901acf6917495890ef79ddb33e4641ea309a803d777a27a198e8802c9b4a0'
MUSIC=tuple(range(28,35))
STATE=tuple(range(16))+tuple(range(0xca,0xf1))
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,
 GuestNativeDirty=0x72aa,GuestNativeStatusSTA=0xeceb,GuestNativeStoreSTA00Y=0xec14,
 GuestNativeStoreSTA01Y=0xec33,GuestNativeStoreSTA02Y=0xec49,GuestNativeStoreSTA03Y=0xec68)
LAYOUT=dict(BB_CORE=(0xb096,3946))
INLINE=(0x81fe,0x8205,0x820c,0x8213)

def original():
 raw=SOURCE.read_bytes();assert sha256(raw).hexdigest()==SHA
 return raw[16+4*16384:16+5*16384],raw[16+7*16384:16+8*16384]

def cfg():
 prg,_=original();byte=lambda a:prg[a-0x8000];word=lambda a:byte(a)|byte(a+1)<<8
 handlers={i:word(0x8415+i*2)+1 for i in MUSIC};todo=[0x8017,0x8035,0x804b,*handlers.values()];code={}
 while todo:
  pc=todo.pop()
  if pc in code:continue
  assert 0x8017<=pc<0x828c and not 0x803b<=pc<0x804b or pc in range(0x845d,0x8d4a),('Code domain',hex(pc))
  name,mode=MPU.disassemble[byte(pc)];assert name not in('BRK','???'),('Code opcode',hex(pc),byte(pc))
  size=Common.SIZE[mode];value=byte(pc+1)if size==2 else word(pc+1)if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  inline=word(pc+3)if name=='JSR'and value in INLINE else None
  code[pc]=dict(name=name,mode=mode,value=value,size=size,inline=inline)
  if name in Common.BRANCH:todo.extend((value,pc+size))
  elif name in('JSR','JMP'):
   assert mode!='ind'
   if value!=0xc4c3:todo.append(value)
   if name=='JSR':todo.append(pc+size+(2 if inline is not None else 0))
  elif name!='RTS':todo.append(pc+size)
 return prg,code,handlers

def component(layout=None,fields=None):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}));prg,code,handlers=cfg()
 projection={a:fields['RgAudioRam']+i for i,a in enumerate(STATE)}
 virtual=fields['RgAudioRam']+len(STATE);tmp_y=virtual+4;private_bytes=len(STATE)+5
 def ram(a):assert a in projection,('RAM operand',hex(a));return projection[a]
 def table(a):
  for lo,hi,label in((0x803b,0x804b,'BbDuration'),(0x828c,0x8415,'BbEnvelope'),(0x845d,0x8d4a,'BbScore')):
   if lo<=a<hi:return label+f'+{a-lo}'
  raise AssertionError(('ROM operand',hex(a)))
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),'.segment "BB_CORE"']
 for pc,q in sorted(code.items()):
  name,mode,value,size,inline=(q[k]for k in('name','mode','value','size','inline'));lines.append(f'BbP{pc:04X}:')
  if name in Common.BRANCH or name in('JSR','JMP'):
   assert value in code or value==0xc4c3
   line=f'{name.lower()} '+('BbInline'if value==0xc4c3 else f'BbP{value:04X}')
  elif mode in('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='inx':
   assert name=='LDA'and value in(1,3);line=f'jsr BbRead{value}X'
  elif mode=='iny':
   assert name=='LDA'and value==8;line='jsr BbRead8Y'
  elif value<0x2000:
   if mode in('zpx','abx'):
    assert value in range(10),('Indexed RAM operand',hex(pc),name,hex(value));line=f'{name.lower()} ${ram(0xca)-0xca+value:04x},x'
   else:
    assert mode in('zpg','abs'),('Direct RAM operand',hex(pc),q);line=f'{name.lower()} ${ram(value):04x}'
  elif value==0x4015:
   assert mode=='abs'and name in('LDA','STA');line='lda #0'if name=='LDA'else'jsr GuestNativeStatusSTA'
  elif 0x4000<=value<=0x400f:
   assert name=='STA'
   if mode=='abx':assert value==0x4000;line='jsr BbInitStoreX'
   else:
    assert mode=='aby'and value<=0x4003;line=f'jsr GuestNativeStoreSTA0{value-0x4000}Y'
  else:
   assert mode in('abs','abx','aby');suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   line=f'{name.lower()} {table(value)}{suffix}'
  lines.append(' '+line)
  if inline is not None:lines.append(f' .word ${inline:04x},${pc+2:04x}')
 lines+=['BbRead8Y:',' php',' tya',' clc',f' adc ${ram(8):04x}',' sta $03',f' lda ${ram(9):04x}',
         ' adc #0',' jmp BbReadTranslate','BbRead1X:',' php',f' lda ${ram(0xca)-0xca+1:04x},x',' sta $03',
         f' lda ${ram(0xca)-0xca+2:04x},x',' jmp BbReadTranslate','BbRead3X:',' php',
         f' lda ${ram(0xca)-0xca+3:04x},x',' sta $03',f' lda ${ram(0xca)-0xca+4:04x},x',
         'BbReadTranslate:',' sta $04',f' sty ${tmp_y:04x}',' cmp #$84',' bcc BbReadEnvelope',' bne BbReadScore',
         ' lda $03',' cmp #$5d',' bcc BbReadEnvelope','BbReadScore:',' lda $03',' clc',
         ' adc #<(BbScore-$845d)',' sta $03',' lda $04',' adc #>(BbScore-$845d)',' jmp BbReadFetch',
         'BbReadEnvelope:',' lda $03',' clc',' adc #<(BbEnvelope-$828c)',' sta $03',
         ' lda $04',' adc #>(BbEnvelope-$828c)','BbReadFetch:',' sta $04',' ldy #0',' plp',' lda ($03),y',
         ' php',f' ldy ${tmp_y:04x}',' plp',' rts',
         'BbInline:',' tsx',' lda $0103,x',' sta $03',' lda $0104,x',' sta $04',' ldy #1',
         ' lda ($03),y',f' sta ${ram(0):04x}',' iny',' lda ($03),y',f' sta ${ram(1):04x}',
         ' iny',' lda ($03),y',f' sta ${ram(2):04x}',' iny',' lda ($03),y',f' sta ${ram(3):04x}',
         ' clc',' lda #4',' adc $0103,x',' sta $0103,x',' lda #0',' adc $0104,x',' sta $0104,x',' rts',
         'BbInitStoreX:',' php',' pha',' cpx #16',' bcc BbInitTone','BbVirtualStore:',f' sta ${virtual-16:04x},x',' pla',' plp',' rts',
         'BbInitTone:',f' sty ${tmp_y:04x}',' txa',' tay',' pla',' jsr GuestNativeStoreSTA00Y',f' ldy ${tmp_y:04x}',' plp',' rts',
         'BbDispatch:',f' lda ${ram(15):04x}',' sec',' sbc #28',' asl a',' cmp #14',' bcs BbDispatchDone',' tax',
         ' lda BbTargets+1,x',' pha',' lda BbTargets,x',' pha','BbDispatchDone:',' rts','BbTargets:',
         '.word '+','.join(f'BbP{handlers[i]:04X}-1'for i in MUSIC)]
 def public(name,body):
  lines.extend((name+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
   ' lda $04',' sta RgAudioCpuZp+1',' clc',*body,' lda RgAudioCpuZp',' sta $03',' lda RgAudioCpuZp+1',' sta $04',
   ' pla',' tay',' pla',' tax',' pla',' plp',' rts'))
 public('BbMusicInit',[' ldx #0',' lda #0','BbClear:',' sta RgAudioRam,x',' inx',f' cpx #{private_bytes}',
                       ' bne BbClear',' jsr BbP8017'])
 public('BbMusicCue',[' lda RgAudioCpuZp+2',f' sta ${ram(15):04x}',' jsr BbDispatch'])
 index=lines.index('BbMusicCue:');lines[index+1:index+1]=[' sta RgAudioCpuZp+2']
 public('BbMusicTick',[' jsr BbP804B'])
 public('BbMusicStop',[' jsr BbP8017',' jsr BbP8035'])
 for lo,hi,label in((0x803b,0x804b,'BbDuration'),(0x828c,0x8415,'BbEnvelope'),(0x845d,0x8d4a,'BbScore')):
  lines.extend((label+':','.byte '+','.join(map(str,prg[lo-0x8000:hi-0x8000]))))
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f" {opposite[q['op']].lower()} BbSkip{serial}\n jmp {q['operand']}\nBbSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 return dict(program,layout=layout,fields=fields,projection=projection,private_bytes=private_bytes,
  virtual_DMC=virtual,source_code=code,handlers=handlers,status_callback=fields['GuestNativeStatusSTA'],
  write_callbacks={fields[f'GuestNativeStoreSTA0{i}Y']:i for i in range(4)})

class SourceBus(list):
 def __init__(self):
  super().__init__([0]*65536);a,c=original()
  list.__setitem__(self,slice(0x8000,0xc000),a);list.__setitem__(self,slice(0xc000,0x10000),c)
  self.events=[];self.writes=set();self.reads=set();self.heads=set();self.indirect_reads=set()
 def __getitem__(self,a):
  if isinstance(a,int):self.reads.add(a)
  return list.__getitem__(self,a)
 def __setitem__(self,a,v):
  assert isinstance(a,int)and a<0x8000,('Source ROM write',hex(a),v)
  if 0x4010<=a<0x4014:assert v==0,('Unexpected source DMC command',hex(a),v)
  if 0x4000<=a<=0x4017:self.events.append((a,v))
  self.writes.add(a);return list.__setitem__(self,a,v)

def call(cpu,entry):
 m=cpu.memory;cpu.a=cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd;cpu.stPushWord(0x7eff);cpu.pc=entry;m.events=[]
 for _ in range(30000):
  if cpu.pc==0x7f00:break
  assert m[cpu.pc]!=0,('BRK',hex(cpu.pc),entry)
  m.heads.add(cpu.pc)
  op=m[cpu.pc]
  if op in(0xa1,0xb1):
   z=(m[cpu.pc+1]+(cpu.x if op==0xa1 else 0))&255
   at=((m[z]|m[(z+1)&255]<<8)+(cpu.y if op==0xb1 else 0))&65535;m.indirect_reads.add(at)
  cpu.step()
 else:raise AssertionError(('Call bound',hex(entry),hex(cpu.pc)))
 assert cpu.sp==0xfd
 return list(m.events)

def census(frames=8192):
 rows=[];heads=set();reads=set();writes=set();indirect=set()
 for command in MUSIC:
  m=SourceBus();c=NesMPU(memory=m);call(c,0x8017);m[0x0f]=command;call(c,0x8000)
  digest=sha256();stores=0;counts=set();inactive=None
  for frame in range(frames):
   events=call(c,0x8003);stores+=len(events)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   counts.add(tuple(m[a]for a in(0xca,0xd4,0xde,0xe7)))
   if inactive is None and not any(m[a]for a in(0xca,0xd4,0xde,0xe7)):inactive=frame+1
  heads.update(m.heads);reads.update(m.reads);writes.update(m.writes);indirect.update(m.indirect_reads)
  rows.append(dict(command=command,frames=frames,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),
                   first_all_channels_inactive_frame=inactive,statuses=sorted(counts)))
 return dict(passed=True,source_ROM_SHA256=SHA,music=rows,heads=sorted(heads),writes=sorted(writes),
             indirect_reads=sorted(indirect),all_read_bytes=len(reads),
             common_code_heads=sorted(at for at in heads if at<0x845d),
             SFX_envelope_heads=sorted(at for at in heads if 0x8102<=at<0x8176),
             SFX_table_reads=sorted(at for at in reads if 0x828c<=at<0x8415))

class PortBus(list):
 def __init__(self,p):
  super().__init__([0]*65536);self.program=p;self.events=[];self.writes=set();self.heads=set()
  for name,data in p['images'].items():
   at=p['layout'][name][0];list.__setitem__(self,slice(at,at+len(data)),data)
 def __setitem__(self,a,v):
  p=self.program;f=p['fields']
  assert isinstance(a,int)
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
   m.events.append((0x4015,cpu.a));cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  if cpu.pc in p['write_callbacks']:
   offset=p['write_callbacks'][cpu.pc]+cpu.y;assert 0<=offset<16,('Writer ABI extent',offset)
   m[p['fields']['GuestNativeApu']+offset]=cpu.a
   at=p['fields']['GuestNativeDirty']+offset;m[at]=(m[at]+1)&255
   cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  if cpu.pc==p['symbols']['BbVirtualStore']:
   assert 16<=cpu.x<20 and cpu.a==0
   m.events.append((0x4000+cpu.x,cpu.a))
  assert m[cpu.pc]!=0,('BRK',entry,hex(cpu.pc));m.heads.add(cpu.pc);cpu.step()
 else:raise AssertionError(('Public call bound',entry,hex(cpu.pc)))
 assert cpu.sp==0xfd and(cpu.a,cpu.x,cpu.y)==(a,x,y)and not((cpu.p^flags)&0xcf),('Physical AXYP/SP',entry)
 assert bytes(m[3:5])==borrowed,('Foreground pointer',entry)
 return cpu.processorCycles-before,list(m.events)

def qualify(p,frames=16384):
 ticks=0;rows=[];writes=set();heads=set();source_writes=set();silent_DMC=set()
 def compare(s,b):
  for at in STATE:assert s[at]==b[p['projection'][at]],('Private source state',ticks,hex(at),s[at],b[p['projection'][at]])
 def pair(dirty=0):
  s=SourceBus();c=NesMPU(memory=s);b=PortBus(p);d=NesMPU(memory=b)
  if dirty:
   for i in range(p['private_bytes']):list.__setitem__(b,p['fields']['RgAudioRam']+i,(dirty+i*73)&255)
  expected=call(c,0x8017);_,actual=invoke(d,'BbMusicInit',a=dirty&255,x=(dirty*17)&255,y=(dirty*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[dirty&7])
  assert actual==expected,('Init ordered APU',expected,actual)
  compare(s,b);return s,c,b,d
 def cue(s,c,b,d,value):
  s[15]=value;expected=call(c,0x8000)
  _,actual=invoke(d,'BbMusicCue',a=value,x=(value*17)&255,y=(value*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[value&7])
  assert actual==expected,('Cue ordered APU',value,expected,actual);compare(s,b)
 def step(s,c,b,d):
  nonlocal ticks
  expected=call(c,0x8003);list.__setitem__(b,3,(ticks*19)&255);list.__setitem__(b,4,(ticks*23)&255)
  cycles,actual=invoke(d,'BbMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7])
  assert actual==expected,('Frame ordered APU',ticks,expected,actual);compare(s,b)
  writes.update(b.writes);source_writes.update(s.writes);heads.update(s.heads)
  silent_DMC.update((at,v)for at,v in actual if 0x4010<=at<0x4014);ticks+=1
  return cycles,actual
 for dirty in range(1,257):pair(dirty)
 for value in MUSIC:
  s,c,b,d=pair();cue(s,c,b,d,value);digest=sha256();stores=0;peak=0;inactive=None;seen={};repeat=None
  for frame in range(frames):
   cycles,events=step(s,c,b,d);peak=max(peak,cycles);stores+=len(events)
   for at,v in events:digest.update(bytes((at-0x4000,v)))
   if inactive is None and not any(s[a]for a in(0xca,0xd4,0xde,0xe7)):inactive=frame+1
   state=bytes(s[a]for a in STATE)
   if repeat is None and state in seen:repeat=dict(first=seen[state],repeat=frame+1,period=frame+1-seen[state])
   seen[state]=frame+1
   if frame+1>=min(8192,frames)and(repeat is not None or inactive is not None and frame+1>=inactive+128):break
  rows.append(dict(command=value,frames=frame+1,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),
   first_all_channels_inactive_frame=inactive,first55byte_state_repeat=repeat,peak_component_model_cycles=peak))
 for first in MUSIC:
  for second in MUSIC:
   s,c,b,d=pair();cue(s,c,b,d,first)
   for frame in range(32):step(s,c,b,d)
   cue(s,c,b,d,second)
   for frame in range(128):step(s,c,b,d)
   expected=call(c,0x8017)+call(c,0x8035);_,actual=invoke(d,'BbMusicStop')
   assert actual==expected,('Stop ordered APU',expected,actual);compare(s,b)
   for frame in range(32):step(s,c,b,d)
 assert all(v==0 for at,v in silent_DMC)
 return dict(passed=True,paired_ticks=ticks,music=rows,directed_music_transitions=49,dirty_RAM_constructors=256,
  source_state_bytes=len(STATE),source_state_and_ordered_APU_exact=True,physical_AXYP_SP_and_foreground_pointer_preserved=True,
  source_heads=len(heads),source_data_writes=sorted(at for at in source_writes if at<0x100),
  strict_write_extent=dict(private=[p['fields']['RgAudioRam'],p['fields']['RgAudioRam']+p['private_bytes']],
   cpu_scratch=[p['fields']['RgAudioCpuZp'],p['fields']['RgAudioCpuZp']+3],
   APU=[p['fields']['GuestNativeApu'],p['fields']['GuestNativeApu']+16],
   dirty=[p['fields']['GuestNativeDirty'],p['fields']['GuestNativeDirty']+16],
   virtual_DMC=[p['virtual_DMC'],p['virtual_DMC']+4]),
  DMC_init_only_zero=True,status_read='Original LDA4015 OR15 is projected as DMC-off LDA0 OR15; no selected cue enables DMC.',
  callbacks='Typed AXYP-preserving status/buffer models only; actual current host/mixer/IRQ/native playback unqualified.')

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--frames',type=int,default=16384);ap.add_argument('--size-only',action='store_true');args=ap.parse_args()
 p=component();q=dict(source_ROM_SHA256=SHA,source_recipe_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
  layout={name:dict(start=p['layout'][name][0],bytes=len(data),SHA256=sha256(data).hexdigest())for name,data in p['images'].items()},
  exports={name:at for name,at in p['symbols'].items()if name.startswith('BbMusic')},private_bytes=p['private_bytes'],
  channel_statuses=[p['projection'][a]for a in(0xca,0xd4,0xde,0xe7)])
 if not args.size_only:
  q.update(passed=True,qualification=qualify(p,args.frames));(ROOT/'build/bubble-music-1213/component.json').write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(q))
