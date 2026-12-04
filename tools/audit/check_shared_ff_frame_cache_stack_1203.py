"""Fresh source/valid-frame retired-cell complement for frame-cache helpers.

No CPU observations are rerun or relabelled. Query cells are actual retired
history, never scratch. This derives the frozen source census at the exact
new bounds and checks every added native helper's page1/data reader domain.
"""
import ast
import argparse
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import check_shared_ff_frame_cache_isr_1203 as Core
import check_shared_wwf_proxy_stack_1203 as S
import check_shared_ff_hot_draw_stack_final_1203 as Actor

C,T,ROOT=Core.C,Core.T,Core.ROOT
H=lambda x:sha256(x).hexdigest()
STACK_SHA='f4f55f37d8aa958d843f222150d697d6e2199bd95a953b181c8eba4363b19820'
ACTOR_SHA='4477e62dfbe5e4a20915407bf8d4e60049d0cde0064dfc1ac1595f9bc64e33b5'


def qualify(raw,image,cells):
    Core.pins();expected,metadata=C.construction(raw);assert bytes(image)==expected
    assert H(Path(S.__file__).read_bytes())==STACK_SHA
    assert H(Path(Actor.__file__).read_bytes())==ACTOR_SHA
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
    ns=dict(vars(S),CELLS=cells);exec(compile(derived,str(Path(__file__).resolve())+'::queried_cells','exec'),ns)
    census=ns['frame_census']();assert not census['direct_pending_reads']
    bundle=T.W.Symbols.bundle()
    with patch.object(S,'CELLS',cells):
        special=S.special_frames(raw,census)
        arrays=Actor.actor_arrays(bundle,census,cells)
        pointers=S.pointer_complement(raw)
    assert special['passed']and arrays['passed']and pointers['passed']
    assert not{0x1f9,0x1fa}&set(cells)
    special['marker_contract']='Actual queried retired cells exclude01F9/01FA; live Main/SFC markers are not treated as lower retireddata.'
    q=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='qualify')
    pin=next(n for n in q.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='sourcepins'for t in n.targets))
    sourcepins=ast.literal_eval(pin.value)
    for name,digest in sourcepins.items():assert H((ROOT/name).read_bytes())==digest
    allocations=sorted(set((int(v['start'],0),int(v['size'],0))for v in bundle['segs'].values()
        if v.get('name')in('"SHORTRAM"','"SMCCODE"')))
    assert allocations==[(0x100,0x5a),(0x15a,0x21)]
    assert not[(k,v['val'])for k,v in bundle['syms'].items()if 'seg'in v and 0x17b<=int(v['val'],0)<0x200]
    assert raw[C.off(96,0xab25):C.off(96,0xab25)+6]==bytes.fromhex('babd130129fe')
    frame_reads=[];frame_writes=[];indirect=[];heads=[]
    regions=[(62,*r)for r in metadata['helpers']]+[(63,'MainEnd',C.End.START,C.End.END-C.End.START)]
    for bank,name,start,length in regions:
        at=C.off(bank,start);code=image[at:at+length];offset=0
        while offset<length:
            pc=start+offset;op=code[offset];mn,mode=MPU.disassemble[op];n=T.SIZES[mode]
            assert offset+n<=length and mn not in('???','BRK','TXS','RTI'),(name,hex(pc),mn,mode)
            operand=int.from_bytes(code[offset+1:offset+n],'little')if n>1 else None
            heads.append((name,pc,mn,mode,code[offset:offset+n].hex()))
            if mode in('abs','abx','aby')and operand<0x2000:
                physical=operand&0x7ff
                if mode=='abs':assert physical not in cells
                elif physical<=max(cells)and physical+255>=min(cells):
                    assert mode=='abx'
                    if mn=='LDA':
                        assert physical in(0x104,0x107,0x108);frame_reads.append((name,pc,physical))
                    else:
                        assert mn=='STA'and physical in(0x105,0x106);frame_writes.append((name,pc,physical))
            if mode in('inx','iny','ind'):
                assert mode=='iny'and mn=='LDA'and operand==3 and name.startswith('PublicPACK')
                indirect.append((name,pc,operand))
            offset+=n
        assert offset==length
    assert len(frame_reads)==3 and sorted(q[2]for q in frame_reads)==[0x104,0x107,0x108]
    assert len(frame_writes)==2 and sorted(q[2]for q in frame_writes)==[0x105,0x106]
    assert len(indirect)==2
    stubs=[]
    for head in sorted(C.COLD):
        at=C.off(62,head);code=image[at:at+5]
        assert code[0]==0x20
        pointer=head+2 # actual JSR pushed word; public decoder readsY1/2
        target=int.from_bytes(code[3:5],'little')
        assert pointer>=0x8000 and pointer+2<0xc000
        stubs.append(dict(head=head,JSR_target=int.from_bytes(code[1:3],'little'),word_pointer=pointer,word_values=[pointer+1,pointer+2],target=target))
    program=C.Layout.L.D.program();text=program['source']
    assert 'tsx\n lda $0107,x\n sta R0\n lda $0108,x\n sta R1' in text
    assert 'ldy #1\n lda (R0),y\n sta Target\n iny\n lda (R0),y' in text
    assert 'tsx\n sta $0105,x\n lda #>SuccessTailMinusOne\n sta $0106,x' in text
    bindings={**census['bindings'],**sourcepins}
    for module in(Core,C,S,Actor,C.Layout,C.Layout.L,C.Layout.L.D):
        path=Path(module.__file__).resolve();bindings[path.as_posix()]=H(path.read_bytes())
    path=Path(__file__).resolve();bindings[path.as_posix()]=H(path.read_bytes())
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),covered_retired_cells=list(cells),
        fresh_frame_census=census,derived_frame_census_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        source_special_frames_and_TXS=special,fresh_actor_indexed_domains=arrays,
        initialized_pointer_RDA_VRAM_and_transition_domains=pointers,
        exact_native_allocations=allocations,new_official_helper_heads=heads,
        new_frame_readers=frame_reads,new_live_return_word_writers=frame_writes,
        new_indirect_descriptor_reads=indirect,initialized_native_stub_words=stubs,
        frame_contracts=['Reject0104,X is the same TSX-derived savedP field as oldFwCheck AA71; its four saved live bytes precede thepeek.',
            'PublicPACK snapshots P/A/X/Y plusR0/R1 beforeTSX; offsets7/8 read its own just-created stubJSR returnword. It reads onlynativeROM word bytes at thatreturn+1/+2, thenrestoresR0/R1.',
            'AfterpoppingR0/R1, PACK offsets5/6 rewrite onlythat same still-live stubJSR returnword; original outercallerframe is untouched. P/A/X/Y pops use their just-pushed frame.',
            'No addedhelper usesTXS or a storedSP. Ordinary PHA/PHP/JSR/IRQ/NMI write beforeallocating; pops and source-typed framepeeks consume onlylive bytes. Existing typedframe/TXS/descriptor transitions are freshlyqueriedabove.'],
        future_first_read='At retirement each namedcell isbelow actualSP. Under original nonwrapped validframe/initialized-pointer ABI its first future live consumption requires a priorpush/allocation/write. Observed remaining_unread lists are retained; no overwrite or byteidentity is inferred.',
        source_CPU_only=True,CPU_cases=0,Mesen=False,ROM_files=0,output_files=0,
        scope='Exact observed cellquery, initialized valid native/private descriptors, bounded actor indices and canonical nonwrapped frames. Public/cold R0 scratch/NMI race and actual interrupted endpoints remain separate mandatory gates.',
        bindings=bindings)


