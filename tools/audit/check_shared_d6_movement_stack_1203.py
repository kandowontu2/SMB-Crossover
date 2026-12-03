"""Fresh D6 retired-history source/valid-frame complement; no CPU replay.

The queried cells are not zeroed or classified as application scratch. Their
first future consumption requires a source-valid live allocation/write. Real
ISR observations and the complete callback/Main comparisons remain separate.
"""
import ast
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import check_shared_wwf_proxy_stack_1203 as S
import check_shared_d6_movement_1203 as Q

C,T=Q.C,Q.T
ROOT=Q.ROOT
H=lambda b:sha256(b).hexdigest()
STACK_PIN='f4f55f37d8aa958d843f222150d697d6e2199bd95a953b181c8eba4363b19820'
CELLS=tuple(range(0x1a5,0x1ea))


def qualify(raw,candidate=None,cells=CELLS):
 raw=bytes(raw);assert H(raw)==C.PARENT
 image=C.compose(raw)
 if candidate is not None:assert bytes(candidate)==image
 cells=tuple(sorted(set(cells)));assert cells and min(cells)>=0x17b and max(cells)<=0x1f7
 assert H(Path(S.__file__).read_bytes())==STACK_PIN
 tree=ast.parse(Path(S.__file__).read_text())
 function=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='frame_census')
 class Bound(ast.NodeTransformer):
  changes=0
  def visit_Constant(self,n):
   if n.value==0x1c5:self.changes+=1;return ast.copy_location(ast.Constant(max(cells)),n)
   return n
 modifier=Bound();function=modifier.visit(function);assert modifier.changes==1
 derived=ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[]))
 namespace=dict(vars(S),CELLS=cells)
 exec(compile(derived,str(Path(__file__).resolve())+'::actual_D6_cells','exec'),namespace)
 census=namespace['frame_census']();assert not census['direct_pending_reads']
 bundle=T.W.Symbols.bundle()
 indexed=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='indexed_data')
 assign=next(n for n in indexed.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='bounds'for t in n.targets))
 indexed.body.insert(indexed.body.index(assign)+1,ast.parse("bounds.update({'Enemy_Y_Position':5,'SprObject_Y_Position':24,'Player_Y_Position':24,'Block_Y_HighPos':3,'Misc_Y_HighPos':8,'$be':5,'$bd':6,'$00bd':6})").body[0])
 indexed_tree=ast.fix_missing_locations(ast.Module(body=[indexed],type_ignores=[]))
 indexed_namespace=dict(vars(S),CELLS=cells)
 exec(compile(indexed_tree,str(Path(__file__).resolve())+'::typed_native_object_indices','exec'),indexed_namespace)
 memory_source=(ROOT/'src/memory.s').read_text();common=(ROOT/'src/common.s').read_text()
 assert 'SprObject_Y_Position := Player_Y_Position'in memory_source
 declared=[('Player_Y_Position',1),('Enemy_Y_Position',6),('Fireball_Y_Position',2),('Block_Y_Position',4),('Misc_Y_Position',9),('Bubble_Y_Position',3)]
 for name,count in declared:assert f'RESERVE_ZP {name}, {count}'in memory_source
 assert 'RESERVE_ZP Block_Y_HighPos, 4'in memory_source and 'RESERVE_ZP Misc_Y_HighPos, 9'in memory_source
 assert sum(n for name,n in declared)==25
 assert '.byte $07, $16, $0d'in common and 'adc ObjOffsetData,y'in common
 assert 'lda #$09'in common and 'adc R0'in common and 'ldx ObjectOffset'in common
 offscreen=(ROOT/'tools/reference/native_enemy_offscreen_edge_1110.s').read_text()
 mini=(ROOT/'tools/reference/mini_native_descriptor_1110.s').read_text()
 assert 'cpx #6\n    bcs Native'in offscreen and 'inx\n    stx $07\n    lda $bd,x'in offscreen
 assert 'cpy #7\n    bcs Native'in mini and 'lda $00bd,y'in mini
 with patch.object(S,'CELLS',cells):
  frames=S.special_frames(raw,census);arrays=indexed_namespace['indexed_data'](bundle,census);pointers=S.pointer_complement(raw)
 assert frames['passed']and arrays['passed']and pointers['passed']
 allocations=sorted(set((int(r['start'],0),int(r['size'],0))for r in bundle['segs'].values()
  if r.get('name')in('"SHORTRAM"','"SMCCODE"')))
 assert allocations==[(0x100,0x5a),(0x15a,0x21)]
 aliases=[(name,r['val'])for name,r in bundle['syms'].items()if 'seg'in r and 0x17b<=int(r['val'],0)<0x200]
 assert not aliases
 old_qualify=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='qualify')
 pin_assign=next(n for n in old_qualify.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='sourcepins'for t in n.targets))
 sourcepins=ast.literal_eval(pin_assign.value)
 for name,digest in sourcepins.items():assert H((ROOT/name).read_bytes())==digest
 program=C.program();chunks=program['chunks'];seen={};reads=[];edges=[]
 # Exact source-built36/66 instruction bytes precede the three6-row
 # immutable tables. The only fallthrough at the latter boundary is the
 # final LDY2/BNE, whose nonzero condition is literal and not input-derived.
 for lo,length in((0xa614,36),(0xa73d,66)):
  offset=0;part=chunks[lo]
  while offset<length:
   pc=lo+offset;mn,mode=MPU.disassemble[part[offset]]
   assert mn not in('???','BRK','JSR','TSX','TXS','RTI')
   n=T.SIZES[mode];encoded=part[offset:offset+n];seen[pc]=(mn,mode,encoded.hex())
   assert offset+n<=length and mode not in('inx','iny','ind')
   if mode in('abs','abx','aby'):
    at=int.from_bytes(encoded[1:],'little')
    assert at>=0x2000 or mn=='STA'and at in(0x162,0x16a,0x16c,0x16d)or mn=='JMP'and at==0x15d,(pc,mn,mode,at)
    reads.append((pc,mn,mode,at))
   if mn=='JMP':edges.append((pc,int.from_bytes(encoded[1:],'little')))
   if mode=='rel':edges.append((pc,pc+2+(encoded[1]if encoded[1]<128 else encoded[1]-256)))
   offset+=n
  assert offset==length
 assert chunks[0xa73d][62:65]==bytes.fromhex('a002d0')
 displacement=chunks[0xa73d][65];displacement=displacement if displacement<128 else displacement-256
 assert 0xa73d+66+displacement==program['labels']['GoEmit']
 assert all(target in seen or target==0x15d for pc,target in edges)
 assert raw[C.OFF(96,0xab25):C.OFF(96,0xab25)+6]==bytes.fromhex('babd130129fe')
 bindings={**census['bindings'],**sourcepins,
  Path(__file__).resolve().relative_to(ROOT).as_posix():H(Path(__file__).read_bytes()),
  Path(S.__file__).resolve().relative_to(ROOT).as_posix():STACK_PIN,
  Path(C.__file__).resolve().relative_to(ROOT).as_posix():H(Path(C.__file__).read_bytes()),
  Path(C.Budget.__file__).resolve().relative_to(ROOT).as_posix():H(Path(C.Budget.__file__).read_bytes()),
  'smb1base-mmc5-expanded.cfg':H((ROOT/'smb1base-mmc5-expanded.cfg').read_bytes())}
 return dict(passed=True,source_CPU_only=True,Mesen=False,ROM_files=0,output_files=0,
  parent_SHA256=H(raw),candidate_SHA256=H(image),covered_retired_cells=list(cells),
  exact_native_allocations=allocations,allocated_or_segment_aliases_above017A=aliases,
  source_frame_readers=len(census['frame_readers']),source_live_copy_loops=frames,
  bounded_data_arrays=arrays,initialized_pointer_RDA_VRAM_and_transition_domains=pointers,
  derived_frame_census_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
  derived_object_array_AST_SHA256=H(ast.dump(indexed_tree,include_attributes=False).encode()),
  additional_native_object_bounds=dict(declared_Y_arrays=declared,total_slots=25,
   SprObject_index_maximum=24,Enemy_index_maximum=5,
   raw_BD_BE_readers='Exact CPX6 offscreen worker (X0..5 before increment, X1..6 after); exact CPY7 Mini descriptor (Y0..6).',
   source_contract='Only initialized native player/enemy/fireball/block/misc/bubble object domains. Enemy slot APIs0..5; generic sprite-object offsets0..24, including declared block/misc/bubble translated indices. Z2 native Player_Y_Position indexed motion is an admitted player/object slot, not arbitrary X. No corrupt raw index is admitted.'),
  actual_new_selector_heads=seen,new_selector_operands=reads,new_explicit_page1_data_readers=[],
  induction='Each queried cell is below actualSP when treated as retired. PHA/PHP/JSR/IRQ/NMI allocate by writing before loweringSP; valid pop/return and TSX frame peeks consume live cells. The two bounded live-copy loops, source-owned array bounds, initialized indirect/RDA/VRAM domains and fresh-frame TXS restoration are explicitly retained. No first data read can consume a retired value without intervening allocation/write.',
  limits='Source-valid initialized nonwrapped stack/indices/pointers and actual caller graph. No arbitrary corrupt pointer, raw private interior or stale detached frame is admitted. New selector PHA/PHP/PLA/PLP are ordinary matched live-frame operations, not general SP-indexed data access.',
  observed_current_next_Main_overwrites_are_separate=True,bindings=bindings)


qualify_stack=qualify
