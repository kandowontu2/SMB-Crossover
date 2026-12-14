"""Music-only positive-header Karnov source component; native loops28/30/34."""
from pathlib import Path
from hashlib import sha256
import json,sys,argparse
from functools import lru_cache
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import component_dk_music_1213 as C
import study_karnov_tiny_music_1213 as S
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
SOURCE=S.SOURCE;SHA=S.SHA;CUES=(28,30,34)
FIELDS=dict(RgAudioRam=0x6f3d,RgAudioCpuZp=0x71dd,GuestNativeApu=0x7282,GuestNativeDirty=0x72aa,
 GuestNativeStatusSTA=0xeceb,GuestNativeStoreSTA00Y=0xec14)
LAYOUT=dict(KA_CORE=(0xa48b,2933),KA_SPILL=(0xdeac,128),KA_EXTRA=(0xa2a9,87))
STATE=tuple(range(0xf0,0x100))+tuple(range(0x300,0x400))
H=lambda b:sha256(b).hexdigest()

def original():
 r=SOURCE.read_bytes();assert H(r)==SHA;return r[16+13*8192:16+14*8192]

@lru_cache(None)
def coverage():
 heads=set()
 for cue in CUES:
  m=S.Bus();c=NesMPU(memory=m);S.call(c,0xa000);S.call(c,0xa003,cue)
  for _ in range(16384):S.call(c,0xa006)
  heads.update(m.heads)
 p=original();word=lambda a:p[a-0xa000]|p[a+1-0xa000]<<8
 return [word(0xa60b+2*i)for i in range(46)if word(0xa60b+2*i)in heads]

