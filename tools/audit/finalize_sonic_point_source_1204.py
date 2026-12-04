"""Consolidate independent Sonic source gates and exact native comparisons.

Rechecks every bound file. Historical matrices remain unchanged. No ROM or
emulator API; local nightly installation is a separate explicit producer.
"""
from pathlib import Path
import json

import compose_shared_sonic_point_read_1204 as C

ROOT = C.ROOT
OUT = ROOT / 'build/sonic-point-final-source-1204/receipt.json'
EVIDENCE = {
    'component': ('sonic-point-component-source-1204.json', 'c7afd17dddefc92cf03bf37f96880e453a458a7a0cc87b2ad16359c643ae5c70'),
    'async_readers': ('sonic-point-async-reader-source-1204.json', '8b54d6dd662197f4251c612a7399dc5296ddca4be36e0775460410d243b13b10'),
    'vectors': ('sonic-point-vectors-source-1204.json', '55c866c695150116ad9e7ad4653a7a851ce22012dce3512353f29498187e1143'),
    'native_parent': ('sonic-point-parent-native-1204.json', 'aa40a86fa49b42c365a4ce8f9eaa9a12aa796a49b78ab3160d0074e8bfcdb20e'),
    'native_private': ('sonic-point-private-native-1204.json', '018c0139178a8326c26b240468ec55acb75c1ab426290c27fcd73b97bd587f86'),
}


def consolidate(raw):
    assert C.H(raw) == C.PARENT
    image, layout = C.construction(raw)
    assert C.H(image) == C.CANDIDATE and C.inverse(image) == raw
    documents, bindings, evidence = {}, {}, {}
    def add(name, digest):
        path = Path(name)
        path = (path if path.is_absolute() else ROOT / path).resolve()
        assert C.H(path.read_bytes()) == digest, ('Changed evidence dependency', path)
        key = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
        assert key not in bindings or bindings[key] == digest, ('Conflicting source binding', key)
        bindings[key] = digest
    for role, (name, expected) in EVIDENCE.items():
        path = ROOT / 'docs/qa' / name
        data = path.read_bytes()
        assert C.H(data) == expected
        document = json.loads(data)
        documents[role] = document
        evidence[role] = dict(path=path.relative_to(ROOT).as_posix(), SHA256=expected)
        add(path, expected)
        for name, digest in document.get('bindings', {}).items():
            add(name, digest)
    component, readers, vectors = (documents[name] for name in ('component', 'async_readers', 'vectors'))
    stages = component['stages']
    names = ('SONIC', 'SUPER SONIC', 'MARIO', 'SAMUS ARAN', 'MINI MARIO')
    assert set(stages) == {'finite', 'ingress', *('Main_' + name for name in names)}
    assert all(stage['passed'] for stage in stages.values())
    assert component['parent_SHA256'] == C.PARENT and component['candidate_SHA256'] == C.CANDIDATE
    assert stages['finite']['cases'] == 9176 and stages['finite']['paired_leaves'] == 18352
    assert sum(stages['Main_' + name]['Main_pairs'] for name in names) == 160
    assert all(not stages['Main_' + name]['retired_cells'] for name in names)
    assert stages['ingress']['full365B_owned'] and len(stages['ingress']['two_real_source_callers']) == 2
    assert readers['passed']
    assert vectors['passed'] and vectors['qualification_complete'] and vectors['source_first_read_qualified']
    assert sum(row['vectors'] for row in vectors['rows']) == 834
    assert vectors['future_stack']['passed']
    assert all(row['partial_output_reads_in_vectors'] == row['retired_read_before_overwrite'] == 0
               for row in vectors['rows'])
    parent, private = documents['native_parent'], documents['native_private']
    assert parent['passed'] and parent['mode'] == 'parent' and parent['candidate_SHA256'] == C.PARENT
    assert private['passed'] and private['mode'] == 'candidate' and private['candidate_SHA256'] == C.CANDIDATE
    assert [row['name'] for row in parent['cases']] == list(names)
    assert [row['name'] for row in private['cases']] == list(names)
    native = []
    for old, new in zip(parent['cases'], private['cases']):
        a, b = old['result']['receipt'], new['result']['receipt']
        assert a['passed'] and b['passed']
        left, right = dict(a), dict(b)
        assert left.pop('ROM_SHA256') == C.PARENT and right.pop('ROM_SHA256') == C.CANDIDATE
        saving = 0
        if old['name'] in names[:2]:
            x, y = left.pop('inclusive_Main_costs'), right.pop('inclusive_Main_costs')
            assert x.keys() == y.keys()
            for phase in x:
                assert x[phase]['calls'] == y[phase]['calls']
                delta = x[phase]['cycles'] - y[phase]['cycles']
                assert delta == 346 * x[phase]['calls']
                assert x[phase]['maximum'] - y[phase]['maximum'] == 346
                saving += delta
            assert saving == 64 * 346
        assert left == right, ('All other native observations', old['name'])
        native.append(dict(name=old['name'], cycles_saved=saving,
            old_lag=a['native_lag_NMI'], new_lag=b['native_lag_NMI'],
            old_frames=a['inclusive_video_frames'], new_frames=b['inclusive_video_frames']))
    for path in (__file__, C.__file__, ROOT / 'tools/audit/run_sonic_point_native_1204.py'):
        add(path, C.H(Path(path).read_bytes()))
    return dict(passed=True, qualification_complete=True, source_qualified=True,
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
        source_CPU_only=True, Mesen=False, ROM_files=0, output_files=1,
        installed=False, layout=layout, evidence=evidence, bindings=bindings,
        finite_leaf_pairs=18352, genuine_Main_pairs=160, actual_busy_vector_cases=834,
        genuine_ISR_caller='Sweep BAEB only; finite and source producer/consumer gates cover Shape B7EA separately.',
        retired_cells=[0x1ca, 0x1cc, 0x1cd, 0x1ce, 0x1cf],
        remaining_unwritten_unread_preserved=[0x1ca], future_first_read_qualified=True,
        native_private_comparison=native, native_visible_lag_improved=False,
        allowed_transient_write_stream='Exactly physicalRAM2:0104..<0116. All18 endpoint values and all other state remain strict; synchronous and async consumer proofs are mandatory.',
        source_scope='Initialized Sonic/Super world and normal-ready world callbacks with coherent mapped private code, valid bounded native/ROM/VRAM pointers and nonwrapped source frames; nonnested interrupts. No detached actor call inside a foreign SoundTest driver, forged descriptors, malformed pointers or arbitrary stack domain.',
        limitations=['Worst detached fast failure adds328cycles; this is not an all-input speedup.',
            'Native64-update idle/walk sample retains Sonic64 skippedNMIs/96physicalframes;346cycles saved perupdate does not establish60FPS.',
            'No full1-1, allpowerup, allcue or allroster qualification is claimed.',
            'Current native evidence is private only. Actual Downloads replacement/replay remains a separate gate.'])


def main():
    result = consolidate(C.ROM.read_bytes())
    assert not OUT.exists()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    print('SONIC_POINT_FINAL_SOURCE ' + json.dumps(dict(passed=True,
        candidate=result['candidate_SHA256'], bindings=len(result['bindings']),
        SHA256=C.H(OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
