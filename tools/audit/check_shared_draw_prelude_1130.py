"""Reproduce fixed-span shared draw ownership, native callers, OAM and ISR in memory."""

import sys,struct,json
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
sys.path.insert(0,'tools/audit')
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import check_shinobi_shared_epoch_1130 as E
import inspect_shared_header_pair_1130 as A
R,N,W,B=E.R,E.N,E.W,E.B
BASE=Path('build/shared-ff-validation-1130/candidate.nes')
raw=None;image=None;bundle=None;seeds={}
H=lambda v:sha256(v).hexdigest()
START,END=0xa155,0xa203
CUTS=((0xa185,0xa18e,5),(0xa192,0xa195,2),(0xa1af,0xa1b8,5),(0xa1c6,0xa1c9,0),(0xa1cc,0xa1de,32),(0xa1f6,0xa203,11))
def moved(a):
 for s,e,n in CUTS:assert not s<a<e,('interior',hex(a))
 return a-sum(e-s-n for s,e,n in CUTS if e<=a)
def off(a):return 16+4*8192+(a&8191)
def assemble():
 block=raw[off(START):off(END)]
 memory=[0]*65536;memory[START:END]=block;d=Disassembler(MPU(memory=memory))
 replacements={}
 gate='''sta $016a
 lda $6002
 cmp #2
 bne Foreign
 lda #$a1
 sta $016c
 lda #$be
 sta $016d
 lda #$cf
 jsr $015a
 jmp Done
Foreign:
 php
 plp
 ora #0
Done:
'''
 chooser='''lda $6c0b
 beq Store
 lda $6c07
Store:
 sta $06de'''
 for s,e,n in CUTS:
  text=gate if s==0xa1cc else chooser if s==0xa1f6 else f'bmi ${moved(0xa1c6):04x}' if s==0xa192 else '' if s==0xa1c6 else 'pha\njsr $a3f1\npla'
  data,_=A.Asm.assemble(text,moved(s));assert len(data)==n
  replacements[s]=data
 result=bytearray();pc=START
 while pc<END:
  if pc in replacements:
   result+=replacements[pc];pc=next(e for s,e,n in CUTS if s==pc);continue
  n,text=d.instruction_at(pc);v=bytearray(memory[pc:pc+n])
  if n==3:
   target=int.from_bytes(v[1:],'little')
   if START<=target<END:struct.pack_into('<H',v,1,moved(target))
  elif n==2 and v[0]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
   target=pc+2+int.from_bytes(v[1:2],'little',signed=True)
   newtarget=moved(target)if START<=target<END else target
   distance=newtarget-(moved(pc)+2);assert -128<=distance<=127
   v[1]=distance&255
  result+=v;pc+=n
 assert len(result)==END-START
 return bytes(result)

import sys,json
sys.path.insert(0,'tools/audit')
from pathlib import Path
from unittest.mock import patch
import check_shinobi_shared_epoch_1130 as E
import inspect_shared_header_pair_1130 as A
R,N,W,B=E.R,E.N,E.W,E.B

original=B.main_step
class Capture(E.Cold):
 def __init__(self):self.cpu=None
 def run(self,c,stop):
  for _ in range(3000000):
   if(c.pc,c.sp)==stop:return
   if c.pc==0xa1cc and c.memory.rawtags[1]==132 and self.cpu is None:self.cpu=E.Shared.clone(c)
   c.step()
  raise AssertionError('capture bound')
def startup(m,pad,trace=None):return original(m,pad,trace or E.Cold())
source='''sta $016a
 lda $6002
 cmp #2
 bne Foreign
 lda #$a1
 sta $016c
 lda #$be
 sta $016d
 lda #$cf
 jsr $015a
 jmp Done
Foreign:
 php
 plp
 ora #0
Done:
'''
code,_=A.Asm.assemble(source,0x5900);assert len(code)==32
def execute(seed,new,p,a):
 c=E.Shared.clone(seed);m=c.memory
 c.pc=0x5900 if new else 0xa1cc
 m[0x5900:0x5900+len(code)]=code;c.p=p;c.a=a;c.processorCycles=0
 end=0x5900+len(code)if new else 0xa1de;sp=c.sp
 for _ in range(1000000):
  if(c.pc,c.sp)==(end,sp):return c
  assert m[c.pc],('BRK',hex(c.pc));c.step()
 raise AssertionError('leaf bound')

LOOP_SOURCE='''Init:
 lda #23
 sta $0b
 lda $06e0
 clc
 adc #19
 cmp #24
 bcc InitialReady
 sbc #24
InitialReady:
 sta $06e0
 lda $0e
 lsr
 lda $06e0
 bcs PositiveLoop
NegativeLoop:
 sec
 sbc #13
 bcs NegativeReady
 adc #24
NegativeReady:
 beq NegativeFirebars
 tay
 ldx $06e1,y
 beq NextNegative
 cpx #$fc
 bcs NextNegative
 pha
 jsr $a3f1
 pla
NextNegative:
 dec $0b
 bpl NegativeLoop
 bmi LoopEnded
NegativeFirebars:
 jsr $a261
 lda #0
 beq NextNegative
PositiveFirebars:
 jsr $a261
 lda #0
 beq NextPositive
PositiveLoop:
 clc
 adc #13
 cmp #24
 bcc PositiveReady
 sbc #24
PositiveReady:
 beq PositiveFirebars
 tay
 ldx $06e1,y
 beq NextPositive
 cpx #$fc
 bcs NextPositive
 pha
 jsr $a3f1
 pla
NextPositive:
 dec $0b
 bpl PositiveLoop
LoopEnded:
 sta $06e0
'''

