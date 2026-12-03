"""Receipt-only consolidation of the scoped WWF empty-proxy source proof.

No CPU matrix replay, ROM writer, native runner or installer.  The existing
unqualified one-file checkpoint becomes the complete source receipt only
after every independent gate is explicitly complete and source-bound.
"""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path

import check_shared_wwf_proxy_empty_1203 as Q
import compose_shared_wwf_proxy_current_1203 as Publish

ROOT=Q.ROOT
H=lambda data:sha256(data).hexdigest()
CONTROLS=('MARIO','MINI MARIO','BASS','SONIC','FF FIGHTER','PRINCE PERSIA')


def fit_provenance(stage):
    historical=stage['executed_checker_source']
    assert H(historical.encode())==stage['executed_checker_SHA256']
    old,current=ast.parse(historical),ast.parse(Path(Q.__file__).read_text())
    pick=lambda tree:next(q for q in tree.body if isinstance(q,ast.FunctionDef) and q.name=='fit')
    dump=lambda node:ast.dump(node,include_attributes=False)
    assert dump(pick(old))==dump(pick(current))
    assert H(dump(pick(old)).encode())==stage['executed_fit_AST_SHA256']
    # Flat-bus fixture repair happened after the cheap fit, before any
    # primitive CPU case. All fit globals/imports and its function are exact.
    top=lambda tree:[dump(q) for q in tree.body if isinstance(q,(ast.Import,ast.ImportFrom,ast.Assign))]
    assert top(old)==top(current)
    return dict(passed=True,historical_executed_checker_SHA256=stage['executed_checker_SHA256'],
        current_checker_SHA256=H(Path(Q.__file__).read_bytes()),
        fit_function_AST_SHA256=stage['executed_fit_AST_SHA256'],
        fit_function_and_top_level_imports_constants_AST_identical=True,
        fixture_change='Flat.rawtags added for the strict CPU alias after fit; no CPU case had executed in the failed initial primitive attempt.',
        no_completed_CPU_matrix_replayed=True)


def merge_bindings(value,out,fit_old=None):
    if isinstance(value,list):
        for q in value:merge_bindings(q,out,fit_old)
    elif isinstance(value,dict):
        for key,child in value.items():
            if key in('bindings','source_SHA256','sources','current_bindings') and isinstance(child,dict):
                for name,digest in child.items():
                    assert isinstance(digest,str) and len(digest)==64,(key,name)
                    if fit_old is not None and name=='tools/audit/check_shared_wwf_proxy_empty_1203.py' and digest==fit_old:
                        continue
                    p=Path(name);p=p if p.is_absolute() else ROOT/p
                    assert p.is_file() and H(p.read_bytes())==digest,('Current exact source binding',name)
                    assert name not in out or out[name]==digest,('Conflicting executed dependency',name)
                    out[name]=digest
            else:merge_bindings(child,out,fit_old)


