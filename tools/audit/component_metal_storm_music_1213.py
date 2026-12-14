"""Original Metal Storm music-only component in the C16-upper fixture."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json,sys
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_dk_music_1213 as Common
import component_ice_music_1213 as Ice
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
SOURCE=Path('C:/NES/Metal Storm (USA).nes')
SHA='22e7576958e842c564153bf799293cedf90c6a0aaee302b73ec8af88a7481d87'
SONGS=(48,49,50,51,53,55,56,57,60)
STATE=tuple(range(0xe8,0x100))+tuple(range(0x780,0x800))
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,
            GuestNativeDirty=0x72aa,GuestNativeStatusSTA=0xeceb)
LAYOUT=dict(MS_IMAGE=(0xd000,3900))
OUT=ROOT/'build/metal-music-1213/component.json'
H=lambda b:sha256(b).hexdigest()

@lru_cache(None)
def original():
 raw=SOURCE.read_bytes();assert len(raw)==393232 and H(raw)==SHA
 return raw[16+3*8192:16+4*8192]

def byte(at):return original()[at-0xa000]
def word(at):return byte(at)|byte(at+1)<<8

@lru_cache(None)
def score_graph(song):
 assert 48<=song<=61
 required=set();words=set();commands=set();dac=[]
 for table in (0xa3c2,0xa43e,0xa4ba,0xa536):
  pc=word(table+song*2);ret=None;seen=set()
  for serial in range(100000):
   if (pc,ret)in seen:break
   seen.add((pc,ret));value=byte(pc);required.add(pc)
   if value>=0x90 or value<0x80:pc+=1;continue
   commands.add(value);assert value<0x8e,('Invalid score command',song,hex(pc),hex(value))
   if value in (0x85,0x8b):
    words.add(pc+1);required.update((pc+1,pc+2))
    if value==0x85:ret=pc+2
    pc=word(pc+1);continue
   if value==0x86:
    if ret is None:required.add(pc+1);break
    pc=ret+1;ret=None;continue
   if value==0x87:break
   if value==0x89:pc+=1;continue
   size=3 if value==0x8d and byte(pc+1)else 2
   if value==0x88:dac.append((pc,byte(pc+1)))
   required.update(range(pc,pc+size));pc+=size
  else:raise AssertionError(('Score graph bound',song))
 return frozenset(required),frozenset(words),frozenset(commands),tuple(dac)

class SourceBus(Ice.Bus):
 def __init__(self):
  super().__init__(prg=bytes(16384));list.__setitem__(self,slice(0xa000,0xc000),original())

class ComparedSourceBus(SourceBus):
 """Tag only actual script-pointer byte writes, without altering execution.

 F0/F1 are subsequently reused as scalar scratch, including independent
 overwrites of F0. Last-writer provenance keeps each surviving pointer byte
 canonical instead of assuming the pair is always a complete pointer.
 """
 def __init__(self):
  super().__init__();self.pointer_byte_origin={};self.executing=None
 def __setitem__(self,at,value):
  if at in (0xf0,0xf1):
   origin=None
   if self.executing in (0xa2d5,0xa33b,0xa2da,0xa340):
    cursor=list.__getitem__(self,0xf4)|list.__getitem__(self,0xf5)<<8
    high=self.executing in (0xa2da,0xa340)
    operand=cursor-int(high);origin=(word(operand),int(high))
   self.pointer_byte_origin[at]=origin
  return super().__setitem__(at,value)

class ComparedCPU(NesMPU):
 def step(self):
  self.memory.executing=self.pc
  return super().step()

@lru_cache(None)
def profile():
 heads=set();ram=set();durations={};reads=set();dac=set()
 for song in SONGS:
  memory=SourceBus();cpu=NesMPU(memory=memory);Ice.call(cpu,0xa361);memory[0x7f3]=song
  required=score_graph(song)[0];finish=None
  for frame in range(16000):
   _,events=Ice.call(cpu,0xa000)
   dac.update(v for a,v in events if a==0x4011)
   if finish is None and required<=memory.reads:finish=frame+257
   if finish is not None and frame>=finish:break
  else:raise AssertionError(('Score coverage bound',song,len(required-memory.reads),sorted(required-memory.reads)[:12]))
  durations[song]=frame+1;heads|=memory.heads;reads|=memory.reads
  ram|={a for a in memory.reads|memory.touched if a<0x2000 and not 0x100<=a<0x200}
 for left in SONGS:
  for right in SONGS:
   memory=SourceBus();cpu=NesMPU(memory=memory);Ice.call(cpu,0xa361);memory[0x7f3]=left
   for frame in range(37):Ice.call(cpu,0xa000)
   memory[0x7f3]=right
   for frame in range(257):Ice.call(cpu,0xa000)
   heads|=memory.heads;reads|=memory.reads
   ram|={a for a in memory.reads|memory.touched if a<0x2000 and not 0x100<=a<0x200}
 assert ram<=set(STATE),('Unprojected state',ram-set(STATE))
 return tuple(sorted(heads)),durations,tuple(sorted(ram)),tuple(sorted(reads)),tuple(sorted(dac))

def component(layout=None,fields=None):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}))
 heads,durations,ram,reads,dac=profile();assert not dac,'Admitted music uses DAC'
 projection={a:fields['RgAudioRam']+i for i,a in enumerate(STATE)}
 private_bytes=len(STATE)+2;dispatch=fields['RgAudioRam']+len(STATE)
 script=set().union(*(score_graph(s)[0]for s in SONGS))
 pointer_words=set().union(*(score_graph(s)[1]for s in SONGS))
 # Rest/transpose combinations intentionally read beyond the nominal24
 # periods into the original header bytes. Preserve the full byte-Y view
 # numerically; those incidental pointer-shaped values are not relocated.
 metadata=set(range(0xa06a,0xa082))|set(range(0xa24b,0xa267))|set(range(0xa392,0xa492))
 data={at:f'MsData{at:04X}'for at in script|metadata};code={}
 for pc in heads:
  name,mode=MPU.disassemble[byte(pc)];assert name not in ('BRK','???');size=Common.SIZE[mode]
  value=byte(pc+1)if size==2 else word(pc+1)if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,value=value,size=size)
 def target(at):
  if at in code:return f'MsP{at:04X}'
  if at in data:return data[at]
  return 'MsForbidden'
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),f'MsDispatchPointer=${dispatch:04x}',
        '.segment "MS_IMAGE"']
 for pc,row in code.items():
  name,mode,value,size=(row[k]for k in ('name','mode','value','size'));lines.append(f'MsP{pc:04X}:')
  if name in Common.BRANCH or name in ('JSR','JMP')and mode=='abs':line=f'{name.lower()} {target(value)}'
  elif mode in ('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':assert value==0xf4;line=f'{name.lower()} ($03),y'
  elif value<0x2000:
   assert value in projection,('Unprojected source operand',hex(pc),hex(value))
   suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
   operand=f'${projection[value]:04x}'
   line=f'{name.lower()} '+('(MsDispatchPointer)'if mode=='ind'and value==0xf0 else operand+suffix)
   if value in(0xf4,0xf5):
    if name=='STA':line+=f'\n sta ${3+value-0xf4:02x}'
    elif name=='INC':line+=f'\n php\n pha\n lda ${projection[value]:04x}\n sta ${3+value-0xf4:02x}\n pla\n plp'
  elif 0x4000<=value<=0x4017:
   assert name=='STA'
   if value in (0x4010,0x4017):assert mode=='abs';line='nop'
   elif value==0x4015:assert mode=='abs';line='jsr GuestNativeStatusSTA'
   else:
    assert 0x4000<=value<=0x4003 and mode=='abx',('Unsupported DAC/APU',hex(pc),hex(value),mode)
    offset=value-0x4000
    line=f'sta GuestNativeApu+{offset},x\n php\n inc GuestNativeDirty+{offset},x\n plp'
  elif value in(0xa3c2,0xa43e,0xa4ba,0xa536):
   assert name=='LDA'and mode=='aby';line=f'lda MsHeader{(value-0xa3c2)//124},y'
  elif value in(0xa3c3,0xa43f,0xa4bb,0xa537):
   assert name=='LDA'and mode=='aby';line=f'lda MsHeader{(value-0xa3c3)//124}+1,y'
  else:
   assert mode in ('abs','abx','aby')and target(value)!='MsForbidden',('Unclassified ROM operand',hex(pc),hex(value),mode)
   suffix=',x'if mode=='abx'else',y'if mode=='aby'else'';line=f'{name.lower()} {target(value)}{suffix}'
  if pc==0xa123:lines+=[' sec',' sbc #48']
  if pc==0xa18c:
   lines+=[' lda MsDispatchReloc,y',' sta MsDispatchPointer',
           ' lda MsDispatchReloc+1,y',' sta MsDispatchPointer+1']
  lines.append(' '+line)
  if name not in ('RTS','JMP')and pc+size not in code:lines.append(' jmp MsForbidden')
 lines+=['MsForbidden:',' brk','MsMusicCue:',f' sta ${projection[0x7f3]:04x}',' rts']
 def public(name,body):
  lines.extend((name+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
   ' lda $04',' sta RgAudioCpuZp+1',f' lda ${projection[0xf4]:04x}',' sta $03',
   f' lda ${projection[0xf5]:04x}',' sta $04',*body,' lda RgAudioCpuZp',' sta $03',
   ' lda RgAudioCpuZp+1',' sta $04',' pla',' tay',' pla',' tax',' pla',' plp',' rts'))
 public('MsMusicInit',[' ldx #0',' lda #0','MsClear:',' sta RgAudioRam,x',' inx',
                      f' cpx #{private_bytes}',' bne MsClear',' jsr MsPA361'])
 public('MsMusicTick',[' jsr MsPA000'])
 for table in range(4):
  lines.append(f'MsHeader{table}:')
  for song in range(48,62):
   original_pointer=word(0xa3c2+124*table+2*song)
   lines.append(' .word '+(target(original_pointer)if song in SONGS else'MsForbidden'))
 lines+=['MsDispatchReloc:']
 for at in range(0xa24b,0xa267,2):lines.append(' .word '+target(word(at)))
 # Packed sparse source runs preserve every sequential read. All absolute
 # script call/jump words are decoded by score_graph and rewritten here.
 for at,label in sorted(data.items()):
  value=byte(at);pointer=at if at in pointer_words else at-1 if at-1 in pointer_words else None
  if pointer is not None:value=('>'if at==pointer+1 else'<')+target(word(pointer))
  lines.extend((label+':',f' .byte {value}'))
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f" {opposite[q['op']].lower()} MsSkip{serial}\n jmp {q['operand']}\nMsSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 return dict(program,source=source,layout=layout,fields=fields,projection=projection,private_bytes=private_bytes,
             dac_address=None,data_mapping={at:program['symbols'][label]for at,label in data.items()},
             source_code=code,profile_durations=durations,observed_source_ram=ram,
             status_callback=fields['GuestNativeStatusSTA'],active_byte=projection[0x7f3])

def port_call(cpu,entry,a=0,x=0,y=0,flags=0x24):
 memory=cpu.memory;p=memory.p;cpu.a,cpu.x,cpu.y,cpu.p=a,x,y,flags;cpu.sp=0xfd
 cpu.stPushWord(0x7eff);cpu.pc=p['symbols'][entry];before=cpu.processorCycles;memory.events=[]
 borrowed=bytes(memory[3:5])
 for serial in range(12000):
  if cpu.pc==0x7f00:break
  if cpu.pc==p['status_callback']:
   memory.events.append((0x4015,cpu.a));cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  assert memory[cpu.pc]!=0,('Forbidden port branch',entry,hex(cpu.pc));cpu.step()
 else:raise AssertionError(('Port call bound',entry,hex(cpu.pc)))
 assert cpu.sp==0xfd and(cpu.a,cpu.x,cpu.y)==(a,x,y)and not((cpu.p^flags)&0xcf),('Public registers',entry)
 assert bytes(memory[3:5])==borrowed,'Foreground pointer'
 return cpu.processorCycles-before,list(memory.events)

def placement_chunks(p=None):
 p=component()if p is None else p
 return [dict(bank=16,cpu=p['layout'][name][0],data=bytes(blob),section=name)
         for name,blob in p['images'].items()]

def qualify(p):
 ticks=0;writes=set();rows=[]
 pointers=((0xf4,0xf5),)+tuple((a,a+1)for a in range(0x7a0,0x7bd,4))+tuple((a,a+1)for a in range(0x7e1,0x7fe,4))
 pointer_bytes={a for pair in pointers for a in pair}
 def pair():
  source=ComparedSourceBus();cpu=ComparedCPU(memory=source);port=Common.PortBus(p);pc=NesMPU(memory=port)
  _,expected=Ice.call(cpu,0xa361);_,actual=port_call(pc,'MsMusicInit')
  assert actual==[(a,v)for a,v in expected if a not in(0x4010,0x4017)]
  return source,cpu,port,pc
 def state(source,port):
  for at in STATE:
   if at not in pointer_bytes:
    expected=source[at];origin=source.pointer_byte_origin.get(at)
    if origin is not None:
     old,high=origin;assert old in p['data_mapping'],('Script pointer origin',hex(old))
     expected=(p['data_mapping'][old]>>(8*high))&255
    assert expected==port[p['projection'][at]],('Source state',ticks,hex(at),source[at],expected,port[p['projection'][at]],origin)
  for low,high in pointers:
   old=source[low]|source[high]<<8;new=port[p['projection'][low]]|port[p['projection'][high]]<<8
   assert p['data_mapping'].get(old,0)==new,('Source pointer',ticks,hex(low),hex(old),hex(new),p['data_mapping'].get(old))
 def cue(source,cpu,port,pc,song):
  source[0x7f3]=song;port_call(pc,'MsMusicCue',a=song)
 def step(source,cpu,port,pc):
  nonlocal ticks
  _,expected=Ice.call(cpu,0xa000)
  list.__setitem__(port,3,(ticks*19)&255);list.__setitem__(port,4,(ticks*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7]
  cycles,actual=port_call(pc,'MsMusicTick',a=ticks&255,x=(ticks*17)&255,y=(ticks*31)&255,flags=flags)
  assert actual==expected,('Ordered original APU',ticks,expected,actual)
  assert all(0x4000<=a<0x4010 for a,v in expected),('Unexpected PCM/status',expected)
  state(source,port);writes.update(port.touched);ticks+=1;return cycles,actual
 for flags in(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef):
  port=Common.PortBus(p);cpu=NesMPU(memory=port);f=p['fields'];start=f['RgAudioRam']
  list.__setitem__(port,slice(start,start+p['private_bytes']),[0xa5]*p['private_bytes'])
  list.__setitem__(port,slice(3,5),[0x96,0x69])
  for key in('GuestNativeApu','GuestNativeDirty'):list.__setitem__(port,slice(f[key],f[key]+16),[0x5a]*16)
  _,events=port_call(cpu,'MsMusicInit',a=0x87,x=0xe3,y=0x4b,flags=flags)
  assert events==[(0x4015,15)]and not any(port[start:start+p['private_bytes']]),'Dirty-RAM initialization'
  for key in('GuestNativeApu','GuestNativeDirty'):assert port[f[key]:f[key]+16]==[0x5a]*16,'Init changed host images'
 for song in SONGS:
  source,cpu,port,pc=pair();cue(source,cpu,port,pc,song);digest=sha256();stores=peak=0;stopped=None
  for frame in range(p['profile_durations'][song]):
   cycles,events=step(source,cpu,port,pc);stores+=len(events);peak=max(peak,cycles)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   if stopped is None and source[0x7f3]==0:stopped=frame+1
  assert score_graph(song)[0]<=source.reads
  rows.append(dict(song=song,ticks=frame+1,whole_score_bytes_read=len(score_graph(song)[0]),
   ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),peak_component_cycles=peak,native_stopped_at_tick=stopped))
 for left in SONGS:
  for right in SONGS:
   source,cpu,port,pc=pair();cue(source,cpu,port,pc,left)
   for frame in range(37):step(source,cpu,port,pc)
   cue(source,cpu,port,pc,right)
   for frame in range(513):step(source,cpu,port,pc)
 return dict(passed=True,paired_ticks=ticks,music=rows,tested_transition_pairs=len(SONGS)**2,
  complete_reachable_score_byte_coverage=True,projected_source_state_and_ordered_APU_intents_exact=True,
  mixed_F0_F1_scratch_uses_last_source_writer_typed_pointer_projection=True,
  dirty_private_RAM_Init_zero_and_host_buffers_untouched=True,
  public_AXYP_SP_and_foreground_pointer_preserved=True,source_SFX_queues_remain_zero=True,
  no_DPCM_DAC_or_voice_output_in_admitted_music=True,write_extent=Common.write_extent(p,writes))

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--size-only',action='store_true');args=parser.parse_args()
 p=component();heads,durations,ram,reads,dac=profile()
 q=dict(source_ROM_SHA256=SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),
        selected=SONGS,source_code_bytes=sum(Common.SIZE[MPU.disassemble[byte(pc)][1]]for pc in heads),
        selected_score_bytes=len(set().union(*(score_graph(s)[0]for s in SONGS))),
        observed_RAM_bytes=len(ram),durations=durations,DAC_values=dac,
        all_music=[dict(song=s,score_bytes=len(score_graph(s)[0]),DAC=score_graph(s)[3])for s in range(48,62)],
        layout={name:dict(start=p['layout'][name][0],bytes=len(blob),end=p['layout'][name][0]+len(blob),SHA256=H(blob))for name,blob in p['images'].items()},
        total_bytes=sum(map(len,p['images'].values())),private_state_bytes=p['private_bytes'],fields=FIELDS,
        exports={name:p['symbols'][name]for name in('MsMusicInit','MsMusicCue','MsMusicTick')},active_byte=p['active_byte'],
        five_area_playlist=[48,49,50,51,53],
        original_initialization_host_owned=dict(frame_counter_4017=0xc0,DMC_control_4010=0),
        scope='Initialized07F3 music-only; source07E3/07E7 SFX requests remainzero. Original4017/4010 initialization host-owned. C16 upper fixture only; no physical grant, mapper, host, IRQ or native qualification.')
 if not args.size_only:
  q.update(passed=True,qualification=qualify(p))
  alternate=component(fields=dict(RgAudioRam=0x6200,RgAudioCpuZp=0x6300,GuestNativeApu=0x6400,
                                  GuestNativeDirty=0x6420,GuestNativeStatusSTA=0xff00))
  remapped=qualify(alternate)
  q['alternate_binding_qualification']=dict(passed=True,fields=alternate['fields'],
    paired_ticks=remapped['paired_ticks'],tested_transition_pairs=remapped['tested_transition_pairs'],
    source_state_and_ordered_APU_intents_exact=True)
  q['helper_bindings']={str(Path(m.__file__).relative_to(ROOT)):H(Path(m.__file__).read_bytes())for m in(Common,Ice)}
  OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(q),flush=True)

if __name__=='__main__':main()