import copy,re,argparse
import compose_shared_draw_prelude_1130 as C
COHORTS={'BASS':(9,0),'SAMUS ARAN':(2,0),'ROGUE DAWN':(2,1),'MEGA MAN':(1,0),'PROTO MAN':(1,1),
 'FF FIGHTER':(21,0),'FF WHITE MAGE':(21,1),'FF BLACK MAGE':(21,2),'FF THIEF':(21,3),'SHINOBI':(10,1),
 'PRINCE PERSIA':(29,1),'SIMON BELMONT':(5,0),'GRANT':(5,1),'SYPHA':(5,2),'ALUCARD':(5,3),
 'VIC VIPER':(17,0),'OCTOPUS':(17,1),'TWINBEE':(17,2),'PENTAROU':(17,3),
 'DONKEY KONG':(27,0),'DONKEY KONG JR':(27,1),'MINI MARIO':(0,8),
 'HULK HOGAN':(28,0),'TED DIBIASE':(28,1),'BAM BAM BIGELOW':(28,2),'HONKY TONK MAN':(28,3),
 'RANDY SAVAGE':(28,4),'ANDRE THE GIANT':(28,5),'RASH':(23,0),'ZITZ':(23,1)}
def ready(name,watch=False):
 if name not in seeds:
  with patch.dict(R.ROSTER,COHORTS),patch.object(B,'main_step',startup):
   seeds[name]=R.start(raw,bundle,name)
 value=N.fork(seeds[name])
 if watch:
  copy_to=list.__new__(Watch);list.extend(copy_to,list.__iter__(value))
  for k,v in value.__dict__.items():setattr(copy_to,k,v if k=='bundle'else copy.deepcopy(v))
  value=copy_to
 return value
def main_profiles():
 rows=[]
 class Context(E.Cold):
  def __init__(self):self.wait=False;self.calls=0
  def run(self,c,stop):
   for _ in range(2500000):
    if(c.pc,c.sp)==stop:
     assert not self.wait
     return
    if self.wait:
     assert c.pc==0xa1f5 and c.memory.rawtags[1]==128,'Fixed86AC targets OBJECT bank0, not bank4'
     self.wait=False;self.calls+=1
    if c.pc==0x86ac:
     assert c.memory.rawtags[0]==254 and c.memory.rawtags[1]==128 and c.memory[0x145]==128
     self.wait=True
    assert c.memory[c.pc],('Main context BRK',hex(c.pc));c.step()
   raise AssertionError('Main context bound')
 contexts=0
 with patch.dict(R.ROSTER,COHORTS),patch.object(B,'main_step',startup):
  for name in COHORTS:
   models=[ready(name),R.start(image,bundle,name)]
   E.equal(*models,(name,'ordinary cold menu/start'))
   cycles=[0,0]
   for pad in(0,1,129,1,64,64,0):
    for j,m in enumerate(models):
     E.Shared.clear(m);t=Context();cycles[j]+=original(m,pad,t)[0];contexts+=t.calls
    E.equal(*models,(name,pad,'whole Main+normal NMI'))
   row=dict(name=name,updates=7,cycles=cycles,saved=cycles[0]-cycles[1])
   assert row['saved']>=0,row;rows.append(row)
   print('DRAW_MAIN '+json.dumps(row),flush=True)
  models=[]
  for code in(raw,image):
   m=N.fork(seeds['VIC VIPER']);m.bundle=dict(m.bundle,raw=code)
   for window,tag in enumerate(tuple(m.rawtags)):
    if tag&128:m.raw_page(window,tag)
   m[0x5dad]=1;m[0x5dae]=0;models.append(m)
  cycles=[0,0]
  for pad in(0,1,64,0):
   for j,m in enumerate(models):
    E.Shared.clear(m);t=Context();cycles[j]+=original(m,pad,t)[0];contexts+=t.calls
   E.equal(*models,('ViperAuto',pad))
  rows.append(dict(name='ViperAuto',updates=4,cycles=cycles,saved=cycles[0]-cycles[1]))
 return dict(passed=True,rows=rows,total_updates=sum(r['updates']for r in rows),fixed_86AC_bank0_contexts=contexts,
  whole_native_SMC_WRAM_CHR_mapping_ordered_PPU_exact=True)
