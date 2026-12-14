"""Relocatable original Ice Climber music and sound effects, CPU only.

All source code and score come from the authenticated supplied ROM. The
pinned supplied disassembly classifies every audio instruction and pointer.
4017 is host-owned; 4011 is retained in a separate private DAC byte.
No current bank, mapper, IRQ or native qualification is implied.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,re,sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
SOURCE=Path('C:/NES/Ice Climber (USA, Europe, Korea) (En).nes')
SOURCE_SHA='491898c9b0bf6b242d08bb0841141ca404f8e54383a1814cdb7feab451da8701'
ASM=ROOT/'chr/characters/ice-climbers-source-bank_FF.asm'
ASM_SHA='767733b27d9c9537a4ad93339d4d49a2db7099da27f551335d74611db921caa0'
STATE=tuple(range(0xf0,0x100))+tuple(range(0x700,0x707))+(0x709,0x70e,0x711,0x712)
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
BRANCH={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}
LAYOUT=dict(IC_CORE=(0xa000,4096),IC_SCORE=(0xc000,2048))
SCORE_BLOCKS=((0xfd22,0xfd4d),(0xfd4d,0xfdef),(0xfdef,0xfe4a),(0xfe4a,0xfeb9),
              (0xfeb9,0xff71),(0xff71,0xffd2),(0xffd2,0xffd8),(0xffd8,0xffd9),(0xffd9,0xfff9))
FIELDS=dict(WorkBase=0x6f3d,PointerSave=0x71dd,GuestNativeApu=0x7282,GuestNativeDirty=0x72aa)
PACKED_LAYOUT=dict(IC_CORE=(0xaaa1,527),IC_MUSIC=(0xd661,574),IC_TABLES=(0xded4,300),
  IC_DATA_FD22=(0x6f60,43),IC_HEADER_PAD=(0x6f8b,1),IC_DATA_FD4D=(0xdf5c,162),IC_DATA_FDEF=(0x6f8c,91),
  IC_DATA_FE4A=(0xd7ac,111),IC_DATA_FEB9=(0x6fe7,184),IC_DATA_FF71=(0xd81b,97),
  IC_DATA_FFD2=(0xac6c,6),IC_DATA_FFD8=(0xac72,1),IC_DATA_FFD9=(0xd87c,32))
MUSIC={1:'mountain preview',2:'background stage loop',4:'title introduction then title loop',
       8:'title loop',16:'mountain complete',32:'pause',64:'resume',128:'silence'}
SFX=((0xfc,(1,2,4)),(0xfe,(1,2,4,8,16)),(0xff,(1,2,4,8)))
H=lambda data:sha256(data).hexdigest()

def original():
 raw=SOURCE.read_bytes();assert H(raw)==SOURCE_SHA and len(raw)==24592
 assert H(ASM.read_bytes())==ASM_SHA
 return raw[16:16400]

def source_code(prg):
 code={}
 for line in ASM.read_text().splitlines():
  m=re.search(r'0x([0-9A-F]{6}) 00:([0-9A-F]{4}): ((?:[0-9A-F]{2} ){1,3}) +([A-Z]{3})\b',line)
  if not m:continue
  pc=int(m[2],16)
  if not 0xf91e<=pc<0xfd22:continue
  name,mode=MPU.disassemble[prg[pc-0xc000]];assert name==m[4]
  size=SIZES[mode];assert bytes.fromhex(m[3])==prg[pc-0xc000:pc-0xc000+size]
  value=prg[pc-0xc000+1]if size==2 else int.from_bytes(prg[pc-0xc000+1:pc-0xc000+3],'little')if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,value=value,size=size)
 assert sum(q['size']for q in code.values())==946
 return code

def component(layout=None,fields=None,*,profile='music_events',host_only=False,code_segments=None,
              tables_segment=None,tick_segment=None,exit_segment=None):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}))
 assert profile in ('full','music_events')
 prg=original();fullcode=source_code(prg)
 selected=profile_heads(prg)if profile=='music_events'else set(fullcode)
 code={pc:q for pc,q in fullcode.items()if pc in selected}
 projection={at:fields['WorkBase']+i for i,at in enumerate(STATE)}
 dac=fields['WorkBase']+len(STATE)
 occupied={a for pc,q in fullcode.items()for a in range(pc,pc+q['size'])}
 tables={at:f'IcData{at:04X}'for at in range(0xf91e,0xfd22)if at not in occupied}
 score={at:f'IcData{at:04X}'for at in range(0xfd22,0xfff9)}
 data={**tables,**score};assert len(tables)==82 and len(score)==727
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),'.segment "IC_CORE"']
 def target(at):
  if at in data:return data[at]
  assert at in fullcode,('Unclassified source target',hex(at))
  return f'IcP{at:04X}'if at in code else'IcForbidden'
 writes=[]
 for pc,q in code.items():
  if pc in (code_segments or {}):
   lines.extend((f' jmp IcP{pc:04X}',f'.segment "{code_segments[pc]}"'))
  name,mode,value,size=(q[k]for k in ('name','mode','value','size'))
  lines.append(f'IcP{pc:04X}:')
  if name in BRANCH or name in ('JSR','JMP'):
   assert mode in ('rel','abs');line=f'{name.lower()} {target(value)}'
  elif mode in ('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':
   assert name=='LDA'and value==0xf6;line='lda ($03),y'
  elif value<0x2000:
   assert value in projection,('Unclassified source RAM',hex(pc),hex(value))
   suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
   line=f'{name.lower()} ${projection[value]:04x}{suffix}'
   if name=='STA'and value in (0xf6,0xf7):line+=f'\n sta ${3+value-0xf6:02x}'
  elif 0x4000<=value<=0x4017:
   assert name in ('STA','STX','STY')
   if value==0x4017:
    assert pc==0xf920;line='nop'
   elif value==0x4011:
    assert pc==0xf94f and name=='STY'and mode=='abs';line=f'sty ${dac:04x}'
   else:
    index=value-0x4000;suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
    assert 0<=index<16
    line=f'{name.lower()} GuestNativeApu+{index}{suffix}\n php\n inc GuestNativeDirty+{index}{suffix}\n plp'
    writes.append((pc,name,value,mode))
  else:
   assert mode in ('abs','abx','aby'),(hex(pc),name,mode,hex(value))
   suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   # Original base FD21 is the RTS just before the selector array; Y>=1.
   operand=data[value+1]+'-1'if value not in data and value+1 in data else target(value)
   line=f'{name.lower()} {operand}{suffix}'
  lines.append(' '+line)
  # Source tables split executable spans; every such boundary is an RTS.
  if name not in ('JMP','RTS'):
   if pc+size not in code:lines.append(' jmp IcForbidden')
 lines.extend(('IcForbidden:',' brk'))
 if tables_segment:lines.append(f'.segment "{tables_segment}"')
 for at,label in tables.items():lines.extend((label+':',f'.byte {prg[at-0xc000]}'))
 if tick_segment:lines.append(f'.segment "{tick_segment}"')
 if not host_only:
  lines+=['IcMusicInit:',' php',' pha',' txa',' pha',f' ldx #{len(STATE)}',' lda #0','IcClear:',
          ' sta WorkBase,x',' dex',' bpl IcClear',' pla',' tax',' pla',' plp',' rts']
  for name,at in [('IcMusicCue',0xfb),('IcSfx1',0xfc),('IcSfx2',0xfe),('IcSfx3',0xff)]:
   lines.extend((name+':',f' sta ${projection[at]:04x}',' rts'))
 lines+=['IcMusicTick:',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta PointerSave',
         ' lda $04',' sta PointerSave+1',f' lda ${projection[0xf6]:04x}',' sta $03',
         f' lda ${projection[0xf7]:04x}',' sta $04',' jsr IcPF91E',' lda PointerSave',' sta $03',
         ' lda PointerSave+1',' sta $04',' pla',' tay',' pla',' tax',' pla',' plp',' rts']
 if exit_segment:
  lines.extend((f'.segment "{exit_segment}"','IcMusicExit:',' jsr IcMusicTick',' lda #$a6',' jmp $9a0c'))
 if 'IC_SCORE'in layout:lines.append('.segment "IC_SCORE"')
 pointer_words=tuple(range(0xfd2b,0xfd4a,5))
 for at,label in score.items():
  if 'IC_SCORE'not in layout and at in {a for a,z in SCORE_BLOCKS}:
   lines.append(f'.segment "IC_DATA_{at:04X}"')
  value=prg[at-0xc000]
  ptr=next((p for p in pointer_words if at in (p,p+1)),None)
  if ptr is not None:
   old=int.from_bytes(prg[ptr-0xc000:ptr-0xc000+2],'little');assert old in score
   value=('>'if at==ptr+1 else'<')+score[old]
  lines.extend((label+':',f'.byte {value}'))
 if 'IC_HEADER_PAD'in layout:
  # FC3B reads a source byte immediately after the seven descriptor rows.
  # Keep that exact source705 write despite relocating the following score.
  lines.extend(('.segment "IC_HEADER_PAD"',f'.byte {prg[0xfd4d-0xc000]}'))
 source='\n'.join(lines)+'\n'
 opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in BRANCH):raise
   instruction=row[0];parts=source.splitlines();line=instruction['line']-1
   parts[line]=f" {opposite[instruction['op']].lower()} IcSkip{serial}\n jmp {instruction['operand']}\nIcSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 return dict(program,layout=layout,fields=fields,projection=projection,dac_address=dac,
             state_bytes=len(STATE)+1,data_mapping={at:program['symbols'][label]for at,label in data.items()},
             source_code=code,source_APU_writes=writes,profile=profile,host_only=host_only)

class Bus(list):
 def __init__(self,prg=None,program=None):
  super().__init__([0]*65536);self.program=program;self.events=[];self.touched=set()
  self.reads=set();self.heads=set();self.ready=False
  if program is None:list.__setitem__(self,slice(0x8000,0x10000),prg*2)
  else:
   for name,image in program['images'].items():
    start=program['layout'][name][0];list.__setitem__(self,slice(start,start+len(image)),image)
  self.ready=True
 def __getitem__(self,a):
  if isinstance(a,int):self.reads.add(a)
  return list.__getitem__(self,a)
 def __setitem__(self,a,v):
  assert isinstance(a,int)and a<0x8000,('ROM store',hex(a),v)
  p=self.program
  if p is not None:
   f=p['fields'];allowed=(0x100<=a<0x200 or a in (3,4)or f['WorkBase']<=a<f['WorkBase']+p['state_bytes']
    or f['PointerSave']<=a<f['PointerSave']+2 or f['GuestNativeApu']<=a<f['GuestNativeApu']+16
    or f['GuestNativeDirty']<=a<f['GuestNativeDirty']+16)
   assert allowed,('Port write outside owned intervals',hex(a),v)
   if f['GuestNativeApu']<=a<f['GuestNativeApu']+16:self.events.append((0x4000+a-f['GuestNativeApu'],v))
   elif a==p['dac_address']:self.events.append((0x4011,v))
  elif 0x4000<=a<=0x4017:self.events.append((a,v))
  self.touched.add(a);return list.__setitem__(self,a,v)

def call(cpu,entry,a=0,x=0,y=0,flags=0x24):
 m=cpu.memory;p=m.program;cpu.a,cpu.x,cpu.y,cpu.p=a,x,y,flags;cpu.sp=0xfd;cpu.stPushWord(0x7eff)
 cpu.pc=p['symbols'][entry]if p is not None else entry;m.events=[];before=cpu.processorCycles;borrowed=bytes(m[3:5])
 for _ in range(12000):
  if cpu.pc==0x7f00:break
  assert m[cpu.pc]!=0,('BRK',hex(cpu.pc),entry);m.heads.add(cpu.pc);cpu.step()
 else:raise AssertionError(('Call bound',entry,hex(cpu.pc)))
 assert cpu.sp==0xfd
 if p is not None:
  assert (cpu.a,cpu.x,cpu.y)==(a,x,y)and not((cpu.p^flags)&0xcf)
  assert bytes(m[3:5])==borrowed
 return cpu.processorCycles-before,list(m.events)

def packed():
 p=component(layout=PACKED_LAYOUT,host_only=True,code_segments={0xfbfc:'IC_MUSIC'},
             tables_segment='IC_TABLES',tick_segment='IC_TABLES',exit_segment='IC_TABLES')
 ram_sections=('IC_DATA_FD22','IC_HEADER_PAD','IC_DATA_FDEF','IC_DATA_FEB9')
 p['ram_copy_image']=b''.join(p['images'][name]for name in ram_sections)
 assert len(p['ram_copy_image'])==319
 p['ram_copy_destination']=0x6f60
 p['ram_sections']=ram_sections
 p['ROM_banks']={name:50 if p['layout'][name][0]<0xc000 else 49
                  for name in p['images']if name not in ram_sections}
 intervals=[]
 for name,data in p['images'].items():
  at=p['layout'][name][0];points=set(range(at,at+len(data)))
  assert all(not(points&previous)for _,previous in intervals),('Packed overlap',name)
  intervals.append((name,points))
 assert p['symbols']['IcMusicExit']==0xdf54 and len(p['images']['IC_TABLES'])==136
 return p

def profile_heads(prg):
 """Initialized source music plus exact native death/game-over producers.

 No source sfx2 request, or sfx1/sfx3 value other than 0/1 is admitted.
 Source code itself remains authoritative; outside this API traps visibly.
 """
 heads=set()
 for left in MUSIC:
  for right in MUSIC:
   m=Bus(prg=prg);cpu=NesMPU(memory=m);m[0xfb]=left
   for frame in range(37):call(cpu,0xf91e)
   m[0xfb]=right
   for frame in range(2048):
    if frame in (11,127,511):m[0xff]=1
    if frame in (17,181,809):m[0xfc]=1
    call(cpu,0xf91e)
   heads|=m.heads
 return heads

def qualify(p):
 prg=original();ticks=0;writes=set();dac_values=set();rows=[]
 def pair():
  source=Bus(prg=prg);cpu=NesMPU(memory=source);port=Bus(program=p);pc=NesMPU(memory=port)
  if not p.get('host_only'):call(pc,'IcMusicInit')
  return source,cpu,port,pc
 def cue(source,cpu,port,pc,queue,mask):
  source[queue]=mask
  name={0xfb:'IcMusicCue',0xfc:'IcSfx1',0xfe:'IcSfx2',0xff:'IcSfx3'}[queue]
  if p.get('host_only'):port[p['projection'][queue]]=mask
  else:call(pc,name,a=mask)
 def step(source,cpu,port,pc):
  nonlocal ticks
  _,expected=call(cpu,0xf91e)
  list.__setitem__(port,3,(ticks*19)&255);list.__setitem__(port,4,(ticks*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7]
  cycles,actual=call(pc,'IcMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,flags=flags)
  assert actual==[(a,v)for a,v in expected if a!=0x4017],('Ordered original APU',ticks,expected,actual)
  for at in STATE:
   if at in (0xf6,0xf7):continue
   assert source[at]==port[p['projection'][at]],('Original state',ticks,hex(at),source[at],port[p['projection'][at]])
  old=source[0xf6]|source[0xf7]<<8;new=port[p['projection'][0xf6]]|port[p['projection'][0xf7]]<<8
  assert p['data_mapping'].get(old,0)==new,('Original pointer',ticks,hex(old),hex(new))
  writes.update(port.touched);dac_values.update(v for a,v in actual if a==0x4011)
  ticks+=1;return cycles,actual
 for mask,name in MUSIC.items():
  source,cpu,port,pc=pair();cue(source,cpu,port,pc,0xfb,mask)
  seen={};end=None;cycle=None;digest=sha256();stores=0;peak=0
  for frame in range(8192):
   cycles,events=step(source,cpu,port,pc);peak=max(peak,cycles);stores+=len(events)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   state=bytes(source[at]for at in STATE)
   if end is None and state in seen:
    cycle=[seen[state],frame+1-seen[state]];end=frame+1+max(64,2*cycle[1])
   seen[state]=frame+1
   if end is not None and frame+1>=end:break
  else:raise AssertionError(('Music source bound',mask))
  rows.append(dict(mask=mask,name=name,paired_ticks=frame+1,exact_original_cycle=cycle,
   ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),maximum_component_cycles=peak))
 effects=SFX if p['profile']=='full'else((0xfc,(1,)),(0xff,(1,)))
 for queue,masks in effects:
  for mask in masks:
   for music in (0,2,4,8):
    source,cpu,port,pc=pair()
    if music:cue(source,cpu,port,pc,0xfb,music)
    for frame in range(37):step(source,cpu,port,pc)
    cue(source,cpu,port,pc,queue,mask)
    for frame in range(512):step(source,cpu,port,pc)
 for left in MUSIC:
  for right in MUSIC:
   source,cpu,port,pc=pair();cue(source,cpu,port,pc,0xfb,left)
   for frame in range(37):step(source,cpu,port,pc)
   cue(source,cpu,port,pc,0xfb,right)
   for frame in range(2048):
    if frame in (11,127,511):cue(source,cpu,port,pc,0xff,1)
    if frame in (17,181,809):cue(source,cpu,port,pc,0xfc,1)
    step(source,cpu,port,pc)
 f=p['fields'];apu=f['GuestNativeApu'];dirty=f['GuestNativeDirty']
 return dict(passed=True,paired_ticks=ticks,music=rows,all64_music_transitions_with_death_and_gameover=True,
   original_private_state_and_ordered_logical_APU_exact=True,original_physical_DAC_and_frame_control_host_owned=True,
   public_physical_AXYP_SP_and_foreground_pointer_preserved=True,
   write_extent=dict(APU_buffer=[apu,apu+16],dirty_buffer=[dirty,dirty+16],
     observed_APU_offsets=sorted(a-apu for a in writes if apu<=a<apu+16),
     observed_dirty_offsets=sorted(a-dirty for a in writes if dirty<=a<dirty+16),
     strict_each_store_whitelist=True,virtual_DAC_private_byte=p['dac_address'],DAC_values=sorted(dac_values)))

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--size-only',action='store_true');parser.add_argument('--full',action='store_true');parser.add_argument('--packed',action='store_true');args=parser.parse_args()
 p=packed()if args.packed else component(profile='full'if args.full else'music_events')
 summary=dict(layout={n:[p['layout'][n][0],len(b)]for n,b in p['images'].items()},
   total_bytes=sum(map(len,p['images'].values())),state_bytes=p['state_bytes'],DAC=p['dac_address'],
   exports={n:p['symbols'][n]for n in ('IcMusicInit','IcMusicCue','IcMusicTick','IcMusicExit','IcSfx1','IcSfx2','IcSfx3')if n in p['symbols']})
 if args.packed:summary.update(ROM_banks=p['ROM_banks'],ram_sections=p['ram_sections'],
     ram_copy_destination=p['ram_copy_destination'],ram_copy_bytes=len(p['ram_copy_image']),
     ram_copy_SHA256=H(p['ram_copy_image']))
 if not args.size_only:
  summary.update(passed=True,profile=p['profile'],qualification=qualify(p),
    bindings={str(SOURCE):SOURCE_SHA,str(ASM.relative_to(ROOT)):ASM_SHA,
              str(Path(__file__).relative_to(ROOT)):H(Path(__file__).read_bytes())},
    images={name:dict(bytes=len(data),SHA256=H(data))for name,data in p['images'].items()},
    scope='Source CPU component only; placement, mapper, IRQ, current mixer and native qualification remain caller-owned.')
  (ROOT/'build/ice-music-1213/component.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps(summary))

if __name__=='__main__':main()
