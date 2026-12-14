"""Real projected DK FD-mask source component. No ROM writer or host lease.

Only Init/Cue/Tick are admitted: no external writes of private source fields.
The initialized FD-only contract excludes original FC/FE/FF gameplay effects.
Their unreachable branches trap, rather than executing detached source code.
"""
from pathlib import Path
from hashlib import sha256
import json, sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/audit'),str(ROOT/'tools/reference')]
import check_original_dk_audio_1212 as Oracle
import check_dk_audio_port_1212 as Previous
import component_dk_audio_1212 as Old
from verify_native_relocation import NesMPU
from py65.devices.mpu6502 import MPU
from sonic_sms_compact_cold_worker_1110 import assemble

H=lambda data:sha256(data).hexdigest()
SIZE=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
BRANCH={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}
STATE=Old.SOURCE_RAM_STATE
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,GuestNativeDirty=0x72aa)
LAYOUT=dict(DK_CORE=(0xaec0,1600),DK_DATA1=(0xb575,283),DK_DATA2=(0xb6d6,152))

def original():
 raw=Oracle.ROM_PATH.read_bytes();assert H(raw)==Oracle.ROM_SHA256
 return raw[16:16+0x4000]

def source_byte(prg,at):return prg[(at-0x8000)&0x3fff]

def original_call(cpu,pc=0xfa48):
 cpu.a,cpu.x,cpu.y,cpu.p=0x1e,2,0,0x24
 cpu.sp=0xfd;cpu.stPushWord(0x7eff);cpu.pc=pc
 before=cpu.processorCycles;heads=set();cpu.memory.apu=[]
 for _ in range(8000):
  if cpu.pc==0x7f00:break
  heads.add(cpu.pc);cpu.step()
 else:raise AssertionError(('Original bound',hex(cpu.pc)))
 assert cpu.sp==0xfd
 return heads,cpu.processorCycles-before,list(cpu.memory.apu)

def seed(prg):
 bus=Oracle.SourceBus(prg);cpu=Previous.boot(bus)
 return bytes(list.__getitem__(bus,a&0x7ff)for a in STATE)

def source_heads(prg):
 initial=seed(prg);heads=set()
 for mask in (0,*Oracle.MASKS):
  bus=Oracle.SourceBus(prg)
  for a,v in zip(STATE,initial):list.__setitem__(bus,a&0x7ff,v)
  cpu=NesMPU(memory=bus);bus[0xfd]=mask
  for frame in range(2500):
   h,_,_=original_call(cpu);heads|=h
   if not bus[0x102] and frame>=63:break
  else:raise AssertionError(('Original duration',mask))
 return sorted(heads),initial