def assembly_proof():
 # Derive the unchanged backend and the two caller restorations from original
 # current bytes, then assemble the store-preserving parity-block reflow.
 tail=assemble()
 prefix,labels=A.Asm.assemble(LOOP_SOURCE,START)
 assert START+len(prefix)==0xa1bd and labels['LoopEnded']==C.NEW_EXIT
 value=prefix+tail[len(prefix):]
 assert value==C.NEW
 assert value[0xa1bd-START:]==tail[0xa1bd-START:]
 return dict(passed=True,labels=labels,worker_SHA256=H(value),
  backend_A1BD_through_A208_byte_exact_reused=True,
  old_preimage=C.OLD.hex(),new_preimage=C.NEW.hex(),
  old_loop_exit=C.observer_layout(raw),new_loop_exit=C.observer_layout(image),
  no_new_state_or_allocation=True)

def ownership():
 C.guards(raw)
 ops=set(bytes.fromhex('ad bd b9 cd dd d9 2d 3d 39 0d 1d 19 4d 5d 59 6d 7d 79 ed fd f9 2c ac ae bc be 8d 9d 99 8c 8e ce ee 0e 2e 4e 6e'))
 refs=[]
 for bank in range(128):
  data=raw[16+bank*8192:16+(bank+1)*8192]
  for i in range(8190):
   if data[i]in ops and data[i+1:i+3]==bytes.fromhex('e006'):
    refs.append((bank,0xa000+i,data[i:i+3].hex()))
 expected=[(4,p)for p in(0xa03c,0xa048,0xa04e,0xa159,0xa165,0xa16b,0xa185,0xa18b,0xa1af,0xa1b5,0xa1c6,0xb840)]
 expected += [(39,0xae62),(40,0xa250),(43,0xbcdf),(53,0xa0e0),(63,0xa640),(75,0xa42a),(81,0xa79f),(85,0xafab),(91,0xbbf6),(97,0xabcb),(118,0xb531),(125,0xbbcc),(127,0xbbcc)]
 assert [(b,p)for b,p,_ in refs]==expected,refs
 assets=[]
 for bank in(39,40,43,53):
  path=Path(f'audio/expanded/playlist-{bank-39:02x}.bin');data=path.read_bytes()
  assert raw[16+bank*8192:16+(bank+1)*8192]==data
  assets.append(dict(bank=bank,path=str(path),SHA256=H(data)))
 path=Path('audio/bass/water-shield.dmc');data=path.read_bytes()
 for bank in(125,127):
  start=0x1b8a if bank==125 else 0x1140
  source_start=start-0x1140
  assert raw[16+bank*8192+start:16+bank*8192+0x1e11]==data[source_start:]
  assets.append(dict(bank=bank,path=str(path),SHA256=H(data),matched_start=start,source_offset=source_start,bytes=len(data)-source_start))
 # Other apparent reads straddle current CPX#6 operands/branch bytes.
 boundaries=((63,0xa63d,'e008f06ee006f06a'),(75,0xa428,'bd035de0069002'),
  (81,0xa79e,'a60de006b00a'),(85,0xafaa,'a60de006b038'),
  (118,0xb52b,'ad0260c919d04de006b049'))
 for bank,pc,hexdata in boundaries:
  value=bytes.fromhex(hexdata);at=16+bank*8192+(pc&8191)
  assert raw[at:at+len(value)]==value,(bank,hex(pc),'current instruction boundary')
 native=raw[off(0xa000):off(0xa000)+8192]
 near=[(0xa000+i,int.from_bytes(native[i+1:i+3],'little'))for i in range(8190)
       if native[i]in(0x20,0x4c)and START<=int.from_bytes(native[i+1:i+3],'little')<END and not START<=0xa000+i<END]
 assert near==[(0xa08a,0xa1c6),(0xa114,0xa155),(0xa142,0xa155)],near
 relative=[]
 for i in range(8191):
  if native[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
   target=0xa000+i+2+int.from_bytes(native[i+1:i+2],'little',signed=True)
   if START<=target<END and not START<=0xa000+i<END:relative.append((0xa000+i,target))
 assert not relative
 far=[]
 for bank in range(128):
  data=raw[16+bank*8192:16+(bank+1)*8192]
  for i in range(8174):
   if data[i]==data[i+5]==data[i+10]==0xa9 and data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==132:
    pc=data[i+1]|data[i+6]<<8
    ordinary=data[i+12]in(0x20,0x4c)and data[i+13:i+15]==bytes.fromhex('5a01')
    prepared=data[i+12:i+15]==bytes.fromhex('8d6201')and data[i+15]in(0x20,0x4c)and data[i+16:i+18]==bytes.fromhex('5d01')
    if START<=pc<END and(ordinary or prepared):far.append((bank,0xa000+i,pc))
 assert not far
 public=raw[16+79*8192:16+80*8192];pub=[]
 for row in range(144):
  ix=public[0x1975+row];tag=public[0x1a33+ix];pc=public[0x18e5+row]|public[0x1a05+ix]<<8
  if tag==132 and START<=pc<END:pub.append((row,pc))
 assert not pub
 fixed=[]
 for bank in(126,127):
  data=raw[16+bank*8192:16+(bank+1)*8192]
  for i in range(8190):
   target=int.from_bytes(data[i+1:i+3],'little')
   if data[i]in(0x20,0x4c)and START<=target<END:fixed.append((bank,(0x8000 if bank==126 else 0xe000)+i,target))
 assert fixed==[(126,0x86ac,0xa1f5)],fixed
 assert W.address(bundle,'GuestPostEnemyCollision')==0xa1f5 and W.location(bundle,'GuestPostEnemyCollision')==517
 expected=bytes.fromhex('8d4401ad450148a9808d45018d1551ad4401207b83a200860d2060a2bd0d01f003206989e8e006d0ee')
 assert raw[C.off(0x83b2,126):C.off(0x83b2,126)+len(expected)]==expected
 paths=(Path('src/metasprite_engine.s'),Path('src/megaman_weapons.s'),Path('src/memory.s'))
 declared=[]
 for p in Path('src').rglob('*'):
  if p.is_file()and p.suffix in('.s','.inc')and 'SpriteShuffleOffset'in p.read_text(errors='replace'):declared.append(p.as_posix())
 assert set(declared)==set(p.as_posix()for p in paths)
 return dict(passed=True,all_native_absolute_operand_candidates=refs,
  native_semantic_reads='Only bank4 shuffle loops and MmReserveBegin; before/after saved-callee intervals. Indexed/indirect descendants and actual vectors are additionally guarded on effective address6E0 in occupied/ISR tests.',
  noncode_asset_proofs=assets,other_current_instruction_boundaries=boundaries,
  near_ingress=near,external_relative=relative,ordinary_prepared_far=far,public144_interior=pub,
  fixed_near_aliases=fixed,fixed_alias_scope='86AC calls bank0 A1F5 GuestPostEnemyCollision in the held far-OBJECT frame; actual Main contexts asserted',
  source_symbol_closure=declared,
  indexed_native_writer_candidates=[(91,0xbbf6),(97,0xabcb)],
  no_invariant_claim_for_other_writers='Final native store retained; all256 phase bytes tested. No orphan span reused.',
  source_paths_and_SHA256={str(p):H(p.read_bytes())for p in(*paths,Path('src/roll_fast_render.s'),Path('src/mmc5.s'),Path('src/samus_weapons.s'),Path('src/rogue_dawn_host_weapons.s'),Path('src/bass_source_sfx.s'))})
def foreign_domain():
 with patch.object(B,'main_step',startup):
  m=ready('BASS');t=Capture();original(m,0,t)
  cpus=[E.Shared.clone(t.cpu),E.Shared.clone(t.cpu)]
  for c in cpus:c.memory[0x5900:0x5900+len(code)]=code
  count=0
  for owner in range(256):
   if owner==2:continue
   for p in range(256):
    results=[]
    for j,c in enumerate(cpus):
     mem=c.memory;N.put(mem,SelectedCharacter=owner);E.Shared.clear(mem)
     c.pc=0x5900 if j else 0xa1cc;c.sp=t.cpu.sp;c.a=(owner+p)&255;c.x=p^0x9b;c.y=owner^0x71;c.p=p;c.processorCycles=0
     end=0x5900+len(code)if j else 0xa1de
     for step in range(200):
      if c.pc==end and c.sp==t.cpu.sp:break
      c.step()
     else:raise AssertionError(('foreign bound',owner,p,j))
     assert not mem.ram_writes
     assert all(0x100<=at<0x200 or at==0x5115 for at,val in mem.writes),(owner,p,j,'foreign writes',mem.writes)
     results.append((c.a,c.x,c.y,c.p,c.sp))
    expected=(p&0x4c)|0x30|(owner&0x80)|(2 if owner==0 else 0)|(owner>=2)
    assert results[0]==results[1]==(owner,p^0x9b,owner^0x71,expected,t.cpu.sp),(owner,p,results,expected)
    count+=1
  return dict(passed=True,cases=count,owners=255,statuses=256,AXYP_SP_exact=True,no_application_or_WRAM_writes=True)
scenarios=('empty','beam1','beam2','beam3','beam4','beam5','beam6','bombs','explosion','mixed','death','deathpit','fullOam','unready2','unready3','inactive0','inactive7','inactive9','inactive11','inactive255','timer','pause','variant255')
def mutate(m,scene):
 for i in range(3):
  for field,value in(('SmShotType',int(scene[4]) if scene.startswith('beam') else 1 if scene=='mixed' else 0),('SmShotImpact',i&1),('SmShotDir',(1,2,3)[i]),('SmShotX',80+i*16),('SmShotPage',0),('SmShotY',104+i*24),('SmBombAge',(3,57,58)[i] if scene in('bombs','mixed') else (59,65,80)[i] if scene=='explosion' else 0),('SmBombX',90+i*16),('SmBombPage',0),('SmBombY',170)):
   m[W.address(m.bundle,field)+i]=value
 if scene in('death','deathpit'):N.put(m,MmDeathFlag=1,MmDeathAge=8,MmDeathPit=int(scene=='deathpit'))
 if scene=='fullOam':N.put(m,CurrentOAMOffset=252,GuestOamRotationActive=1,RgOamRotation=248)
 if scene.startswith('unready'):m.ram[int(scene[-1])][0x1fe0:0x1ff0]=bytes(16)
 if scene.startswith('inactive'):N.put(m,GameEngineSubroutine=int(scene[8:]))
 if scene=='timer':N.put(m,TimerControl=1)
 if scene=='pause':N.put(m,GamePauseStatus=1)
 if scene=='variant255':m[0x5fee]=255
def owned_domain():
 rows=[]
 with patch.dict(R.ROSTER,{'ROGUE DAWN':(2,1)}),patch.object(B,'main_step',startup):
  for name in('SAMUS ARAN','ROGUE DAWN'):
   m=ready(name);t=Capture();original(m,0,t);assert t.cpu;cases=0;costs=set()
   for scene in scenarios:
    cpus=[E.Shared.clone(t.cpu),E.Shared.clone(t.cpu)]
    for c in cpus:c.memory[0x5900:0x5900+len(code)]=code;mutate(c.memory,scene)
    for p in range(256):
     for j,c in enumerate(cpus):
      mem=c.memory;E.Shared.clear(mem);c.pc=0x5900 if j else 0xa1cc
      c.sp=t.cpu.sp;c.a=(p*71+3)&255;c.x=p^0x9b;c.y=p^0x71;c.p=p;c.processorCycles=0
      end=0x5900+len(code)if j else 0xa1de
      for step in range(3000000):
       if(c.pc,c.sp)==(end,t.cpu.sp):break
       assert mem[c.pc],('owned BRK',name,scene,p,hex(c.pc));c.step()
      else:raise AssertionError(('owned bound',name,scene,p))
     left,right=cpus
     regs=lambda c:(c.a,c.x,c.y,c.p,c.sp)
     assert regs(left)==regs(right),(name,scene,p,regs(left),regs(right))
     so,sn=E.Shared.state(left.memory),E.Shared.state(right.memory)
     assert so[:1]+so[2:]==sn[:1]+sn[2:],(name,scene,p,'application/maps/WRAM')
     assert left.memory.ppu_log==right.memory.ppu_log,(name,scene,p,'PPU')
     assert [(a,v)for a,v in left.memory.writes if 0x200<=a<0x300]==[(a,v)for a,v in right.memory.writes if 0x200<=a<0x300]
     costs.add((left.processorCycles,right.processorCycles));cases+=1
    print('DRAW_OWNER2_SCENE',json.dumps(dict(name=name,scene=scene,cases=256)),flush=True)
   rows.append(dict(name=name,cases=cases,scenes=len(scenarios),all_P=True,cycles=sorted(costs),AXYP_SP_application_WRAM_maps_PPU_OAM_exact=True))
 return dict(passed=True,rows=rows,total_cases=sum(r['cases']for r in rows))
def rotation_domain():
 
 memory_old=[0]*65536;memory_new=[0]*65536
 memory_old[0xa000:0xc000]=raw[off(0xa000):off(0xa000)+8192]
 memory_new[0xa000:0xc000]=image[off(0xa000):off(0xa000)+8192]
 a=MPU(memory=memory_old);b=MPU(memory=memory_new);count=0
 for p in range(256):
  for active in(0,1,128,255):
   for start in range(256):
    for mem in(memory_old,memory_new):mem[0x6c0b]=active;mem[0x6c07]=start;mem[0x6e1]=(p+start)&255
    for c,pc in((a,0xa1f6),(b,moved(0xa1f6))):
     c.pc,c.a,c.x,c.y,c.p,c.sp=pc,91,71,109,p,224
     for _ in range(10):
      if c.pc==0xa208:break
      c.step()
     else:raise AssertionError('rotation bound')
    assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(p,active,start,'rotation plusfollowingLDY/LDX')
    assert memory_old[0x6de]==memory_new[0x6de]
    count+=1
 return dict(passed=True,cases=count,through_LDY0_LDXObject_toA208=True,AXYP_SP_Cursor_exact=True)
def stubbed(variant,phase,parity,mode,flags):
 m=[0]*65536;m[0xa000:0xc000]=variant[off(0xa000):off(0xa000)+8192]
 m[0x6e0]=phase;m[14]=parity
 for i in range(1,24):m[0x6e1+i]=0 if mode==0 else 0xfc if mode==1 else i if mode==2 else (0 if i%3 else 0x67)
 c=MPU(memory=m,pc=START);c.a,c.x,c.y,c.p,c.sp=83,7,91,flags,224
 end=0xa1c9 if variant is raw else 0xa1bd
 events=[]
 for step in range(3000):
  if c.pc==end:
   return (c.a,c.x,c.y,c.p,c.sp,m[0x6e0],m[11],tuple(events))
  if c.pc==0xa3f1:
   events.append((c.a,c.x,c.y,c.p))
   c.a=(phase+7)&255;c.x=71;c.y=109;c.p=(flags^0x5b)&255
   c.pc=(c.stPopWord()+1)&65535
  elif c.pc==0xa261:
   events.append(('world',))
   c.a,c.x,c.y,c.p=85,103,201,flags^0x31;c.pc=(c.stPopWord()+1)&65535
  else:c.step()
 raise AssertionError(('stub loop bound',phase,parity,mode,flags,hex(c.pc)))
def loop_domain():
 count=0
 for phase in range(256):
  for parity in range(2):
   for mode in range(4):
    for flags in(0,1,4,8,0x40,0x61,0x80,255):
     left,right=stubbed(raw,phase,parity,mode,flags),stubbed(image,phase,parity,mode,flags)
     assert left==right,(phase,parity,mode,flags,left,right)
     count+=1
 return dict(passed=True,cases=count,phases=256,parities=2,occupancy_modes=4,all_final_registers_phase_loopcount_and_actor_order_exact=True)
 
from collections import Counter
BaseBus=W.ControllerBus
class Watch(BaseBus):
 forbid_shuffle=False
 def __getitem__(self,key):
  assert not(self.forbid_shuffle and key==0x6e0),('Intermediate6E0 read',getattr(self,'point',None))
  return super().__getitem__(key)
 def __setitem__(self,key,value):
  assert not(self.forbid_shuffle and key==0x6e0),('Intermediate6E0 write',getattr(self,'point',None))
  return super().__setitem__(key,value)
cuts={};deepest={};counts=Counter();minima=[255,255]
def finish_draw(c,stop,new,collect=False):
 m=c.memory;child=getattr(m,'child_return',None);minimum=255;localcalls=0
 calls=(0xa184,0xa1b2,0xa099)if new else(0xa188,0xa1b2,0xa099)
 after={calls[0]+3,calls[1]+3}
 for steps in range(500000):
  if(c.pc,c.sp)==stop:
   assert not m.forbid_shuffle and child is None
   return minimum,localcalls
  bank=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
  m.point=(bank,c.pc);minimum=min(minimum,c.sp)
  if child and(c.pc,c.sp)==child:
   m.forbid_shuffle=False;child=None;m.child_return=None
  begin=bank==132 and c.pc in calls
  if collect and new:
   watched=bank==132 and START<=c.pc<END
   if watched:
    key=(c.pc,c.p&4)
    if key not in cuts or c.sp<cuts[key][0].sp:
     cuts[key]=(E.Shared.clone(c),stop)
   if child:
    which=child[0]
    if which not in deepest or c.sp<deepest[which][0].sp:deepest[which]=(E.Shared.clone(c),stop)
  assert m[c.pc],('DrawBRK',hex(c.pc),bank)
  sp=c.sp;pc=c.pc;c.step()
  if begin:
   assert child is None
   child=(pc+3,sp);m.child_return=child;m.forbid_shuffle=True;localcalls+=1
 raise AssertionError(('Drawbound',hex(c.pc)))
def draw_case(seed,scene,phase,frame,cursor,active=1,entry=START):
 result=[];writes=[]
 for new,code in((False,raw),(True,image)):
  c=N.NesMPU(memory=N.fork(seed),pc=START);c=E.Shared.clone(c,code);m=c.memory
  m.raw_page(1,132);N.put(m,CurrentBank=132,CurrentOAMOffset=cursor,SpriteShuffleOffset=phase,
   FrameCounter=frame,GuestOamRotationActive=active,RgOamRotation=248)
  meta=W.address(m.bundle,'ObjectMetasprite');m[meta:meta+24]=bytes(24)
  occupied=0 if scene in('zero','firebar','small_lift') else 1 if scene=='one' else 23
  for i in range(1,occupied+1):
   m[meta+i]=0xfc if scene=='invalid' else 0x67+(i&1)
   for name,value in(('PlayerFacingDir',1+(i&1)),('SprObject_X_Position',100+i%4*16),
    ('SprObject_PageLoc',0),('SprObject_Y_Position',160),('SprObject_Y_HighPos',1),
    ('SprObject_SprAttrib',0x20),('ObjectVerticalFlip',0)):
    m[W.address(m.bundle,name)+i]=value
  if scene=='dead':N.put(m,MmDeathFlag=1,MmDeathAge=8)
  if scene in('firebar','small_lift'):
   slot=0;ident=0x1b if scene=='firebar' else 0x2b
   N.put(m,AreaPointer=0x62,WorldNumber=1,ObjectOffset=slot)
   for field,value in(('Enemy_ID',ident),('Enemy_Flag',1),('Enemy_State',0),
    ('Enemy_X_Position',110),('Enemy_PageLoc',0),('Enemy_Y_Position',112),('Enemy_Y_HighPos',1)):
    m[W.address(m.bundle,field)+slot]=value
   N.invoke(m,'InitEnemyObject',x=slot)
   if scene=='firebar':N.invoke(m,'ProcFirebar',x=slot)
   m.raw_page(1,132);N.put(m,CurrentBank=132)
  c.pc,c.a,c.x,c.y,c.p,c.sp=entry,83,7,91,0x20,224;c.stPushWord(0x5aff);E.Shared.clear(m)
  low,called=finish_draw(c,(0x5b00,224),new,collect=phase==7)
  minima[int(new)]=min(minima[int(new)],low);counts['calls_'+str(new)]+=called
  result.append(c);writes.append([(a,v)for a,v in m.writes if 0x200<=a<0x300])
 a,b=result
 assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(scene,phase,frame,cursor,'regs')
 E.equal(a.memory,b.memory,('draw',scene,phase,frame,cursor,active))
 assert writes[0]==writes[1],(scene,'OAM')
 assert bytes(a.memory[0x100+a.sp+1:0x200])==bytes(b.memory[0x100+b.sp+1:0x200])
 counts['cases']+=1
 return a.processorCycles-b.processorCycles
def occupied():
 bundle=W.Symbols.bundle();orig=B.main_step;rows=[]
 def startup(m,pad,trace=None):return orig(m,pad,trace or E.Cold())
 cohorts={'BASS':(9,0),'SAMUS ARAN':(2,0),'ROGUE DAWN':(2,1),'FF FIGHTER':(21,0),'SHINOBI':(10,1),
  'GRANT':(5,1),'VIC VIPER':(17,0),'DONKEY KONG':(27,0),'HULK HOGAN':(28,0),'RASH':(23,0)}
 with patch.object(W,'ControllerBus',Watch),patch.object(B,'main_step',startup),patch.dict(R.ROSTER,cohorts):
  for name in cohorts:
   seed=ready(name,watch=True);save=Counter()
   read_ops=set(bytes.fromhex('ad bd b9 cd dd d9 2d 3d 39 0d 1d 19 4d 5d 59 6d 7d 79 ed fd f9 2c ac ae bc be'))
   aliases=[(bank,hex(0xa000+i if bank==1 else 0xc000+i),code[i:i+3].hex())for bank,code in enumerate(seed.ram) if bank in(1,2,3)for i in range(8190)if code[i]in read_ops and bytes(code[i+1:i+3])==bytes.fromhex('e006')]
   print('DRAW_READY_WRAM_6E0',json.dumps(dict(name=name,aliases=aliases)),flush=True)
   for frame in(40,41):
    for cursor in(0,252):
     for scene in('zero','one','full','invalid','dead','firebar','small_lift'):
      save[draw_case(seed,scene,7,frame,cursor)]+=1
   if name=='BASS':
    for phase in range(24):
     for frame in(40,41):
      for scene in('zero','one','full'):save[draw_case(seed,scene,phase,frame,248 if phase&1 else 0,phase&1)]+=1
   if name=='BASS':
    for frame in(40,41):
     for phase in(0,7,23):
      for scene in('zero','one','full','firebar','small_lift'):
       save[draw_case(seed,scene,phase,frame,248,entry=0xa038)]+=1
   rows.append(dict(name=name,cases=sum(save.values()),savings=dict(save),ready_WRAM_6E0_aliases=aliases))
   print('DRAW_OCCUPIED',json.dumps(rows[-1]),flush=True)
 return dict(passed=True,rows=rows,counts=dict(counts),minimumSP=minima,cuts=len(cuts),deepest=len(deepest),no_nested_6E0_reads_or_writes=True)


def safe_equal(a,b,label):
 flags=a.forbid_shuffle,b.forbid_shuffle
 a.forbid_shuffle=b.forbid_shuffle=False
 try:E.equal(a,b,label)
 finally:a.forbid_shuffle,b.forbid_shuffle=flags
def interrupts():
 vectors=Counter();effects=Counter();minimum=255;nmi_deep={};samples=list(cuts.values())+list(deepest.values())
 def view(c):
  m=c.memory
  return((c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),
   bytes(m[0x15a:0x17b]),bytes(m[3:13]),tuple(m.rawtags),tuple(map(bytes,m.ram)))
 def until(c,stop,nested=False):
  nonlocal minimum
  for step in range(100000):
   if(c.pc,c.sp)==stop:return
   minimum=min(minimum,c.sp)
   if nested and not c.p&4:
    tag=c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
    key=(tag,c.pc)
    if key not in nmi_deep or c.sp<nmi_deep[key].sp:
     if len(nmi_deep)<40:nmi_deep[key]=E.Shared.clone(c)
   assert c.memory[c.pc],('ISRBRK',hex(c.pc));c.step()
  raise AssertionError(('ISRbound',hex(c.pc)))
 for original,stop in samples:
  for kind in('NMI','IRQ'):
   if kind=='IRQ'and original.p&4:continue
   c=E.Shared.clone(original);parent=E.Shared.clone(original,raw);reference=E.Shared.clone(original)
   for z in(c,parent,reference):N.put(z.memory,NmiDisable=255);E.Shared.clear(z.memory)
   before=view(c);point=c.pc,c.sp;expected=list(before)
   for shadow,port,window in((0x145,0x5115,1),(0x7da1,0x5116,2)):
    if bytes(c.memory[c.pc:c.pc+3])==bytes((0x8d,port&255,port>>8)):
     assert c.a==c.memory[shadow]
     maps=list(expected[4]);maps[window]=c.memory[shadow];expected[4]=tuple(maps)
   for z in(c,parent):
    z.nmi()if kind=='NMI' else z.irq();until(z,point,nested=z is c and kind=='NMI')
   assert view(c)==view(parent),(kind,hex(original.pc),'pairedISR')
   safe_equal(c.memory,parent.memory,(kind,hex(original.pc),'pairedISRstate'))
   assert c.memory.writes==parent.memory.writes and c.memory.ram_writes==parent.memory.ram_writes
   assert view(c)==tuple(expected),(kind,hex(original.pc),'foreground')
   # Only exact parent-matched native ISR-owned effects are copied into the
   # uninterrupted reference. Foreground ZP/stack/SMC/WRAM was checked above.
   saved_forbid=c.memory.forbid_shuffle,reference.memory.forbid_shuffle
   c.memory.forbid_shuffle=reference.memory.forbid_shuffle=False
   for at in(*range(0x17b),*range(0x200,0x800),*range(0x5c00,0x8000)):
    if c.memory[at]!=reference.memory[at]:
     reference.memory[at]=c.memory[at];effects[kind,at]+=1
   reference.memory.ppuctrl=c.memory.ppuctrl
   c.memory.forbid_shuffle,reference.memory.forbid_shuffle=saved_forbid
   E.Shared.clear(c.memory);E.Shared.clear(reference.memory)
   finish_draw(c,stop,True);finish_draw(reference,stop,True)
   assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==(reference.a,reference.x,reference.y,reference.p,reference.sp,reference.pc),(kind,'continuationregs')
   safe_equal(c.memory,reference.memory,(kind,hex(original.pc),'fullDrawAllcontinuation'))
   vectors[kind]+=1
 for sample in nmi_deep.values():
  c=E.Shared.clone(sample);parent=E.Shared.clone(sample,raw);point=c.pc,c.sp;before=view(c)
  for z in(c,parent):E.Shared.clear(z.memory);z.irq();until(z,point)
  assert view(c)==view(parent)==before,('nestedIRQ',point)
  safe_equal(c.memory,parent.memory,('nestedIRQ',point));vectors['nestedIRQ']+=1
 return dict(passed=True,cuts=len(samples),vectors=dict(vectors),minimum_ISR_SP=minimum,
  foreground_and_full_continuation_exact=True,actual_parent_matched_effects=[(kind,hex(at),n)for(kind,at),n in sorted(effects.items())])


def qualify(parent):
 global raw,image,bundle
 raw=parent;assert H(raw)==C.PARENT
 image=C.compose(raw);bundle=W.Symbols.bundle()
 assert C.inverse(image)==raw
 proof=dict(passed=True,parent=H(raw),candidate=H(image),source_only=True,outputs=0,
  exact_scope='Only existing nativePRG4 A155..A203 and A08A operand. All actors/parser visits retained. Final shuffle store retained. Every other native byte and all CHR/cookies/packets remain exact.',
  assembly=assembly_proof(),ownership=ownership())
 proof['full_Main']=main_profiles()
 proof['foreign_owner_P']=foreign_domain()
 proof['owned_Samus_Rogue_P']=owned_domain()
 proof['rotation_following_XPY']=rotation_domain()
 proof['all_phase_loop']=loop_domain()
 proof['occupied']=occupied()
 proof['interrupts']=interrupts()
 assert C.inverse(image)==raw
 changes={i for at,old,new in C.edits()for i in range(at,at+len(old))}
 assert all(a==b or i in changes for i,(a,b)in enumerate(zip(raw,image)))
 proof['all_unowned_bytes_and_CHR_exact']=True
 return image,proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--output',type=Path)
 p.add_argument('--mount-parent',type=Path,help='Optional native-only rebase after full f7 qualification')
 args=p.parse_args()
 image,proof=qualify(BASE.read_bytes())
 if args.mount_parent:
  parent=args.mount_parent.read_bytes();mounted=C.compose(parent)
  assert C.inverse(mounted)==parent
  for at,old,new in C.edits():assert parent[at:at+len(old)]==raw[at:at+len(old)]
  proof['rebase']=dict(parent=H(parent),candidate=H(mounted),native_preimages_exact=True,
    inverse_exact=True,all_unowned_native_and_CHR_preserved=True)
  image=mounted
 proof['source_SHA256']={p.name:H(p.read_bytes())for p in(Path(__file__),Path(C.__file__))}
 if args.output:
  assert not args.output.exists()
  args.output.mkdir(parents=True);proof['outputs']=2
  (args.output/'candidate.nes').write_bytes(image)
  (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
 print('SHARED_DRAW_PRELUDE '+json.dumps(dict(passed=True,candidate=H(image),outputs=proof['outputs'],
  source=proof['source_SHA256'],receipt=H(json.dumps(proof,sort_keys=True).encode()))),flush=True)

