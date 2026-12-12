"""Merge disjoint interrupt checks only for the same verified MMC5 bytes."""
from pathlib import Path
import json
import check_parodius_music_irq_1212 as IRQ
import check_parodius_irq_transitions_1212 as Change
import compose_parodius_area_1212 as C

ROOT,H=C.ROOT,C.H
OUT=ROOT/'build/pa-irq-verified-1212/receipt.json'


def main():
    image=C.compose(C.parent())
    cases={}
    bindings={}
    batches=[]
    q=dict(passed=False,candidate_SHA256=H(image),parent_SHA256=C.PARENT,cases=cases,bindings=bindings,batches=batches)
    for name,want in (('parodius-area-irq',IRQ.CASES[:8]),('pa-area-irq-a',IRQ.CASES[8:11]),('pa-area-irq-b',IRQ.CASES[11:])):
        data=(ROOT/'build'/(name+'-1212')/'receipt.json').read_bytes()
        r=json.loads(data)
        assert r['candidate_SHA256']==H(image) and r['parent_SHA256']==C.PARENT
        assert r['preflight']['passed']and r['fixed_IRQ']['passed']
        assert r['zero_page00_native_baseline']['same_write_trace']
        assert set(want)<=r['cases'].keys()
        for k,v in r['bindings'].items():
            assert H(Path(k).read_bytes())==v,k
            bindings[Path(k).resolve().relative_to(ROOT).as_posix()]=v
        batches.append(dict(name=name,SHA256=H(data),used=want,
            previous_observer_failure=r.get('prior_observer_failure'),
            transition_observer=name.startswith('pa-')))
        for key in want:
            row=r['cases'][key]
            assert key not in cases and row['passed'] and row['case']==key
            assert row['exact_native_private_R0_SMC_borrowedZP_live_stack_maps_and_resumed_hardware']
            assert row['minimum_SP']>=0x7f
            n=row['counts']['IRQ_0']
            assert n==row['counts']['IRQ_128'] and n>0 and row['IRQ_cycle_histogram']=={'120':2*n}
            if name=='parodius-area-irq' or key=='resume':
                assert not row['E_publications'],'No logger-visible bank status observations on original instrumented cases'
            cases[key]={k:v for k,v in row.items()if k!='reached_heads'}
        q['zero_page00_native_baseline']=r['zero_page00_native_baseline']
        q['preflight']=r['preflight']
        q['fixed_IRQ']=r['fixed_IRQ']
    for path in (__file__,Change.__file__,IRQ.__file__):
        k=Path(path).resolve().relative_to(ROOT).as_posix()
        bindings[k]=H(Path(path).read_bytes())
    assert list(cases)==list(IRQ.CASES)
    q.update(passed=True,total_vectors=2*sum(r['counts']['IRQ_0']for r in cases.values()),
             minimum_SP=min(r['minimum_SP']for r in cases.values()),
             max_logical_NMI_cycles=max(r['max_logical_NMI_cycles']for r in cases.values()),
             scope='Modeled IRQ cuts inside complete host NMIs with both pending states. The separate native suite tests DMA, samples and Audio Test timing. Variant change tests release of the old owner. A new area request is required after release.')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('IRQ',len(cases),q['total_vectors'],q['minimum_SP'],q['max_logical_NMI_cycles'])


if __name__=='__main__':main()
