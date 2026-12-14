"""Extend current Sonic contact return to its native floor query.

Layer on the qualified186-byte worker. Both query leaves keep their exact
returned Y, X0, A/P and native effects. All original auth guards remain.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import argparse
import inspect
import json

import compose_sonic_contact_exit_1214 as Parent

H = lambda value: sha256(value).hexdigest()
PARENT_SOURCE = '1cc51a484d71f1e05297f23fbb50e01aea4ecd3c8842ca8393d1cb97b9d2f61f'
PARENT_PACKET = 'e6d1df65081495b8dd999197a1040c592b6c262903ee561a0a2f981ab6e45ad1'
ORIGIN = Parent.ORIGIN
AT = Parent.AT


@lru_cache(None)
def program():
    assert H(Path(Parent.__file__).read_bytes()) == PARENT_SOURCE
    source = Parent.Original.program()['source']
    old = ' cmp #42\n beq Contact\n sta $016c'
    assert source.count(old) == 1
    source = source.replace(old, ' cmp #42\n beq Contact\n cmp #105\n beq Contact35\n sta $016c')
    old = 'Contact:\n lda $0111,x'
    assert source.count(old) == 1
    source = source.replace(old, '''Contact35:
 lda $0111,x
 pha
 ldy $010e,x
 plp
 jsr $d2e9
 jmp ContactReturn
Contact:
 lda $0111,x''')
    old = ' jsr $d2f5\n php\n tsx\n sta $0111,x'
    assert source.count(old) == 1
    source = source.replace(old, ''' jsr $d2f5
ContactReturn:
 php
 tsx
 sta $0111,x
 tya
 sta $010f,x''')
    p = Parent.Original.Old.assemble(source, {'EXIT': (ORIGIN, 209)})
    image = p['images']['EXIT']; assert len(image) == 208, len(image)
    return dict(image=image, source=source, symbols=p['symbols'], instructions=p['instructions'])


@lru_cache(None)
def api():
    """Reuse the frozen current proof, rebinding only its precise envelopes."""
    assert H(Path(Parent.__file__).read_bytes()) == PARENT_SOURCE
    scope = dict(vars(Parent), Parent=Parent, program=program, PARENT_PACKET=PARENT_PACKET)
    old_envelope = "Original.Old.program()['images']['EXIT'] + b'\\xff' * 38"
    new_envelope = "Parent.program()['image'] + b'\\xff' * 22"
    sources = []
    for name in ('transform', 'compose', 'inverse', 'normalized', 'equal', 'nmi_cut', 'qualify'):
        text = inspect.getsource(getattr(Parent, name))
        text = text.replace(old_envelope, new_envelope)
        text = text.replace('186 if version else 148', '208 if version else 186')
        text = text.replace('186', '208') if name != 'qualify' else text
        if name == 'transform':
            old = "meta[0x1CA:0x1CF] == bytes.fromhex('a900090060')"
            assert old in text
            text = text.replace(old, old + "\n    assert meta[0x169:0x16C] == bytes.fromhex('4ce9d2')\n    assert meta[0x2E9:0x2F5] == bytes.fromhex('a50fc908f0034c86954cd2bf')")
        sources.append(text)
        exec(compile(text, __file__ + '::' + name, 'exec'), scope)
    scope['derived_source_SHA256'] = H('\n'.join(sources).encode())
    return SimpleNamespace(**scope)


def compose(raw): return api().compose(raw)
def inverse(image, expected_parent=None): return api().inverse(image, expected_parent)


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); raw = Parent.T.ROM.read_bytes(); image = compose(raw)
    assert inverse(image, H(raw)) == raw and compose(image) == image
    result = dict(parent_SHA256=H(raw), candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()), parent_source_SHA256=PARENT_SOURCE,
        derived_proof_source_SHA256=api().derived_source_SHA256,
        worker_bytes=208, existing_owned_envelope_bytes=209,
        source=program()['source'], worker_SHA256=H(program()['image']),
        old_payload_SHA256=PARENT_PACKET, new_payload_SHA256=H(Parent.Packet.payload(image)),
        cookie=image[Parent.Packet.COOKIE_AT:Parent.Packet.COOKIE_AT + 16].hex(),
        proof=api().qualify(raw, image), native=False, installed=False, ROM_files=0)
    path = args.output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['Sonic_two_query_exit_1214'] = result
    path.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps({key: result[key] for key in ('parent_SHA256', 'candidate_SHA256')}))


if __name__ == '__main__': main()
