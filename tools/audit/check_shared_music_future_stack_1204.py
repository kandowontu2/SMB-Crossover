"""Fresh current music retired-cell first-reader source complement.

Reexecutes source clauses for the exact observed cells. No historical CPU
receipt is relabelled, no retired cell is zeroed or promised overwritten.
"""
import ast
import copy
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import compose_shared_music_current_1204 as C
import check_shared_music_long_match_tick_1204 as K
import check_shared_wwf_proxy_stack_1203 as Stack
import check_shared_ff_hot_draw_stack_final_1203 as ActorClause
import compose_shared_sonic_point_read_1204 as Point

ROOT=C.ROOT;H=C.H
OUT=ROOT/'build/music-long-match-source-1204/receipt.json'
STACK_SHA='f4f55f37d8aa958d843f222150d697d6e2199bd95a953b181c8eba4363b19820'
ACTOR_SHA='4477e62dfbe5e4a20915407bf8d4e60049d0cde0064dfc1ac1595f9bc64e33b5'
CELLS=tuple(sorted({0x1cd,0x1ce,0x1cf,0x1d1,*range(0x1d6,0x1db)}))
READS={'LDA','LDX','LDY','ADC','SBC','AND','ORA','EOR','CMP','CPX','CPY','BIT','ASL','LSR','ROL','ROR','INC','DEC'}
GET=lambda raw,b,p,n:raw[C.Music.off(b,p):C.Music.off(b,p)+n]


def machine_readers(rows,cells):
    result=[]
    for r in rows:
        if r['op']not in READS:continue
        mode=r['mode'];v=r['operand']
        if mode in('imp','acc','imm','rel'):continue
        if mode in('inx','iny','ind'):
            result.append(dict(PC=r['pc'],op=r['op'],mode=mode,pointer=v,indirect=True));continue
        if mode in('zpx','zpy'):domain={(v+i)&255 for i in range(256)}
        else:domain={((v+i)&65535)for i in range(256 if mode in('abx','aby')else 1)}
        hits=sorted({a&0x7ff for a in domain if 0<=a<0x2000}&set(cells))
        if hits:result.append(dict(PC=r['pc'],op=r['op'],mode=mode,operand=v,retired_hits=hits))
    return result


