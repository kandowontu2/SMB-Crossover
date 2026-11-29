"""Bounded aggregate cold/header/fragment proof; fixtures remain in memory."""

import sys,struct,json
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
sys.path.insert(0,'tools/audit')
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import prince_private_first_1129 as L
import inspect_shared_header_pair_1130 as A
P=L.Pipe
H=lambda v:sha256(v).hexdigest()
pages=(*P.PAGES,P.EXTRA_PAGE)
LO=P.Packet.LOADER+97; OS=0xc100; OE=0xc232; OLDEND=0xc27f
CUTS=((0xc133,0xc145,11),(0xc14d,0xc15f,14),(0xc15f,0xc17b,12),(0xc1c9,0xc1db,11))
def moved(a):
 for s,e,n in CUTS:
  assert not s<a<e,('Interior target',hex(a),hex(s))
 return a-sum(e-s-n for s,e,n in CUTS if e<=a)
NEWCUTS=tuple((moved(s),moved(s)+n,s,e)for s,e,n in CUTS)
def unmoved(a):
 for s,e,old_s,old_e in NEWCUTS:
  assert not s<a<e,('New interior target',hex(a),hex(s))
 return a+sum((old_e-old_s)-(e-s)for s,e,old_s,old_e in NEWCUTS if e<=a)
def ins(code,origin,end):
 m=[0]*65536;m[origin:origin+len(code)]=code;d=Disassembler(MPU(memory=m));p=origin
 while p<end:
  n,t=d.instruction_at(p);assert p+n<=end,(hex(p),n);yield p,bytes(m[p:p+n]),t;p+=n
def copy(a,b,start):
 src=f"""ldx #2
Loop:
 lda ${a:04x},x
 sta ${b:04x},x
 dex
 bpl Loop"""
 return bytes(A.Asm.assemble(src,start)[0])
def replacements():
 result={}
 for s,e,n in CUTS:
  at=moved(s)
  if s==0xc14d:
   src=f"""ldx #$fe
Loop:
 lda ${moved(0xc23d):04x},y
 sta $bfac,x
 sta $05,x
 iny
 inx
 bne Loop"""
   val=bytes(A.Asm.assemble(src,at)[0])
  elif s==0xc15f:
   src=f"""ldx #$fc
Loop:
 lda ${moved(0xc23d):04x},y
 sta ${moved(0xc233)-0xfc:04x},x
 iny
 inx
 bne Loop"""
   val=bytes(A.Asm.assemble(src,at)[0])
  else:
   a,b=(0xc23a,0xc237)if s==0xc133 else(0xc237,0xc23a)
   val=copy(moved(a),moved(b),at)
  assert len(val)==n
  result[s]=val
 return result
REPL=replacements()
BR=(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0)
def relocated(p,b,fn,lower,upper):
 x=bytearray(b)
 if len(b)==3:
  a=b[1]|b[2]<<8
  if lower<=a<upper:struct.pack_into('<H',x,1,fn(a))
 elif len(b)==2 and b[0]in BR:
  target=p+2+int.from_bytes(b[1:2],'little',signed=True)
  target=fn(target)if lower<=target<upper else target
  rel=target-(fn(p)+2);assert -128<=rel<128,(hex(p),rel)
  x[1]=rel&255
 return bytes(x)
def cursor(n):
 page,offset=divmod(n,1024);address=0xc00+offset
 return bytes((page-(len(pages)-17),address&255,address>>8))
def compact_header(header):
 assert len(header)==31806 and header[LO+0x30:LO+0x33]==bytes.fromhex('8c32c2')
 assert header[LO+0x10e:LO+0x111]==bytes.fromhex('bd6ec2')
 assert header[LO+0x13a:LO+0x13d]==cursor(len(header))
 code=header[LO:LO+OE-OS];out=bytearray();skip=0
 for p,b,t in ins(code,OS,OE):
  if p<skip:continue
  if p in REPL:
   out+=REPL[p];skip=next(e for s,e,n in CUTS if s==p);continue
  out+=relocated(p,b,moved,OS,OLDEND)
 assert len(out)==272
 out+=header[LO+OE-OS:];result=bytearray(header[:LO]+out)
 i=LO+moved(0xc23a)-OS;result[i:i+3]=cursor(len(result))
 assert len(result)==31772
 return bytes(result)