def component(layout=None,fields=None,*,spec=None):
 layout=dict(LAYOUT if layout is None else layout);fields=dict(FIELDS,**(fields or {}))
 spec=dict(spec or {});prg=spec.get('original',original)()
 heads,initial=spec.get('source_heads',source_heads)(prg);occupied=set(heads)
 state=spec.get('state',STATE)
 projected={a:fields['RgAudioRam']+i for i,a in enumerate(state)}
 # Pitch and duration lookup rows stay source-exact; place them in the core.
 tables={at:f'DkData{at:04X}' for at in range(*spec.get('tables',(0xfb00,0xfb62)))}
 mapping={at:f'DkInline{at:04X}'for at in range(*spec.get('data',(0xfe59,0xffcd)))}
 declarations='\n'.join(f'{k}=${v:04x}'for k,v in fields.items())+'\n'
 lines=[declarations,'.segment "DK_CORE"']
 def target(at):
  if at in mapping:return mapping[at]
  if at in tables:return tables[at]
  if at in occupied:return f'DkP{at:04X}'
  return 'DkForbidden'
 writes=[]
 for pc in heads:
  if pc==spec.get('split_pc'):
   lines.append(f' jmp DkP{pc:04X}')
   lines.append('.segment "DK_HELPERS"')
  op=source_byte(prg,pc);name,mode=MPU.disassemble[op];n=SIZE[mode]
  value=source_byte(prg,pc+1)if n==2 else source_byte(prg,pc+1)|source_byte(prg,pc+2)<<8 if n==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  lines.append(f'DkP{pc:04X}:')
  if name in BRANCH:line=f'{name.lower()} {target(value)}'
  elif name in ('JMP','JSR'):
   assert mode=='abs';line=f'{name.lower()} {target(value)}'
  elif mode in ('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':
   assert name=='LDA' and value==0xf7
   line='lda ($03),y'
  elif value<0x2000:
   assert value in projected,('Missing state',hex(pc),hex(value),name,mode)
   suffix=',x'if mode in ('zpx','abx')else',y'if mode in ('zpy','aby')else''
   line=f'{name.lower()} ${projected[value]:04x}{suffix}'
   if name=='STA'and value in (0xf7,0xf8):line+=f'\n sta ${3+value-0xf7:02x}'
  elif 0x4000<=value<=0x4017:
   assert name in ('STA','STX','STY')
   if value==0x4017:
    assert pc==spec.get('frame_pc',0xfa4a);line='nop' # Host owns the APU frame sequencer.
   elif value==0x4011:
    assert 'dac_address'in spec and name=='STA'and mode=='abs',('Unleased DAC intent',hex(pc))
    line=f"sta ${spec['dac_address']:04x}" # Private logical DAC; never a mixer-buffer offset.
   else:
    index=value-0x4000;suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
    assert 0<=index<16,('APU ABI extent',hex(pc),hex(value))
    line=f'{name.lower()} GuestNativeApu+{index}{suffix}\n php\n inc GuestNativeDirty+{index}{suffix}\n plp'
    writes.append((pc,name,value,mode))
  else:
   assert mode in ('abs','abx','aby'),(hex(pc),name,mode,hex(value))
   suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   line=f'{name.lower()} {target(value)}{suffix}'
  lines.append(' '+line)
  if name not in ('RTS','JMP')and pc+n not in occupied:
   lines.append(' jmp DkForbidden')
 lines+=['DkForbidden:',' brk']
 if 'DK_HELPERS'in layout:lines.append('.segment "DK_HELPERS"')
 if 'tables_segment'in spec:lines.append(f".segment \"{spec['tables_segment']}\"")
 for at in tables:lines +=[tables[at]+':',f'.byte {source_byte(prg,at)}']
 if 'DK_HELPERS'in layout:lines.append('.segment "DK_HELPERS"')
 initname='DkMusicInit';cuename='DkMusicCue';tickname='DkMusicTick'
 initial_tail=['lda #1','sta RgAudioRam+21']if 'initial_tail'not in spec else spec['initial_tail']
 clear_tail=['sta RgAudioRam+23']if not spec else[]
 if 'dac_address'in spec:clear_tail.append(f"sta ${spec['dac_address']:04x}")
 lines +=[initname+':',' php',' pha',' txa',' pha',f' ldx #{22 if not spec else len(state)-1}',' lda #0','DkClear:',
          ' sta RgAudioRam,x',' dex',' bpl DkClear',*clear_tail,*initial_tail,
          ' pla',' tax',' pla',' plp',' rts',cuename+':',f' sta ${projected[0xfd]:04x}',' rts',
          tickname+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',
          ' sta RgAudioCpuZp',' lda $04',' sta RgAudioCpuZp+1',
          f' lda ${projected[0xf7]:04x}',' sta $03',f' lda ${projected[0xf8]:04x}',' sta $04',
          f" jsr DkP{spec.get('entry',0xfa48):04X}",' lda RgAudioCpuZp',' sta $03',' lda RgAudioCpuZp+1',' sta $04',
          ' pla',' tay',' pla',' tax',' pla',' plp',' rts']
 for segment,entries in [(spec.get('data_segment','DK_CORE'),mapping)]:
  lines.append(f'.segment "{segment}"')
  for at in entries:
   # Nine literal original descriptor pointer pairs are individually rebound.
   descriptor,count=spec.get('descriptors',(0xfe62,9))
   pointer=next((descriptor+5*i+1 for i in range(count)if at in (descriptor+5*i+1,descriptor+5*i+2)),None)
   value=source_byte(prg,at)
   if pointer is not None:
    old=source_byte(prg,pointer)|source_byte(prg,pointer+1)<<8
    assert old in mapping,(hex(at),hex(old))
    value=('>'if at==pointer+1 else'<')+mapping[old]
   lines.append(mapping[at]+':')
   lines.append(f'.byte {value}')
 source='\n'.join(lines)+'\n'
 opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in BRANCH):raise
   instruction=row[0];parts=source.splitlines();line=instruction['line']-1
   parts[line]=f" {opposite[instruction['op']].lower()} DkSkip{serial}\n jmp {instruction['operand']}\nDkSkip{serial}:"
   source='\n'.join(parts)+'\n'
 else:raise AssertionError('Long branch convergence')
 return dict(program,layout=layout,fields=fields,projection=projected,source_initial=initial,
             source_heads=heads,source_writes=writes,data_mapping={at:program['symbols'][name]for at,name in mapping.items()},
             original_ROM_SHA256=Oracle.ROM_SHA256,private_bytes=len(state)+(0 if spec else 1),
             dac_address=spec.get('dac_address'))

