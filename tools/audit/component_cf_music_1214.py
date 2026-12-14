"""Original Contra Force music driver, source-pointer preserving WRAM component.

The payload occupies the A/C windows only. This is a CPU component, not a
mapper or current-host qualification. Original DPCM requests remain typed
callbacks; their original sample bytes must be resident in an appropriate E
ROM mirror before a hardware DMC start is admitted.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,re,sys,zipfile
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import study_contra_force_music_1213 as Original
import component_dk_music_1213 as Common
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
H=lambda b:sha256(b).hexdigest()
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,
            GuestNativeSTA=0xec14)
# Contiguous source RAM ranges keep all indexed addressing exact.
STATE=tuple(range(0xe0,0xf0))+tuple(range(0x304,0x335))+tuple(range(0x540,0x600))
HOST_START=0xdf00
TRACKS=Original.TRACKS
DPCM_RANGES=((0xc040,0xc051),(0xc180,0xc271),(0xc2c0,0xc2e1),
             (0xc340,0xc421),(0xc480,0xc491),(0xc500,0xc541))
DPCM_START=0xd400

def samples(raw):
 image=bytearray(832);cursor=DPCM_START;mapping={}
 for lo,hi in DPCM_RANGES:
  cursor=(cursor+63)&~63;mapping[lo]=cursor
  image[cursor-DPCM_START:cursor-DPCM_START+hi-lo]=raw[0x18010+lo-0xc000:0x18010+hi-0xc000]
  cursor+=hi-lo
 assert cursor<=DPCM_START+len(image)
 return bytes(image),mapping

def admitted_data(raw,code):
 """In-memory read closure of the explicit initialized qualification corpus."""
 occupied={a for pc,q in code.items()for a in range(pc,pc+q['size'])}
 reads=set();direct=set()
 def run(cpu,pc):
  m=cpu.memory;cpu.pc=pc;cpu.a=cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd;cpu.stPushWord(0x7eff)
  for _ in range(50000):
   if cpu.pc==0x7f00:break
   q=code[cpu.pc];value=q['value']
   if value is not None and value>=0x8000 and q['name']not in('JMP','JSR')and q['mode']in('abs','abx','aby'):
    index=cpu.x if q['mode']=='abx'else cpu.y if q['mode']=='aby'else 0
    direct.update(range(value,value+index+1))
   cpu.step()
  else:raise AssertionError('Original census bound')
  reads.update(m.reads-occupied)
 def fresh(request):
  m=Original.Bus(raw);cpu=NesMPU(memory=m);run(cpu,0xb3d6);m[0xee]=request;run(cpu,0xb286);return m,cpu
 for request,_ in TRACKS:
  m,cpu=fresh(request);seen=set();stop=None
  for frame in range(8256):
   run(cpu,0xaa0f);key=bytes(m[0x540:0x600]+m[0x32f:0x335])
   if stop is None and(key in seen or not any(m[0x546:0x54c])):stop=frame+65
   seen.add(key)
   if frame==stop:break
 for first,_ in TRACKS:
  for second,_ in TRACKS:
   m,cpu=fresh(first)
   for _ in range(17):run(cpu,0xaa0f)
   m[0xee]=second;run(cpu,0xb286)
   for _ in range(17):run(cpu,0xaa0f)
 # Preserve dispatch words, including initialized unused control handlers.
 direct.update(range(0x8018,0x8056));direct.update(range(0x8066,0x8074))
 values=reads|direct;ranges=Original.ranges(values);merged=[]
 for lo,hi in ranges:
  if merged and lo-merged[-1][1]<=32 and not any(a in occupied for a in range(merged[-1][1],lo)):
   merged[-1][1]=hi
  else:merged.append([lo,hi])
 return merged

def original():
 raw=Original.SOURCE.read_bytes();assert H(raw)==Original.SOURCE_SHA
 return raw

def code_map(raw):
 with zipfile.ZipFile(Original.CHECKPOINT)as archive:text=archive.read(Original.SOURCE_ASM).decode()
 assert H(text.encode())==Original.ASM_SHA
 code={}
 for line in text.splitlines():
  m=re.search(r'0x([0-9A-F]{6}) 04:([0-9A-F]{4}): (?:[0-9A-F]{2} ){1,3} +([A-Z]{3})\b',line)
  if not m or int(m[2],16)>=0xb400:continue
  pc=int(m[2],16);off=int(m[1],16);name,mode=MPU.disassemble[raw[off]];size=Common.SIZE[mode]
  assert name==m[3]
  value=raw[off+1]if size==2 else raw[off+1]|raw[off+2]<<8 if size==3 else None
  if mode=='rel':value=pc+2+(value if value<128 else value-256)
  code[pc]=dict(name=name,mode=mode,size=size,value=value)
 return code

def component(layout=None,fields=None):
 raw=original();code=code_map(raw);fields=dict(FIELDS,**(fields or {}))
 projection={a:fields['RgAudioRam']+i for i,a in enumerate(STATE)}
 occupied={a for pc,q in code.items()for a in range(pc,pc+q['size'])}
 ranges=admitted_data(raw,code)
 def byte(a):return raw[(0x10010+a-0x8000)if a<0xc000 else(0x18010+a-0xc000)]
 cursor=0xa000;mapping={};chunks=[]
 for lo,hi in ranges:
  chunks.append((lo,hi,cursor));mapping.update({a:cursor+a-lo for a in range(lo,hi)})
  cursor+=hi-lo
 core=(cursor+15)&~15
 layout=dict(layout or dict(CF_DATA=(0xa000,cursor-0xa000),CF_CORE=(core,DPCM_START-core),
                           CF_DPCM=(DPCM_START,832)))
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in fields.items()),'.segment "CF_DATA"']
 lines+=['.byte '+','.join(str(byte(a))for lo,hi,_ in chunks for a in range(lo,hi)),'.segment "CF_CORE"']
 dispatch=sorted({byte(a)|byte(a+1)<<8 for lo,hi in ((0x8018,0x8056),(0x8066,0x8074))for a in range(lo,hi,2)})
 assert all(a in code for a in dispatch)
 readptrs=set();apu=[]
 cache_lo=fields['RgAudioRam']+len(STATE)+2;cache_hi=cache_lo+1
 for pc,q in sorted(code.items()):
  name,mode,value,size=(q[k]for k in ('name','mode','value','size'));lines.append(f'CfP{pc:04X}:')
  if name in Common.BRANCH or name in('JMP','JSR'):
   if mode=='ind':assert pc==0x8015 and value==0xe2;line='jmp CfDispatch'
   else:assert value in code,('Unclassified control',hex(pc),q);line=f'{name.lower()} CfP{value:04X}'
  elif mode in('imp','acc'):line=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':line=f'{name.lower()} #${value:02x}'
  elif mode=='iny':
   assert name=='LDA'and value in(0xe0,0xe2,0xe6,0xea);readptrs.add(value);line=f'jsr CfRead{value:02X}'
  elif value<0x2000:
   assert value in projection,('Unclassified RAM',hex(pc),q)
   suffix=',x'if mode in('abx','zpx')else',y'if mode in('aby','zpy')else''
   line=f'{name.lower()} ${projection[value]:04x}{suffix}'
  elif 0x4000<=value<=0x4017:
   assert name=='STA'and mode in('abs','abx');apu.append((pc,value,mode))
   # One typed A/Y writer accepts every source APU intent, including 4010..15.
   # It must preserve AXYP and not use the ordinary 16-byte buffer for DPCM.
   line=f'jsr CfWrite{value:04X}{"X"if mode=="abx"else""}'
  else:
   assert value in mapping,('Unclassified ROM operand',hex(pc),q)
   suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
   line=f'{name.lower()} ${mapping[value]:04x}{suffix}'
  lines.append(' '+line)
  if name not in('RTS','JMP'):assert pc+size in code,('Unclassified fallthrough',hex(pc),q)
 # Reads retain the original numeric script pointers in private RAM. Add Y
 # before translation, so a crossing of a packed chunk edge remains exact.
 for pointer in sorted(readptrs):
  lines +=[f'CfRead{pointer:02X}:',' php',f' lda ${projection[pointer]:04x}',f' cmp ${cache_lo:04x}',
   f' bne CfReadMiss{pointer:02X}',f' lda ${projection[pointer+1]:04x}',f' cmp ${cache_hi:04x}',
   f' bne CfReadMiss{pointer:02X}',' plp',' lda ($03),y',' rts',f'CfReadMiss{pointer:02X}:',
   f' lda ${projection[pointer]:04x}',f' sta ${cache_lo:04x}',f' lda ${projection[pointer+1]:04x}',f' sta ${cache_hi:04x}',
   ' tya',' clc',f' adc ${projection[pointer]:04x}',' sta $03',
           f' lda ${projection[pointer+1]:04x}',' adc #0',' sta $04',' jmp CfReadTranslate']
 lines+=['CfReadTranslate:',' txa',' pha',' lda $04',' cmp #$8f',' bcc CfSlowRead',
  ' cmp #$a6',' bcc CfFastRead0',' cmp #$a7',' bcc CfSlowRead',
  ' cmp #$ab',' bcc CfFastRead1',' cmp #$b4',' bcc CfSlowRead',' cmp #$ba',' bcc CfFastRead2',
  'CfSlowRead:',' ldx #0','CfFind:',
  ' lda $04',' cmp CfEndHi,x',' bcc CfFound',' bne CfNext',' lda $03',' cmp CfEndLo,x',' bcc CfFound',
  'CfNext:',' inx',f' cpx #{len(chunks)}',' bne CfFind',' brk','CfFound:',
  ' lda $03',' clc',' adc CfDeltaLo,x',' sta $03',' lda $04',' adc CfDeltaHi,x',' sta $04',
  'CfReadDone:',' pla',' tax',' plp',' lda ($03),y',' rts']
 # Replace the final load with a flag/AXY preserving zero-index read helper.
 # Saved source flags remain below the saved X on the CPU stack.
 end=lines.index(' pla',lines.index('CfReadTranslate:'))
 lines[end:end+5]=[' pla',' tax',f' sty ${fields["RgAudioRam"]+len(STATE):04x}',
  ' lda $03',' sec',f' sbc ${fields["RgAudioRam"]+len(STATE):04x}',' sta $03',
  ' lda $04',' sbc #0',' sta $04',' plp',' lda ($03),y',' rts']
 for i,lo in enumerate((0x8fa7,0xa7ec,0xb400)):
  delta=mapping[lo]-lo
  lines +=[f'CfFastRead{i}:',' lda $03',' clc',f' adc #${delta&255:02x}',' sta $03',
   ' lda $04',f' adc #${(delta>>8)&255:02x}',' sta $04',' jmp CfReadDone']
 for label,values in [('CfEndLo',[hi&255 for lo,hi,at in chunks]),('CfEndHi',[hi>>8 for lo,hi,at in chunks]),
   ('CfDeltaLo',[(at-lo)&255 for lo,hi,at in chunks]),('CfDeltaHi',[((at-lo)&65535)>>8 for lo,hi,at in chunks])]:
  lines +=[label+':','.byte '+','.join(map(str,values))]
 lines+=['CfDispatch:',' php',' pha',' txa',' pha',' ldx #0','CfDispatchFind:',
  f' lda ${projection[0xe2]:04x}',' cmp CfOldLo,x',' bne CfDispatchNext',
  f' lda ${projection[0xe3]:04x}',' cmp CfOldHi,x',' beq CfDispatchFound','CfDispatchNext:',
  ' inx',f' cpx #{len(dispatch)}',' bne CfDispatchFind',' brk','CfDispatchFound:',
  ' lda CfNewLo,x',' sta $03',' lda CfNewHi,x',' sta $04',' lda #0',f' sta ${cache_hi:04x}',
  ' pla',' tax',' pla',' plp',' jmp ($03)']
 for label,values in [('CfOldLo',[str(a&255)for a in dispatch]),('CfOldHi',[str(a>>8)for a in dispatch]),
  ('CfNewLo',[f'<CfP{a:04X}'for a in dispatch]),('CfNewHi',[f'>CfP{a:04X}'for a in dispatch])]:
  lines +=[label+':','.byte '+','.join(values)]
 for value,mode in sorted({(v,m)for _,v,m in apu}):
  suffix='X'if mode=='abx'else''
  lines +=[f'CfWrite{value:04X}{suffix}:',' php',' pha',' tya',' pha',f' ldy #${value-0x4000:02x}']
  if suffix:lines +=[' txa',' clc',f' adc #${value-0x4000:02x}',' tay']
  # A is below saved Y; use a private temp rather than touching caller stack.
  lines +=[' jmp CfWriteCommon']
 lines +=['CfWriteCommon:',' pla',f' sta ${fields["RgAudioRam"]+len(STATE)+1:04x}',' pla',' jsr GuestNativeSTA',
    ' pha',' lda #0',f' sta ${cache_hi:04x}',' pla',
    ' php',f' ldy ${fields["RgAudioRam"]+len(STATE)+1:04x}',' plp',' plp',' rts']
 # The writer helper saves A before deriving the register index; callbacks
 # preserve A/X/Y/P. Restore source flags after restoring original Y.
 def public(label,body):
  lines.extend([label+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',
   ' lda $04',' sta RgAudioCpuZp+1',' lda #0',f' sta ${cache_hi:04x}',*body,' jmp CfPublicExit'])
 public('CfMusicInit',[' lda #0',' ldx #0','CfClear:',f' sta RgAudioRam,x',' inx',f' cpx #255',' bne CfClear',
  ' sta RgAudioRam+255',f' sta RgAudioRam+256',' jsr CfPB3D6'])
 # There are 257 source state bytes, plus two helper-only bytes.
 assert len(STATE)==257
 public('CfMusicCue',[f' lda RgAudioCpuZp+2',f' sta ${projection[0xee]:04x}',' ldx #0',' ldy #0',' jsr CfPB286'])
 i=lines.index('CfMusicCue:');lines[i+1:i+1]=[' sta RgAudioCpuZp+2']
 public('CfMusicTick',[' jsr CfPAA0F'])
 public('CfMusicStop',[' jsr CfPB3D6'])
 lines+=['CfPublicExit:',' lda RgAudioCpuZp',' sta $03',' lda RgAudioCpuZp+1',' sta $04',
   ' pla',' tay',' pla',' tax',' pla',' plp',' rts']
 sample_image,sample_mapping=samples(raw)
 lines +=['.segment "CF_DPCM"','.byte '+','.join(map(str,sample_image))]
 source='\n'.join(lines)+'\n';opposite=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for serial in range(100):
  try:program=assemble(source,layout);break
  except AssertionError as error:
   row=error.args[0]
   if not(isinstance(row,tuple)and len(row)==2 and isinstance(row[0],dict)and row[0].get('op')in Common.BRANCH):raise
   q=row[0];parts=source.splitlines();parts[q['line']-1]=f' {opposite[q["op"]].lower()} CfSkip{serial}\n jmp {q["operand"]}\nCfSkip{serial}:';source='\n'.join(parts)+'\n'
 else:raise AssertionError('Branch convergence')
 return dict(program,layout=layout,fields=fields,projection=projection,private_bytes=len(STATE)+4,
  source_code=code,data_mapping=mapping,chunks=chunks,source_ROM_SHA256=Original.SOURCE_SHA,
  status_callback=fields['GuestNativeSTA'],DPCM_relocation=sample_mapping)

class PortBus(list):
 def __init__(self,p):
  super().__init__([0]*65536);self.program=p;self.events=[];self.touched=set()
  for name,image in p['images'].items():
   at=p['layout'][name][0];list.__setitem__(self,slice(at,at+len(image)),image)
 def __setitem__(self,a,v):
  p=self.program;f=p['fields'];assert isinstance(a,int)
  allowed=(0x100<=a<0x200 or a in(3,4)or f['RgAudioRam']<=a<f['RgAudioRam']+p['private_bytes']
   or f['RgAudioCpuZp']<=a<f['RgAudioCpuZp']+3)
  assert allowed,('Unowned port write',hex(a),v)
  self.touched.add(a);return list.__setitem__(self,a,v)

def call(cpu,entry,a=0,x=0,y=0,flags=0x24):
 m=cpu.memory;p=getattr(m,'program',None);cpu.a,cpu.x,cpu.y,cpu.p=a,x,y,flags
 cpu.sp=0xfd;cpu.stPushWord(0x7eff);cpu.pc=p['symbols'][entry]if p else entry
 m.events=[];borrowed=bytes(m[3:5]);before=cpu.processorCycles
 for _ in range(50000):
  if cpu.pc==0x7f00:break
  if p and cpu.pc==p['status_callback']:
   assert 0<=cpu.y<=0x17,('APU callback extent',cpu.y)
   m.events.append((0x4000+cpu.y,cpu.a));cpu.pc=(cpu.stPopWord()+1)&65535;cpu.processorCycles+=6;continue
  if not p:assert cpu.pc in OriginalCode,('Original code escape',hex(cpu.pc))
  assert m[cpu.pc]!=0,('BRK',entry,hex(cpu.pc),hex(m[3]|m[4]<<8));cpu.step()
 else:raise AssertionError(('Call bound',entry,hex(cpu.pc)))
 assert cpu.sp==0xfd
 if p:
  assert(cpu.a,cpu.x,cpu.y)==(a,x,y)and not((cpu.p^flags)&0xcf),('Physical AXYP',entry)
  assert bytes(m[3:5])==borrowed
 return cpu.processorCycles-before,list(m.events)

OriginalCode={}
def qualify(p,frames=8192):
 global OriginalCode
 OriginalCode=p['source_code'];raw=original();total=0;rows=[];sample_reads=set();extent=set()
 def compare(s,d):
  for at in STATE:assert s[at]==d[p['projection'][at]],('Source state',total,hex(at),s[at],d[p['projection'][at]])
 def pair():
  s=Original.Bus(raw);sc=NesMPU(memory=s);d=PortBus(p);dc=NesMPU(memory=d)
  _,left=call(sc,0xb3d6);_,right=call(dc,'CfMusicInit');assert left==right;compare(s,d)
  return s,sc,d,dc
 def command(s,sc,d,dc,value):
  s[0xee]=value;_,left=call(sc,0xb286);_,right=call(dc,'CfMusicCue',a=value,x=17,y=31)
  assert left==right,('Cue APU',value,left,right);compare(s,d)
 def tick(s,sc,d,dc):
  nonlocal total
  _,left=call(sc,0xaa0f);list.__setitem__(d,3,total*17&255);list.__setitem__(d,4,total*31&255)
  cycles,right=call(dc,'CfMusicTick',a=total&255,x=total*7&255,y=total*13&255,
    flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[total&7])
  assert left==right,('Tick APU',total,left,right);compare(s,d);total+=1;extent.update(d.touched)
  for a,v in left:
   if a==0x4015 and v&0x10:
    start=0xc000+s[0x4012]*64;length=s[0x4013]*16+1;sample_reads.update(range(start,start+length))
  return cycles,left
 for request,name in TRACKS:
  s,sc,d,dc=pair();command(s,sc,d,dc,request);seen={};repeat=None;ended=None;peak=0;stores=0;digest=sha256()
  for frame in range(frames):
   cycles,events=tick(s,sc,d,dc);peak=max(peak,cycles);stores+=len(events)
   for a,v in events:digest.update(bytes((a-0x4000,v)))
   state=bytes(s[a]for a in STATE)
   # Match the original census's stable sequencer state, excluding scratch.
   key=bytes(s[0x540:0x600]+s[0x32f:0x335])
   if repeat is None and key in seen:repeat=[seen[key],frame+1-seen[key]]
   if ended is None and not any(s[0x546:0x54c]):ended=frame+1
   seen[key]=frame+1
   if repeat is not None or ended is not None:break
  rows.append(dict(request=request,name=name,frames=frame+1,source_state_repeat=repeat,ended_at=ended,
    ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),peak_component_cycles=peak))
  for _ in range(64):tick(s,sc,d,dc)
 # Paired original request priority across every music transition.
 transitions=0
 for first,_ in TRACKS:
  for second,_ in TRACKS:
   s,sc,d,dc=pair();command(s,sc,d,dc,first)
   for _ in range(17):tick(s,sc,d,dc)
   command(s,sc,d,dc,second)
   for _ in range(17):tick(s,sc,d,dc)
   transitions+=1
  # Release keeps the original stop requests and preserves the same state.
  _,expected=call(sc,0xb3d6);_,actual=call(dc,'CfMusicStop',a=0x97,x=0x43,y=0x27,flags=0xe7)
  assert expected==actual;compare(s,d)
 assert sample_reads=={a for lo,hi in DPCM_RANGES for a in range(lo,hi)},Original.ranges(sample_reads)
 return dict(passed=True,paired_ticks=total,music=rows,directed_transitions=transitions,
   source_state_bytes=len(STATE),source_state_and_ordered_APU_intents_exact=True,
   physical_AXYP_SP_and_foreground_ZP_preserved=True,strict_owned_write_extent=True,
   source_DPCM_ranges=Original.ranges(sample_reads),source_DPCM_bytes=len(sample_reads),
   paired_original_stop_checks=len(TRACKS),
   callback_contract='Typed flag/AXY-preserving A/Y register writer only. Original4012 remains unchanged; actual host must translate4012 through DPCM_relocation. Actual mixer/DMC hardware not qualified.')

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--size-only',action='store_true');ap.add_argument('--frames',type=int,default=8192);a=ap.parse_args()
 p=component();record=dict(source_ROM_SHA256=Original.SOURCE_SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),
  layout={n:dict(start=p['layout'][n][0],bytes=len(v),SHA256=H(v))for n,v in p['images'].items()},
  exports={k:v for k,v in p['symbols'].items()if k.startswith('CfMusic')},state_bytes=len(STATE),private_bytes=p['private_bytes'],
  source_data_chunks=p['chunks'],host_reserved=[HOST_START,0xe000],
  scope='Original source component only. No host, mapper, IRQ, DMC waveform, ROM or native qualification.')
 import component_fast_music_1214 as Fast
 banks=[bytearray(8192),bytearray(8192)]
 for n,v in p['images'].items():
  if n=='CF_DPCM':continue
  at=p['layout'][n][0]
  for i,b in enumerate(v):banks[(at+i-0xa000)//8192][(at+i-0xa000)%8192]=b
 record['packed_bank_bytes_without_samples']=list(map(lambda b:len(Fast.encode(bytes(b))),banks))
 sample_data=p['images']['CF_DPCM'];banks[1][DPCM_START-0xc000:DPCM_START-0xc000+len(sample_data)]=sample_data
 record['packed_bank_bytes_with_samples']=list(map(lambda b:len(Fast.encode(bytes(b))),banks))
 record['DPCM']=dict(source_ranges=DPCM_RANGES,relocation=p['DPCM_relocation'],reserved=[DPCM_START,DPCM_START+832],
  required_bytes=598,source4012_intents_unchanged=True,host_must_translate4012=True)
 if not a.size_only:
  record['qualification']=qualify(p,a.frames);out=ROOT/'build/cf-component-1214';out.mkdir(exist_ok=True)
  (out/'component.json').write_text(json.dumps(record,indent=2)+'\n')
 print(json.dumps(record))
if __name__=='__main__':main()
