"""Bind exact-current coupling to completed immutable component proofs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import check_shared_parser_current_1203 as Q

ROOT = Q.ROOT
H = lambda b: sha256(b).hexdigest()
FF_PROOF = ROOT/'docs/qa/shared-ff-body-source-1203.json'


def bind(proof_path):
    data = json.loads(proof_path.read_text())
    assert data['passed'] and data['source_CPU_only'] and not data['Mesen']
    bindings = data.get('bindings', data.get('source_SHA256'))
    assert bindings
    assert all(H((ROOT/name).read_bytes()) == digest for name, digest in bindings.items())
    return data, dict(bindings)


def finalize(parser_path):
    current = json.loads(Q.OUT.read_text())
    assert not current['passed'] and current['current_parent_source_coupling_passed']
    assert current['parent_SHA256'] == Q.C.PARENT
    assert current['candidate_SHA256'] == Q.C.CANDIDATE
    assert current['fresh_mixed_Main']['paired_Main'] == 30
    assert all(H((ROOT/name).read_bytes()) == digest for name, digest in current['bindings'].items())
    parser, pb = bind(parser_path)
    ff, fb = bind(FF_PROOF)
    assert (parser['parent_SHA256'], parser['candidate_SHA256']) == (Q.C.Parser.PARENT, Q.C.Parser.CANDIDATE)
    assert (ff['parent_SHA256'], ff['candidate_SHA256']) == (Q.C.FF.PARENT, Q.C.FF.CANDIDATE)
    assert parser['parent_SHA256'] == ff['parent_SHA256']
    assert H(Path(Q.C.Parser.__file__).read_bytes()) in pb.values()
    assert H(Path(Q.C.FF.__file__).read_bytes()) in fb.values()
    assert parser['source_qualified']
    assert parser['summary']['full_changed_gateway_worker_ISR_vectors'] == 880
    assert parser['summary']['typed_suffix_cases'] == 1792
    partial = ROOT/'docs/qa/shared-parser-root-isr-partial-1203.json'
    assert pb[partial.relative_to(ROOT).as_posix()] == H(partial.read_bytes())
    root_stages = json.loads(partial.read_text())
    assert set(root_stages['stages']) == {'FF FIGHTER', 'SONIC'}
    assert all(stage['passed'] for stage in root_stages['stages'].values())
    for name, digest in root_stages['bindings'].items():
        assert H((ROOT/name).read_bytes()) == digest, ('Retained root ISR dependency', name)
        assert name not in pb or pb[name] == digest
        pb[name] = digest
    bindings = dict(current['bindings'])
    for group in (pb, fb):
        for name, digest in group.items():
            assert name not in bindings or bindings[name] == digest, ('Conflicting component dependency', name)
            bindings[name] = digest
    for path in (parser_path, FF_PROOF, Path(__file__).resolve()):
        bindings[path.relative_to(ROOT).as_posix()] = H(path.read_bytes())
    raw = Q.C.Parser.Study.T.ROM.read_bytes()
    image = Q.C.compose(raw)
    assert Q.C.inverse(image) == raw
    assert current['disjoint_hunks_and_both_composition_orders_byte_exact']
    current.update(passed=True, source_CPU_only=True, Mesen=False, bindings=bindings,
        inherited_parser_proof=parser_path.relative_to(ROOT).as_posix(),
        inherited_parser_proof_SHA256=H(parser_path.read_bytes()),
        inherited_FF_body_proof=FF_PROOF.relative_to(ROOT).as_posix(),
        inherited_FF_body_proof_SHA256=H(FF_PROOF.read_bytes()),
        native_qualified=False,
        scope='Exactbd1a FFbody descendant→701c parser proposal. Inherits unchanged parser runtime/source ingress, typed unit, reader and IRQ proofs plus unchanged FF function/cookie proof. Freshfivecohort30Main mixed-code coupling preserves fullnative/private/mapper/I/O endpoints and837saved/Main. Native measurements, fullstage/allroster/allpowerup and lagfree are separate obligations.',
        concurrency_composition='Both source components retain their exact runtime bytes and disjoint owned extents. Parser IRQ proof covers temporary82/BB A views with complete mapper ledgers; FF static ISR closure excludes descriptor reads under initialized pointer/ownership domains. FF private packet and its native expected cookie remain byteexact through the current parser delta.',
        pending='Private native comparison required before installation.')
    assert all(H((ROOT/name).read_bytes()) == digest for name, digest in bindings.items())
    Q.OUT.write_text(json.dumps(current, indent=2)+'\n', encoding='utf-8')
    return dict(passed=True, SHA256=H(Q.OUT.read_bytes()), bindings=len(bindings),
        parent_SHA256=Q.C.PARENT, candidate_SHA256=Q.C.CANDIDATE,
        path=Q.OUT.relative_to(ROOT).as_posix())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parser-proof', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(finalize(args.parser_proof.resolve())), flush=True)
