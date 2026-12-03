"""Actual current-opcode no-shadow-OAM proof for the WWF guest-audio route.

The immutable Bowser envelope branch uses the independently source-bound
valid-state induction; arbitrary malformed audio states are not admitted.
No CPU/ROM/capture/output writer or emulator API.
"""
from pathlib import Path
from hashlib import sha256
from py65.devices.mpu6502 import MPU
import compose_shared_empty_sfx_mix_1202 as Mix
import check_wwf_noise_counter_bound_1203 as Noise

ROOT=Path(__file__).resolve().parents[2]

def qualify(raw):
    raw=bytes(raw)
    Mix.guard(raw,True)
    noise=Noise.qualify(raw)
    assert noise['passed']
    sizes=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
    def tag(pc):
     return 126 if 0x8000<=pc<0xa000 else 29 if 0xa000<=pc<0xc000 else 127 if 0xe000<=pc<=0xffff else None
    def get(pc,n=1):
     t=tag(pc);assert t is not None,hex(pc);at=16+t*8192+(pc&8191);return raw[at:at+n]
    
    queue=[(0xa425,None,None,None,None),(0xa4ec,None,None,None,None)];seen=set();heads={};unknown=[];stores={};pruned=[]
    while queue:
     pc,z,n,c,a=queue.pop();key=pc,z,n,c,a
     if key in seen:continue
     seen.add(key);assert len(seen)<100000
     if tag(pc) is None:unknown.append(('outside',pc));continue
     op=get(pc)[0];mn,mode=MPU.disassemble[op];assert mn!='???',(hex(pc),op)
     size=sizes[mode];q=get(pc,size);v=int.from_bytes(q[1:],'little')if size>1 else None
     heads[pc]=(op,mn,mode,v)
     if mn in ('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR') and mode!='acc':
      stores[pc]=(pc,mn,mode,v)
      if v==0x5117:assert mn=='STA' and mode=='abs' and a==255
     if mn in ('RTS','RTI'):continue
     if mn=='BRK':unknown.append(('BRK',pc));continue
     if mn=='JMP':
      if mode=='ind':unknown.append(('indirect',pc,v));continue
      queue.append((v,z,n,c,a));continue
     if mn=='JSR':
      if tag(v) is None:unknown.append(('call',pc,v))
      else:queue.append((v,z,n,c,a))
      queue.append((pc+size,None,None,None,None));continue
     if mode=='rel':
      dest=(pc+2+(v if v<128 else v-256))&65535
      decision={'BEQ':z,'BNE':None if z is None else not z,'BMI':n,'BPL':None if n is None else not n,'BCS':c,'BCC':None if c is None else not c}.get(mn)
      if pc==0xaccd:
       assert get(0xacc8,5)==bytes.fromhex('ad0260c909')
       assert a==29 and decision is False,('Selected29 stable foreign Bass branch',a,decision)
      if pc==0xa38d:
       assert get(0xa37e,16)==bytes.fromhex('a9408ddc07addc074aa8a20fb98ea3d0')
       assert all(get(0xa38e+i)[0] for i in range(33))
       decision=True
       pruned.append((pc,'Original validBowserFlame counter0..40 ->Y0..20; immutable33envelopesnonzero'))
      if decision is not False:queue.append((dest,z,n,c,a))
      if decision is not True:queue.append((pc+size,z,n,c,a))
      continue
     if mn=='LDA':
      a=v if mode=='imm'else 29 if mode=='abs'and v==0x6002 else None
      z=None if a is None else a==0;n=None if a is None else bool(a&128)
     elif mn in ('LDX','LDY'):
      z=v==0 if mode=='imm'else None;n=bool(v&128)if mode=='imm'else None
     elif mn in ('AND','ORA','EOR')and mode=='imm':
      a=(a&v if mn=='AND'else a|v if mn=='ORA'else a^v) if a is not None else 0 if mn=='AND'and v==0 else 255 if mn=='ORA'and v==255 else None
      z=None if a is None else a==0;n=None if a is None else bool(a&128)
     elif mn in ('AND','ORA','EOR'):
      a=None;z=n=None
     elif mn=='CMP':
      if mode=='imm'and a is not None:z=a==v;n=bool((a-v)&128);c=a>=v
      else:z=n=c=None
     elif mn in ('CPX','CPY','ADC','SBC'):z=n=c=None;a=None if mn in('ADC','SBC')else a
     elif mn in ('LSR','ASL','ROR','ROL'):
      if mode=='acc':
       if mn=='LSR':c=None if a is None else bool(a&1);a=None if a is None else a>>1
       elif mn=='ASL':c=None if a is None else bool(a&128);a=None if a is None else a*2&255
       else:a=None;c=None
      else:c=None
      z=None if a is None or mode!='acc'else a==0;n=False if mn=='LSR'else None if a is None or mode!='acc'else bool(a&128)
     elif mn in ('INX','DEX','INY','DEY','INC','DEC','TSX'):z=n=None
     elif mn in ('TXA','TYA','PLA'):a=None;z=n=None
     elif mn in ('TAX','TAY'):z=None if a is None else a==0;n=None if a is None else bool(a&128)
     elif mn=='PLP':z=n=c=None
     elif mn=='CLC':c=False
     elif mn=='SEC':c=True
     elif mn=='BIT':z=n=None
     queue.append((pc+size,z,n,c,a))
    hits=[]
    for pc,mn,mode,at in stores.values():
     if mode in ('inx','iny'):hits.append(('indirectstore',pc,mn,mode,at));continue
     dom=range(256)if mode in ('zpx','zpy')else range(at,at+(256 if mode in ('abx','aby')else 1))
     if any(0x200<=(v&0x7ff)<0x300 for v in dom if v<0x2000):hits.append((pc,mn,mode,at))
    
    aliases=(119,120,125,127);different=[]
    for pc,(op,mn,mode,v)in heads.items():
     if pc<0xe000:continue
     expected=get(pc,sizes[mode])
     for bank in aliases:
      actual=raw[16+bank*8192+(pc&8191):16+bank*8192+(pc&8191)+len(expected)]
      if actual!=expected:different.append((bank,hex(pc),expected.hex(),actual.hex()))
    
    assert not unknown and not hits and not different
    assert len(heads)==1295 and len(stores)==331
    for _,_,mode,at in stores.values():
     domain=range(256)if mode in ('zpx','zpy')else range(at,at+(256 if mode in ('abx','aby')else 1))
     assert not any(p in (0x6002,0x5115,0x5116)for p in domain)
    noise_counter_writers=[(hex(pc),mn,mode,hex(at))for pc,mn,mode,at in stores.values()if at==0x7dc]
    code_digest=sha256(b''.join(pc.to_bytes(2,'little')+get(pc,sizes[v[2]])for pc,v in sorted(heads.items()))).hexdigest()
    return dict(passed=True,parent_SHA256=sha256(raw).hexdigest(),entrypoints=['9D:A425 GuestAudioBegin','9D:A4EC GuestAudioFinish'],
     actual_reachable_opcode_heads=len(heads),abstract_flag_states=len(seen),actual_writer_heads=len(stores),
     unresolved_calls_or_indirect_jumps=[],indirect_stores=0,OAM_targets=0,
     all_indexed_writer_register_values=256,hardware_A_C_remaps=0,SelectedCharacter_writers=0,
     verified_fixed_E_aliases=list(aliases),all_reached_E_instruction_bytes_identical=True,
     code_graph_SHA256=code_digest,native9D_SHA256=sha256(raw[16+29*8192:16+30*8192]).hexdigest(),
     noise_counter_writers=noise_counter_writers,noise_counter_induction=noise,
     pruned_table_edge=sorted(set(pruned)),native_mode='Retained WWF selected29 accepted-audio route under existing non-nested/non-wrapped stack contract.',
     limits='Admitted completed-world/post-initialization state from the noise lemma. Does not claim arbitrary corrupt counters/control pointers or InitializeMemory halfway through clearing counter/buffer.',
     source_SHA256={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):sha256(Path(p).read_bytes()).hexdigest()for p in (__file__,Mix.__file__,Noise.__file__)} )
    