def expand_header(header,original):
 assert len(header)==31772 and header[LO+0x30:LO+0x33]==bytes.fromhex('8c10c2')
 assert header[LO+moved(0xc20e)-OS:LO+moved(0xc20e)-OS+3]==bytes.fromhex('bd4cc2')
 assert header[LO+moved(0xc23a)-OS:LO+moved(0xc23a)-OS+3]==cursor(len(header))
 code=header[LO:LO+moved(OE)-OS];out=bytearray();skip=0
 for p,b,t in ins(code,OS,moved(OE)):
  if p<skip:continue
  item=next((z for z in NEWCUTS if z[0]==p),None)
  if item:
   s,e,old_s,old_e=item
   assert code[s-OS:e-OS]==REPL[old_s]
   out+=original[LO+old_s-OS:LO+old_e-OS];skip=e;continue
  out+=relocated(p,b,unmoved,OS,moved(OLDEND))
 assert len(out)==306
 out+=header[LO+moved(OE)-OS:];result=bytearray(header[:LO]+out)
 i=LO+0xc23a-OS;result[i:i+3]=cursor(len(result))
 assert len(result)==31806
 return bytes(result)
def backing(image):
 return b''.join(image[P.Packet.CHR+p*1024:P.Packet.CHR+(p+1)*1024]for p in pages)
def parse(image):
 data=backing(image);marker=data[LO+0x30:LO+0x33]
 compact=marker==bytes.fromhex('8c10c2');assert compact or marker==bytes.fromhex('8c32c2'),marker.hex()
 n=31806-34*compact;table=31772-34*compact
 header=data[:n];tab=header[table:];assert len(tab)==34
 assert tuple(a|b<<8 for a,b in zip(tab[:17],tab[17:]))==pages[-17:]
 rows=tuple(struct.iter_unpack('<4H',header[table-32:table]))
 assert header[LO+8:LO+13]==bytes.fromhex('a0182030c1')
 packed,pos=P.split_packed(data,n,rows,L.ORDER)
 chunks=tuple(P.Packet.decode(a,b[3])for a,b in zip(packed,rows))
 assert data[pos:]==b'\xff'*(len(data)-pos)
 cookie=P.Packet.cookie(chunks,data[:pos]);assert image[P.Packet.COOKIE:P.Packet.COOKIE+16]==cookie
 return dict(header=header,rows=rows,packed=packed,chunks=chunks,cookie=cookie,used=pos,compact=compact)
def mount(image,header,packed,chunks):
 payload=header+b''.join(packed[i]for i in L.ORDER);assert len(payload)<=48128,len(payload)
 result=bytearray(image);cookie=P.Packet.cookie(chunks,payload)
 result[P.Packet.COOKIE:P.Packet.COOKIE+16]=cookie
 for i,p in enumerate(pages):
  at=P.Packet.CHR+p*1024;result[at:at+1024]=payload[i*1024:(i+1)*1024].ljust(1024,b'\xff')
 return bytes(result)

import check_shinobi_shared_epoch_1130 as E
R,N,W,B=E.R,E.N,E.W,E.B
Native=N.NesMPU
class Transport:
 def __init__(self,rows,chunks,cookie,packed):
  self.rows=rows;self.chunks=chunks;self.cookie=cookie;self.packed=packed;self.active=None;self.completed=[];self.imports=0;self.saves=0;self.steps=0
 def decoder(self,c):
  m=c.memory;index=L.ORDER[len(self.completed)];start,dst,count,size=self.rows[index]
  direct=min(count,0xdc00-start);addresses=list(range(start,start+direct))+list(range(0xc280,0xc280+count-direct))
  assert count==len(addresses)==len(set(addresses))
  assert bytes(m[k]for k in addresses)==self.packed[index],('packed entry',index)
  assert m.rawtags[1]==(1 if index==3 else 3)
  assert N.get(m,'CurrentBank')==m.rawtags[1]
  assert c.p&4 and N.get(m,'NmiDisable')&128
  assert N.get(m,'DisableScreenFlag') and N.get(m,'Mirror_PPUMASK')&0x18==0
  assert m.ram[2][0x1fe0]==m.ram[3][0x1fe0]==0
  ret=(m[0x100+((c.sp+1)&255)]+256*m[0x100+((c.sp+2)&255)]+1)&65535
  self.active=dict(index=index,dst=dst,size=size,cursor=0,writes=0,addresses=addresses,indices={v:i for i,v in enumerate(addresses)},ret=(ret,(c.sp+2)&255),bank=m.rawtags[1])
 def step(self,c):
  self.steps+=1;m=c.memory
  if c.pc==0xc000 and m.rawtags[2]==2:
   assert self.active is None and len(self.completed)<4
   self.decoder(c)
  elif self.active and(c.pc,c.sp)==self.active['ret']:
   a=self.active;assert a['writes']==a['size'] and a['cursor']==len(a['addresses']),(a['index'],a['writes'],a['cursor'])
   self.completed.append(dict(stream=a['index'],bank=a['bank'],packed=a['cursor'],decoded=a['writes'],wrapped_input=a['addresses'][-1]<a['addresses'][0]));self.active=None
  if c.pc==0xa000 and m.rawtags[1]==1 and len(self.completed)==4:
   assert self.active is None and bytes(m.ram[1][:len(self.chunks[3])])==self.chunks[3];self.imports+=1
  if c.pc==0xbbc1 and m.rawtags[1]==3 and len(self.completed)==4:
   assert self.imports and all(bytes(m.ram[b][0x1fe0:0x1ff0])==self.cookie for b in(2,3));self.saves+=1
