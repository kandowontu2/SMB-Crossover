"""Source-authenticated Battletoads area/event music; isolated CPU fixture.

Admits source songs 1,3,4,10,11,13,18 only. These use native APU noise,
not the software-DAC percussion of title16 and level-complete20. SFX queues
remain zero. A15/C16 are logical fixtures, not a physical storage grant.
"""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from functools import lru_cache
import argparse,json,re,sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_dk_music_1213 as Common
import component_ice_music_1213 as Ice
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble

SOURCE=Path('C:/NES/Battletoads (USA).nes')
SOURCE_SHA='2cc2a9afae9b9e875f0fd2f36affb615d81ce4301dbf530336fc23add999e63d'
ARCHIVE=ROOT/'docs/qa/checkpoints/2026-10-30/battletoads-source-core-loader-v2/original-core-source-and-controls.zip'
MEMBER='build/battletoads-original-source-v1/reference/music/music.asm'
MUSIC_SHA='047891a6391c241a9fb57f1f01a64010ce8c2359d2956d312f59c71a2470a965'
SONGS={1:'Turbo Tunnel',3:"Ragnarok's Canyon",4:'Wookie Hole',10:'Continue',
       11:'Boss',13:'Surf City',18:'Intermission'}
BLOCKS=((0x9f03,0xa068),(0xa068,0xa15e),(0xa15e,0xa47e),(0xa9c8,0xaad0),
        (0xaad0,0xaec8),(0xb863,0xb8e3),(0xc123,0xc705))
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,GuestNativeDirty=0x72aa)
# Preserve the source's four-byte channel strides; do not pack individual
# indexed fields across holes. ZP scalar state is separately projected.
STATE=(0x32,0x33,0x34,0x37,0x38,0x39,0x3a,0x3b,0x42,0x45,0x46,0x4f)+tuple(range(0x301,0x3b1))
POINTERS=((0x37,0x38),)+tuple((a,a+1)for a in range(0x303,0x310,4))+tuple((a,a+1)for a in range(0x341,0x34e,4))+((0x3a4,0x3a8),(0x3ac,0x3b0))
LAYOUT=dict(BT_CORE=(0xa0c8,1848),BT_SCORE_A=(0xa800,2048),BT_SCORE_C=(0xc000,4096))
H=lambda b:sha256(b).hexdigest()

@lru_cache(None)
def original():
 raw=SOURCE.read_bytes();assert len(raw)==262160 and H(raw)==SOURCE_SHA
 return raw[16+3*32768:16+4*32768]

@lru_cache(None)
def score_source():
 with ZipFile(ARCHIVE)as archive:source=archive.read(MEMBER)
 assert H(source)==MUSIC_SHA
 at=0x8e9a;labels={};rows=[]
 for line in source.decode('utf-8-sig').splitlines():
  line=line.split(';')[0].strip();label=re.match(r'^([\w?]+):',line)
  if label:labels[label[1]]=at;line=line[label.end():].strip()
  if not line:continue
  row=re.fullmatch(r'\.(BYTE|WORD)\s+(.*)',line,re.I);assert row,line
  values=[x.strip()for x in row[2].split(',')];rows.append((at,row[1],values))
  at+=len(values)*(2 if row[1]=='WORD'else 1)
 data={}
 for pc,kind,values in rows:
  for value in values:
   value=labels[value]if value in labels else int(value[1:],16)if value.startswith('$')else int(value)
   for byte in value.to_bytes(2 if kind=='WORD'else 1,'little'):data[pc]=byte;pc+=1
 assert at==0xcce5
 assert bytes(data[a]for a in range(0x8e9a,at))==original()[0x8e9a-0x8000:at-0x8000]
 return labels,data

