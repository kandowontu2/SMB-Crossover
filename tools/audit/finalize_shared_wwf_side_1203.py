"""Consolidate retained WWF side stages without replaying CPU matrices.

One existing primary receipt is updated only after the independent callback,
admission, funding and complete interrupt gates are all explicitly passed.
This is not a ROM writer, native qualification, installer, or promotion tool.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

import collect_shared_wwf_side_study_1203 as K
import compose_shared_wwf_side_current_1203 as Publish

ROOT = K.ROOT
H = lambda data: sha256(data).hexdigest()
CALLBACKS = ROOT/'docs/qa/shared-wwf-side-callbacks-source-1203.json'
CALLBACKS_SHA256 = '066b79fd8a28cdecc1bcd71953a12fde754b60c23f63b16d96c274564956b504'
CHECKPOINT = ROOT/'docs/qa/shared-wwf-side-checkpoint-1203.json'
CHECKPOINT_SHA256 = '257a6c2ba14bafdad18177ff80cd56a2e9613ae8102a3fcc9aaeb3cb586cfc0f'


def collect_bindings(value, result):
    """Flatten recorded file-binding maps, keeping every conflicting pin loud."""
    if isinstance(value, list):
        for row in value:
            collect_bindings(row, result)
    elif isinstance(value, dict):
        for key, child in value.items():
            if key in ('bindings', 'source_SHA256', 'sources', 'current_bindings') and isinstance(child, dict):
                for name, digest in child.items():
                    assert isinstance(digest, str) and len(digest) == 64, (key, name, digest)
                    path = ROOT/name
                    assert path.is_file() and H(path.read_bytes()) == digest, ('Current retained source', name)
                    assert name not in result or result[name] == digest, ('Conflicting stage binding', name)
                    result[name] = digest
            else:
                collect_bindings(child, result)


def checked_proof(path):
    data = json.loads(path.read_text())
    assert data['passed'] and data['source_CPU_only'] and not data['Mesen'], path
    assert data['parent_SHA256'] == Publish.PARENT and data['candidate_SHA256'] == Publish.CANDIDATE
    assert not data.get('limited_smoke', False), path
    return data


def finalize(isr_path, checkpoint_path=CHECKPOINT, output_path=K.OUT):
    isr_path = Path(isr_path).resolve()
    checkpoint_path = Path(checkpoint_path).resolve()
    output_path = Path(output_path).resolve()
    assert output_path.is_relative_to(ROOT/'build')
    assert output_path not in (checkpoint_path, isr_path.resolve(), CALLBACKS.resolve()), 'Do not mutate an inherited proof'
    assert not output_path.exists(), 'Final output must be a new file in its bounded owned root'
    assert H(checkpoint_path.read_bytes()) == CHECKPOINT_SHA256
    data = json.loads(checkpoint_path.read_text())
    assert not data['passed'] and not data['candidate_qualified']
    assert data['parent_SHA256'] == Publish.PARENT and data['candidate_SHA256'] == Publish.CANDIDATE
    stages = data['stages']
    assert all(stage['value']['passed'] for stage in stages.values())
    costs = [row for key, stage in stages.items() if key.startswith('mains_') for row in stage['value']['rows']]
    expected = set(K.Q.WWF+K.Q.CONTROLS)
    assert len(costs) == len(expected) == 16 and {row['name'] for row in costs} == expected
    assert sum(row['paired_Main'] for row in costs) == 288
    assert sum(row['measured_Main'] for row in costs) == 32
    for row in costs:
        wanted = 1740 if row['name'] in K.Q.WWF else -24 if row['name'] == 'SONIC' else 0
        assert row['saved_histogram'] == {str(wanted): 2}, (row['name'], row['saved_histogram'])
    assert stages['prefix_units']['value']['cases'] == 331776
    assert stages['independent_funding']['value']['passed']
    admission = stages['independent_admission']['value']
    assert admission['passed'] and admission['normal_route']['no_header_cookie_ready_epoch_cache_read']
    assert admission['normal_route']['no_argument_dependent_rejection']
    assert admission['C2_interaction']['passed']
    marker = stages['canonical_marker']['value']
    assert marker['passed'] and marker['counts']['source_cases'] == 244
    assert marker['early_guard_same_retained_PHP']
    assert not marker['literal_FA_byte_identity_for_high_gaps']
    assert H(CALLBACKS.read_bytes()) == CALLBACKS_SHA256
    callbacks = checked_proof(CALLBACKS)
    assert callbacks['complete_callback_pairs'] == 1560 and callbacks['genuine_Main_continuations'] == 24
    assert set(callbacks['stages']) == set(K.Q.WWF)
    for row in callbacks['stages'].values():
        assert row['passed'] and row['exact_full_AXYP_PC_SP_no_P_mask']
        assert row['callback_cycle_saving_histogram'] == {'435': 260}
    isr = checked_proof(isr_path)
    # The independent owner must publish explicit complete coverage and its
    # source lifetime contract.  A partial collection cannot pass this gate.
    assert isr.get('qualification_complete') is True, 'Independent complete ISR aggregate required'
    assert isr.get('peer_sources', {}).get(checkpoint_path.relative_to(ROOT).as_posix()) == H(checkpoint_path.read_bytes()), 'ISR must consume the same immutable peer checkpoint'
    bindings = {}
    collect_bindings(data, bindings)
    collect_bindings(callbacks, bindings)
    collect_bindings(isr, bindings)
    for name, source in callbacks.get('executed_sources', {}).items():
        assert H((ROOT/name).read_bytes()) == source['SHA256']
        bindings[name] = source['SHA256']
    # A helper that reports its own SHA as a scalar is still bound by path.
    funding = ROOT/'tools/audit/check_shared_wwf_side_funding_1203.py'
    assert H(funding.read_bytes()) == stages['independent_funding']['value']['source_SHA256']
    bindings[funding.relative_to(ROOT).as_posix()] = H(funding.read_bytes())
    raw = K.Q.T.ROM.read_bytes()
    image = Publish.compose(raw)
    assert Publish.inverse(image) == raw
    extents = Publish.static_extents(raw)
    assert len(extents) == 4 and sum(len(old) for at, old, new in extents) == 68
    assert image[1048592:] == raw[1048592:]
    for path in (checkpoint_path, CALLBACKS, isr_path, Path(__file__).resolve(), Path(Publish.__file__).resolve()):
        bindings[path.relative_to(ROOT).as_posix()] = H(path.read_bytes())
    data.update(passed=True, source_qualified=True, source_CPU_only=True, Mesen=False,
        candidate_qualified=False, native_qualified=False, bindings=bindings,
        inherited_checkpoint=checkpoint_path.relative_to(ROOT).as_posix(),
        inherited_checkpoint_SHA256=H(checkpoint_path.read_bytes()),
        inherited_callback_proof=CALLBACKS.relative_to(ROOT).as_posix(),
        inherited_callback_proof_SHA256=CALLBACKS_SHA256,
        inherited_ISR_proof=isr_path.relative_to(ROOT).as_posix(),
        inherited_ISR_proof_SHA256=H(isr_path.read_bytes()),
        ISR_summary={key: value for key, value in isr.items()
                     if key not in ('bindings', 'source_SHA256', 'executed_sources')},
        source_summary=dict(whole_Main_cost_and_endpoint_pairs=288, measured_idle_Right_Main=32,
            WWF_per_Main_cycles_saved=1740, Sonic_per_Main_extra_cycles=24,
            other_nine_controls_delta=0, prefix_units=331776,
            canonical_marker_SP_cases=244,
            independent_complete_callback_pairs=1560, independent_Main_continuations=24,
            orphan_Draw_bytes=27, new_RAM_bytes=0, private_packet_cookie_changes=0),
        static_extents=[dict(offset=at, bytes=len(old), old_SHA256=H(old), new_SHA256=H(new))
                        for at, old, new in extents],
        scope='Exact strict701c→c128 source qualification only. Six WWF variants keep the identical fixed native side sampler; invalid roles and every marker84 case retain the original ladder. Two live emitter funders add3cycles when reached. No primary/health/reset code, RAM, private packet or cookie changes. Native cadence, occupied/fullstage/allpowerup and installation remain separate obligations.',
        provenance='Completed cost and prefix stage objects are retained with their original executed whole-source hashes. The receipt-only collector/finalizer does not claim those matrices ran its own file. The frozen prototype remains unchanged; the strict publication wrapper pins the exact tested image.',
        checkpoint_scope='All defined source gates passed; no native/cadence result is inferred.',
        pending=['Root private native and actual Downloads qualification before delivery.'])
    for name, digest in bindings.items():
        assert H((ROOT/name).read_bytes()) == digest, ('Final flat binding', name)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    return dict(passed=True, source_CPU_only=True, bindings=len(bindings),
        parent_SHA256=Publish.PARENT, candidate_SHA256=Publish.CANDIDATE,
        path=output_path.relative_to(ROOT).as_posix(), SHA256=H(output_path.read_bytes()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--isr-proof', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, default=CHECKPOINT)
    parser.add_argument('--out', type=Path, default=K.OUT)
    args = parser.parse_args()
    print(json.dumps(finalize(args.isr_proof.resolve(), args.checkpoint, args.out), separators=(',', ':')), flush=True)
