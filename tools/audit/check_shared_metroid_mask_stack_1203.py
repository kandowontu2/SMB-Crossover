"""Candidate-specific future-reader query for measured selector IRQ history.

Reuses exact frozen source clauses at freshly queried cell bounds, not their
old CPU observations. Native semantic state is never removed from equality.
"""
import ast
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import compose_shared_metroid_mask_selector_v2_1203 as C
import check_shared_ff_frame_cache_stack_1203 as Prior
import check_shared_metroid_mask_readers_1203 as Readers

ROOT=C.ROOT
S,Actor,T=Prior.S,Prior.Actor,Prior.T
H=lambda b:sha256(b).hexdigest()
PRIOR_SHA='423579ac1ca9186c52340b8a3dd4a36b1b1041a6fa63a268d5b3e9fe290a30dd'


def qualify(raw,image,cells):
    assert C.compose(raw)==image
    assert H(Path(Prior.__file__).read_bytes())==PRIOR_SHA
    assert H(Path(S.__file__).read_bytes())==Prior.STACK_SHA
    assert H(Path(Actor.__file__).read_bytes())==Prior.ACTOR_SHA
    cells=tuple(sorted(set(cells)));assert cells and min(cells)>=0x17b and max(cells)<=0x1f7
    tree=ast.parse(Path(S.__file__).read_text())
    frame=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='frame_census')
    class Bound(ast.NodeTransformer):
        changes=0
        def visit_Constant(self,n):
            if n.value==0x1c5:self.changes+=1;return ast.copy_location(ast.Constant(max(cells)),n)
            return n
    bound=Bound();frame=bound.visit(frame);assert bound.changes==1
    derived=ast.fix_missing_locations(ast.Module(body=[frame],type_ignores=[]))
    ns=dict(vars(S),CELLS=cells);exec(compile(derived,str(Path(__file__).resolve())+'::actual_retired_union','exec'),ns)
    census=ns['frame_census']();assert not census['direct_pending_reads']
    bundle=T.W.Symbols.bundle()
    with patch.object(S,'CELLS',cells):
        special=S.special_frames(raw,census)
        arrays=Actor.actor_arrays(bundle,census,cells)
        pointers=S.pointer_complement(raw)
    assert special['passed']and arrays['passed']and pointers['passed']
    reader=Readers.qualify(raw,image)
    q=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='qualify')
    pin=next(n for n in q.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='sourcepins'for t in n.targets))
    sourcepins=ast.literal_eval(pin.value)
    for name,digest in sourcepins.items():assert H((ROOT/name).read_bytes())==digest
    allocations=sorted(set((int(v['start'],0),int(v['size'],0))for v in bundle['segs'].values()
        if v.get('name')in('"SHORTRAM"','"SMCCODE"')))
    assert allocations==[(0x100,0x5a),(0x15a,0x21)]
    assert not[(k,v['val'])for k,v in bundle['syms'].items()if 'seg'in v and 0x17b<=int(v['val'],0)<0x200]
    code=C.program()['code'];i=0;heads=[];stack=[];indirect=[];bounded_stores=[]
    while i<len(code):
        op=code[i];mn,mode=MPU.disassemble[op];n=T.SIZES[mode]
        assert mn not in('???','BRK','TXS','TSX','RTI','JSR')
        v=int.from_bytes(code[i+1:i+n],'little')if n>1 else None
        if mode in('abs','abx','aby')and v<0x2000:
            # The unchanged descriptor copy is an absolute,Y store, not an
            # unbounded page1 reader. LDY0/INY/CPY4 fixesY to0..3; IRQs restore
            # each interruptedY literally. Its endpoint isE3, belowretiredRAM.
            assert (C.START+i,mn,mode,v)==(0xd4ca,'STA','aby',0xe0)
            assert code[9:21]==bytes.fromhex('a000b1e499e000c8c004d0f6')
            assert 0xe0+3<min(cells)
            bounded_stores.append((C.START+i,v,0,3,0xe3))
        if mode in('inx','iny','ind'):
            assert mn=='LDA'and mode=='iny'and v in(0xe0,0xe4);indirect.append((C.START+i,v))
        if mn in('PHA','PLA'):stack.append((C.START+i,mn))
        heads.append((C.START+i,mn,mode,v));i+=n
    assert len(stack)==2 and [v[1]for v in stack]==['PHA','PLA']
    assert len(indirect)==4
    bindings={**census['bindings'],**sourcepins,**reader['bindings']}
    for module in(Prior,S,Actor,C,Readers):
        path=Path(module.__file__).resolve();bindings[path.as_posix()]=H(path.read_bytes())
    path=Path(__file__).resolve();bindings[path.as_posix()]=H(path.read_bytes())
    return dict(passed=True,covered_retired_cells=list(cells),fresh_frame_census=census,
        derived_frame_census_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        source_special_frames_and_TXS=special,fresh_actor_indexed_domains=arrays,
        initialized_pointer_RDA_VRAM_and_transition_domains=pointers,exact_native_allocations=allocations,
        new_official_selector_heads=heads,new_stack_operations=stack,new_indirect_readers=indirect,new_bounded_scratch_stores=bounded_stores,
        selector_frame='The original input-maskPHA and matchingPLA allocate/read one live byte at unchangeddepth. No new savedSP, TSX/TXS, arbitrary page1 reader or detachedframe exists.',
        descriptor_domain='E4=D200+one of10sourceownedrows; E0 is its immutableC97 pointertable. Actual descriptor/table bytes and all256masks are separately qualified; no pointer canaddressnative/mirroredpage1.',
        future_first_read='Actual queried cells are retired below both interruptedSPs. First future live consumption requires priorwriting allocation/push under frozen initialized-pointer/nonwrapped-frame ABI. Literal observed remaining_unread arrays remainunchanged; no overwrite inferred.',
        scope='Existing initializedRogue/native/private descriptors and nonwrappedvalidframes; no arbitrary corruptpointer, stale detachedframe, synthesized privateentry or nestedAudioUpdate claim.',
        CPU_cases=0,source_CPU_only=True,Mesen=False,bindings=bindings)
