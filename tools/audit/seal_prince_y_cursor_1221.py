"""Seal the single source receipt; compose publisher rebasing only in memory."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import music_source_pin_1221 as Input
import study_jay_menu_deadline_1215 as Deadline
import study_prince_y_cursor_1221 as C

H=lambda b:sha256(b).hexdigest()


def run(a):
    path=a.output/'receipt.json'
    q=json.loads(path.read_text())
    stages=('layout','whole','output_faults','mount_and_validator','ISR','failure_ISR')
    for key in stages:
        assert q[key]['passed'] and not q[key].get('failure'),key
    assert not q.get('failure')
    sources={
        'composer':'study_prince_y_cursor_1221.py',
        'whole':'qualify_prince_y_cursor_1221.py',
        'output_faults':'check_prince_y_cursor_faults_1221.py',
        'mount_and_validator':'check_prince_y_cursor_mount_1221.py',
        'ISR':'check_prince_y_cursor_isr_1221.py',
        'failure_ISR':'check_prince_y_cursor_isr_1221.py',
    }
    hashes={k:H(Path(__file__).with_name(v).read_bytes())for k,v in sources.items()}
    assert hashes['composer']==q['composer_SHA256']
    assert hashes['whole']==q['source_SHA256']
    for key in ('output_faults','mount_and_validator','ISR','failure_ISR'):
        assert q[key]['source_SHA256']==hashes[key]
        assert q[key]['composer_SHA256']==hashes['composer']
        assert q[key]['candidate_SHA256']==q['candidate_SHA256']

    before=q['whole']['parent']['cold']['decoder_returns']
    after=q['whole']['child']['cold']['decoder_returns']
    assert before==after and [r['stream']for r in before]==[0,3,1,2]
    proof=q['whole']['child']['proof'];isr=q['ISR'];fault=q['failure_ISR']
    assert (proof['puts'],proof['tokens'],proof['GetByte_calls'],isr['Setup_calls'])==(18325,6159,14666,1559)
    expected=3*proof['puts']+3*proof['tokens']+isr['Setup_calls']-6
    assert expected==q['whole']['cycles_saved']==75005
    assert {r['stream']for r in isr['cuts']if r['role']=='helper'}=={0,1,3}
    assert fault['role_counts']['fault_adapter_or_unwind']==9
    assert fault['stopped_after_genuine_failure_RTS']
    assert len(q['output_faults']['rows'])==9
    legacy=[r['spec']for r in q['output_faults']['rows']if r['child_failure']['legacy_terminal']]
    assert len(legacy)==3 and all(r[0]==3 for r in legacy)
    assert len(q['mount_and_validator']['rows'])==6

    raw,installed_hash=Input.read();installed=Input.P.Sunny.ROM.read_bytes()
    assert H(installed)==installed_hash
    normalized=C.compose(raw);rebased=C.compose(installed)
    assert H(normalized)==q['candidate_SHA256']
    assert Deadline.local(normalized)==rebased
    assert Deadline.local(rebased,True)==normalized
    assert C.inverse(rebased,installed)==installed
    assert H(Input.P.Sunny.ROM.read_bytes())==installed_hash

    q['source_qualification']={
        'passed':True,'source_only':True,'Mesen':False,'ROM_files':0,'installed':False,
        'source_SHA256':H(Path(__file__).read_bytes()),'source_hashes':hashes,
        'all_four_decoder_return_AXYP_SP_and_private_tail_exact':True,
        'corrected_source_cycles_saved':expected,
        'savings_formula':'3*18325 output bytes + 3*6159 token checks + 1559 Setup calls - 6 Done-tail cycles',
        'local_CE_cycles':6,'global_CE_table_unchanged':q['layout']['local_cycle_table']['global_table_not_mutated'],
        'reached_ISR_cuts':isr['reached_cuts']+fault['reached_cuts'],
        'actual_busy_NMIs':isr['actual_busy_NMIs']+fault['actual_busy_NMIs'],
        'actual_masked_IRQ_checks':isr['masked_IRQ_checks']+fault['masked_IRQ_checks'],
        'minimum_SP':min(isr['minimum_SP'],fault['minimum_SP']),
        'temporary_helper_absent_during_final_state':True,
        'installed_publisher_parent_SHA256':installed_hash,
        'normalized_candidate_SHA256':H(normalized),'rebased_candidate_SHA256':H(rebased),
        'exact_publisher_commutation_and_inverse':True,
        'unmodified_existing_contracts':{
            'legacy_RAM1_fault_terminals':legacy,
            'legacy_RAM1_fault_scope':'Both parent and child reach the same PC1904/SP188 terminal. Fresh public cold re-invocation retries exactly; no automatic game recovery or new fail-closed repair is claimed.',
            'runtime_validator':'Current parent and child compare first4 cookie bytes. Late12 are accepted by both; full16 publication and source digest are retained.',
        },
        'remaining':'Root native candidate timing/controls and delivery qualification. Source IRQ checks are genuinely masked under actual I1; no unmasked-IRQ or native cadence claim.',
    }
    path.write_text(json.dumps(q,indent=2)+'\n')
    print('PRINCE_Y_SEALED',H(path.read_bytes()),path.stat().st_size,H(rebased),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