@lru_cache(None)
def score_graph(song):
 """Decode score control flow, including pointers written as literal BYTEs."""
 labels,data=score_source();used=set();words=set();commands=set()
 sizes={3:4,8:4,9:1,10:6,11:6,12:2,13:4,14:4,15:1,16:2,17:2,18:2,
        19:2,20:2,21:1,22:4,23:5,24:2,25:2,26:2,27:2,28:4,29:2,
        31:3,32:1,33:1,34:1}
 def word(pc):return data[pc]|data[pc+1]<<8
 for channel in range(1,5):
  pc=labels[f'track{song}_ch{channel}'];fixed=extra=False;loop=(0,0);slot1=slot2=0;seen=set()
  for step in range(200000):
   state=(pc,fixed,extra,loop,slot1,slot2)
   if state in seen:break
   seen.add(state);value=data[pc];used.add(pc)
   if value>=128:size=1+extra+(not fixed)
   else:
    commands.add(value);assert value not in (2,4)and value<=38,('Outside music-only score',song,hex(pc),value)
    if value==0:break
    if value==1:words.add(pc+1);used.update(range(pc,pc+3));pc=word(pc+1);continue
    if value==5:
     address,count=loop;assert address
     count=(count-1)&255;loop=(address,count);pc=word(address)if count else address+2;continue
    if value==6:fixed=bool(data[pc+1]);size=2
    elif value==7:fixed=False;size=1
    elif value==30:
     words.add(pc+2);used.update(range(pc,pc+4));loop=(pc+2,data[pc+1]);pc=word(pc+2);continue
    elif value in (35,36):
     words.add(pc+1);used.update(range(pc,pc+3))
     if value==35:slot1=pc+1
     else:slot2=pc+1
     pc=word(pc+1);continue
    elif value in (37,38):pc=(slot1 if value==37 else slot2)+2;continue
    else:size=sizes[value]
    if value==31:extra=bool(data[pc+1]&128)
    if value in (32,33):extra=False
    if value==33:fixed=False
    if value==34:extra=True
    assert not 24<=value<=29,('Software PCM outside admitted API',song,hex(pc))
   used.update(range(pc,pc+size));pc+=size
  else:raise AssertionError(('Score graph bound',song,channel))
 return frozenset(used),frozenset(words),frozenset(commands)

class SourceBus(Ice.Bus):
 def __init__(self):
  super().__init__(prg=bytes(16384));list.__setitem__(self,slice(0x8000,0x10000),original())

def cue_source(memory,cpu,song):
 memory[0x32]=song
 return Ice.call(cpu,0x880e)

@lru_cache(None)
def profile():
 heads=set();ram=set();durations={}
 for song in SONGS:
  memory=SourceBus();cpu=NesMPU(memory=memory);cue_source(memory,cpu,song)
  required=score_graph(song)[0];finish=None
  for frame in range(24000):
   Ice.call(cpu,0x8865)
   if finish is None and required<=memory.reads:finish=frame+257
   if finish is not None and frame>=finish:break
  else:raise AssertionError(('Score coverage bound',song,len(required-memory.reads),sorted(required-memory.reads)[:12]))
  durations[song]=frame+1;heads|=memory.heads
  ram|={a for a in memory.reads|memory.touched if a<0x2000 and not 0x100<=a<0x200}
 for left in SONGS:
  for right in SONGS:
   memory=SourceBus();cpu=NesMPU(memory=memory);cue_source(memory,cpu,left)
   for frame in range(37):Ice.call(cpu,0x8865)
   cue_source(memory,cpu,right)
   for frame in range(257):Ice.call(cpu,0x8865)
   heads|=memory.heads
   ram|={a for a in memory.reads|memory.touched if a<0x2000 and not 0x100<=a<0x200}
 assert ram<=set(STATE),('Unprojected source state',ram-set(STATE))
 return tuple(sorted(heads)),durations,tuple(sorted(ram))

