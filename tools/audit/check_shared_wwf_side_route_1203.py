"""Independent closed normal-route admission and C2 dependency review.

No candidate/receipt writer. Abstract values retain original register tokens;
every conditional on the admitted CF/D7/E0 path must be decided by its full
domain, rather than by a sampled game state. Interrupt stability is a separate
obligation, as are the funded spans' reader/ingress and runtime ABI proofs.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU
import compose_shared_wwf_side_forward_1203 as C
import compose_shared_collision_metadata_1202 as Metadata

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
SIZES={'imp':1,'acc':1,'imm':2,'zpg':2,'zpx':2,'zpy':2,'rel':2,'inx':2,'iny':2,'abs':3,'abx':3,'aby':3,'ind':3}
def val(values,token=None):return token,frozenset(values)
def one(v):assert len(v[1])==1;return next(iter(v[1]))
def const(n):return val((n&255,))


class Walk:
 def __init__(self,raw,bank,pc,fields=None):
  self.raw,self.bank,self.pc=raw,bank,pc
  self.a,self.x,self.y=(val(range(256),q)for q in('caller_A','caller_X','caller_Y'))
  self.flags={q:{False,True}for q in('c','z','n','v')};self.origin='saved_caller_P'
  self.memory={0x6002:const(29),**(fields or{})};self.stack=[];self.calls=[]
  self.heads=[];self.reads=[];self.writes=[];self.branches=[]
 def bytes(self,pc,n):return self.raw[C.off(self.bank,pc):C.off(self.bank,pc)+n]
 def nz(self,v):
  self.flags['z']={q==0 for q in v[1]};self.flags['n']={bool(q&128)for q in v[1]};self.origin=None
 def read(self,at,index=None):
  addresses={at}if index is None else{(at+i)&65535 for i in index[1]}
  out=set()
  for address in addresses:
   kind='transport_or_given_field'if address in self.memory else'ROM'if address>=0x8000 else'UNDECLARED_MUTABLE'
   self.reads.append((address,kind))
   assert kind!='UNDECLARED_MUTABLE',('Unexpected mutable admission read',self.bank,hex(self.pc),hex(address))
   if address in self.memory:out.update(self.memory[address][1])
   else:out.add(self.bytes(address,1)[0])
  if index is None and at in self.memory:return self.memory[at]
  return val(out)
 def run(self,stop=None,bound=256):
  for _ in range(bound):
   if self.pc==stop:return self
   op=self.bytes(self.pc,1)[0];mn,mode=MPU.disassemble[op]
   assert mn not in('???','BRK')and mode in SIZES,('Unsupported route opcode',self.bank,hex(self.pc),op)
   n=SIZES[mode];encoded=self.bytes(self.pc,n);v=int.from_bytes(encoded[1:],'little')if n>1 else None
   self.heads.append((self.bank,self.pc,encoded.hex(),mn,mode));nextpc=self.pc+n
   if mn in('LDA','LDX','LDY'):
    value=const(v)if mode=='imm'else self.read(v,self.x if mode=='abx'else self.y if mode=='aby'else None)
    setattr(self,{'LDA':'a','LDX':'x','LDY':'y'}[mn],value);self.nz(value)
   elif mn in('STA','STX','STY'):
    assert mode in('abs','zpg')
    value=getattr(self,{'STA':'a','STX':'x','STY':'y'}[mn]);self.memory[v]=value;self.writes.append(v)
   elif mn in('TXA','TYA','TAX','TAY'):
    src,dst={'TXA':('x','a'),'TYA':('y','a'),'TAX':('a','x'),'TAY':('a','y')}[mn]
    setattr(self,dst,getattr(self,src));self.nz(getattr(self,dst))
   elif mn=='PHP':self.stack.append(('P',deepcopy(self.flags),self.origin))
   elif mn=='PHA':self.stack.append(('A',self.a))
   elif mn=='PLA':
    item=self.stack.pop();assert item[0]=='A';self.a=item[1];self.nz(self.a)
   elif mn=='PLP':
    item=self.stack.pop();assert item[0]=='P';self.flags,self.origin=item[1:]
   elif mn in('CMP','CPX','CPY'):
    left=getattr(self,{'CMP':'a','CPX':'x','CPY':'y'}[mn]);right=const(v)if mode=='imm'else self.read(v)
    pairs=[(a,b)for a in left[1]for b in right[1]]
    self.flags.update(c={a>=b for a,b in pairs},z={a==b for a,b in pairs},n={bool((a-b)&128)for a,b in pairs});self.origin=None
   elif mn in('AND','EOR','ORA'):
    assert mode=='imm'
    self.a=val({a&v if mn=='AND'else a^v if mn=='EOR'else a|v for a in self.a[1]});self.nz(self.a)
   elif mn in('ADC','SBC'):
    right=const(v)if mode=='imm'else self.read(v);out=[]
    for a in self.a[1]:
     for b in right[1]:
      for carry in self.flags['c']:
       total=a+b+carry if mn=='ADC'else a-b-(not carry);r=total&255
       overflow=bool((~(a^b)&(a^r)&128)if mn=='ADC'else((a^b)&(a^r)&128))
       out.append((r,total>255 if mn=='ADC'else total>=0,overflow))
    self.a=val(r for r,c,o in out);self.flags['c']={c for r,c,o in out};self.flags['v']={o for r,c,o in out};self.nz(self.a)
   elif mn in('ASL','LSR'):
    assert mode=='acc'
    self.flags['c']={bool(a&128)if mn=='ASL'else bool(a&1)for a in self.a[1]}
    self.a=val((a<<1)&255 if mn=='ASL'else a>>1 for a in self.a[1]);self.nz(self.a)
   elif mn in('DEY','INY'):
    self.y=val((y+(-1 if mn=='DEY'else 1))&255 for y in self.y[1]);self.nz(self.y)
   elif mn in('CLC','SEC'):self.flags['c']={mn=='SEC'};self.origin=None
   elif mode=='rel':
    flag,positive={'BEQ':('z',True),'BNE':('z',False),'BCS':('c',True),'BCC':('c',False),'BMI':('n',True),'BPL':('n',False),'BVS':('v',True),'BVC':('v',False)}[mn]
    assert len(self.flags[flag])==1,('Undecided admission branch',self.bank,hex(self.pc),mn,self.flags)
    taken=next(iter(self.flags[flag]))==positive;target=self.pc+2+int.from_bytes(encoded[1:],'little',signed=True)
    self.branches.append((self.bank,self.pc,mn,taken,target))
    if taken:nextpc=target
   elif mn=='JMP':assert mode=='abs';nextpc=v
   elif mn=='JSR':
    assert mode=='abs'and self.bank==96 and v==0xb639,('Unexpected helper/callback',self.bank,hex(self.pc),hex(v))
    self.calls.append(nextpc);nextpc=v
   elif mn=='RTS':
    if not self.calls:self.pc=nextpc;return self
    nextpc=self.calls.pop()
   else:raise AssertionError(('Unmodelled official route instruction',self.bank,hex(self.pc),mn,mode))
   self.pc=nextpc
  raise AssertionError(('Closed route bound',self.bank,hex(self.pc)))
 def report(self):
  return dict(heads=self.heads,branches=self.branches,reads=self.reads,writes=self.writes,
   graph_SHA256=H(json.dumps(self.heads,separators=(',',':')).encode()))


def normal_route(raw):
 # Full caller argument/status domains; no sampled point/owner cache.
 d9=Walk(raw,89,0xbc58).run(0xfe2c)
 assert one(d9.a)==0xcf and one(d9.memory[0x16c])==0xe0 and one(d9.memory[0x16d])==0xb6
 assert not d9.stack and d9.origin=='saved_caller_P'
 cf=Walk(raw,79,0xb6e0).run(0x15d)
 assert[one(cf.memory[a])for a in(0x16c,0x16d,0x162)]==[0x4a,0xb0,0xd7]
 assert cf.x[0]=='caller_X'and cf.y[0]=='caller_Y'and not cf.stack
 assert cf.memory[0x16a][0]=='caller_A'and cf.origin=='saved_caller_P'
 d7=Walk(raw,87,0xb04a,{0x16c:const(0x4a),0x1fa:val(q for q in range(256)if q!=0x84)}).run(0xb0df)
 assert[one(d7.memory[a])for a in(0x16a,0x16c,0x16d)]==[0x2a,0x97,0xb7]
 assert one(d7.a)==0xe0 and one(d7.x)==0x2a and one(d7.y)==1 and d7.flags['c']=={False}
 e0=Walk(raw,96,0xb797,{0x5fe8:val(q for q in range(256)if q&7<6)})
 e0.a=e0.x=const(0x2a);e0.y=const(1);e0.flags['c']={False};e0.run()
 assert one(e0.a)==0xfe and[one(e0.memory[a])for a in(0x16c,0x16d)]==[0x8b,0x95]and e0.flags['c']=={True}
 # The native SFC resolver returns its result while preserving its caller's
 # own saved frame. Resume the real router's pop/PLP/naked-tail sequence.
 d7.a=e0.a;d7.x=e0.x;d7.y=e0.y;d7.flags=deepcopy(e0.flags);d7.pc=0xb0e2;d7.run(0xfe2f)
 assert[one(d7.memory[a])for a in(0x162,)]==[0xfe]
 assert d7.memory[0x16a][0]=='caller_A'and d7.x[0]=='caller_X'and d7.y[0]=='caller_Y'
 assert d7.origin=='saved_caller_P'and not d7.stack
 phases=dict(D9=d9.report(),CF=cf.report(),D7=d7.report(),E0=e0.report())
 reads={at for q in phases.values()for at,kind in q['reads']if kind!='ROM'}
 assert reads=={0x6002,0x16c,0x1fa,0x5fe8},reads
 writes={at for q in phases.values()for at in q['writes']}
 assert writes<={0x162,0x16a,0x16c,0x16d}
 assert not any(3<=at<=10 for at in writes),'R0..R7 transparent before unchanged native sampler'
 return dict(passed=True,phases=phases,mutable_read_addresses=[f'{q:04X}'for q in sorted(reads)],
  no_header_cookie_ready_epoch_cache_read=True,no_argument_dependent_rejection=True,
  all_caller_A_X_Y_domains=256,all_initial_flag_domains=True,marker_domain_bytes=255,group_domain_bytes=192,
  original_Y_X_and_SafecallOriginalA_tokens_restored=True,R0_through_R7_not_written=True,
  result=dict(leaf='FE:958B',raw_bank='FE',Carry=True),
  excluded_branches=['D7 marker84 matching-C route', 'E0 initial carry-set cold/other-owner route', 'E0 row-bankE0 private-ready path', 'E0 low3>=6 rejection'],
  interrupt_stability='Separate ingress/ISR proof must preserve SelectedCharacter,01FA and low3 until the corresponding old read. This abstract walk does not infer that invariant from natural calls.')


def c2_interaction(raw,candidate):
 p=Metadata.program();at=Metadata.off(Metadata.START)
 assert raw[at:at+219]==candidate[at:at+219]==p['code']
 hook=Metadata.off(Metadata.BOX_HOOK);target=p['labels']['AdmitBox'];encoded=bytes((0x4c,target&255,target>>8))
 assert raw[hook:hook+3]==candidate[hook:hook+3]==encoded
 box=bytearray(raw[Metadata.off(Metadata.BOX):Metadata.off(Metadata.BOX_END)])
 box[Metadata.BOX_HOOK-Metadata.BOX:Metadata.BOX_HOOK-Metadata.BOX+3]=bytes.fromhex('4caeb3')
 assert H(box)==Metadata.BOX_SHA256
 assert H(raw[C.off(0xfc,0xa000):C.off(0xfc,0xa000)+8192])==Metadata.FC_SHA256
 assert raw[C.off(0xfc,0xa000):C.off(0xfc,0xa000)+8192]==candidate[C.off(0xfc,0xa000):C.off(0xfc,0xa000)+8192]
 for name,(pc,data)in Metadata.SHARED.items():
  at=Metadata.off(pc);assert raw[at:at+len(data)]==candidate[at:at+len(data)]==data
 for pc,index in((0xb6c0,12),(0xb6d0,13)):
  at=C.off(0xcf,pc);code=bytes.fromhex('8d6a01089848a0')+bytes((index,))+bytes.fromhex('4c40b8')
  assert raw[at:at+11]==candidate[at:at+11]==code
 # The reachable foreign Turtle Box emitter is factored through the exact
 # existing suffix, without touching input A/X/Y/P or its stack shape.
 old=bytes.fromhex(C.BEFORE[0xaae7]);new=C.program()[0][0xaae7]
 common=raw[C.off(0xd9,0xa991):C.off(0xd9,0xa991)+13]
 assert old==bytes.fromhex('a9d1')+common
 assert new[:5]==bytes.fromhex('a9d14c91a9')
 return dict(passed=True,current219B_Adder_and_public_Box_hook_unchanged=True,
  full_skipped_FC_hash_preserved=True,all7_live_paired_Box_suffixes_unchanged=True,
  CF12_13_owning_auth_and_retirement_entries_unchanged=True,
  reachable_Turtle_Box_foreign_suffix=dict(entry='D9:AAE7',shared='D9:A991',extra_cycles=3,
   same_ordered_low_high_bank_publication_same_JMP015A=True,all_A_X_Y_P_and_stack_inputs_preserved=True),
  no_new_C2_guard_or_header_waiver=True,
  obligations=['Funded AAEC side landing is separate from preserved AAE7 Box entry; independent ingress proof must exclude untyped interior reads/entries.',
   'AAE7 factoring adds3cycles when reached; changed-cut ISR proof must cover its new jump/shared publication gaps.',
   'Other nested side queries remain governed by the side entry/ABI theorem, not by an assertion that metadata providers never call them.'])


def qualify(raw,candidate=None):
 assert H(raw)==C.PARENT
 candidate=C.compose(raw)if candidate is None else bytes(candidate)
 assert H(candidate)=='c128a0ec84de03bb905fc331fbf585c06bc3b1025743c0b056226c3cb7c1143f'
 route=normal_route(raw);interaction=c2_interaction(raw,candidate)
 files=(__file__,C.__file__,Metadata.__file__,ROOT/'src/mmc5.s',ROOT/'src/sound_test.s')
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(candidate),normal_route=route,
  C2_interaction=interaction,source_CPU_only=True,Mesen=False,output_files=0,ROM_copies=0,
  source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in files},
  limits=['Closed synchronous admission/argument theorem under original nonwrapped SFC stack contract; native transport ABI is bound by separate runtime/finite proof.',
   'Mutable selector/variant/marker stability under real IRQ/NMI remains an explicit independent obligation; no sound-catalog or arbitrary-corruption extrapolation.',
   'Candidate does not skip marker84, invalid low3 or foreign-owner cases. Their exact retained continuation is a separate finite proof.'])


if __name__=='__main__':
 print('WWF_SIDE_ROUTE_REVIEW '+json.dumps(qualify((ROOT.parent.parent.parent/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()),separators=(',',':')),flush=True)