def component(layout=None,fields=None):
 p=original();layout=dict(LAYOUT if layout is None else layout);f=dict(FIELDS,**(fields or {}));word=lambda a:p[a-0xa000]|p[a+1-0xa000]<<8
 handlers=coverage();todo=[0xa000,0xa003,0xa006,*handlers];code={}
 forced={0xa134:False,0xa1c7:True,0xa1f8:False,0xa200:True,0xa2aa:True,0xa74f:False}
 while todo:
  pc=todo.pop()
  if pc in code:continue
  assert 0xa000<=pc<0xa94d and not 0xa009<=pc<0xa011 and not 0xa059<=pc<0xa119 and not 0xa1a9<=pc<0xa1b1 and not 0xa60b<=pc<0xa66d,('code',hex(pc))
  name,mode=MPU.disassemble[p[pc-0xa000]];assert name not in('BRK','???'),('op',hex(pc),name)
  n=C.SIZE[mode];v=p[pc+1-0xa000]if n==2 else word(pc+1)if n==3 else None
  if mode=='rel':v=pc+2+(v if v<128 else v-256)
  code[pc]=dict(name=name,mode=mode,value=v,size=n)
  if mode=='rel':todo.extend([v]if forced.get(pc)is True else[pc+n]if forced.get(pc)is False else[v,pc+n])
  elif name in('JSR','JMP'):
   if mode=='ind':assert pc==0xa608 and v==0xfb
   else:todo.append(v)
   if name=='JSR':todo.append(pc+n)
  elif name!='RTS':todo.append(pc+n)
 proj={a:f['RgAudioRam']+i for i,a in enumerate(STATE)};tmp=f['RgAudioRam']+len(STATE);tmpY=tmp+1;idx=tmp+2;virtual=tmp+3;private=len(STATE)+7
 spans=[(0xa059,0xa119,'KaPitch'),(0xa1a9,0xa1b1,'KaBits'),(0xa60b,0xa667,'KaNativeTargets'),
        (0xa95e,0xa9a6,'KaDirectory'),(0xaa6e,0xaa76,'KaPriority'),(0xb29b,0xb3f3,'KaSong28'),
        (0xb6d6,0xb85a,'KaSong30'),(0xb9ef,0xbaba,'KaSong34')]
 def ram(a):assert a in proj,('ram',hex(a));return proj[a]
 def data(a):
  for lo,hi,label in spans:
   if lo<=a<hi:return f'{label}+{a-lo}'
  raise AssertionError(('data',hex(a)))
 lines=['\n'.join(f'{k}=${v:04x}'for k,v in f.items()),'.segment "KA_CORE"'];reads=set();ops=set();writers=set()
 for pc,q in sorted(code.items()):
  name,mode,v,n=(q[k]for k in('name','mode','value','size'));lines.append(f'KaP{pc:04X}:')
  if pc in forced:
   if forced[pc]:lines.append(f' jmp KaP{v:04X}')
   continue
  if name in C.BRANCH or name in('JSR','JMP'):s='jmp KaDispatch'if mode=='ind'else f'{name.lower()} KaP{v:04X}'
  elif mode in('imp','acc'):s=name.lower()+(' a'if mode=='acc'else'')
  elif mode=='imm':s=f'{name.lower()} #${v:02x}'
  elif mode=='iny':
   assert name in('LDA','ORA','AND','SBC'),('indirect',hex(pc),name);reads.add(v)
   if name=='LDA':s=f'jsr KaRead{v:02X}'
   else:ops.add((name,v));s=f'jsr Ka{name}{v:02X}'
  elif v<0x2000:
   suf=',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else'';s=f'{name.lower()} ${ram(v):04x}{suf}'
  elif v==0x4015:assert name=='STA';s='jsr GuestNativeStatusSTA'
  elif 0x4000<=v<0x4010:
   assert name=='STA'and mode in('abs','abx');writers.add((v,mode));s=f'jsr KaWrite{v-0x4000:02X}{mode}'
  else:
   assert mode in('abs','abx','aby');suf=',x'if mode=='abx'else',y'if mode=='aby'else'';s=f'{name.lower()} {data(v)}{suf}'
  lines.append(' '+s)
  if pc==0xa5fa:lines.append(f' stx ${idx:04x}')
 for z in sorted(reads):
  lines+= [f'KaRead{z:02X}:',' php',f' lda ${ram(z):04x}',' sta $03',f' lda ${ram(z+1):04x}',' sta $04',' jmp KaReadMap']
 for name,z in sorted(ops):
  lines+=[f'Ka{name}{z:02X}:',' php',' pha',f' jsr KaRead{z:02X}',f' sta ${tmp:04x}',' pla',' plp',f' {name.lower()} ${tmp:04x}',' rts']
 lines+=['KaDispatch:',' php',' pha',' tya',' pha',f' ldy ${idx:04x}',' lda KaTargets,y',' sta $03',' lda KaTargets+1,y',' sta $04',' pla',' tay',' pla',' plp',' jmp ($03)','KaTargets:']
 lines+=['.word '+','.join(f'KaP{word(0xa60b+2*i):04X}'if word(0xa60b+2*i)in code else'0'for i in range(46))]
 for reg,mode in sorted(writers):
  off=reg-0x4000;lines+=[f'KaWrite{off:02X}{mode}:',' php',f' sty ${tmpY:04x}']
  if mode=='abx':lines+=[' pha',' txa',' clc',f' adc #{off}',' tay',' pla']
  else:lines+=[f' ldy #{off}']
  lines+=[' jmp KaWrite']
 lines+=['KaWrite:',' cpy #16',' bcs KaVirtual',' jsr GuestNativeStoreSTA00Y',f' ldy ${tmpY:04x}',' plp',' rts']
 def public(name,body):
  lines.extend((name+':',' php',' pha',' txa',' pha',' tya',' pha',' lda $03',' sta RgAudioCpuZp',' lda $04',' sta RgAudioCpuZp+1',
   ' clc',*body,' lda RgAudioCpuZp',' sta $03',' lda RgAudioCpuZp+1',' sta $04',' pla',' tay',' pla',' tax',' pla',' plp',' rts'))
 public('KaMusicInit',[' ldx #0',' lda #0','KaClear256:',' sta RgAudioRam,x',' inx',' bne KaClear256',f' ldx #{private-257}',
                      'KaClearTail:',' sta RgAudioRam+256,x',' dex',' bpl KaClearTail',' jsr KaPA000'])
 public('KaMusicCue',[' lda RgAudioCpuZp+2',' jsr KaPA003']);at=lines.index('KaMusicCue:');lines[at+1:at+1]=[' sta RgAudioCpuZp+2']
 public('KaMusicTick',[' jsr KaPA006'])
 for lo,hi,label in spans:
  lines+=[f'.segment "{"KA_EXTRA"if label in("KaBits","KaDirectory")else"KA_CORE"}"',label+':','.byte '+','.join(map(str,p[lo-0xa000:hi-0xa000]))]
 # Generic pointer translator is placed in the C-window spill, which remains mapped.
 lines+=['.segment "KA_SPILL"','KaVirtual:',' cpy #20',' bcs KaIgnore','KaVirtualStore:',f' sta ${virtual-16:04x},y',
         'KaIgnore:',f' ldy ${tmpY:04x}',' plp',' rts','KaReadMap:',f' sty ${tmpY:04x}',' tya',' clc',' adc $03',' sta $03',' lda $04',' adc #0',' sta $04',
         ' ldy #0','KaFind:',' lda $04',' cmp KaEndHi,y',' bcc KaFound',' bne KaNext',' lda $03',' cmp KaEndLo,y',' bcc KaFound',
         'KaNext:',' iny',f' cpy #{len(spans)+1}',' bne KaFind',' brk','KaFound:',' lda $03',' clc',' adc KaDeltaLo,y',' sta $03',
         ' lda $04',' adc KaDeltaHi,y',' sta $04',' ldy #0',' plp',' lda ($03),y',' php',f' ldy ${tmpY:04x}',' plp',' rts']
 mapping=[(0x300,0x400,f'RgAudioRam+16-$0300')]+[(lo,hi,f'{label}-${lo:04x}')for lo,hi,label in spans]
 for lab,vals in [('KaEndLo',[str(hi&255)for lo,hi,d in mapping]),('KaEndHi',[str(hi>>8)for lo,hi,d in mapping]),
                  ('KaDeltaLo',[f'<({d})'for lo,hi,d in mapping]),('KaDeltaHi',[f'>({d})'for lo,hi,d in mapping])]:
  lines+=[lab+':','.byte '+','.join(vals)]
 text='\n'.join(lines)+'\n';opp=dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
 for n in range(100):
  try:out=assemble(text,layout);break
  except AssertionError as e:
   z=e.args[0]
   if not(isinstance(z,tuple)and len(z)==2 and isinstance(z[0],dict)and z[0].get('op')in C.BRANCH):raise
   q=z[0];a=text.splitlines();a[q['line']-1]=f" {opp[q['op']].lower()} KaSkip{n}\n jmp {q['operand']}\nKaSkip{n}:";text='\n'.join(a)+'\n'
 return dict(out,layout=layout,fields=f,projection=proj,private_bytes=private,virtual_DMC=virtual,
  source_code=code,source_handlers=handlers,status_callback=f['GuestNativeStatusSTA'],write_callback=f['GuestNativeStoreSTA00Y'],spans=spans)

