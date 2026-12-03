"""Consolidate only already-flushed fixed-funder stages; no CPU replay/ROM."""
from hashlib import sha256
import inspect
import json
from pathlib import Path
import check_shared_parser_native_funding_1203 as Q
import check_shared_parser_native_ingress_1203 as Review


def finalize(raw):
    raw=bytes(raw);trial,proposal=Q.image(raw)
    receipt=json.loads(Q.OUT.read_text());stages=receipt['stages']
    assert receipt['parent_SHA256']==Q.H(raw) and receipt['candidate_SHA256']==Q.H(trial)
    # Every CPU stage ran the unchanged complete checker; none is relabeled
    # with a later source hash after an append or fixture correction.
    assert receipt['source_SHA256']==Q.bindings()
    wanted={f'callback_{name}' for name in Q.NAMES}
    wanted|={f'bridge_isr_{name}' for name in Q.NAMES}
    wanted|={f'clear_alias_{alias}' for alias in Q.ALIASES}
    assert set(stages)==wanted,('Incomplete named source coverage',sorted(wanted-set(stages)))
    for name in Q.NAMES:
        cb=stages['callback_'+name];irq=stages['bridge_isr_'+name]
        assert len(cb['independent_cold_Main'])==4
        assert irq['passed'] and irq['read_before_overwrite']==0
        assert cb['dead_history']['read_before_overwrite']==0
        assert cb['saved']==(25 if cb['raw']==3 else 8)
        assert all(row['saved']==cb['saved'] for row in cb['independent_cold_Main'])
    for alias in Q.ALIASES:
        row=stages['clear_alias_'+str(alias)]
        assert row['passed'] and row['cuts']==106 and row['cycles']==[349,349]
        assert row['vectors']==dict(irq=106,nmi=106)
    review=Review.qualify(raw,trial)
    fields=dict(irq=0,nmi=0)
    for key,row in stages.items():
        if key.startswith(('bridge_isr_','clear_alias_')):
            for vector in fields:fields[vector]+=row['vectors'].get(vector,0)
    assert fields==dict(irq=660,nmi=660),fields
    rows=Q.C.extents(raw,parser=False)
    parent=bytearray(trial)
    for at,old,new in rows:
        assert bytes(parent[at:at+len(new)])==new
        parent[at:at+len(new)]=old
    assert bytes(parent)==raw
    bindings=dict(receipt['source_SHA256'])
    bindings.update(review['source_SHA256'])
    for module in (Q.W.Symbols,Q.P.O,Q.P.O.UI,Q.P.O.UI.F,Q.P.Current,
                   Q.P.Current.Cadence,Q.P.Current.Cadence.Previous,Q.J.Scan):
        path=Path(module.__file__).resolve()
        assert path.is_relative_to(Q.ROOT)
        bindings[path.relative_to(Q.ROOT).as_posix()]=Q.H(path.read_bytes())
    for path in (Path(__file__),Path(inspect.getfile(Q.N.NesMPU))):
        path=path.resolve();assert path.is_relative_to(Q.ROOT)
        bindings[path.relative_to(Q.ROOT).as_posix()]=Q.H(path.read_bytes())
    receipt.update(passed=True,source_CPU_only=True,source_funder_qualified=True,
        Mesen=False,ROM_files=0,captures=0,source_SHA256=bindings,
        scope='Only fixed31B post-BG bridge plus byte-identical17B terrainClear relocation. Parser front/gateway, BBgetter and batchworker require their separate proofs.',
        native_runtime_composer_unchanged=True,parser_gateway_present=False,
        source_CPU_summary=dict(bridge_callbacks=7,independent_cold_Main=28,
            IRQ=fields['irq'],busy_NMI=fields['nmi'],source_API_Clear_aliases=4,
            complete_actual_caller_currentMain_nextNormalNMI_Main=True,
            all_native_0100_017A_all_SMC_liveframes_full_WRAM_ordered_maps_IO_exact=True,
            mirror_normalized_dead_history_read_before_overwrite=0,blanket_masks=0),
        ingress_review=review,canonical_inverse_to_exact_parent=True,
        exact_native_extents=[dict(offset=at,bytes=len(old),old_SHA256=Q.H(old),new_SHA256=Q.H(new)) for at,old,new in rows])
    Q.OUT.write_text(json.dumps(receipt,indent=2)+'\n')
    return dict(passed=True,path=Q.OUT.relative_to(Q.ROOT).as_posix(),
                receipt_SHA256=Q.H(Q.OUT.read_bytes()),bytes=Q.OUT.stat().st_size,
                bindings=len(bindings),parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(trial),
                checker_SHA256=Q.H(Path(Q.__file__).read_bytes()),
                ingress_SHA256=Q.H(Path(Review.__file__).read_bytes()),
                source_CPU_summary=receipt['source_CPU_summary'])


if __name__=='__main__':
    print(json.dumps(finalize(Q.T.ROM.read_bytes()),separators=(',',':')),flush=True)
