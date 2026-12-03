"""Consolidate retained FF-body source stages without replay or relabelling.

Historical stage checkers are retained inside the receipt. Their reachable
functions, full classes, imports and global assignments must match today's
frozen checker. Receipt-only flush/bindings are excluded from CPU semantics.
All external dependencies must still match their executed byte hashes.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path

import check_shared_ff_body_decode_1203 as Q

ROOT = Path(__file__).resolve().parents[2]
PRIMARY = Path(Q.__file__).resolve().relative_to(ROOT).as_posix()
H = lambda b: sha256(b).hexdigest()
ENTRIES = dict(prepare='prepare', primitives='primitive_stage', finite='finite_stage',
    cold='cold_stage', main='main_stage', headers='header_fault_stage',
    cold_faults='cold_fault_stage', isr='isr_stage')


def namespace(source):
    nodes = {}
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names = [node.name]
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.asname or a.name.split('.')[0] for a in node.names]
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names = [a.id for t in targets for a in ast.walk(t) if isinstance(a, ast.Name)]
        else:
            continue
        for name in names:
            assert name not in nodes, ('Ambiguous proof-global binding', name)
            nodes[name] = node
    return nodes


def closure(source, entry):
    nodes = namespace(source)
    pending = [entry]
    found = {}
    while pending:
        name = pending.pop()
        if name in found or name in ('flush', 'bindings'):
            continue
        node = nodes[name]
        found[name] = ast.dump(node, include_attributes=False)
        pending.extend(n.id for n in ast.walk(node)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in nodes)
    return found


def verify_stage(stage, entry, receipt, current_source, bindings):
    assert stage['result']['passed'], ('Incomplete stage', entry)
    digest = stage['executed_checker_SHA256']
    source = receipt['executed_checker_sources'][digest]
    assert H(source.encode()) == digest
    old = closure(source, entry)
    new = closure(current_source, entry)
    assert old == new, ('Changed executed proof closure', entry,
        sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k)))
    assert stage['executed_bindings'][PRIMARY] == digest
    for name, expected in stage['executed_bindings'].items():
        if name == PRIMARY:
            continue
        assert H((ROOT/name).read_bytes()) == expected, ('Executed dependency changed', name)
        assert name not in bindings or bindings[name] == expected
        bindings[name] = expected
    return dict(executed_checker_SHA256=digest,
        reachable_AST_SHA256=H(json.dumps(old, sort_keys=True).encode()),
        reachable_names=sorted(old), full_classes_imports_and_constants_included=True)


def finalize():
    receipt = json.loads(Q.OUTPUT.read_text())
    assert not receipt['passed'] and not receipt['Mesen']
    assert receipt['parent_SHA256'] == Q.C.PARENT
    assert receipt['candidate_SHA256'] == Q.C.CANDIDATE
    current = Path(Q.__file__).read_text()
    stages = receipt['stages']
    names = (*Q.FF, *Q.CONTROLS)
    required = {'prepare', 'primitives', 'finite', 'cold', 'headers', 'cold_faults',
        'isr_FF FIGHTER_idle_1_complete', 'readers'}
    required |= {'main_'+n.replace(' ', '_') for n in names}
    assert required <= stages.keys(), ('Missing stages', sorted(required-stages.keys()))
    bindings = {}
    provenance = {}
    for name in sorted(required-{'readers'}):
        family = next(k for k in sorted(ENTRIES, key=len, reverse=True)
            if name == k or name.startswith(k+'_'))
        provenance[name] = verify_stage(stages[name], ENTRIES[family], receipt, current, bindings)

    assert stages['primitives']['result']['cases'] == 393216
    assert stages['finite']['result']['pairs'] == 37920
    assert stages['cold']['result']['classes'] == 4
    assert stages['headers']['result']['pairs'] == 17348
    assert stages['cold_faults']['result']['pairs'] == 32
    mains = [stages['main_'+n.replace(' ', '_')]['result'] for n in names]
    assert all(r['passed'] and r['paired_Main'] == 28 for r in mains)
    assert [r['name'] for r in mains] == list(names)
    assert sum(r['paired_Main'] for r in mains) == 252
    vectors = stages['isr_FF FIGHTER_idle_1_complete']['result']
    assert vectors['passed'] and vectors['diagnostic_limit'] is None
    assert vectors['changed_cut_classes'] == vectors['available_cut_classes'] == 65
    assert vectors['vectors'] == dict(irq_ND255_status0=65, irq_ND255_status128=65,
        nmi_ND255_status0=65, nmi_ND0_status0=65)
    assert vectors['no_descriptor_reads_or_writes_during_each_actual_ISR']

    # The reader stage supplies its own frozen helper and complete typed
    # domains. Its stage provenance is checked separately below once mounted.
    readers = stages['readers']['result']
    assert readers['passed']
    assert stages['readers']['executed_checker_SHA256'] == H(current.encode())
    assert readers['source_SHA256']['tools/audit/check_shared_ff_body_readers_1203.py'] == 'b3f03f10eb92283de74ef4c855a1fbdcfd0d8b9e278d57b86fd9ed01a6ab3c4d'
    assert readers['parent_SHA256'] == Q.C.PARENT and readers['candidate_SHA256'] == Q.C.CANDIDATE
    for name, digest in stages['readers']['executed_bindings'].items():
        assert H((ROOT/name).read_bytes()) == digest, ('Executed reader-stage dependency changed', name)
        assert name not in bindings or bindings[name] == digest
        bindings[name] = digest
    for name, digest in readers['source_SHA256'].items():
        assert H((ROOT/name).read_bytes()) == digest, ('Reader dependency changed', name)
        assert name not in bindings or bindings[name] == digest
        bindings[name] = digest
    bindings[PRIMARY] = H(Path(Q.__file__).read_bytes())
    bindings[Path(__file__).resolve().relative_to(ROOT).as_posix()] = H(Path(__file__).read_bytes())
    assert H(Path(Q.C.__file__).read_bytes()) in bindings.values()
    assert H(Path(Q.Study.__file__).read_bytes()) == Q.C.STUDY_SHA256
    assert all(H((ROOT/name).read_bytes()) == digest for name, digest in bindings.items())
    ignored = [k for k in stages if k.endswith('_probe')]
    assert ignored == ['isr_FF FIGHTER_idle_1_probe']
    assert not stages[ignored[0]]['result']['passed']
    receipt.update(passed=True, source_CPU_only=True, Mesen=False, bindings=bindings,
        qualified_required_stages=sorted(required), executed_stage_provenance=provenance,
        diagnostics_not_counted_as_passed=ignored,
        superseded_stages_not_counted_as_passed=True, native_qualified=False,
        scope='Source CPU qualification of the existing348-byte FF descriptor function and derived full-packet cookie on exacta6 parent. FourFF classes plus five controls. No native cadence, fullstage, allroster or lag-free claim.',
        source_summary=dict(primitives=393216, full_function_pairs=37920,
            independent_cold_classes=4, paired_Main=252, header_auth_pairs=17348,
            cold_verification_fault_pairs=32, changed_cut_classes=65,
            IRQ=130, busy_NMI=65, synthetic_normal_NMI=65,
            captures=0, ROM_copies=0, output_files=1),
        provenance_scope='Reachable full AST classes/imports/constants and exact external dependencies match per executed stage. Receipt-only flush/bindings excluded. Diagnostic/superseded stages retain original status and are not acceptance evidence.')
    receipt['reader_provenance_note'] = 'The selected22 Guest graph and four fresh owner-acquisition lineages are new evidence. The original selected29 noise induction remains verbatim; an inherited helper native_mode annotation mentioning29 is not a new29 or all-sound-catalog claim.'
    Q.OUTPUT.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    return dict(passed=True, SHA256=H(Q.OUTPUT.read_bytes()), bindings=len(bindings),
        parent_SHA256=Q.C.PARENT, candidate_SHA256=Q.C.CANDIDATE,
        path=Q.OUTPUT.relative_to(ROOT).as_posix(), summary=receipt['source_summary'])


if __name__ == '__main__':
    print(json.dumps(finalize(), separators=(',', ':')), flush=True)
