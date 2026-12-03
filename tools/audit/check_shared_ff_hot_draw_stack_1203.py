"""Fresh retired-cell query of the frozen valid-frame stack-reader lemma.

No CPU matrix or observation is relabelled. This derives the source census
for the new exact cell set, retains the old manual source-frame classifications
and initialized-pointer contract, and checks the new prefix adds no reader.
"""
import ast
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import compose_shared_ff_hot_draw_1203 as C
import check_shared_wwf_proxy_stack_1203 as S

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
STACK_SHA='f4f55f37d8aa958d843f222150d697d6e2199bd95a953b181c8eba4363b19820'


def qualify(raw,candidate=None,cells=tuple(range(0x1ce,0x1dc))):
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    cells=tuple(sorted(set(cells)))
    assert cells and min(cells)>=0x17b and max(cells)<=0x1f7
    assert H(Path(S.__file__).read_bytes())==STACK_SHA
    parsed=ast.parse(Path(S.__file__).read_text())
    function=next(q for q in parsed.body if isinstance(q,ast.FunctionDef)and q.name=='frame_census')
    hits=0
    class Bound(ast.NodeTransformer):
        def visit_Constant(self,q):
            nonlocal hits
            if q.value==0x1c5:hits+=1;return ast.copy_location(ast.Constant(max(cells)),q)
            return q
    function=Bound().visit(function);assert hits==1
    tree=ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[]))
    namespace=dict(vars(S),CELLS=cells)
    exec(compile(tree,str(Path(__file__).resolve())+'::new_cells','exec'),namespace)
    census=namespace['frame_census']()
    assert not census['direct_pending_reads']
    bundle=C.T.W.Symbols.bundle()
    with patch.object(S,'CELLS',cells):
        frames=S.special_frames(raw,census)
        data=S.indexed_data(bundle,census)
        pointers=S.pointer_complement(raw)
    assert frames['passed']and data['passed']and pointers['passed']
    allocated=sorted(set((int(q['start'],0),int(q['size'],0))for q in bundle['segs'].values()
        if q.get('name')in ('"SHORTRAM"','"SMCCODE"')))
    assert allocated==[(0x100,0x5a),(0x15a,0x21)]
    old_qualify=next(q for q in parsed.body if isinstance(q,ast.FunctionDef)and q.name=='qualify')
    pins=next(q for q in old_qualify.body if isinstance(q,ast.Assign)
        and any(isinstance(t,ast.Name)and t.id=='sourcepins'for t in q.targets))
    sourcepins=ast.literal_eval(pins.value)
    for name,digest in sourcepins.items():assert H((ROOT/name).read_bytes())==digest
    aliases=[name for name,value in bundle['syms'].items()if 'seg'in value
        and 0x17b<=int(value['val'],0)<0x200]
    assert not aliases
    # The changed code adds no absolute, indirect or indexed page1 reader.
    # Its stack observations are only ordinary PLA/PLP of its just-pushed
    # P/A/X image. Y is untouched, and all entry SPs exit unchanged at FE2F.
    from py65.devices.mpu6502 import MPU
    code=C.program()['new'];todo=[C.START];seen={}
    while todo:
        pc=todo.pop()
        if pc in seen or not C.START<=pc<C.END:continue
        op=code[pc-C.START];mn,mode=MPU.disassemble[op]
        assert mn not in('???','BRK','JSR','LDY','TAY','INY','DEY','TYA')
        size=C.T.SIZES[mode];q=code[pc-C.START:pc-C.START+size]
        seen[pc]=(mn,mode,q.hex())
        if mode not in('imm','imp','acc','rel'):
            operand=int.from_bytes(q[1:],'little')
            assert operand>=0x2000 or mn=='STA'and operand in(0x162,0x16a,0x16c,0x16d)
        if mn=='JMP':assert q==bytes.fromhex('4c2ffe');continue
        todo.append(pc+size)
        if mode=='rel':todo.append(pc+2+(q[1]if q[1]<128 else q[1]-256))
    assert raw[C.off(96,0xab25):C.off(96,0xab25)+6]==bytes.fromhex('babd130129fe')
    return dict(passed=True,source_CPU_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        covered_retired_cells=list(cells),native_allocated_aliases_above017A=aliases,
        native_page1_allocations=allocated,original_bound_source_pins_rechecked=True,
        fresh_frame_census=census,source_special_frames_and_TXS=frames,
        lower_base_named_indexed_data=data,initialized_pointer_complement=pointers,
        derived_frame_census_AST_SHA256=H(ast.dump(tree,include_attributes=False).encode()),
        new_prefix_official_heads=len(seen),new_prefix_page1_data_readers=[],
        canonical_admission='Separate ingress gate must establish real incoming SFC frame SP<=FA. Removed Y cell is entrySP-3<=F7; 01F9/01FA markers cannot be that cell. No arbitrary rawnear/high-SP/interior admission is inferred here.',
        future_first_read='Retired cells remain unoverwritten history when reported. PHA/PHP/JSR/IRQ/NMI write before loweringSP; pops and authenticated frame peeks consume live frames. Classified TXS operations only discard or restore a freshly saved live frame. Under the retained valid nonwrapped/initialized-pointer ABI no first read precedes a write.',
        observed_history_not_claimed_overwritten=True,old_matrix_results_not_relabelled=True,
        scope='Existing admitted valid frames/indices/pointers, nonwrapped stack and original non-nested audio. Fresh static cell-range query; actual callback/Main/ISR endpoints and ingress are separate required gates.',
        source_SHA256={**census['bindings'],**sourcepins,
            str(Path(__file__).resolve()):H(Path(__file__).read_bytes()),
            str(Path(S.__file__).resolve()):STACK_SHA,str(Path(C.__file__).resolve()):H(Path(C.__file__).read_bytes()),
            str(Path(S.Residency.__file__).resolve()):H(Path(S.Residency.__file__).read_bytes()),
            'smb1base-mmc5-expanded.cfg':H((ROOT/'smb1base-mmc5-expanded.cfg').read_bytes())},
        Mesen=False,ROM_files=0,output_files=0)


if __name__=='__main__':
    import json
    print('FF_HOT_STACK '+json.dumps(qualify(C.T.ROM.read_bytes()),separators=(',',':')),flush=True)
