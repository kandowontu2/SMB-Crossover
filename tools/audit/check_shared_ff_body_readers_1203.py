"""Actual FF interrupt-reader bridge; no matrix or output writer.

Derives graphs from frozen source helpers, retaining the original selected29
noise result verbatim. The new22 admission is an explicit separate obligation.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import compose_shared_ff_body_decode_1203 as C
import check_shared_wwf_normal_video_1203 as Video
import check_shared_wwf_audio_native_writers_1203 as Audio

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
WWF=ROOT/'docs/qa/shared-wwf-oam-tag-source-1203.json'
READS={'LDA','LDX','LDY','CMP','CPX','CPY','AND','ORA','EOR','ADC','SBC','BIT','INC','DEC','ASL','LSR','ROL','ROR'}


def symbols():
 w=C.Study.T.W;b=w.Symbols.bundle();out={}
 names=('ExpandedAudioUpdate','ExpandedAudioTick','VgAudioDispatch','LmNativeMusicGate',
  'KbAudioFamily','RemainingAudioBegin','RemainingAudioTick','SophiaLandAudioTick',
  'CrossoverGraphicsBank','ExpandedGraphicsBank','DwResidentGraphicsSelector',
  'RemainingAudioSupported','XgAudioPtr','XgLzPosition','XgLzCopy','XgLzHistory',
  'XgAudioStackLo','XgAudioStackHi','XgAudioStackBank','VRAM_AddrTable_Low','VRAM_AddrTable_High')
 for name in names:
  if name not in b['syms']:continue
  q=dict(PC=w.address(b,name),symbol=b['syms'][name])
  try:q['offset']=w.location(b,name)
  except (ValueError,KeyError,AssertionError):pass
  out[name]=q
 return out


def pointer_material(raw):
 w=C.Study.T.W;b=w.Symbols.bundle();out={}
 for name,next_name in(('XgAreaHi','XgLoopBanks'),('XgLoopHi','XgEventBanks'),
  ('XgEventHi','XgEventLoopBanks'),('XgEventLoopHi','XgMacroLo'),('XgMacroHi','XgMacro32')):
  size=w.address(b,next_name)-w.address(b,name);at=w.location(b,name);data=raw[at:at+size]
  out[name]=dict(PC=w.address(b,name),offset=at,bytes=size,min=min(data),max=max(data),
   non_ROM_high_values=sorted(set(q for q in data if not 0xa0<=q<=0xbf)),SHA256=H(data))
 aux,heads=auxiliary_graph(raw);writers=[]
 for(bank,pc),(mn,mode,encoded)in heads.items():
  code=bytes.fromhex(encoded);v=int.from_bytes(code[1:],'little')if len(code)>1 else None
  if mn in('STA','INC','DEC')and v in(0xde,0xdf,0xe3,0xe4,0xe5,0xe6):
   at=16+bank*8192+(pc&8191)
   writers.append(dict(bank=bank,PC=f'{pc:04X}',op=mn,operand=v,prior24_and_store=raw[at-24:at+len(code)].hex()))
 return dict(tables=out,pointer_writers=writers)


def pointer_domains(raw,aux_heads,video_heads):
 """Bound current actual pointer producers, including the delivered table fold."""
 def get(bank,pc,n):
  at=16+bank*8192+(pc&8191);return raw[at:at+n]
 # The symbol file predates this immutable source table fold. Bind its
 # actual source worker and actual operands rather than stale XgAreaHi.
 source=(ROOT/'tools/reference/native_audio_frame_token_1110_v1.s').read_text()
 pre=source.split('.segment "CODE"',1)[0]
 body=source.split('ReadSongPointer:',1)[1].split('GroundCodecDispatch:',1)[0]
 p=C.Study.assemble(pre+'.segment "SONG"\nReadSongPointer:\n'+body,{'SONG':(0xc1c2,0x40)})
 worker=p['images']['SONG'];assert get(38,0xc1c2,len(worker))==worker
 rows=get(38,0xc000,252);unique_hi=get(38,0xc180,66)
 assert max(rows)==65 and min(rows)==0 and all(v<66 for v in rows)
 assert all(0xa0<=v<0xc0 for v in unique_hi)
 macro_lo=get(38,0xc2f4,222);macro_hi=get(38,0xc3d2,222)
 macro_ptr=[lo|hi<<8 for lo,hi in zip(macro_lo,macro_hi)]
 assert min(macro_ptr)==0xc4b0 and max(macro_ptr)<0xc858
 assert macro_ptr==sorted(set(macro_ptr))
 ends=macro_ptr[1:]+[0xc858]
 assert all(get(38,end-1,1)==b'\x1f'for end in ends),'Typed macro return terminators'
 # The only persistent history high-byte constructors are literal74 and
 # the byte-exact 2KB-wrap code. Copy distance is masked to11 bits.
 assert bytes.fromhex('290785e88a4a4a4a18690385e2a5e3e5e785e5a5e4e5e8') in get(38,0xcb50,0x30)
 assert bytes.fromhex('a5e4e5e8c974b00318690885e6') in get(38,0xcb60,0x20)
 assert bytes.fromhex('a5e6c97cd004a97485e6') in get(38,0xcb78,0x20)
 assert bytes.fromhex('a5e4c97cd004a97485e4') in get(38,0xcb90,0x18)
 assert bytes.fromhex('a27486e4') in get(38,0xcb20,0x15)
 copy_cases=0
 for position in range(0x7400,0x7c00):
  for distance in range(2048):
   value=position-distance-1
   if value<0x7400:value+=0x800
   assert 0x7400<=value<0x7c00;copy_cases+=1
 aux=reader_census(aux_heads,True)
 assert sorted((r['bank'],r['PC'],r['operand'])for r in aux['indirect_readers'])==[(38,'CB14',0xde),(38,'CB7A',0xe5),(38,'CBA4',0xde)]
 # Every video indirect read uses the NMI's00/01 pointer, never FF R0/R1
 # at03/04. Actual initial roots are the20 native pointers,04D9,04BA+X,
 # and07E0; normal queue progression stays inside valid generated packets.
 vr=reader_census(video_heads,True)
 assert len(vr['indirect_readers'])==13 and all(q['operand']==0 for q in vr['indirect_readers'])
 lo=get(126,0x8128,20);hi=get(126,0x813c,20);pointers=[a|b<<8 for a,b in zip(lo,hi)]
 assert all(p<0x600 or p>=0x8000 for p in pointers)
 assert get(116,0xcddf,8)==bytes.fromhex('a9d98500a9048501')
 assert get(127,0xe058,14)==bytes.fromhex('900ba9e08500a90785014c828060')
 assert bytes.fromhex('8a1869ba8500a90469008501') in get(116,0xce4a,0x18)
 return dict(passed=True,actual_music_table_fold_source_exact=True,
  native_music_row_indexes=252,unique_song_records=66,all_unique_song_high_bytes_A0_BF=True,
  macro_records=222,macro_data_half_open=['C4B0','C858'],all_macro_records_have_ReturnMacro_terminators=True,
  typed_macro_depth_half_open=[0,33],main_stream_pointer_domain='ROM A000..BFFF; RawByte wraps C0→A0 and advances ROM bank',
  macro_pointer_domain='Immutable current C38 macro records, C4B0..<C858; nested pointers use the original bounded32-entry stack',
  LZ_history_half_open=['7400','7C00'],LZ_copy_distance_cases=copy_cases,
  all3_expanded_audio_indirect_read_sites_bound=True,
  native_video_pointer_registers=[0,1],FF_decoder_pointer_registers=[3,4],
  native20_VRAM_pointer_values=[f'{q:04X}'for q in pointers],
  additional_video_roots=['04D9','04BA+X (X anybyte, result≤05B9)','07E0'],
  all13_native_video_indirect_reads_bound=True,
  scope='Initialized generated music/VRAM-command domains and original bounded/non-nested stack. No malformed command pointers or partial InitializeMemory admission.',
  table_fold_source_SHA256=H(source.encode()))


def admission(raw,Q):
 """Fresh actual22 cold/acquire lineage; original29 finite lemma stays intact."""
 t=Q.T;bundle=t.W.Symbols.bundle();character=t.W.address(bundle,'GuestAudioCharacter')
 rows=[]
 for name in Q.FF:
  events=[];base=Q.ProofCPU
  class Intake(base):
   def step(self):
    m=self.memory;where=t.point(self)
    if m[0x6002]==22:
     if where==(0x9d,0xa425):
      events.append(dict(kind='GuestBegin',previous=m[character],buffer=m[0x159],counter=m[0x7dc],mode=m[0x771]))
     elif where[0]==0x9d and 0xa425<=where[1]<0xa4ec and m[self.pc]==0x8d and(m[self.pc+1]|m[self.pc+2]<<8)==0x159:
      assert self.a==0
      events.append(dict(kind='AcquireClear',owner=m[character],value=self.a))
     elif where==(3,C.START):
      assert bytes(m.ram[3][0x1fe0:0x1ff0])==C.cookie(raw)
      assert not m[0x159]&3 or 1<=m[0x7dc]<=64
      events.append(dict(kind='FFBody',owner=m[character],buffer=m[0x159],counter=m[0x7dc],
       NmiDisable=m[0x139],mode=m[0x771]))
    return super().step()
  with Q.context(),Q.patch.object(t.N,'NesMPU',Intake),Q.patch.object(t.Q.P.O.UI.F,'NesMPU',Intake):
   t.Q.P.start(raw,name)
  body=[q for q in events if q['kind']=='FFBody'];clears=[q for q in events if q['kind']=='AcquireClear']
  assert body and clears and all(q['owner']==22 for q in clears)
  first=next(i for i,q in enumerate(events)if q['kind']=='FFBody')
  assert any(q['kind']=='AcquireClear'for q in events[:first])
  assert all(q['owner']==22 and q['mode']!=0 for q in body)
  rows.append(dict(name=name,events=events,actual_FF_body_calls=len(body),owner_acquired_before_first_body=True))
 # Bind the common acquisition/reset fact used by both owner domains.
 source=(ROOT/'src/guest_audio.s').read_text();begin=source.split('.proc GuestAudioBegin',1)[1].split('.endproc',1)[0]
 assert 'cmp GuestAudioCharacter\n  beq Queues'in begin
 assert 'lda #0\n  jsr MegaManRushLandCharacterReset'in begin
 assert 'sta NoiseSoundBuffer'in begin
 assert 'cmp #CHARACTER_PIT\n  bcc NativeQueues'in begin
 assert 'lda NoiseSoundQueue\n  sta GuestWorldQueues+2'in begin
 # Every support-leaf flag input takes the same native22 unsupported branch.
 sy=symbols();pc=sy['RemainingAudioSupported']['PC'];offset=sy['RemainingAudioSupported']['offset'];bank=(offset-16)//8192
 from verify_native_relocation import NesMPU
 for status in range(256):
  m=bytearray(65536);m[0xa000:0xc000]=raw[16+bank*8192:16+(bank+1)*8192];m[0x6002]=22
  c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=85,79,143,status,224;c.stPushWord(0x5aff)
  for _ in range(64):
   if(c.pc,c.sp)==(0x5b00,224):break
   assert c.disassemble[m[c.pc]][0]not in('???','BRK');c.step()
  else:raise AssertionError('Native22 support leaf bound')
  assert(c.a,c.x,c.y,c.p&1)==(22,79,143,0)
 return dict(passed=True,rows=rows,separate_genuine_cold_menu_Start_images=4,
  actual_22_owner_acquired_before_private_body=True,actual_body_mode0_observations=0,
  original_selected29_induction_not_relabelled=True,new22_state_induction='Completed initialization/GuestBegin acquisition starts buffer0; all shared-noise queue bytes preserve the unchanged valid buffer/counter boundary. Native22 auxiliary graph adds no counter/buffer writer.',
  shared_owner_clear_path_source_bound=True,actual_native_supported_leaf_all256P=True,
  excludes_partial_InitializeMemory_arbitrary_counter_corruption_and_nested_audio=True,
  full_sound_catalog_or_all_public_mode0_tuple_admission_not_claimed=True)


def auxiliary_graph(raw):
 """Native FF music/RDA/graphics callees, with only source22 branch facts."""
 from py65.devices.mpu6502 import MPU
 sy=symbols();sizes=Video.SIZES
 def get(bank,pc,n):
  at=16+bank*8192+(pc&8191);return raw[at:at+n]
 def locate(pc,abank):
  if 0x8000<=pc<0xa000:return 126
  if 0xa000<=pc<0xc000:
   assert abank==7,('Unexpected A-code audio call',hex(pc),abank)
   return 7
  if 0xc000<=pc<0xe000:return 38
  if 0xe000<=pc<=0xffff:return 127
  raise AssertionError(('Non-ROM audio control target',hex(pc)))
 supported=sy['RemainingAudioSupported']['PC']
 roots=('ExpandedAudioUpdate','ExpandedAudioTick','VgAudioDispatch','LmNativeMusicGate',
  'KbAudioFamily','RemainingAudioBegin','SophiaLandAudioTick','CrossoverGraphicsBank')
 queue=[];seen=set();heads={};unknown=[];noise_writers=[]
 for name in roots:
  pc=sy[name]['PC'];bank=(sy[name]['offset']-16)//8192
  queue.append((bank,pc,7 if bank==7 else None,None,None,None,None))
 while queue:
  bank,pc,abank,a,c,z,n=queue.pop();key=bank,pc,abank,a,c,z,n
  if key in seen:continue
  seen.add(key);assert len(seen)<50000
  op=get(bank,pc,1)[0];mn,mode=MPU.disassemble[op]
  assert mn not in('???','BRK')and mode in sizes,(bank,hex(pc),op,mn,mode)
  size=sizes[mode];code=get(bank,pc,size);v=int.from_bytes(code[1:],'little')if size>1 else None
  heads[bank,pc]=(mn,mode,code.hex())
  if mn in('STA','STX','STY','INC','DEC')and v in(0x159,0x7dc):noise_writers.append((bank,pc,mn,mode,v))
  def add(dest,aa=a,cc=c,zz=z,nn=n):
   queue.append((locate(dest,abank),dest,abank,aa,cc,zz,nn))
  if mn in('RTS','RTI'):continue
  if mn=='JMP':
   assert mode=='abs',('Indirect native FF-audio control',bank,hex(pc),v)
   add(v);continue
  if mn=='JSR':
   add(v)
   if abank==7 and v==supported:
    # Concrete selected22 follows the actual immediate-CMP support leaf to
    # CLC/RTS. It neither enters the NSF decoder nor borrows its pointers.
    add(pc+size,22,False,False,False)
   else:add(pc+size,None,None,None,None)
   continue
  if mode=='rel':
   dest=(pc+2+(v if v<128 else v-256))&65535
   decision={'BEQ':z,'BNE':None if z is None else not z,'BMI':n,'BPL':None if n is None else not n,
    'BCS':c,'BCC':None if c is None else not c}.get(mn)
   if decision is not False:add(dest)
   if decision is not True:add(pc+size)
   continue
  if mn=='LDA':
   a=v if mode=='imm'else 22 if mode=='abs'and v==0x6002 else None
   z=None if a is None else a==0;n=None if a is None else bool(a&128)
  elif mn in('LDX','LDY'):
   z=v==0 if mode=='imm'else None;n=bool(v&128)if mode=='imm'else None
  elif mn in('AND','ORA','EOR'):
   a=(a&v if mn=='AND'else a|v if mn=='ORA'else a^v)if mode=='imm'and a is not None else None
   z=None if a is None else a==0;n=None if a is None else bool(a&128)
  elif mn=='CMP':
   if mode=='imm'and a is not None:c=a>=v;z=a==v;n=bool((a-v)&128)
   else:c=z=n=None
  elif mn in('ADC','SBC'):a=c=z=n=None
  elif mn in('CPX','CPY'):c=z=n=None
  elif mn in('ASL','LSR','ROL','ROR'):
   if mode=='acc':a=None
   c=z=n=None
  elif mn in('TXA','TYA','PLA'):a=z=n=None
  elif mn in('TAX','TAY'):z=None if a is None else a==0;n=None if a is None else bool(a&128)
  elif mn in('INX','DEX','INY','DEY','INC','DEC','TSX'):z=n=None
  elif mn=='BIT':z=n=None
  elif mn=='PLP':c=z=n=None
  elif mn=='CLC':c=False
  elif mn=='SEC':c=True
  add(pc+size,a,c,z,n)
 assert not noise_writers,noise_writers
 census=reader_census(heads,True)
 assert not census['possible_direct_FF_descriptor_reads']
 digest=H(json.dumps(sorted((b,pc,*v)for(b,pc),v in heads.items()),separators=(',',':')).encode())
 return dict(passed=False,heads=len(heads),abstract_states=len(seen),readers=census,
  new_noise_buffer_or_counter_writers=noise_writers,code_graph_SHA256=digest,
  roots={name:sy[name]for name in roots},pointer_domain_proofs_pending=True),heads


def noise_result(raw):
 proof=json.loads(WWF.read_text());found=[]
 def visit(q):
  if isinstance(q,dict):
   if 'noise_counter_induction'in q:found.append(q['noise_counter_induction'])
   for v in q.values():visit(v)
  elif isinstance(q,list):
   for v in q:visit(v)
 visit(proof)
 assert found and len({json.dumps(q,sort_keys=True)for q in found})==1
 result=found[0]
 assert result['passed']and result['cases']==7340032
 assert 'selected29'in result['scope']
 assert H(raw[16+29*8192:16+30*8192])==result['bank9D_SHA256']
 for name,digest in result['bindings'].items():assert H((ROOT/name).read_bytes())==digest
 return result


def graph(module,raw,local,owner=None):
 source=Path(module.__file__).read_text()
 node=next(q for q in ast.parse(source).body if isinstance(q,ast.FunctionDef)and q.name=='qualify')
 text=ast.get_source_segment(source,node)
 namespace=dict(vars(module))
 if owner is not None:
  old="else 29 if mode=='abs'and v==0x6002 else None"
  assert text.count(old)==1 and text.count('assert a==29 and decision is False')==1
  text=text.replace(old,f"else {owner} if mode=='abs'and v==0x6002 else None")
  text=text.replace('assert a==29 and decision is False',f'assert a=={owner} and decision is False')
  original=noise_result(raw)
  namespace['Noise']=SimpleNamespace(qualify=lambda q:original,__file__=module.Noise.__file__)
 node=ast.parse(text).body[0]
 ret=node.body[-1];assert isinstance(ret,ast.Return)and isinstance(ret.value,ast.Call)
 ret.value.keywords.append(ast.keyword(arg='_heads',value=ast.Name(id=local,ctx=ast.Load())))
 mod=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
 exec(compile(mod,str(Path(__file__).resolve())+'::derived_graph','exec'),namespace)
 result=namespace['qualify'](raw)
 return result,H(ast.dump(mod,include_attributes=False).encode())


def reader_census(heads,video=False):
 direct=[];indirect=[];count=0
 for key,value in heads.items():
  if video:
   bank,pc=key;mn,mode,encoded=value;code=bytes.fromhex(encoded)
   operand=int.from_bytes(code[1:],'little')if len(code)>1 else None
  else:
   pc=key;op,mn,mode,operand=value;bank=126 if pc<0xa000 else 29 if pc<0xc000 else 127
  if mn not in READS or mode in('imm','imp','acc'):continue
  count+=1
  row=dict(bank=bank,PC=f'{pc:04X}',op=mn,mode=mode,operand=operand)
  if mode in('iny','inx','ind'):indirect.append(row);continue
  domain=range(256)if mode in('zpx','zpy')else range(operand,operand+(256 if mode in('abx','aby')else 1))
  if any(0x5c40<=at&65535<0x5c7d for at in domain):direct.append(row)
 return dict(reader_heads=count,possible_direct_FF_descriptor_reads=direct,indirect_readers=indirect)


def inspect(raw):
 assert H(raw)==C.PARENT
 audio,ap=graph(Audio,raw,'heads',22)
 video,vp=graph(Video,raw,'seen')
 ah=audio.pop('_heads');vh=video.pop('_heads')
 a=reader_census(ah);v=reader_census(vh,True)
 pointer_writes=[]
 for(bank,pc),(mn,mode,encoded)in vh.items():
  code=bytes.fromhex(encoded);operand=int.from_bytes(code[1:],'little')if len(code)>1 else None
  if mn in('STA','STX','STY','INC','DEC')and operand in(0,1):
   at=16+bank*8192+(pc&8191)
   pointer_writes.append(dict(bank=bank,PC=f'{pc:04X}',op=mn,operand=operand,previous16_and_store=raw[at-16:at+len(code)].hex()))
 assert not a['possible_direct_FF_descriptor_reads']and not v['possible_direct_FF_descriptor_reads']
 return dict(passed=False,source_CPU_only=True,Mesen=False,input_SHA256=H(raw),
  audio_graph_selected22=a,video_graph=v,
  video_NmiR0_R1_writer_heads=pointer_writes,
  audio_official_heads=audio['actual_reachable_opcode_heads'],video_official_heads=video['reached_official_instruction_heads'],
  derived_graph_AST_SHA256=dict(audio=ap,video=vp),original_noise_induction_preserved=audio['noise_counter_induction'],
  pending='Close explicit22 admission, indirect-video domains, expanded-music and other external callees; not yet qualification.',
  source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in(__file__,Audio.__file__,Video.__file__,WWF)},
  output_files=0,ROM_copies=0)


def qualify(raw,candidate=None,Q=None):
 """Close the removed intermediate store in genuine initialized FF use.

 This is a new selected22 admission proof. Historical selected29 results are
 retained verbatim and are not renamed or presented as a new sound catalog.
 """
 assert H(raw)==C.PARENT
 candidate=C.compose(raw)if candidate is None else bytes(candidate)
 assert H(candidate)==C.CANDIDATE and C.inverse(candidate,C.PARENT)==bytes(raw)
 if Q is None:
  import check_shared_ff_body_decode_1203 as Q
 audio,ap=graph(Audio,raw,'heads',22);ah=audio.pop('_heads')
 video,vp=graph(Video,raw,'seen');vh=video.pop('_heads')
 aux,xh=auxiliary_graph(raw)
 ac=reader_census(ah);vc=reader_census(vh,True)
 assert not ac['possible_direct_FF_descriptor_reads']and not ac['indirect_readers']
 assert not vc['possible_direct_FF_descriptor_reads']
 pointers=pointer_domains(raw,xh,vh)
 assert pointers['passed']
 aux.update(passed=True,pointer_domain_proofs_pending=False)
 # Every consumed native instruction is unchanged in the candidate. Fixed-E
 # audio aliases are also compared at actual instruction heads, not by label.
 alias_checks=0
 for(bank,pc),(_,_,encoded)in {**xh,**vh}.items():
  expected=bytes.fromhex(encoded);at=16+bank*8192+(pc&8191)
  assert candidate[at:at+len(expected)]==raw[at:at+len(expected)]==expected
  if bank==127:
   for alias in(119,120,125,127):
    pos=16+alias*8192+(pc&8191)
    assert raw[pos:pos+len(expected)]==expected
    alias_checks+=1
 for pc,(op,mn,mode,value)in ah.items():
  bank=126 if pc<0xa000 else 29 if pc<0xc000 else 127
  count=Video.SIZES[mode];at=16+bank*8192+(pc&8191)
  assert raw[at:at+count]==candidate[at:at+count]
 acquired=admission(raw,Q)
 # Source/private ownership: C3 is an inspection alias, not an alternative
 # executable entry. The established loader admits the same exported start
 # through its unchanged full16-byte check. Only internal labels relocate.
 k=C.kernel(raw);outside=[];inside=[]
 for i in range(len(k)-2):
  target=k[i+1]|k[i+2]<<8
  if k[i]in(0x20,0x4c,0x6c)and C.START<=target<C.END:
   row=(0xa000+i,k[i],target)
   (inside if C.START<=0xa000+i<C.END else outside).append(row)
 assert outside==[(0xa397,0x20,C.START),(0xb479,0x20,C.START)]
 reservation=ROOT/'docs/qa/checkpoints/2026-10-30/ff-ram3-private-allocation/root-review-and-reservations.json'
 allocation=json.loads(reservation.read_text())
 assert allocation['CHR']['first_page']==893 and allocation['CHR']['page_count']==8
 assert 'Exclusive FF code/host adapters in A000..BFFF' in allocation['PRG_RAM']['bank3']
 loader=(ROOT/'tools/audit/ff_wram_loader_v3.s').read_text()
 assert 'FW_GATE FwRenderChunk,FfRenderChunk' in loader
 assert 'cmp #22' in loader and 'cmp FwCookie,x' in loader
 assert C.program()['old_symbols']['FfRenderChunk']==C.program()['new_symbols']['FfRenderChunk']==C.START
 files=(__file__,Audio.__file__,Video.__file__,WWF,reservation,
  ROOT/'tools/reference/native_audio_frame_token_1110_v1.s',
  ROOT/'src/guest_audio.s',ROOT/'src/music_drivers/audio.s',
  ROOT/'tools/audit/ff_wram_loader_v3.s',ROOT/'src/final_fantasy_render.s',
  ROOT/'tools/reference/final_fantasy_host_render_v6.s')
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(candidate),
  source_CPU_only=True,Mesen=False,output_files=0,ROM_copies=0,
  original_selected29_noise_induction_preserved=audio['noise_counter_induction'],
  new_selected22_admission=acquired,actual_selected22_guest_audio=audio,
  native_video=video,native22_auxiliary=aux,typed_pointer_domains=pointers,
  actual_native_reader_census=dict(guest=ac,video=vc),
  exact_candidate_instruction_correspondence=True,fixedE_alias_instruction_checks=alias_checks,
  derived_graph_AST_SHA256=dict(audio_selected22=ap,video=vp),
  owning_source_entry=dict(start='RAM3:B4A3',old_and_new_bytes=348,new_used_bytes=347,
   private_direct_calls=outside,internal_absolute_edges=inside,
   exported_native_gate='FwRenderChunk: unchanged owner/full16-byte cookie check and FwCallEnter',
   C3_alias='Existing cookie/data inspection; no new C-window code entry'),
  removed_store_observability='Only native-palette intermediate store before a shadow overwrite is removed. Genuine IRQ/NMI native video, GuestBegin/Finish and selected22 native music/graphics callees have no descriptor read in5C40..<5C7D under their bound typed-pointer domains.',
  limits=['Genuine initialized FF private callback/loader ancestry, original non-nested/non-wrapped stack and valid generated music/VRAM domains.',
   'No arbitrary corrupt control/data pointer, partial InitializeMemory, nested AudioUpdate or invented interior private-code entry admission.',
   'The synthetic normal-NMI changed-cut matrix is conservative extra ABI coverage, not evidence that normal-ready NMI occurs in captured busy Main.',
   'No all-sound-catalog extrapolation from the cold acquisition observations; shared-noise closure is the unchanged source induction plus actual22 acquisition and complete reached writer graph.'],
  source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in files})