def component(layout=None,fields=None):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}))
 prg=original();heads,durations,ram=profile();projection={at:fields['RgAudioRam']+i for i,at in enumerate(STATE)}
 data={at:f'BtData{at:04X}'for a,z in BLOCKS for at in range(a,z)}
 data.update({at:f'BtData{at:04X}'for at in range(0x8e20,0x8f20)})
 data.update({at:f'BtData{at:04X}'for at in range(0x959e,0x965b)})
 data.update({at:f'BtData{at:04X}'for at in range(0x8b7b,0x8bc9)})
 code={}
 for pc in heads:
  name,mode=MPU.disassemble[prg[pc-0x8000]];assert name not in ('???','BRK');size=Common.SIZE[mode]
  value=prg[pc+1-0x8000]if size==2 else int.from_bytes(prg[pc+1-0x8000:pc+3-0x8000],'little')if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,value=value,size=size)
 def target(at):
  if at in code:return f'BtP{at:04X}'
  if at in data:return data[at]
  return 'BtForbidden'
 private_bytes=len(STATE)+2;dispatch_pointer=fields['RgAudioRam']+len(STATE)
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),f'BtDispatchPointer=${dispatch_pointer:04x}',
        '.segment "BT_CORE"']
 for pc,row in code.items():
  name,mode,value,size=(row[k]for k in ('name','mode','value','size'));lines.append(f'BtP{pc:04X}:')
  if name in Common.BRANCH or name in ('JSR','JMP')and mode=='abs':line=f'{name.lower()} {target(value)}'
  elif mode in ('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':assert value==0x37;line=f'{name.lower()} ($03),y'
  elif value<0x2000:
   assert value in projection,('Unprojected operand',hex(pc),hex(value),mode)
   suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
   operand=f'${projection[value]:04x}'
   line=f'{name.lower()} '+('(BtDispatchPointer)'if mode=='ind'and value==0x3a else f'({operand})'if mode=='ind'else operand+suffix)
   if name=='STA'and value in (0x37,0x38):line+=f'\n sta ${3+value-0x37:02x}'
  elif 0x4000<=value<=0x4017:
   assert name=='STA'and mode=='abx'and 0x4000<=value<=0x4003,('Unsupported audio side effect',hex(pc),hex(value))
   index=value-0x4000;line=f'sta GuestNativeApu+{index},x\n php\n inc GuestNativeDirty+{index},x\n plp'
  else:
   assert mode in ('abs','abx','aby');suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   assert target(value)!='BtForbidden',('Unclassified data',hex(pc),hex(value))
   line=f'{name.lower()} {target(value)}{suffix}'
  if pc==0x8b6c:
   # Keep source scratch3A/3B source-exact even after they become ordinary
   # volume/period scratch again. Execute through a separate relocated vector.
   lines += [' lda BtDispatchReloc,x',' sta BtDispatchPointer',
             ' lda BtDispatchReloc+1,x',' sta BtDispatchPointer+1']
  lines.append(' '+line)
  if name not in ('RTS','JMP')and pc+size not in code:lines.append(' jmp BtForbidden')
 lines+=['BtForbidden:',' brk','BtMusicInit:',' php',' pha',' txa',' pha',' ldx #0',
         ' lda #0','BtClear:',' sta RgAudioRam,x',' inx',f' cpx #{private_bytes}',
         ' bne BtClear',' pla',' tax',' pla',' plp',' rts']
 for entry,call in (('Cue','880E'),('Tick','8865')):
  lines += ['BtMusic'+entry+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
            ' lda $04',' sta RgAudioCpuZp+1',f' lda ${projection[0x37]:04x}',' sta $03',
            f' lda ${projection[0x38]:04x}',' sta $04']
  if entry=='Cue':
   # Saved public A is the third stack byte below current SP (Y,X,A,P).
   lines+=[' tsx',' lda $0103,x',f' sta ${projection[0x32]:04x}']
  lines += [f' jsr BtP{call}',' lda RgAudioCpuZp',' sta $03',' lda RgAudioCpuZp+1',' sta $04',
            ' pla',' tay',' pla',' tax',' pla',' plp',' rts']
 # The table drives JMP(private projected pointer). Only exercised music
 # handlers are linked; all detached SFX and PCM targets trap explicitly.
 for segment,spans in (('BT_SCORE_C',((0x8b7b,0x8bc9),(0x8e20,0x8f20),(0x959e,0x965b),*[(a,z)for a,z in BLOCKS if a!=0xc123])),
                       ('BT_SCORE_A',((0xc123,0xc705),))):
  lines.append(f'.segment "{segment}"')
  pointer_words=set(range(0x95b3,0x965b,2))
  pointer_words|=set().union(*(score_graph(song)[1]for song in SONGS))
  for a,z in spans:
   for at in range(a,z):
    value=prg[at-0x8000];pointer=at if at in pointer_words else at-1 if at-1 in pointer_words else None
    if pointer is not None:
     old=int.from_bytes(prg[pointer-0x8000:pointer+2-0x8000],'little')
     value=('>'if at==pointer+1 else'<')+target(old)
    lines.extend((data[at]+':',f' .byte {value}'))
  if segment=='BT_SCORE_C':
   lines.append('BtDispatchReloc:')
   for at in range(0x8b7b,0x8bc9,2):
    old=int.from_bytes(prg[at-0x8000:at+2-0x8000],'little');lines.append(' .word '+target(old))
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f" {opposite[q['op']].lower()} BtSkip{serial}\n jmp {q['operand']}\nBtSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 for name in ('Init','Cue','Tick'):program['symbols']['DkMusic'+name]=program['symbols']['BtMusic'+name]
 return dict(program,layout=layout,fields=fields,projection=projection,private_bytes=private_bytes,dac_address=None,
             data_mapping={at:program['symbols'][label]for at,label in data.items()},
             code_mapping={at:program['symbols'][f'BtP{at:04X}']for at in code},
             active_bytes=tuple(projection[at]for at in range(0x301,0x30e,4)),source_songs=dict(SONGS),
             source_code=code,source=source,profile_durations=durations,observed_source_ram=ram)

def placement_chunks(p=None):
 """Return assembled bytes for the A15/C16 fixture; performs no ROM write."""
 p=component()if p is None else p
 return [dict(bank=15 if p['layout'][name][0]<0xc000 else 16,
              cpu=p['layout'][name][0],data=bytes(blob),section=name)
         for name,blob in p['images'].items()]

def qualify(p):
 ticks=0;writes=set();rows=[];pointer_bytes={a for pair in POINTERS for a in pair}
 mapping=dict(p['data_mapping'],**{})|p['code_mapping']
 def pair():
  memory=SourceBus();cpu=NesMPU(memory=memory);port=Common.PortBus(p);pc=NesMPU(memory=port)
  Common.port_call(pc,'DkMusicInit');return memory,cpu,port,pc
 def state(memory,port):
  for at in STATE:
   if at not in pointer_bytes:assert memory[at]==port[p['projection'][at]],('State',ticks,hex(at),memory[at],port[p['projection'][at]])
  for low,high in POINTERS:
   old=memory[low]|memory[high]<<8;new=port[p['projection'][low]]|port[p['projection'][high]]<<8
   assert mapping.get(old,0)==new,('Pointer',ticks,hex(low),hex(old),hex(new),mapping.get(old))
 def cue(memory,cpu,port,pc,song):
  _,expected=cue_source(memory,cpu,song);_,actual=Common.port_call(pc,'DkMusicCue',a=song)
  assert actual==expected;state(memory,port)
 def step(memory,cpu,port,pc):
  nonlocal ticks
  _,expected=Ice.call(cpu,0x8865)
  list.__setitem__(port,3,(ticks*19)&255);list.__setitem__(port,4,(ticks*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7]
  cycles,actual=Common.port_call(pc,'DkMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,pflags=flags)
  assert actual==expected,('Original ordered audio',ticks,expected,actual)
  assert all(0x4000<=a<0x4010 for a,v in expected),('PCM/status side effect',expected)
  state(memory,port);writes.update(port.touched);ticks+=1;return cycles,actual
 for flags in (0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef):
  port=Common.PortBus(p);cpu=NesMPU(memory=port);f=p['fields']
  begin=f['RgAudioRam'];list.__setitem__(port,slice(begin,begin+p['private_bytes']),[0xa5]*p['private_bytes'])
  list.__setitem__(port,slice(3,5),[0x96,0x69])
  for key in ('GuestNativeApu','GuestNativeDirty'):list.__setitem__(port,slice(f[key],f[key]+16),[0x5a]*16)
  _,events=Common.port_call(cpu,'DkMusicInit',a=0x87,x=0xe3,y=0x4b,pflags=flags)
  assert not events and not any(port[begin:begin+p['private_bytes']]),'Dirty-RAM Init'
  for key in ('GuestNativeApu','GuestNativeDirty'):assert port[f[key]:f[key]+16]==[0x5a]*16,'Init changed host buffers'
 for song in SONGS:
  memory,cpu,port,pc=pair();cue(memory,cpu,port,pc,song);digest=sha256();stores=peak=0;stopped=None
  for frame in range(p['profile_durations'][song]):
   cycles,events=step(memory,cpu,port,pc);peak=max(peak,cycles);stores+=len(events)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   if stopped is None and not any(memory[a]for a in range(0x301,0x30e,4)):stopped=frame+1
  assert score_graph(song)[0]<=memory.reads
  assert (stopped is not None)==(song==18),('Native termination classification',song,stopped)
  rows.append(dict(song=song,name=SONGS[song],ticks=frame+1,whole_score_bytes_read=len(score_graph(song)[0]),
                   ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),peak_component_cycles=peak,
                   native_stopped_at_tick=stopped))
 for left in SONGS:
  for right in SONGS:
   memory,cpu,port,pc=pair();cue(memory,cpu,port,pc,left)
   for frame in range(37):step(memory,cpu,port,pc)
   cue(memory,cpu,port,pc,right)
   for frame in range(513):step(memory,cpu,port,pc)
 return dict(passed=True,paired_ticks=ticks,music=rows,all49_mid_song_transitions=True,
   dirty_private_RAM_Init_all_bytes_zero_and_host_buffers_untouched=True,
   complete_selected_score_byte_coverage=True,source_state_and_ordered_APU_intents_exact=True,
   physical_public_AXYP_SP_and_foreground_pointer_restored=True,
   no_DPCM_DAC_or_voice_output_in_admitted_music=True,write_extent=Common.write_extent(p,writes))

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--size-only',action='store_true');args=parser.parse_args()
 p=component();q=dict(source_ROM_SHA256=SOURCE_SHA,source_score_SHA256=MUSIC_SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),
  layout={name:dict(start=p['layout'][name][0],bytes=len(data),limit=p['layout'][name][0]+p['layout'][name][1],SHA256=H(data))for name,data in p['images'].items()},
  total_bytes=sum(map(len,p['images'].values())),private_state_bytes=p['private_bytes'],observed_source_ram_bytes=len(p['observed_source_ram']),
  exports={name:p['symbols'][name]for name in ('BtMusicInit','BtMusicCue','BtMusicTick')},fields=p['fields'],
  active_bytes=p['active_bytes'],logical_physical_fixture=dict(A=15,C=16,host_reserved=[0xa000,0xa0c8]),
  source_songs=SONGS,area_playlist=dict(ground=3,water=13,underground=4,castle=11,bonus=1),
  event_choices=dict(intro=18,death=10,game_over=10,win=18,win_castle=18,star=11,hurry=1),
  event_scope='Continue/Intermission are authentic donor tracks assigned to host events; not original death/victory semantics.',
  scope='Initialized private music API only. Source SFX queues remain zero. No physical bank grant, mapper, host, IRQ, native or delivery qualification.')
 if not args.size_only:
  q.update(passed=True,qualification=qualify(p),
   helper_bindings={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())for m in (Common,Ice)})
  out=ROOT/'build/toad-music-1213';out.mkdir(parents=True,exist_ok=True)
  (out/'component.json').write_text(json.dumps(q,indent=2)+'\n')
  (out/'component.s').write_text(p['source'])
 print(json.dumps(q),flush=True)

if __name__=='__main__':main()
