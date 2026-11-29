"""Combine the qualified header and bank-return changes over the current nightly."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_header_pair_1130 as Header
import compose_shared_resolver_tail_1130 as Resolver

H = lambda data: sha256(data).hexdigest()
BASE = Path('build/prince-shared-renderer-1130/candidate.nes')


def compose(raw):
    assert H(raw) == Header.PARENT
    header = Header.compose(raw)
    resolver = Resolver.compose(raw, bt_neutral=True)
    image = Resolver.compose(header, bt_neutral=True)
    assert Header.inverse(Resolver.inverse(image)) == raw
    header_changes = {i for i, (a, b) in enumerate(zip(raw, header)) if a != b}
    resolver_changes = {i for i, (a, b) in enumerate(zip(raw, resolver)) if a != b}
    assert header_changes.isdisjoint(resolver_changes)
    assert {i for i, (a, b) in enumerate(zip(raw, image)) if a != b} == (
        header_changes | resolver_changes)
    return image


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = BASE.read_bytes()
    image = compose(raw)
    evidence = {}
    for name, path in (
        ('header', Path('build/shared-header-proposal-1130')),
        ('resolver', Path('build/shared-resolver-tail-bt-1130')),
    ):
        proof = json.loads((path / 'receipt.json').read_text())
        component = Header.compose(raw) if name == 'header' else Resolver.compose(
            Path('build/prince-ground-bank-grab-1129/candidate.nes').read_bytes(),
            bt_neutral=True)
        assert proof['passed'] and proof['candidate_SHA256'] == H(component)
        assert (path / 'candidate.nes').read_bytes() == component
        evidence[name] = H((path / 'receipt.json').read_bytes())
    proof = {
        'passed': True,
        'verification_scope': 'Disjoint component composition and exact inverse',
        'parent_SHA256': H(raw),
        'candidate_SHA256': H(image),
        'header_SHA256': H(Header.compose(raw)),
        'resolver_on_parent_SHA256': H(Resolver.compose(raw, bt_neutral=True)),
        'component_receipt_SHA256': evidence,
        'source_SHA256': H(Path(__file__).read_bytes()),
        'native_Mesen_pending': True,
        'installed': False,
    }
    args.output.mkdir(exist_ok=True)
    (args.output / 'candidate.nes').write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(proof), flush=True)