def main():
    import json
    ap=argparse.ArgumentParser();ap.add_argument('--seal',action='store_true');args=ap.parse_args()
    data=json.loads(Core.OUT.read_text());original=Core.OUT.read_bytes()
    assert data['owned_changed_cut_stages_complete']and set(data['stages'])==set(Core.ROOTS)
    cells=set();counts=0
    for result in data['stages'].values():
        assert result['passed']and result['qualification_complete']
        cells.update(result['retired_cells']);counts+=sum(result['vectors'].values())
    assert counts==294 and sum(r['tested_cuts']for r in data['stages'].values())==98
    raw=C.Begin.ROM.read_bytes();image,_=C.construction(raw)
    result=qualify(raw,image,cells)
    for path,digest in data['bindings'].items():assert H(Path(path).read_bytes())==digest
    source=Path(__file__).read_bytes()
    assert Core.OUT.read_bytes()==original
    if args.seal:
        assert 'future_stack'not in data
        data['future_stack']=result;data['passed']=data['qualification_complete']=True
        data['bindings'].update({str((ROOT/p).resolve()if not Path(p).is_absolute()else Path(p).resolve()):h
            for p,h in result['bindings'].items()})
        data['stack_checker_SHA256']=H(source);data['stack_checker_source']=source.decode()
        data['total_changed_cuts']=98;data['total_vectors']=294
        data['scope_complete']='Owned genuine FF Main miss/hit/heartbeat/end changed-cut vectors + future-reader complement only; full component public/cold/foreign/header/RAM/native gates remain separate.'
        data['actual_normal_ready_end_cuts']=sum(1 for r in data['stages']['end']['witnesses']if r['NmiDisable']==0 and r['vector']=='nmi')
        assert Path(__file__).read_bytes()==source
        Core.save(data)
    print('FRAME_CACHE_STACK '+json.dumps(dict(passed=True,cells=sorted(cells),vectors=counts,
        source_SHA256=H(source),receipt_SHA256=H(Core.OUT.read_bytes())if args.seal else None,
        remaining_unread_by_stage={k:v['remaining_unread']for k,v in data['stages'].items()}),separators=(',',':')),flush=True)


if __name__=='__main__':main()