class PortBus(list):
 def __init__(self,p):
  super().__init__([0]*65536);self.program=p;self.events=[];self.writes=set()
  for key,blob in p['images'].items():
   at=p['layout'][key][0];list.__setitem__(self,slice(at,at+len(blob)),blob)
 def __setitem__(self,a,v):
  p=self.program;f=p['fields'];assert isinstance(a,int)
  assert (0x100<=a<0x200 or a in(3,4)or f['RgAudioRam']<=a<f['RgAudioRam']+p['private_bytes']or
   f['RgAudioCpuZp']<=a<f['RgAudioCpuZp']+3 or f['GuestNativeApu']<=a<f['GuestNativeApu']+16 or
   f['GuestNativeDirty']<=a<f['GuestNativeDirty']+16),('unowned write',hex(a),v)
  if f['GuestNativeApu']<=a<f['GuestNativeApu']+16:self.events.append((0x4000+a-f['GuestNativeApu'],v))
  self.writes.add(a);return list.__setitem__(self,a,v)

def invoke(c,name,a=0,x=0,y=0,flags=0x24):
 m=c.memory;p=m.program;c.a,c.x,c.y,c.p=a,x,y,flags;c.sp=0xfd;c.stPushWord(0x7eff);c.pc=p['symbols'][name]
 m.events=[];borrowed=bytes(m[3:5])
 for _ in range(50000):
  if c.pc==0x7f00:break
  if c.pc==p['status_callback']:
   assert not c.a&16;m.events.append((0x4015,c.a));c.pc=(c.stPopWord()+1)&65535;continue
  if c.pc==p['write_callback']:
   assert 0<=c.y<16,('writer extent',c.y)
   m[p['fields']['GuestNativeApu']+c.y]=c.a;at=p['fields']['GuestNativeDirty']+c.y;m[at]=(m[at]+1)&255
   c.pc=(c.stPopWord()+1)&65535;continue
  if c.pc==p['symbols']['KaVirtualStore']:
   assert 16<=c.y<20;m.events.append((0x4000+c.y,c.a))
  assert m[c.pc]!=0,('BRK',name,hex(c.pc));c.step()
 else:raise AssertionError(('call bound',name,hex(c.pc)))
 assert c.sp==0xfd and(c.a,c.x,c.y)==(a,x,y)and not((c.p^flags)&0xcf),('physical AXYP/SP',name)
 assert bytes(m[3:5])==borrowed;return list(m.events)

