"""Mount the qualified FF heartbeat over the delivered shared runtime.

No generated ROM copy is needed: compose returns the exact in-memory image.
Source CPU qualification and Mesen delivery bindings remain separate receipts.
"""
from pathlib import Path
import json
import compose_ff_heartbeat_1130 as Patch
import compose_shared_runtime_current_1130 as Shared

PARENT = Shared.CANDIDATE
CANDIDATE = 'b474bf805dd5660fcc48065fcd12cb8481171177e6ba02c974ba9cc3e2b6290a'
H = Patch.H


def compose(raw):
    assert H(raw) == PARENT
    proof = json.loads(Path('build/shared-ff-heartbeat-1130/receipt.json').read_text())
    assert proof['passed'] and proof['candidate_SHA256'] == Patch.CANDIDATE
    assert proof['composer_SHA256'] == H(Path(Patch.__file__).read_bytes())
    image = Patch.compose(raw)
    assert H(image) == CANDIDATE and inverse(image) == raw
    assert image[1048592:] == raw[1048592:]
    assert Shared.Floor.extract(image) == Shared.Floor.extract(raw)
    return image


def inverse(image):
    assert H(image) == CANDIDATE
    raw = Patch.inverse(image)
    assert H(raw) == PARENT
    return raw
