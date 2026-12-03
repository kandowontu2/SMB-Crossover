"""Consolidate retained parser-front stages and Root's frozen source review."""
import ast
import ctypes
import json
from pathlib import Path
import check_shared_parser_front_lifetime_1203 as Q
import check_enemy_offset_consumers_1203 as Consumers


def natural_mains(raw):
    base,trial=Q.images(raw)
    with Q.T.context():
        for name in Q.NAMES:
            pair=[Q.P.start(code,name) for code in (base,trial)];rows=[]
            for phase,pad in (('idle',0),('Right',1),('Right+A',129),('release',0)):
                costs=[];cpus=[]
                for m in pair:
                    Q.J.clear(m);cost,_=Q.B.main_step(m,pad,Q.Capture());costs.append(cost)
                    c=Q.N.NesMPU(memory=m,pc=0)
                    c.a,c.x,c.y,c.p,c.sp,c.pc=m.joint_last_Main;cpus.append(c)
                Q.Q.equal(*cpus,(name,phase,'natural independent cold/Main'))
                rows.append(dict(phase=phase,cycles=costs,saved=costs[0]-costs[1]))
            Q.flush('natural_'+name,dict(passed=True,name=name,Main=4,rows=rows,
                actual_unmodified_inputs=True,all_native_0100_017A_SMC_liveframe_WRAM_IO_exact=True),raw)