def qualify(p,frames=16384):
 ticks=0;rows=[];virtual_values=set();writes=set()
 def compare(s,b):
  assert s[0x301]==s[0x309]==0,('effects profile',ticks)
  for at in STATE:assert s[at]==b[p['projection'][at]],('state',ticks,hex(at),s[at],b[p['projection'][at]])
 def pair(dirty=0):
  s=S.Bus();c=NesMPU(memory=s);b=PortBus(p);d=NesMPU(memory=b)
  if dirty:
   for i in range(p['private_bytes']):list.__setitem__(b,p['fields']['RgAudioRam']+i,(dirty+i*73)&255)
  expected=S.call(c,0xa000);actual=invoke(d,'KaMusicInit',a=dirty&255,x=dirty*17&255,y=dirty*31&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[dirty&7])
  assert actual==expected,('init APU',expected,actual);compare(s,b);return s,c,b,d
 def cue(s,c,b,d,value):
  expected=S.call(c,0xa003,value);actual=invoke(d,'KaMusicCue',a=value,x=value*17&255,y=value*31&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[value&7])
  assert actual==expected,('cue APU',value,expected,actual);compare(s,b)
 def step(s,c,b,d):
  nonlocal ticks
  expected=S.call(c,0xa006);list.__setitem__(b,3,ticks*19&255);list.__setitem__(b,4,ticks*23&255)
  actual=invoke(d,'KaMusicTick',a=ticks&255,x=ticks*17&255,y=ticks*31&255,
   flags=(0x20,0x21,0x24,0x28,0x60,0xa0,0xe7,0xef)[ticks&7])
  assert actual==expected,('frame APU',ticks,expected,actual);compare(s,b)
  virtual_values.update((a,v)for a,v in actual if 0x4010<=a<0x4014);writes.update(b.writes);ticks+=1;return actual
 for dirty in range(1,257):pair(dirty)
 for value in CUES:
  s,c,b,d=pair();cue(s,c,b,d,value);digest=sha256();stores=0
  for _ in range(frames):
   for at,v in step(s,c,b,d):digest.update(bytes((at-0x4000,v)));stores+=1
  rows.append(dict(cue=value,frames=frames,ordered_APU_intents=stores,ordered_SHA256=digest.hexdigest(),live_mask=s[0x30a]))
 for first in CUES:
  for second in CUES:
   s,c,b,d=pair();cue(s,c,b,d,first)
   for _ in range(64):step(s,c,b,d)
   cue(s,c,b,d,second)
   for _ in range(256):step(s,c,b,d)
 return dict(passed=True,paired_ticks=ticks,music=rows,directed_transitions=9,dirty_RAM_constructors=256,
  all272_source_bytes_and_ordered_APU_exact=True,physical_AXYP_SP_and_foreground_pointer_preserved=True,
  private_extent=[p['fields']['RgAudioRam'],p['fields']['RgAudioRam']+p['private_bytes']],
  APU_extent=[p['fields']['GuestNativeApu'],p['fields']['GuestNativeApu']+16],
  dirty_extent=[p['fields']['GuestNativeDirty'],p['fields']['GuestNativeDirty']+16],
  virtual_DMC_extent=[p['virtual_DMC'],p['virtual_DMC']+4],virtual_DMC_commands=sorted(virtual_values),
  DMC_enable_never_set=True,music_only_positive_headers_and_zero_SFX_queues=True,
  scope='Finite admitted three-loop profile; native handler census and direct CFG closure. Typed current-mixer callbacks only; mapper/IRQ/native playback remain caller-owned.')

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--frames',type=int,default=16384);ap.add_argument('--size-only',action='store_true');a=ap.parse_args()
 p=component();q=dict(source_ROM_SHA256=SHA,source_recipe_SHA256=H(Path(__file__).read_bytes()),cues=CUES,
  layout={k:dict(start=p['layout'][k][0],bytes=len(v),SHA256=H(v))for k,v in p['images'].items()},
  exports={k:v for k,v in p['symbols'].items()if k.startswith('KaMusic')},private_bytes=p['private_bytes'],live_mask=p['projection'][0x30a])
 print('Assembled',json.dumps(q),flush=True)
 if not a.size_only:
  q.update(passed=True,qualification=qualify(p,a.frames));(ROOT/'build/karnov-tiny-music-1213/component.json').write_text(json.dumps(q,indent=2)+'\n')
 print(json.dumps(q))
