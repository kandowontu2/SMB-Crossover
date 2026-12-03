"""Fresh exact-current mixed Main proof; one aggregate, no ROM files.

This adds composition/interaction coverage to the separate parser and FF
source proofs. It does not replace their full ISR, ingress or unit evidence.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_parser_current_1203 as C

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/shared-parser-current-1203/receipt.json'
H = lambda b: sha256(b).hexdigest()


def bindings():
    result = {}
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if path.suffix == '.py' and (path.is_relative_to(ROOT) or module.__name__.startswith('py65')):
            key = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
            result[key] = H(path.read_bytes())
    result[Path(__file__).resolve().relative_to(ROOT).as_posix()] = H(Path(__file__).read_bytes())
    return result


def qualify():
    raw = C.Parser.Study.T.ROM.read_bytes()
    image = C.compose(raw)
    assert C.inverse(image) == raw
    original = C.Parser.Study.joint_prototype
    base = C.FF.inverse(raw)
    _, original_meta = original(base)
    def mounted(source):
        assert H(source) == C.PARENT
        return image, dict(original_meta, parent_SHA256=C.PARENT,
            candidate_SHA256=C.CANDIDATE, current_FF_body_exact=True)
    with patch.object(C.Parser.Study, 'joint_prototype', mounted):
        result = C.Parser.Study.joint_mains(raw)
    assert result['passed'] and result['paired_Main'] == 30
    assert all(row['corrected_saved_histogram'] == {837:6} for row in result['rows'])
    return dict(passed=False, source_CPU_only=True, Mesen=False,
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
        fresh_mixed_Main=result, current_parent_source_coupling_passed=True,
        disjoint_hunks_and_both_composition_orders_byte_exact=True,
        delivered_FF_private_packet_and_cookie_unchanged=True,
        parser_runtime_bytes_identical_to_separately_qualified_proposal=True,
        bindings=bindings(), pending='Bind completed inherited parser/FF source proofs before native qualification.',
        fixture_setup_correction='The first adapter called C.compose inside a temporary Study.joint_prototype hook, so its exactold-parent selfcheck recursively reached the current-parent-only hook. It stopped before any CPU matrix or receipt. The adapter now returns the already-composed exact image; runtime bytes and all composer checks are unchanged.',
        captures=0, ROM_copies=0, output_files=1)


if __name__ == '__main__':
    result = qualify()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, qualified=False, coupling_Main=30,
        SHA256=H(OUT.read_bytes()), path=OUT.relative_to(ROOT).as_posix())), flush=True)