monitor=None
class Bus(W.ControllerBus):
 def __getitem__(self,k):
  if monitor and monitor.active and isinstance(k,int):
   a=monitor.active;i=a['cursor']
   if i<len(a['addresses'])and a['addresses'][i]==k:a['cursor']+=1
  return super().__getitem__(k)
 def __setitem__(self,k,v):
  if monitor and monitor.active and isinstance(k,int):
   a=monitor.active;off=k-a['dst']
   if 0<=off<a['size']:
    overlap=a['indices'].get(k)
    assert overlap is None or overlap<a['cursor'],('Unread overwrite',a['index'],hex(k),overlap,a['cursor'])
    assert off==a['writes'] and v==monitor.chunks[a['index']][off],('Output',a['index'],off,a['writes'])
    a['writes']+=1
  super().__setitem__(k,v)
class CPU(Native):
 def step(self):
  if monitor:monitor.step(self)
  return super().step()
def cold_pair(raw,image):
 global monitor,old
 old=parse(raw);new=parse(image);r=raw;child=image
 models=[];proofs=[];bundle=W.Symbols.bundle()
 original_main=B.main_step
 def startup(m,pad,trace=None):return original_main(m,pad,trace or E.Cold())
 with patch.dict(R.ROSTER,{'PRINCE PERSIA':(29,1)}),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(B,'main_step',startup):
  for label,image,info in(('old',r,old),('compact',child,new)):
   monitor=Transport(info['rows'],info['chunks'],info['cookie'],info['packed'])
   m=R.start(image,bundle,'PRINCE PERSIA')
   assert len(monitor.completed)==4 and monitor.active is None and monitor.imports and monitor.saves,(label,monitor.completed,monitor.imports,monitor.saves)
   models.append(m);proofs.append(dict(label=label,completed=monitor.completed,imports=monitor.imports,saves=monitor.saves,steps=monitor.steps))
   print('HEADER_COLD_ONE',json.dumps(proofs[-1]),flush=True);monitor=None
 def equal_models(label):
  for bank in(2,3):models[1].ram[bank][0x1fe0:0x1ff0]=old['cookie']
  try:E.equal(*models,label)
  finally:
   for bank in(2,3):models[1].ram[bank][0x1fe0:0x1ff0]=new['cookie']
 equal_models('compact cold after cookie normalization')
 for pad in(0,1,0,8,0):
  for m in models:E.Shared.clear(m);original_main(m,pad,E.Cold())
  equal_models(('warm',pad))
 
 return dict(passed=True,rows=proofs,full_state_equal=True,warm_updates=5,ordered_PPU_equal=True,outputs=0)

import argparse
import prince_cold_header_compact_1130 as C
import compose_ff_validation_1130 as FF

def cold_seed(raw):
 """Ordinary Prince menu/start with actual four-stream decoder instrumentation.

 Returns (ready ControllerBus, small proof). Continue full updates with
 B.main_step(model,pad,E.Cold()); no files, fixtures or emulator are created.
 """
 global monitor
 info=C.inspect(raw)
 tracker=Transport(info['rows'],info['chunks'],info['cookie'],info['packed'])
 original_main=B.main_step
 def startup(m,pad,trace=None):return original_main(m,pad,trace or E.Cold())
 try:
  monitor=tracker
  with patch.dict(R.ROSTER,{'PRINCE PERSIA':(29,1)}),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(B,'main_step',startup),C.compatibility():
   model=R.start(raw,W.Symbols.bundle(),'PRINCE PERSIA')
  assert len(tracker.completed)==4 and tracker.active is None and tracker.imports and tracker.saves
  return model,dict(passed=True,ROM=H(raw),completed=tracker.completed,
   imports=tracker.imports,saves=tracker.saves,steps=tracker.steps,
   no_unread_input_overwritten=True)
 finally:monitor=None

