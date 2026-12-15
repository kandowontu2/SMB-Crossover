"""Admit deferred browser details only after NMI consumed the hero packet.

Overlay order: canonical Names, Shared, Delta browser, Budget, then this fence.
Only dirty stopped-browser idle may tail-jump to the resident E127 leaf.
It leaves pending state intact while the existing VRAM queue is nonempty.
The proposed9-byte lease must be granted before ordinary composition.
"""
from pathlib import Path
import json
import component_bgm_delta_queue_1214 as Delta

H,off=Delta.H,Delta.off
START,END=0xe4d7,0xe4e0
OLD=bytes.fromhex('1b22100a1b2424151e')
LEAF=bytes.fromhex('adae04d0034ca7a360')
CALLER=0xa29e
OLD_CALL=bytes.fromhex('4ca7a3')
NEW_CALL=bytes.fromhex('4cd7e4')
assert len(OLD)==len(LEAF)==END-START==9


def has_grant():
    path=Path('docs/qa/bgm-ui-grants-1214.json')
    if not path.exists():return False
    q=json.loads(path.read_bytes())
    return q.get('granted')and any(r.get('start')==START and r.get('end_exclusive')==END and 'queue'in r.get('owner','').lower()for r in q['fixed_names']['assigned'])


def transform(raw,reverse=False,proposed=False):
    assert proposed or has_grant(),'Root scoped9B deferred queue gate grant required'
    raw=bytes(raw);assert Delta.is_delta(raw),'Category-aware Delta browser must precede queue fence'
    out=bytearray(raw)
    for bank,pc,before,after in((127,START,OLD,LEAF),(99,CALLER,OLD_CALL,NEW_CALL)):
        if reverse:before,after=after,before
        at=off(bank,pc);actual=raw[at:at+len(before)]
        if actual==after:continue
        assert actual==before,('Exact queue-fence preimage',bank,hex(pc),actual.hex(),before.hex())
        out[at:at+len(after)]=after
    return bytes(out)


def compose(raw,proposed=False):return transform(raw,proposed=proposed)
def inverse(raw,proposed=False):return transform(raw,reverse=True,proposed=proposed)
