"""Read-only source complement for six explicitly observed scan histories.

These are retired CPU cells, never a footer/state normalization. Individual
vector tests still require live frames exact and reject read-before-write.
"""
import ast
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import check_shared_wwf_proxy_stack_1203 as Prior
import compose_shared_wwf_scan_used_1203 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT=Path(__file__).resolve().parents[2]
H=lambda q:sha256(q).hexdigest()
CELLS=tuple(range(0x1d0,0x1d6))
PRIOR_SHA='f4f55f37d8aa958d843f222150d697d6e2199bd95a953b181c8eba4363b19820'


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert H(Path(Prior.__file__).read_bytes())==PRIOR_SHA
    bundle=T.W.Symbols.bundle()
    allocations=sorted(set((int(q['start'],0),int(q['size'],0))for q in bundle['segs'].values()
        if q.get('name')in('"SHORTRAM"','"SMCCODE"')))
    assert allocations==[(0x100,0x5a),(0x15a,0x21)]
    aliases=[(n,q['val'])for n,q in bundle['syms'].items()
             if 'seg'in q and 0x17b<=int(q['val'],0)<0x200]
    assert not aliases
    tree=ast.parse(Path(Prior.__file__).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='frame_census')
    class Bound(ast.NodeTransformer):
        changes=0
        def visit_Constant(self,n):
            if n.value==0x1c5:self.changes+=1;return ast.copy_location(ast.Constant(max(CELLS)),n)
            return n
    modifier=Bound();node=modifier.visit(node);assert modifier.changes==1
    derived=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    namespace=dict(vars(Prior),CELLS=CELLS)
    exec(compile(derived,str(Path(__file__).resolve())+'::D0_D5_frame_reader','exec'),namespace)
    with patch.object(Prior,'CELLS',CELLS):
        census=namespace['frame_census']();assert not census['direct_pending_reads']
        frames=Prior.special_frames(raw,census)
        arrays=Prior.indexed_data(bundle,census)
        pointers=Prior.pointer_complement(raw)
    code=C.program()['code'];pc=C.START;offset=0;operands=[]
    sizes={'imp':1,'acc':1,'imm':2,'zpg':2,'zpx':2,'zpy':2,'inx':2,'iny':2,
           'rel':2,'abs':3,'abx':3,'aby':3,'ind':3}
    while offset<len(code):
        op,mode=MPU.disassemble[code[offset]];assert op!='???'
        assert op not in('TSX','TXS','PHA','PHP','PLA','PLP','RTI')
        assert mode not in('inx','iny','ind')
        if mode in('abs','abx','aby'):
            at=int.from_bytes(code[offset+1:offset+3],'little')
            assert not(0<=at<0x2000 and(at&0x7ff)<=max(CELLS)
                       and(at&0x7ff)+(255 if mode in('abx','aby')else 0)>=min(CELLS))
            operands.append((pc,op,mode,at))
        size=sizes[mode];offset+=size;pc+=size
    assert offset==165
    bindings={**census['bindings'],Path(__file__).resolve().relative_to(ROOT).as_posix():H(Path(__file__).read_bytes()),
        Path(Prior.__file__).resolve().relative_to(ROOT).as_posix():PRIOR_SHA,
        Path(C.__file__).resolve().relative_to(ROOT).as_posix():H(Path(C.__file__).read_bytes()),
        'smb1base-mmc5-expanded.cfg':H((ROOT/'smb1base-mmc5-expanded.cfg').read_bytes())}
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),covered_retired_cells=list(CELLS),
        exact_native_allocations=allocations,allocated_or_segment_symbols_in_retired_page1=aliases,
        source_frame_readers=len(census['frame_readers']),classified_live_copy_loops=frames['loops'],
        bounded_lower_or_named_data_arrays=arrays['rows'],direct_retired_readers=[],
        unknown_indexed_or_frame_readers=[],new_Core_operands=operands,
        new_Core_adds_no_explicit_stack_reader=True,
        initialized_indirect_RDA_VRAM_and_transition_domains=pointers,
        derived_frame_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        induction='For each named01D0..01D5 cell below the actualSP, stack allocation writes before loweringSP and valid reads consume aboveSP. Bounded copies and raising/discarding TXS retain their source-live-frame ancestry. No declared data array, allocated global, initialized indirect/RDA/VRAM reader consumes these retired values. Real ISR/current+nextMain write-before-read observations remain separately reported; this theorem does not relabel cells as already overwritten.',
        limits='Initialized source-owned native/private entry graph and nonwrapped valid stack. No arbitrary pointer/index/SMC corruption, raw private interior entry or stale detached-frame reuse.',
        bindings=bindings)


qualify_stack=qualify