def structure(raw):
 p=C.inspect(raw);h=p['header_bytes'];short=compact_header(h)
 assert short==C.inspect(C.transform(raw))['header_bytes']
 assert expand_header(short,h)==h
 # Every static code target is remapped. No branch/call enters an edited
 # fragment's interior; the only new interior edges are its bounded loops.
 jumps=[];relocations=[]
 for pc,b,text in ins(C.OLD_CODE,OS,OE):
  if len(b)==3 and b[0]in(0x20,0x4c):
   target=int.from_bytes(b[1:],'little');jumps.append((pc,target))
   if OS<=target<OLDEND:moved(target)
  elif len(b)==2 and b[0]in BR:
   target=pc+2+int.from_bytes(b[1:],'little',signed=True);jumps.append((pc,target));moved(target)
  if len(b)==3 and OS<=int.from_bytes(b[1:],'little')<OLDEND:
   relocations.append((pc,int.from_bytes(b[1:],'little'),moved(int.from_bytes(b[1:],'little'))))
 assert h[:LO]==short[:LO] and h[P.Packet.LOADER:LO]==C.BOOT
 assert len(h[LO+306:])==len(short[LO+272:])==77
 return dict(passed=True,old_code=H(C.OLD_CODE),new_code=H(C.NEW_CODE),
  old_header=len(h),new_header=len(short),saved=34,
  absolute_pointer_relocations=relocations,control_edges=jumps,
  no_interior_fragment_ingress=True,
  bootstrap_copy='Unchanged97B: copies512B toC100..C2FF; packed tail copied beyond header is dead, stage wrap remainsC280',
  decoder254=H(h[31072:31326]),asset_and_boot_prefix=H(h[:LO]),
  old_data=dict(SavedY=0xc232,Dest=0xc233,Count=0xc235,SavedCursor=0xc237,LiveCursor=0xc23a,Config=0xc23d,PageLo=0xc25d,PageHi=0xc26e),
  new_data=dict(SavedY=0xc210,Dest=0xc211,Count=0xc213,SavedCursor=0xc215,LiveCursor=0xc218,Config=0xc21b,PageLo=0xc23b,PageHi=0xc24c),
  initial_cursors=[C.cursor(len(h)).hex(),C.cursor(len(short)).hex()])

def fragment_abi():
 fields=(*range(0xc233,0xc25d),3,4,0xc0aa,0xc0ab)
 memory=[0]*65536
 oldcpu=MPU(memory=memory);newcpu=MPU(memory=memory)
 cases=0
 for start,end,n in CUTS:
  original=C.OLD_CODE[start-OS:end-OS]
  if start in(0xc133,0xc1c9):
   a,b=(0xc23a,0xc237)if start==0xc133 else(0xc237,0xc23a)
   current=copy(a,b,0x9000)
  elif start==0xc14d:
   current=A.Asm.assemble('ldx #$fe\nLoop:\n lda $c23d,y\n sta $bfac,x\n sta $05,x\n iny\n inx\n bne Loop',0x9000)[0]
  else:
   current=A.Asm.assemble('ldx #$fc\nLoop:\n lda $c23d,y\n sta $c137,x\n iny\n inx\n bne Loop',0x9000)[0]
  assert len(current)==n
  memory[0x8000:0x8000+len(original)]=original
  memory[0x9000:0x9000+len(current)]=current
  # All256 input status values, all256 byte values. Four native descriptor
  # rows occur equally, while each cursor/descriptor byte covers its domain.
  for flags in range(256):
   for byte in range(256):
    snapshots=[]
    for cpu,pc,code in((oldcpu,0x8000,original),(newcpu,0x9000,current)):
     for i,at in enumerate(fields):memory[at]=(byte+i*71)&255
     cpu.pc,cpu.a,cpu.x,cpu.y,cpu.p=pc,byte,(byte+29)&255,(byte&3)*8+(2 if start==0xc15f else 0),flags
     for _ in range(50):
      if cpu.pc==pc+len(code):break
      cpu.step()
     else:raise AssertionError(('Fragment bound',hex(start)))
     snapshots.append((tuple(memory[x]for x in fields),cpu.y,cpu.p&0x7d,cpu.a))
    assert snapshots[0][:3]==snapshots[1][:3],(hex(start),flags,byte)
    if start in(0xc14d,0xc15f):assert snapshots[0][3]==snapshots[1][3]
    cases+=1
 return dict(passed=True,cases=cases,statuses=256,byte_domain=256,
  live_memory_Y_CVIDBU_exact=True,
  dead='X overwritten by next bounded descriptor loop or SetPPU; A/NZ from cursor copies overwritten by LDA91/LDY SavedY/LDA Config; descriptorNZ overwritten by nextLDA',
  no_new_state=True,copy_arrays_disjoint=True,
  zero_page_wrap='XFE/FF withSTA05,X writes03/04; BFAC+X writesC0AA/C0AB',
  absolute_wrap='XFC..FF withSTAC137,X writesC233..C236 before relocation')

