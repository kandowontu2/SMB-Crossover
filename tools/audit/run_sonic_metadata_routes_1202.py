"""Root-only unchanged Sonic gameplay routes for the C2 metadata candidate.

The authenticated Sonic packet is byte-identical to the delivered epoch image.
Only the whole-ROM digest and verified native-hook bank digests are rebound.
Existing Lua inputs, assertions, execution limits and two-file cleanup remain.
Native runs require the completed metadata source proof through Generic.prepare.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import compose_shared_collision_metadata_1202 as C
import compose_shared_empty_sfx_mix_current_1202 as Audio
import compose_shared_sonic_epoch_exit_1202 as Epoch
import run_sonic_epoch_routes_1202 as Prior

H = lambda data: sha256(data).hexdigest()
PARENT = '0cfac45ac9036a29206896dfd84d770e9d086dfd7d1d6edfe04bc1795986b003'
CANDIDATE = 'fa6f40db424c2999b37823461e02111f6e84bb275b919df56e1a4c9cdfcfa7a7'
FROZEN = {
    C: 'de0f6a71f6b2a45a2b249ef1ed1690e070e1bdb100e164fb6d2a55ee6455c3b9',
    Audio: 'effa7cf594b2a2510dc9b981af62e99384f6e481476f2cf7e28cade1d07ff215',
    Epoch: 'a019592b8852f00613f0bc25df63066e1594dc603b22484f7aaba344b3498b71',
    Prior: 'ce7e9ae730e04e43683de5ba48eebc2dfe6ae10a37a070a96cd53fc1df83f03e',
}


def bindings(reference, image, form='sonic', route='full'):
    for module, digest in FROZEN.items():
        assert H(Path(module.__file__).read_bytes()) == digest, module.__name__
    assert H(reference) == PARENT
    assert H(image) in (PARENT, CANDIDATE)
    if H(image) == CANDIDATE:
        assert C.compose(reference) == image
    else:
        assert image == reference
    epoch = Audio.inverse(reference)
    old = Epoch.inverse(epoch)
    assert H(epoch) == Audio.PARENT and H(old) == Prior.PARENT
    packet = Prior.C
    for payload in (reference, image):
        assert packet.payload(payload) == packet.payload(epoch), 'Exact entire Sonic packet'
        at = packet.COOKIE_AT
        assert payload[at:at+16] == epoch[at:at+16], 'Exact complete Sonic cookie'
    q = deepcopy(Prior.bindings(old, epoch, form, route))
    q['sha'] = H(image)
    row = Prior.Generic.Current.Cadence.Previous.roster(image)[q['name']]
    assert (row['slot'], row['cycle'], row['raw']) == (25, q['select'], 43)
    for name, hook in q['hooks'].items():
        size = len(bytes.fromhex(hook['hex']))
        if hook['tag'] >= 128:
            at = hook['offset'] + 16
            assert image[at:at+size].hex() == hook['hex'], ('Exact native hook', name)
            bank = hook['tag'] & 127
            hook['bank_SHA256'] = H(image[16+bank*8192:16+(bank+1)*8192])
        else:
            assert Prior.Prior.loaded(image, hook['pc'], size).hex() == hook['hex'], name
    return q


def controller(reference, image, form='sonic', route='full'):
    q = bindings(reference, image, form, route)
    return 'local SONIC_CONFIG=' + Prior.Prior.Smoke.value(q) + '\n' + Prior.Prior.body(route)


def validate(reference, image):
    from check_ff_stdout_controller_source_1110 import LuaRuntime, DLL, DLL_SHA
    assert H(DLL.read_bytes()) == DLL_SHA
    runtime, rows = LuaRuntime(), []
    epoch = Audio.inverse(reference)
    old = Epoch.inverse(epoch)
    for route in Prior.Prior.ROUTES:
        for form in Prior.Prior.FORMS:
            for payload in dict.fromkeys((reference, image)):
                text = controller(reference, payload, form, route)
                runtime.compile(text)
                assert text.split('\n', 1)[1] == Prior.Prior.body(route)
                original = Prior.controller(old, epoch, form, route)
                assert original.count(H(epoch)) == 1
                assert text == original.replace(H(epoch), H(payload), 1), 'Only actual ROM pin differs'
                rows.append(dict(form=form, route=route, ROM=H(payload), script_SHA256=H(text.encode())))
    return dict(passed=True, source_compile_only=True, Mesen=False, output_files=0,
        original_gameplay_Lua_body_byte_exact=True, entire_Sonic_packet_and_cookie_byte_exact=True,
        all_baseline_controller_fields_exact_except_whole_ROM_digest=True,
        adapter_SHA256=H(Path(__file__).read_bytes()), controllers=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proof', required=True, type=Path)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('--trial-only', action='store_true')
    parser.add_argument('--route', choices=Prior.Prior.ROUTES, default='full')
    parser.add_argument('--form', choices=(*Prior.Prior.FORMS, 'both'), default='both')
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    raw, image = Prior.Generic.prepare(C.__name__, args.proof, args.downloads)
    reference = C.inverse(raw, PARENT) if args.downloads else raw
    def deny(*a, **k):
        raise AssertionError('Compile validation attempted an output or process')
    with patch.object(Path, 'write_bytes', deny), patch.object(Path, 'write_text', deny), patch('subprocess.Popen', deny):
        result = validate(reference, image)
    if args.check_only:
        print(json.dumps(result, separators=(',', ':')), flush=True)
        return
    with patch.object(Prior, 'controller', controller):
        Prior.native(reference, raw, image, downloads=args.downloads,
            route=args.route, forms=Prior.Prior.FORMS if args.form == 'both' else (args.form,),
            trial_only=args.trial_only)


if __name__ == '__main__':
    main()
