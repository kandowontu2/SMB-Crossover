"""Freeze the small current-clear child; native dummy-read validation remains."""
from pathlib import Path
import argparse,json
import music_source_pin_1221 as Pin
import study_shared_lives_clear_pairs_1221 as C


def run(a):
    path=a.output/'receipt.json';q=json.loads(path.read_text());root=Path(__file__).resolve().parents[2]
    assert all(q[name]['passed']for name in('layout','leaf','callers_and_ISR'))and not q.get('failure')
    sources={name:C.H((root/'tools/audit'/name).read_bytes())for name in(
        'study_shared_lives_clear_pairs_1221.py','qualify_shared_lives_clear_pairs_1221.py',
        'check_shared_lives_clear_callers_1221.py','qualify_lives_portrait_isr_1214.py')}
    assert sources['study_shared_lives_clear_pairs_1221.py']==q['composer_SHA256']==q['callers_and_ISR']['composer_SHA256']
    assert sources['qualify_shared_lives_clear_pairs_1221.py']==q['source_SHA256']
    assert sources['check_shared_lives_clear_callers_1221.py']==q['callers_and_ISR']['source_SHA256']
    frozen=json.loads((root/'docs/qa/lives-incremental-match-source-1221.json').read_text())['direct_component_hashes']
    decoders={name:frozen[name]for name in('study_prince_y_cursor_1221.py','study_prince_match_stack_1221.py',
        'study_music_fetch_fallthrough_1221.py','compose_music_token_copy_1221.py')}
    assert all(C.H((root/'tools/audit'/name).read_bytes())==digest for name,digest in decoders.items())
    raw,_=Pin.read();installed=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=C.compose(installed);assert C.H(image)==q['rebased_candidate_SHA256']
    assert C.inverse(image,installed)==installed and C.H(C.compose(raw))==q['candidate_SHA256']
    rows=q['callers_and_ISR']['rows'];cuts=[cut for row in rows.values()for cut in row['cuts']]
    assert len(rows)==3 and len(cuts)==90
    irq=sum(row['interrupt_counts'].get('IRQ',0)for row in rows.values())
    nmi=sum(row['interrupt_counts'].get('NMI',0)for row in rows.values())
    assert irq==nmi==180
    q['source_qualification']=dict(passed=True,source_only=True,native_complete=False,installed=False,
        source_SHA256=C.H(Path(__file__).read_bytes()),sources=sources,four_delivered_decoders_unchanged=decoders,
        owner='Existing PRG10 A240..<A264 36-byte routine; staged B4AF..<B4CF remains literal',
        current_parent_CPU=2100,candidate_CPU=1647,CPU_saved_per_call=453,
        aliases_and_all256_P_cases=1024,genuine_callers=list(rows),reached_instruction_state_cuts=len(cuts),
        actual_unmasked_IRQ=irq,actual_busy_NMI=nmi,
        minimum_SP=min(cut[kind]['minimum_SP']for cut in cuts for kind in('IRQ','NMI')),
        exact_raw_public_return_native_targets_ordered_writes_live_stack_PPU_CHR_palette=True,
        required_native_gate='New biased absolute-Y stores cause dummy reads5F07..5F50 and6771..67D3; functional source CPU does not issue those bus reads. Validate native Downloads-context behavior before delivery.',
        no_native_frame_or_FPS_claim=True)
    path.write_text(json.dumps(q,indent=2)+'\n')
    print('SHARED_CLEAR_SEALED',C.H(path.read_bytes()),path.stat().st_size,q['rebased_candidate_SHA256'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