def guards(raw,image):
 count=0
 for value in(raw,image):
  info=C.inspect(value)
  for offset in range(C.WORKER,C.WORKER+info['code']):
   page,local=divmod(offset,1024);at=C.Packet.CHR+C.PAGES[page]*1024+local
   bad=bytearray(value);bad[at]^=1
   try:C.inspect(bytes(bad))
   except AssertionError:count+=1
   else:raise AssertionError(('Missing header byteguard',offset))
 assert count==578
 return dict(passed=True,mutated_worker_bytes=count)

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--output',type=Path)
 args=ap.parse_args()
 reference=Path('build/shared-small-math-1130/candidate.nes').read_bytes()
 raw=Path('build/shared-ff-validation-1130/candidate.nes').read_bytes()
 assert H(reference)=='92590755ef93bc8b2edc0fe20d099b401b9a87ba56e5bf0d7577e9757eb1140f'
 assert H(raw)==C.PARENT
 oldchild=C.transform(reference);image=C.compose(raw)
 assert H(oldchild)=='4946fa1f0587f9a1b35bb01471b905cd3a9837cd487659ec11e5f3ed7d8bc1b5'
 assert FF.inverse(raw)==reference and FF.compose(oldchild)==image and FF.inverse(image)==oldchild
 assert C.inverse(image)==raw and C.repack(image,C.extract(image)[0])==image
 assert C.repack(image,C.extract(image)[0],packed=C.inspect(image)['packed'],compact=False)==raw
 with C.compatibility():
  assert C.Pipe.extract(image)==C.extract(image)
 proof=dict(passed=True,source_only=True,parent=H(raw),candidate=H(image),
  retained_9259=dict(parent=H(reference),candidate=H(oldchild)),
  commutation=dict(FF_then_header_equals_header_then_FF=True,FF_inverse_recovers_9259_component=True),
  structure=structure(raw),fragments=fragment_abi(),byte_guards=guards(raw,image),
  packed=[H(x)for x in C.inspect(image)['packed']],decoded=[H(x)for x in C.extract(image)[0]],
  packed_sizes=[len(x)for x in C.inspect(image)['packed']],
  decoded_sizes=list(map(len,C.extract(image)[0])),rows=C.extract(image)[1],
  old_used=C.extract(raw)[3],new_used=C.extract(image)[3],remaining_capacity=C.CAPACITY-C.extract(image)[3],
  changed_extents=C.static_extents(raw),outputs=2 if args.output else 0)
 print('HEADER_STATIC '+json.dumps({k:proof[k]for k in('parent','candidate','old_used','new_used','remaining_capacity')}),flush=True)
 proof['retained_9259']['cold']=cold_pair(reference,oldchild)
 proof['current_f7_cold']=cold_pair(raw,image)
 proof['source_SHA256']={p.name:H(p.read_bytes())for p in(Path(C.__file__),Path(__file__))}
 if args.output:
  assert not args.output.exists()
  args.output.mkdir(parents=True)
  (args.output/'candidate.nes').write_bytes(image)
  (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
 print('PRINCE_COLD_HEADER '+json.dumps(dict(passed=True,candidate=H(image),receipt=H(json.dumps(proof,sort_keys=True).encode()),outputs=proof['outputs'])),flush=True)

if __name__=='__main__':main()