class PortBus(list):
 def __init__(self,p):
  super().__init__([0]*65536);self.p=p;self.events=[];self.writes=[];self.touched=set();self.ready=False
  for name,image in p['images'].items():
   at=p['layout'][name][0];list.__setitem__(self,slice(at,at+len(image)),image)
  self.ready=True
 def __setitem__(self,a,v):
  assert isinstance(a,int)
  if self.ready:
   allowed=(0x100<=a<0x200 or a in (3,4)or self.p['fields']['RgAudioRam']<=a<self.p['fields']['RgAudioRam']+self.p['private_bytes']
       or self.p['fields']['RgAudioCpuZp']<=a<self.p['fields']['RgAudioCpuZp']+2
       or self.p['fields']['GuestNativeApu']<=a<self.p['fields']['GuestNativeApu']+16
       or self.p['fields']['GuestNativeDirty']<=a<self.p['fields']['GuestNativeDirty']+16
       or a==self.p.get('dac_address'))
   assert allowed,('Unowned port write',hex(a),v)
   self.writes.append((a,v))
   self.touched.add(a)
   base=self.p['fields']['GuestNativeApu']
   if base<=a<base+16:self.events.append((0x4000+a-base,v))
   elif a==self.p.get('dac_address'):self.events.append((0x4011,v))
  return list.__setitem__(self,a,v)

def port_call(c,name,a=0,x=2,y=0,pflags=0x24):
 m=c.memory;c.a,c.x,c.y,c.p=a,x,y,pflags;c.sp=0xfd;c.stPushWord(0x7eff);c.pc=m.p['symbols'][name]
 borrowed=bytes(m[3:5])
 m.events=[];m.writes=[];before=c.processorCycles
 for _ in range(10000):
  if c.pc==0x7f00:break
  assert m[c.pc]!=0,('Forbidden branch',hex(c.pc),name)
  c.step()
 else:raise AssertionError(('Port bound',name,hex(c.pc)))
 assert c.sp==0xfd
 assert [c.a,c.x,c.y]==[a,x,y]and not((c.p^pflags)&0xcf),('Public register preservation',name,[c.a,c.x,c.y,c.p],[a,x,y,pflags])
 assert bytes(m[3:5])==borrowed,('Foreground pointer changed',name)
 return c.processorCycles-before,list(m.events)