def finalize(isr_path,checkpoint=Q.OUT):
    import check_shared_wwf_proxy_empty_ingress_1203 as Ingress
    import check_shared_wwf_proxy_admission_1203 as Admission
    import check_shared_wwf_proxy_consumers_1203 as Consumers
    import check_shared_wwf_proxy_stack_1203 as Stack
    checkpoint=Path(checkpoint).resolve();isr_path=Path(isr_path).resolve()
    assert checkpoint.is_relative_to(ROOT/'build') and checkpoint!=isr_path
    data=json.loads(checkpoint.read_text())
    assert not data['passed'] and data['parent_SHA256']==Publish.PARENT
    assert data['candidate_SHA256']==Publish.CANDIDATE
    stages=data['stages'];required={'fit','primitive_zero','primitive_negative','primitive_positive'}
    required|={'mains_'+name for name in Q.NAMES+CONTROLS}
    required|={'callbacks_'+name for name in Q.NAMES}
    assert set(stages)==required and all(q['passed'] for q in stages.values())
    assert all(q['source_CPU_only'] and not q['Mesen'] for q in stages.values())
    assert all(q['candidate_SHA256']==Publish.CANDIDATE for q in stages.values())
    fit=stages['fit'];provenance=fit_provenance(fit)
    assert fit['inverse_exact'] and fit['occupied_307_bytes_unchanged']
    assert fit['actual_owned_prefix_bytes']==fit['used']==53 and fit['spare']==0
    for kind,cases,hist in (
        ('zero',65536,{'262':1536,'261':64000}),
        ('negative',65536,{'263':1536,'261':64000}),
        ('positive',13824,{'-4':13824})):
        value=stages['primitive_'+kind]
        assert value['cases']==cases and value['cycle_saving_histogram']==hist
        assert value['full_AXYP_and_live_frame_exact'] and value['no_R_or_private_endpoint_waiver']
    for name in Q.NAMES+CONTROLS:
        value=stages['mains_'+name];assert len(value['rows'])==1
        row=value['rows'][0];assert row['name']==name and row['paired_Main']==18
        assert row['saving_histogram']==({'1572':18} if name in Q.NAMES else {'0':18})
        assert value['full_native0100_017A_liveframe_private_SMC_hardware_exact']
    for name in Q.NAMES:
        value=stages['callbacks_'+name]
        assert value['cases']==263 and value['complete_current_and_next_NMI_Main_continuations']==7
        assert value['mirror_normalized_dead_read_before_overwrite']==0
        assert not value['remaining_unread_dead_history']
        assert value['no_native_SMC_private_or_footer_waivers']
        assert value['exact_all_mapper_PPU_OAM_and_private_store_transactions']
        assert value['rows'][0]['normal_public']['raw_snapshot_entries']==0
    isr=json.loads(isr_path.read_text())
    assert isr['passed'] and isr['source_CPU_only'] and not isr['Mesen']
    assert isr['parent_SHA256']==Publish.PARENT and isr['candidate_SHA256']==Publish.CANDIDATE
    expected={name+':Main' for name in Q.NAMES}|{'HULK HOGAN:positive-prefix'}
    assert set(isr['stages'])==set(isr['planned'])==expected
    assert isr['empty_cohorts_complete']
    cuts=vectors=0;unread=set()
    for name,row in isr['stages'].items():
        assert row['passed'] and row['source_CPU_only'] and not row['Mesen']
        assert row['dead_read_before_overwrite']==0
        assert row['tested_cuts']==row.get('cut_count',row.get('cuts'))
        assert not row.get('additional_state_or_hardware_masks',row.get('extra_state_or_hardware_masks'))
        assert row.get('full_callback_current_and_following_Main',row.get('complete_callback_current_and_next_NMI_Main'))
        cuts+=row['tested_cuts'];vectors+=row['vectors'].get('irq',0)+row['vectors'].get('nmi',0)
        unread.update(row['remaining_unread_retired_stack_bytes'])
    assert isr['static_domains']['passed']
    raw=Q.C.current_parent(Q.T.ROM.read_bytes());image=Publish.compose(raw)
    assert Publish.inverse(image)==raw
    ingress=Ingress.qualify(raw,image);admission=Admission.qualify(raw,image)
    consumers=Consumers.qualify(raw,image)
    stack=Stack.qualify(raw,image)
    assert ingress['passed'] and admission['passed'] and consumers['passed'] and stack['passed']
    assert admission['all_genuine_snapshot_entries_NmiDisable_FF']
    assert unread<=set(stack['covered_retired_cells']), 'Future stack-reader/transition proof must cover every retained unread cell'
    bindings={}
    merge_bindings(data,bindings,fit['executed_checker_SHA256'])
    merge_bindings(isr,bindings)
    merge_bindings(ingress,bindings);merge_bindings(admission,bindings);merge_bindings(consumers,bindings)
    merge_bindings(stack,bindings)
    for p in (Path(__file__).resolve(),Path(Q.__file__).resolve(),Path(Publish.__file__).resolve(),
              Path(Ingress.__file__).resolve(),Path(Admission.__file__).resolve(),Path(Consumers.__file__).resolve(),Path(Stack.__file__).resolve(),isr_path):
        bindings[p.relative_to(ROOT).as_posix()]=H(p.read_bytes())
    data.update(passed=True,source_qualified=True,source_CPU_only=True,Mesen=False,
        native_qualified=False,candidate_qualified=False,qualified=False,
        source_SHA256=bindings,bindings=bindings,fit_stage_provenance=provenance,
        independent_ingress=ingress,independent_admission=admission,independent_proxy_consumers=consumers,
        independent_future_stack_lifetime=stack,
        inherited_ISR_path=isr_path.relative_to(ROOT).as_posix(),inherited_ISR_SHA256=H(isr_path.read_bytes()),
        ISR={k:v for k,v in isr.items() if k not in ('bindings','executed_source_text')},
        source_summary=dict(primitive_API_pairs=144896,actual_Main_pairs=216,
            WWF_Main_cycles_saved=1572,control_Main_delta=0,positive_Snapshot_extra_cycles=4,
            complete_callback_pairs=1578,current_and_following_NMI_Main_continuations=42,
            changed_instruction_cuts=cuts,IRQ_busyNMI_vectors=vectors,
            remaining_retired_dead_bytes_unread_through_following_Main=sorted(unread),
            read_before_overwrite=0,changed_bytes=53,new_RAM_bytes=0,private_packet_cookie_changes=0),
        scope='Exact c128 to DAAC only. Native actor/parser/spawn work and every occupied Snapshot body/check/store remain. Each empty valid slot saves262cycles; each positive Flag call adds4. Only original53B admission changes, all307B tail and CHR/private packets exact. Public post-Main calls decline at existing foreground identity guard; genuine admitted raw calls are source-proved busy. No private/SMC/footer/mapper mask. Concrete retired stack history is watched and reported, not claimed byte-identical.',
        provenance='Original completed stage objects and executed checker hashes retained. Only the cheap pre-CPU fit used the earlier checker; its function/import/constant AST identity is revalidated explicitly. Receipt finalization replays no CPU matrix.',
        pending=['Root private native and actual Downloads tests before delivery.'])
    for name,digest in bindings.items():
        p=Path(name);p=p if p.is_absolute() else ROOT/p
        assert H(p.read_bytes())==digest,('Final source binding',name)
    with checkpoint.open('w',encoding='utf-8',newline='\n') as stream:
        json.dump(data,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    return dict(passed=True,source_CPU_only=True,path=checkpoint.relative_to(ROOT).as_posix(),
                SHA256=H(checkpoint.read_bytes()),bindings=len(bindings),parent_SHA256=Publish.PARENT,
                candidate_SHA256=Publish.CANDIDATE,summary=data['source_summary'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--isr-proof',type=Path,required=True)
    parser.add_argument('--checkpoint',type=Path,default=Q.OUT)
    args=parser.parse_args()
    print(json.dumps(finalize(args.isr_proof,args.checkpoint),separators=(',',':')),flush=True)
