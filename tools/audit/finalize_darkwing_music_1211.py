"""Consolidate exact Darkwing music evidence, including remaining lag."""
import json
from pathlib import Path

import compose_darkwing_joint_host_v3_1211 as C
import run_darkwing_music_native_v3_1211 as N

ROOT=C.ROOT
PIN='c3baa9a4dca418dd47deede61682484ad99a563925013885f3aa304f12fda260'
OUT=ROOT/'build/darkwing-music-qualified-1211/receipt.json'
INPUTS={
 'ff-music-qualified-1211':'2fd6e4bb31efb3475b14807c67a45b3000a3080232b65c42ba5b49e48f79c566',
 'darkwing-music-host-source-1211':'011578bc6f81deed944e992e684b61e1d3c8794039365886b00407954a2cae51',
 'darkwing-music-independent-review-1211':'a7ea7c9ab41954e1797d0708ad840bce469857044fc9fc17017d8f2ccce41357',
 'darkwing-music-openings-native-1211':'66a97caed7d6f254173c586b0b77ea5a8886d4eff96de7e111a423649e58a51a',
 'darkwing-music-menu-native-1211':'8bf0c3a171e17558ac838b2d5115695d855625d158d8d27e30f6a5ac7d5b541e',
 'darkwing-music-controls-native-1211':'b07688fd6aeab0aaa6817c079690c751efbc7484f31c08d43a27baf9da71ea95',
}


def qualify():
    evidence={};bindings={}
    for name,h in INPUTS.items():
        path=ROOT/('docs/qa/'+name+'.json');data=path.read_bytes();assert C.H(data)==h,name
        q=json.loads(data);assert q['passed'],name
        evidence[name]=q;bindings[str(path.resolve())]=h
        for k,v in q.get('bindings',{}).items():
            p=Path(k);p=p if p.is_absolute()else ROOT/p
            assert C.H(p.read_bytes())==v,('Changed input',name,k)
            bindings[str(p.resolve())]=v
    assert evidence['ff-music-qualified-1211']['candidate_SHA256']==C.PARENT
    for name in INPUTS:
        if name!='ff-music-qualified-1211':assert evidence[name]['candidate_SHA256']==PIN
    source=evidence['darkwing-music-host-source-1211'];review=evidence['darkwing-music-independent-review-1211']
    assert source['bindings_unchanged_at_end']and source['all54_retained_records_literal']
    assert set(source['stages'])=={'opening','lifecycle','menu','foreign','fresh_inverse'}
    assert all(v['passed']for v in source['stages'].values())
    assert source['proven_core']['passed']and source['six_loan_reference_closure']['passed']
    assert review['writer_stopped']and review['source_review_complete']and review['source_unchanged']
    assert len(review['stages'])==9 and all(v['passed']for v in review['stages'].values())
    bridge=review['stages']['six_cell_bridge'];irq=review['stages']['IRQ_changed_normal']
    assert bridge['paired_V2_V3_bridges']==512 and bridge['X14_return_ABI']
    assert sum(irq['counts'].values())==1934 and irq['resumed_complete_NMI_state_maps_SMC_ZP_IO_exact']
    assert review['stages']['IRQ_changed_paused']['paused_typed_bridge_not_entered']
    native=evidence['darkwing-music-openings-native-1211'];menu=evidence['darkwing-music-menu-native-1211']
    for q in(native,menu):
        assert q['mode']=='candidate'and q['versioned_adapter_SHA256']==C.H(Path(N.__file__).read_bytes())
        assert q['composer_SHA256']==C.H(Path(C.__file__).read_bytes())
        assert len(q['cases'])==1 and q['cases'][0]['result']['passed']and q['cases'][0]['original_source']['passed']
    r=native['cases'][0]['result']['receipt'];m=menu['cases'][0]['result']['receipt']
    assert r['script_RAM_writes']==0 and r['measured_Main']==64 and r['native_lag_NMI']==20
    assert r['dw']['irq_calls']>0 and set(r['dw']['irq_lines'])=={'31'}
    assert m['characters']==41 and menu['cases'][0]['retained_FF_source']['passed']
    assert all(v['ticks']==v['nmis']and v['static_frames']==30 and v['IRQ_calls']==v['visible_scroll_writes']==0 and v['max_NMI_cycles']<29780 for v in m['results'])
    controls=evidence['darkwing-music-controls-native-1211'];assert len(controls['cases'])==8
    assert all(v['passed']and v['lag'][0]==v['lag'][1]and v['exact_APU_prefix_frames']>=64 for v in controls['cases'])
    raw=C.parent();image=C.compose(raw);assert C.H(raw)==C.PARENT and C.H(image)==PIN and C.inverse(image)==raw
    for p in(Path(__file__),Path(C.__file__),Path(N.__file__),Path(N.Frozen.__file__),Path(N.Controls.__file__),ROOT/'tools/audit/install_darkwing_music_1211.py'):
        bindings[str(p.resolve())]=C.H(p.read_bytes())
    return dict(passed=True,source_qualified=True,qualification_complete=True,parent_SHA256=C.PARENT,candidate_SHA256=PIN,
        bindings=bindings,evidence={k:dict(path='docs/qa/'+k+'.json',SHA256=h)for k,h in INPUTS.items()},
        physical_grant=dict(raw_banks=[49,50],core_bank=51,state=[0x7400,0x74a4],loan_ZP=[0xde,0xe4],new_RAM=0,
            scope='Only exact authenticated remaining-pool spans and versioned A/C38/E journal. Complete original16256B retained with displaced68B; exact fixedIRQ clone live in temporary lower49.',
            lower126_restored=True,mapper_header_CHR_and_RAM_sizes_unchanged=True),
        counts=dict(original_API_pairs=4104,producer_cases=16384,reader_cases=6144,status_cases=65536,bridge_pairs=512,
            changed_IRQ_vectors=1934,Main_publication_cases=280,actual_menu_rows=41,actual_foreign_controls=8),
        remaining_lag=dict(Darkwing_per64Main=20,previous_music_baseline=0,first_prototype=37,dual_window_prototype=27),
        scope='Original Darkwing driver/all12roles, source/SFX/owner lifecycle, declared nonnested IRQ/Main domains, actual opening and41-row sustained MusicTest plus8 unchanged foreign controls. Bounded prefixes, not full-song rendering timing/all-stage/all-powerup or lag-free acceptance.',
        nested_NMI_explicitly_excluded=True,remaining=['Actual Downloads replacement and exact private/actual script and observation replay.'],ROM_files=0)


if __name__=='__main__':
    q=qualify();OUT.parent.mkdir(parents=True,exist_ok=True);assert not OUT.exists()
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('DARKWING_QUALIFIED '+json.dumps(dict(passed=True,SHA256=C.H(OUT.read_bytes()),bindings=len(q['bindings']))),flush=True)