def qualify(p):
 prg=original();rows=[];initial=seed(prg);total=0;write_union=set()
 for mask in Oracle.MASKS:
  source=Oracle.SourceBus(prg);sc=NesMPU(memory=source)
  for at,v in zip(STATE,initial):list.__setitem__(source,at&0x7ff,v)
  port=PortBus(p);pc=NesMPU(memory=port)
  port_call(pc,'DkMusicInit');source[0xfd]=mask;port_call(pc,'DkMusicCue',a=mask)
  stores=0;dig=sha256();peak=0
  for frame in range(2500):
   _,_,expected=original_call(sc)
   cycles,actual=port_call(pc,'DkMusicTick',a=frame&255,x=(frame*7)&255,y=(frame*13)&255)
   assert actual==[(a,v)for a,v in expected if a!=0x4017],('Ordered intents',mask,frame,expected,actual)
   stores+=len(actual);dig.update(bytes(v for a,v in actual));peak=max(peak,cycles)
   for at in STATE:
    left=list.__getitem__(source,at&0x7ff);right=port[p['projection'][at]]
    if at in (0xf7,0xf8):continue
    # The source entry's unused ambient accumulator is initialized privately.
    assert left==right,('State mismatch',hex(at),mask,frame,left,right)
   old=source[0xf7]|source[0xf8]<<8;new=port[p['projection'][0xf7]]|port[p['projection'][0xf8]]<<8
   assert p['data_mapping'].get(old,0)==new,('Source pointer',hex(old),hex(new))
   if not source[0x102]:break
  else:raise AssertionError(('Port never stopped',mask))
  # Original terminator remains quiet; no silent automatic replay.
  for tail in range(64):
   _,_,expected=original_call(sc);_,actual=port_call(pc,'DkMusicTick')
   assert actual==[(a,v)for a,v in expected if a!=0x4017]
   assert not source[0x102]and not port[p['projection'][0x102]]
  total+=frame+1+64
  write_union|=port.touched
  rows.append(dict(mask=mask,ticks=frame+1,ordered_APU_intents=stores,values_SHA256=dig.hexdigest(),maximum_component_cycles=peak))
 # Every numeric mask and 64 mid-song transitions use actual original CPU
 # state; no bus alias translates the executable's projected RAM accesses.
 transition_ticks=0
 def pair():
  source=Oracle.SourceBus(prg);sc=NesMPU(memory=source)
  for at,v in zip(STATE,initial):list.__setitem__(source,at&0x7ff,v)
  port=PortBus(p);pc=NesMPU(memory=port);port_call(pc,'DkMusicInit')
  list.__setitem__(source,0xfd,0)
  return source,sc,port,pc
 def step(source,sc,port,pc,serial):
  nonlocal transition_ticks
  _,_,expected=original_call(sc)
  list.__setitem__(port,3,(serial*19)&255);list.__setitem__(port,4,(serial*23)&255)
  flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[serial&7]
  _,actual=port_call(pc,'DkMusicTick',a=serial&255,x=(serial*17)&255,y=(serial*31)&255,pflags=flags)
  write_union.update(port.touched)
  assert actual==[(a,v)for a,v in expected if a!=0x4017],('Transition ordered APU',serial)
  for at in STATE:
   if at in (0xf7,0xf8):continue
   assert list.__getitem__(source,at&0x7ff)==port[p['projection'][at]],('Transition state',serial,hex(at))
  old=source[0xf7]|source[0xf8]<<8;new=port[p['projection'][0xf7]]|port[p['projection'][0xf8]]<<8
  assert p['data_mapping'].get(old,0)==new
  transition_ticks+=1
 source,sc,port,pc=pair()
 for mask in range(256):
  source[0xfd]=mask;port_call(pc,'DkMusicCue',a=mask)
  for i in range(16):step(source,sc,port,pc,transition_ticks)
 for left in Oracle.MASKS:
  for right in Oracle.MASKS:
   source,sc,port,pc=pair();source[0xfd]=left;port_call(pc,'DkMusicCue',a=left)
   for i in range(37):step(source,sc,port,pc,transition_ticks)
   source[0xfd]=right;port_call(pc,'DkMusicCue',a=right)
   for frame in range(2500):
    step(source,sc,port,pc,transition_ticks)
    if not source[0x102]:break
   else:raise AssertionError(('Transition did not finish',left,right))
 return dict(passed=True,rows=rows,paired_ticks=total+transition_ticks,
             exact_write_extent=write_extent(p,write_union),
             all256_masks_16tick_sustained_sequence=True,all64_37tick_mid_song_transitions=True,
             varied_physical_flags_AXY_and_foreground_ZP_restoration=True,
             source_original_stop_and64quiet_ticks=True,
             projected_state_and_ordered_APU_intents_exact=True,physical_public_AXYP_SP_preserved=True,
             source4017_C0_suppressed_for_host_frame_control=True)

def write_extent(p,addresses):
 apu=p['fields']['GuestNativeApu'];dirty=p['fields']['GuestNativeDirty']
 apo=sorted(a-apu for a in addresses if apu<=a<apu+16)
 dto=sorted(a-dirty for a in addresses if dirty<=a<dirty+16)
 return dict(APU_buffer_half_open=[apu,apu+16],dirty_buffer_half_open=[dirty,dirty+16],
             observed_APU_offsets=apo,observed_dirty_offsets=dto,
             outside16B_buffer_writes_rejected_during_every_store=True,
             virtual_DAC_private=p.get('dac_address'),
             no_physical_APU_or_mixer_following_field_writes=True)

def main():
 p=component();q=qualify(p);out=ROOT/'build/cf-music-1213'
 record=dict(passed=True,source=str(Oracle.ROM_PATH),source_ROM_SHA256=Oracle.ROM_SHA256,
   layout={name:dict(start=p['layout'][name][0],bytes=len(data),limit=p['layout'][name][0]+p['layout'][name][1],SHA256=H(data))for name,data in p['images'].items()},
   exports={name:p['symbols'][name]for name in ('DkMusicInit','DkMusicCue','DkMusicTick')},
   private_state=p['projection'],active_byte=p['projection'][0x102],state_bytes=24,fields=p['fields'],
   qualification=q,scope='FD-only initialized source component. No host, mapper, interrupt or native qualification.',
   source_file_SHA256=H(Path(__file__).read_bytes()))
 (out/'dk-receipt.json').write_text(json.dumps(record,indent=2)+'\n')
 (out/'dk-source.s').write_text(p['source'])
 print(json.dumps(record,indent=2))

if __name__=='__main__':main()