def qualify(raw,candidate=None,cells=CELLS):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image=C.compose(raw)if candidate is None else bytes(candidate)
    assert H(image)==C.CANDIDATE and C.inverse(image)==raw
    cells=tuple(sorted(set(cells)));assert cells==CELLS
    assert H(Path(Stack.__file__).read_bytes())==STACK_SHA
    assert H(Path(ActorClause.__file__).read_bytes())==ACTOR_SHA
    # Use the exact existing source parser with only its literal upper query
    # limit changed. CPU mirrors are normalized by that frozen parser.
    source_tree=ast.parse(Path(Stack.__file__).read_text())
    frame=copy.deepcopy(next(q for q in source_tree.body if isinstance(q,ast.FunctionDef)and q.name=='frame_census'))
    class Bound(ast.NodeTransformer):
        changes=0
        def visit_Constant(self,node):
            if node.value==0x1c5:
                self.changes+=1
                return ast.copy_location(ast.Constant(max(cells)),node)
            return node
    change=Bound();frame=change.visit(frame);assert change.changes==1
    derived=ast.fix_missing_locations(ast.Module(body=[frame],type_ignores=[]))
    namespace=dict(vars(Stack),CELLS=cells)
    exec(compile(derived,str(Path(__file__).resolve())+'::current_cells','exec'),namespace)
    census=namespace['frame_census']();assert not census['direct_pending_reads']
    with K.T.context():bundle=K.T.W.Symbols.bundle()
    with patch.object(Stack,'CELLS',cells):
        frames=Stack.special_frames(raw,census)
        arrays=ActorClause.actor_arrays(bundle,census,cells)
        pointers=Stack.pointer_complement(raw)
    assert frames['passed']and arrays['passed']and pointers['passed']
    # Actual folded frameworker is not inferred from stale expanded_audio.s.
    # Two pushes precede TSX;0102,X is exactly the freshly pushed A cell.
    body=GET(raw,38,0xc1c2,30)
    assert body==GET(image,38,0xc1c2,30)==bytes.fromhex('488a48babd0201aabdfcc08d396fbd3ec185debd80c185df68aa68a5df60')
    reader=C.Music.listing(body,0xc1c2)
    assert [r['op']for r in reader[:6]]==['PHA','TXA','PHA','TSX','LDA','TAX']
    assert reader[4]['code']==bytes.fromhex('bd0201')
    assert [r['op']for r in reader[-5:]]==['PLA','TAX','PLA','LDA','RTS']
    assert CounterLike(reader,'PHA')==CounterLike(reader,'PLA')==2
    # All reflowed old/new decoder machine readers are freshly checked. The
    # three indirect data sites have initialized ROM/macro/history domains.
    machine=[]
    for kind,blob,start in(('old',C.Music.program()['old_code'],0xc858),
                           ('new',C.Music.program()['new_code'],0xc854)):
        heads=C.Music.listing(blob,start);leads=machine_readers(heads,cells)
        assert all(r.get('indirect')for r in leads),(kind,'New direct/indexed retired consumer',leads)
        assert {r['pointer']for r in leads}<={0xde,0xe3,0xe5}
        assert all(r['mode']=='iny'for r in leads)
        machine.append(dict(kind=kind,direct_or_indexed_hits=[],indirect_data_sites=leads,
            code_SHA256=H(blob),JSR_targets=[(r['pc'],r['operand'])for r in heads if r['op']=='JSR']))
    # The only newly introduced operation with a stack effect is the extra
    # ordinaryRawByte JSR. It allocates its return before RTS can consume it.
    old=C.Music.program()['old_code'];new=C.Music.program()['new_code']
    old_calls=sum(r['op']=='JSR'for r in C.Music.listing(old,0xc858))
    new_calls=sum(r['op']=='JSR'for r in C.Music.listing(new,0xc854))
    assert new_calls==old_calls+1
    assert not any(r['op']in('TXS','TSX')for r in C.Music.listing(new,0xc854))
    # CurrentPoint is an exact disjoint retained component, not an old source
    # assumption. Its current worker has no implicit/explicit stack activity.
    base=Point.inverse(raw);assert H(base)==C.Music.PARENT
    point=Point.program();point_at=Point.kernel_offset(Point.START-0xa000)
    assert raw[point_at:point_at+365]==image[point_at:point_at+365]==point['new']
    assert not any(r['op']in('JSR','PHA','PLA','PHP','PLP','TXS','TSX')for r in point['instructions'])
    allocated=sorted(set((int(r['start'],0),int(r['size'],0))for r in bundle['segs'].values()
        if r.get('name')in('"SHORTRAM"','"SMCCODE"')))
    assert allocated==[(0x100,0x5a),(0x15a,0x21)]
    aliases=[(name,r['val'])for name,r in bundle['syms'].items()if'seg'in r and 0x17b<=int(r['val'],0)<0x200]
    assert not aliases
    component=ROOT/'docs/qa/music-long-match-component-source-1204.json'
    tick=ROOT/'docs/qa/music-long-match-tick-source-1204.json'
    async_path=ROOT/'docs/qa/music-current-async-domains-1204.json'
    assert H(component.read_bytes())=='92f41623fca280aed1eabdae096b46b2650713caa1067ec31cf0538b3c5e82f0'
    assert H(tick.read_bytes())=='4f8e833f7cb73e521ba36561016f7eea4c471208222619c6511661d3a5db3351'
    assert H(async_path.read_bytes())=='f65ef4ba51aefdd182a1a713bde58296eecde46a2bce4bd7cb0b41ace580dfae'
    comp=json.loads(component.read_bytes());tick_proof=json.loads(tick.read_bytes())
    assert comp['passed']and tick_proof['passed']and tick_proof['all66_actual_source_roots_observed']
    bindings=dict(comp['bindings'])
    for p in(component,tick,async_path,Path(__file__),Path(Stack.__file__),Path(ActorClause.__file__),
             Path(C.__file__),Path(K.__file__),Path(Point.__file__),Path(Point.Point.__file__)):
        bindings[p.resolve().relative_to(ROOT).as_posix()]=H(p.read_bytes())
    bindings.update(census['bindings'])
    for name,digest in bindings.items():
        path=Path(name);path=path if path.is_absolute()else ROOT/path
        assert H(path.read_bytes())==digest,('Current binding',name)
    return dict(passed=True,source_future_first_reader_lemma_only=True,CPU_cases_replayed=0,
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,covered_retired_cells=list(cells),
        native_page1_allocations=allocated,native_allocated_aliases_in_retired_interval=aliases,
        source_frame_census=census,source_frame_query_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        special_frames_and_TXS=frames,indexed_native_object_and_array_domains=arrays,
        initialized_indirect_and_transition_domains=pointers,current_C38_machine_readers=machine,
        actual_ReadSongPointer_frame=dict(physical_bank=38,PC_half_open=[0xc1c2,0xc1e0],SHA256=H(body),
            reader_PC=reader[4]['pc'],effective_address='AfterPHA(A)/TXA/PHA(X), TSX=s-2. LDA0102,X reads0100+s, thefreshlypushedoriginalA. BothPLA restorepriorSP; nearRTS consumesitsownpriorJSRframe.',
            entry_condition='Initializedvalidnonwrappednearframe, s>=2. Currentcapturedaudioframes satisfy strongerbounds; no arbitraryrawentry/overflowclaim.'),
        new_field0_stack_operation='OneordinaryJSRCBA4, sequentialatthesameexistingRawBytecall depth; itsownreturnword iswrittenbeforeRTS readsit. NoTXS/TSX ornewexplicitstackdata operand.',
        initialized_cursor_domain='All66recoded streamsretainexactdecodedtokens andall221reachablemacros; compressedsourcecursorisA000..BFFF andmacrodataisC38 C4B0..C854, neverCPU01xx/mirrors. Copy/output pointersare7400..7BFF withY0 and2KiBwrap. Theseareactualsource/CPUvalidatedfields, notan arbitrarypointerinjectiontheorem.',
        retained_current_Point_no_stack_activity=True,staged_Chip_unreachable=True,
        staged_Chip_scope='DormantChipbyteshave no registeredhost/audioentryorRAMallocation; inherited82cf ownership excludesanyactualcurrententry. Theyarenotintroducedasfuturecallersbythisstoragecomponent.',
        first_reader_induction='AtretirementcellsarebelowactualSP. PHA/PHP/JSR/IRQ/NMI writebeforeloweringSP; pops/returns andvalidatedframepeeks readaboveliveSP. Classifiedframe-discardTXS raisesSP, anddetachedrestorewritesitssavedframe beforeconsumption. Direct/mirror/indexeddata/initializedpointerdomains aboveexcludeindependentfirstreads. Thereforeanyfuturefirstreadrequiresanallocation/write underthenonwrappedvalid-frameABI.',
        observed_unread_cells_not_claimed_overwritten=True,retired_memory_not_zeroed=True,blanket_stack_or_footer_masks=False,
        scope='Exactqueriedcurrentcells only; source-validcanonicalnonwrappedframes andinitializedmusic/pose/VRAM/RDA/native-objectindices. No arbitrarycorruptSP/pointer/SMC, rawinteriorentry, invalidpose/track, staledetachedframe orunmountedChipdriverexecution.',
        bindings=bindings,Mesen=False,ROM_files=0,runtime_mount_qualified=False)


def CounterLike(rows,op):return sum(r['op']==op for r in rows)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    prior=OUT.read_bytes()if OUT.exists()else None
    if prior is not None:
        previous=json.loads(prior)
        assert previous['passed']and previous['source_future_first_reader_lemma_only']
        assert previous['parent_SHA256']==C.PARENT and previous['candidate_SHA256']==C.CANDIDATE
        assert set(previous['covered_retired_cells'])<=set(CELLS)
    q=qualify(C.Sonic.ROM.read_bytes())
    if prior is not None:q['superseded_narrow_source_query']=dict(SHA256=H(prior),
        cells=previous['covered_retired_cells'],reason='NewgenuineScrooge01CE plusfullutilitySHAguard; allsourceclausesfreshlyreexecuted, noCPUcaseoroldresultreused.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_FUTURE_STACK '+json.dumps(dict(passed=True,SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,
        cells=q['covered_retired_cells'],bindings=len(q['bindings']))),flush=True)
