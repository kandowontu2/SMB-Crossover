"""Consolidate frozen music proofs and native observations, without CPU replay.

This qualifies the exact codec/repack on the current MMC5 parent. Chip data
is dormant; its host entry and SMB3 music remain separate integrations.
"""
import json
from pathlib import Path

import compose_shared_music_current_1204 as C

ROOT, H = C.ROOT, C.H
OUT = ROOT/'build/music-current-final-1211/receipt.json'
PROOFS = {
 'music-long-match-component-source-1204': '92f41623fca280aed1eabdae096b46b2650713caa1067ec31cf0538b3c5e82f0',
 'music-long-match-tick-source-1204': '4f8e833f7cb73e521ba36561016f7eea4c471208222619c6511661d3a5db3351',
 'music-current-nmi-prefix-1204': 'a82addacf32289bb13d753b74ad697418ec8a2e968c6a2c86803bad5ac6f924d',
 'music-current-nmi-irq-source-1204': '137758b7df7e2ac823c478a418993fca92957a1493d071950d1178a656e30062',
 'music-current-async-domains-1204': 'f65ef4ba51aefdd182a1a713bde58296eecde46a2bce4bd7cb0b41ace580dfae',
 'music-current-future-stack-source-1204': '82cc34cd83595e5fe040e7ec8880c9122552e8946a03c9d1c94559821069c330',
 'music-current-native-bass-1204': '0d68b71367542d8d09cad25c1853f5fc8a507c465bed1e9f066531ee1c5dd458',
 'music-current-native-families-1204': 'f5b9e50f29e5b78898036642fa008e2a010697165854341244099d75deecc967',
 'music-current-native-controls-1204': '22992db72dcdd1e875a0d6fd63d6cbd9267f280428cd4cf0df4438402e164eb0',
}


def consolidate(raw):
    image, bridge = C.construction(raw)
    assert C.inverse(image) == bytes(raw)
    evidence, bindings = {}, {}
    for name, digest in PROOFS.items():
        path = ROOT/('docs/qa/'+name+'.json')
        assert H(path.read_bytes()) == digest, ('Frozen evidence', name)
        q = json.loads(path.read_bytes())
        evidence[name] = q
        bindings[path.relative_to(ROOT).as_posix()] = digest
        for n, d in q.get('bindings', {}).items():
            bound = Path(n)
            if not bound.is_absolute():
                bound = ROOT/bound
            assert H(bound.read_bytes()) == d, ('Changed proof input', name, n)
            bindings[str(bound.resolve())] = d
    component = evidence['music-long-match-component-source-1204']
    tick = evidence['music-long-match-tick-source-1204']
    assert component['passed'] and component['atomic_codec_and_data_component_qualified']
    assert component['candidate_SHA256'] == C.Music.CANDIDATE
    assert tick['passed'] and tick['registered_Tick_source_semantics_qualified']
    assert tick['all66_actual_source_roots_observed']
    assert tick['complete_counts']['total_registered_Update_pairs'] == 20133
    nmi_count = main_count = irq_count = 0
    retired = set()
    for name in ('music-current-nmi-prefix-1204', 'music-current-nmi-irq-source-1204'):
        # Each prior aggregate intentionally remains incomplete. Its named
        # completed stages are used with the independent async/future lemmas.
        for stage in evidence[name]['stages'].values():
            assert stage['passed'] and stage['candidate_SHA256'] == C.CANDIDATE
            retired.update(stage['retired_cells'])
            for row in stage['rows']:
                nmi_count += row['NMI_pairs']
                main_count += row['Main_pairs']
                irq_count += len(row['IRQ_vectors'])
    assert (nmi_count, main_count, irq_count) == (258, 256, 836)
    async_proof = evidence['music-current-async-domains-1204']
    future = evidence['music-current-future-stack-source-1204']
    assert async_proof['passed'] and async_proof['IRQ_has_no_decoder_cursor_history_cue_owner_or_PRGmapper_access']
    assert future['passed'] and retired <= set(future['covered_retired_cells'])
    assert future['covered_retired_cells'] == [0x1cd,0x1ce,0x1cf,0x1d1,*range(0x1d6,0x1db)]
    cases, frames = [], 0
    for name in ('music-current-native-bass-1204', 'music-current-native-families-1204', 'music-current-native-controls-1204'):
        native = evidence[name]
        assert native['passed'] and native['candidate_SHA256'] == C.CANDIDATE
        for case in native['cases']:
            assert case['passed'] and len(case['results']) == 2
            parent, candidate = case['results']
            assert parent['mode'] == 'parent' and candidate['mode'] == 'candidate'
            for entry, pin in ((parent,C.PARENT),(candidate,C.CANDIDATE)):
                result = entry['result']
                assert result['passed'] and result['native_Mesen'] and not result['images'] and not result['outputs_written']
                assert result['ROM_SHA256'] == result['receipt']['ROM_SHA256'] == pin
                assert result['receipt']['script_RAM_writes'] == 0
            audio = [entry['result']['receipt']['audio']['frames'] for entry in (parent,candidate)]
            assert len(audio[0]) == len(audio[1]) == case['native_APU_prefix_frames']
            assert audio[0] == audio[1], ('Every ordered native APU frame', case['name'])
            frames += len(audio[0])
            cases.append(case['name'])
    assert len(cases) == len(set(cases)) == 18 and frames == 1464
    for path in (Path(__file__), Path(C.__file__)):
        bindings[path.relative_to(ROOT).as_posix()] = H(path.read_bytes())
    return dict(passed=True, source_qualified=True, qualification_complete=True,
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE, bridge=bridge,
        evidence={n:dict(path='docs/qa/'+n+'.json',SHA256=h)for n,h in PROOFS.items()},
        bindings=bindings, CPU_cases_replayed=0, ROM_files=0,
        counts=dict(complete_stream_bytes=1046729, registered_Update_pairs=20133,
            full_NMI_pairs=nmi_count, Main_pairs=main_count, IRQ_vectors=irq_count,
            native_characters=cases, native_APU_frame_pairs=frames),
        source_scope='Exact all66 codec streams/macros, registered native caller transitions, current-parent disjoint bridge, actual normal/lag NMI/IRQ paths plus source IRQ exclusion and valid initialized nonwrapped-frame first-reader clauses.',
        native_scope='18 genuine controller-only cold/menu/Start opening pairs; every retained native APU write/frame exact, sampled lag unchanged. No full campaign, full-tune waveform or physical-console theorem.',
        remaining=['Actual Downloads launch and exact private replay comparison before delivery.',
            'Chip/Dale host entry and SMB3 soundtrack remain separate, unmounted components.'],
        driver_mounted=False, no_releases=True, no_backup_ROMs=True)


if __name__ == '__main__':
    result = consolidate(C.Sonic.ROM.read_bytes())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    assert not OUT.exists()
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('MUSIC_CURRENT_SEALED '+json.dumps(dict(passed=True,
        SHA256=H(OUT.read_bytes()),bindings=len(result['bindings']),counts=result['counts']),
        separators=(',',':')),flush=True)