def finalize(raw):
    base,trial=Q.images(raw)
    receipt=json.loads(Q.OUT.read_text());stages=receipt['stages']
    assert receipt['source_SHA256']==Q.bindings(), 'Executed checker/dependencies changed'
    allcases=[r['name'] for r in Q.cases(raw,'all')]
    rowcases=[r['name'] for r in Q.cases(raw,'rowf')]
    wanted={name+'_'+domain+'_'+case
        for name,cases in (('MARIO',allcases),('HULK HOGAN',rowcases),('SONIC',rowcases))
        for domain in ('busy','normal') for case in cases}
    wanted|={'natural_'+name for name in Q.NAMES}
    assert set(stages)==wanted,('Missing named front stages',sorted(wanted-set(stages)))
    vectors=dict(irq=0,nmi=0);windows=0
    for key,row in stages.items():
        if key.startswith('natural_'):
            assert row['passed'] and row['Main']==4
            continue
        assert row['passed'] and row['read_before_overwrite']==row['blanket_masks']==0
        assert row['ISR_073C_and_internal_RAM_mirror_reads']==row['ISR_073C_writes']==0
        assert row['real_NmiDisable']==(255 if row['domain']=='busy' else 0)
        for vector in vectors:vectors[vector]+=row['vectors'].get(vector,0)
        if row['case'].startswith('row0F_'):
            assert len(row['intermediate_offset_differences'])==2
            windows+=len(row['intermediate_offset_differences'])
    assert vectors==dict(irq=1508,nmi=1508),vectors
    assert len(stages)==43 and windows==48
    provenance=receipt['execution_provenance_before_normal_NMI_invariant_correction']
    source=Path(Q.__file__).read_text();tree=ast.parse(source)
    nodes=[n for n in tree.body if not (isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=='interrupt')]
    protocol=Q.H(ast.dump(ast.Module(body=nodes,type_ignores=[]),include_attributes=False).encode())
    assert protocol==provenance['unchanged_core_AST_SHA256']
    assert provenance['executed_checker_SHA256']=='498b38e0bc0b4d2b1c24d9a153bd580154f69d5d49a72fb186c21dadd8260ee4'
    assert len(provenance['stage_keys'])==28
    assert 'Q.interrupt(c,kind)' in provenance['old_interrupt_source']
    provenance['validated_implication']='Earlier passed stages required0140..017A unchanged, which implies the retained15A..017A condition. Only this own-NMI invariant was narrowed because baseline normalNMI publishesCurrentBankC0146; pairwise allnative0100..017A and allCPUexecution/continuation remain unchanged.'
    review=Q.Ingress.qualify(raw)
    readers=Consumers.qualify(raw)
    assert Q.H(Path(Q.Ingress.__file__).read_bytes())=='306236af8599dbc24b1117291471bce7ab01dc2e03e91b56e5a7fe3eea7768e5'
    assert Q.H(Path(Consumers.__file__).read_bytes())=='f61bbd17148c09dd817ee5db788e783fcc8c2f1e333e29c8ab5a2364a2d26a50'
    assert Q.H(Path(Q.Primitive.__file__).read_bytes()).startswith('0615fc48')
    primitive=dict(passed=True,inherited_Root_execution=True,CPU_cases_replayed_here=0,
        pairs=131072,matrix_counts=[65536,65536],all256_raw_P_and_offsets=True,
        source_checker='tools/audit/check_shared_parser_native_primitives_1203.py',
        checker_SHA256=Q.H(Path(Q.Primitive.__file__).read_bytes()),
        declared_scope='Root retained local endpoint execution; exact same fragments mounted here. Front lifetime is supplied by the40 full-stage objects, not inferred from the primitive.')
    bindings=dict(receipt['source_SHA256'])
    bindings.update(review.get('source_SHA256',{}));bindings.update(readers['source_SHA256'])
    funder=Q.ROOT/'docs/qa/shared-parser-native-funding-source-1203.json'
    assert Q.H(funder.read_bytes())=='0d05eaa931543edb117ca67330a7084ac271491b6a72128b4ec93eeed91b751c'
    bindings[funder.relative_to(Q.ROOT).as_posix()]=Q.H(funder.read_bytes())
    path=Path(__file__).resolve();bindings[path.relative_to(Q.ROOT).as_posix()]=Q.H(path.read_bytes())
    reverse=bytearray(trial);at=Q.C.off(2,0xa679)
    reverse[at:at+91]=Q.C.OLD_FRONT
    assert bytes(reverse)==base
    receipt.update(passed=True,source_CPU_only=True,Mesen=False,ROM_files=0,captures=0,
        source_front_qualified=True,source_SHA256=bindings,candidate_SHA256=Q.H(trial),
        baseline_SHA256=Q.H(base),front_inverse_to_exact_isolated_funder=True,
        scope='Only native2 A679..A6D3 front rewrite over the separately qualified isolated native funder. Original distantBCC9041 retained; noBBgetter/batchworker/gateway execution claimed.',
        static_ingress=review,offset_source_domains=readers,inherited_primitive=primitive,
        source_CPU_summary=dict(typed_cases=40,natural_independent_cold_Main=12,IRQ=vectors['irq'],NMI=vectors['nmi'],
            actual_busy_Main_and_normal_ready_SFC_lineages=True,
            no_NmiDisable_or_Main_marker_mutation=True,intermediate_offset_difference_windows=windows,
            IRQ_NMI_073C_and_mirror_read_write_events=0,
            all_native_0100_017A_SMC_liveframe_full_WRAM_ordered_IO_exact=True,
            callback_currentMain_next_normalNMI_Main_exact=True,
            mirror_normalized_retired_history_read_before_overwrite=0,blanket_masks=0),
        fixture_limits=['All vectors explicitly parameterize native source APIs; none is a natural stage/pickup/actor-birth claim.',
            'Normal ready status and busy Main frame are genuine; parameter fields select immutable native enemy-data bytes.',
            'The masked2E residual uses contiguous enemy-data bytes outside a published record boundary; it is a typed API guard supplement.',
            'Initialized audio pointer/source ownership is retained; no arbitrary corrupt-pointer or fresh all-owner compiled-audio CFG theorem.'],
        continuation_protocol='Busy cases: source callback, pending complete Main, next genuine normalNMI/Main. Normal-ready cases: source callback then next genuine normalNMI/Main; no pending Main is fabricated.')
    Q.OUT.write_text(json.dumps(receipt,indent=2)+'\n')
    return dict(passed=True,path=Q.OUT.relative_to(Q.ROOT).as_posix(),
        receipt_SHA256=Q.H(Q.OUT.read_bytes()),bytes=Q.OUT.stat().st_size,
        bindings=len(bindings),parent_SHA256=Q.H(raw),baseline_SHA256=Q.H(base),
        candidate_SHA256=Q.H(trial),checker_SHA256=Q.H(Path(Q.__file__).read_bytes()),
        summary=receipt['source_CPU_summary'])


if __name__=='__main__':
    import sys
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    if '--mains' in sys.argv:natural_mains(Q.T.ROM.read_bytes())
    else:print(json.dumps(finalize(Q.T.ROM.read_bytes()),separators=(',',':')),flush=True)
