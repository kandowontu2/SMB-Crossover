"""Root-only routes for the scoped Sonic epoch worker.

Keep the frozen gameplay Lua and baseline controller byte-exact. Only the
source-qualified packet's cookie, digest and native hook-bank hashes differ.
No native run is admitted without Generic.prepare's completed source proof.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import re
from unittest.mock import patch

import run_sonic_snapshot_routes_1202 as Prior

Generic, C = Prior.Generic, Prior.C
R, ROM, SHARED = Prior.R, Prior.ROM, Prior.SHARED
H = lambda data: sha256(data).hexdigest()
PARENT = 'd553bc2e838f9fd86cf50fdc1d17ca6444d3925660260a8afc0cd8aa70e34992'
PRIOR_SHA = 'd420ef2bf505e4c53074e96a64456ed27ace0de628f8e11502a7420e0833755b'


def packet_contract(reference, image):
    assert H(Path(Prior.__file__).read_bytes()) == PRIOR_SHA
    assert H(reference) == PARENT and len(image) == len(reference)
    baseline = Prior.packet_contract(reference)
    # The successful epoch tail, its 148-byte worker inside the existing
    # 209-byte packet gap, and the full authentication cookie.
    # A future component with a different lease needs a separate adapter.
    extents = ((C.CHR + 334 * 1024 + 0x27a, 3),
               (C.CHR + 334 * 1024 + 0x2af, 148),
               (C.COOKIE_AT, 16))
    allowed = {i for at, size in extents for i in range(at, at + size)}
    changed = {i for i, (a, b) in enumerate(zip(reference, image)) if a != b}
    assert changed <= allowed, 'Only the declared epoch/cookie lease may differ'
    digest = sha256(C.payload(image)).digest()
    cookie = image[C.COOKIE_AT:C.COOKIE_AT + 16]
    assert cookie == b'\xa7\x2b\x01' + digest[:13], 'Complete authenticated cookie'
    result = deepcopy(baseline)
    result['packet_SHA256'] = digest.hex()
    result['cookie'] = cookie.hex()
    return result


def bindings(reference, image, form, route='full'):
    contract = packet_contract(reference, image)
    q = deepcopy(Prior.bindings(reference, form, route))
    if image == reference:
        return q
    q['sha'], q['cookie'] = H(image), contract['cookie']
    q['current_packet_contract'] = contract
    for name, hook in q['hooks'].items():
        size = len(bytes.fromhex(hook['hex']))
        if hook['tag'] >= 128:
            at = hook['offset'] + 16
            assert image[at:at + size].hex() == hook['hex'], ('Native hook changed', name)
            bank = hook['tag'] & 127
            hook['bank_SHA256'] = H(image[16 + bank * 8192:16 + (bank + 1) * 8192])
        else:
            assert Prior.loaded(image, hook['pc'], size).hex() == hook['hex'], ('Packet hook changed', name)
    return q


def controller(reference, image, form='sonic', route='full'):
    q = bindings(reference, image, form, route)
    return 'local SONIC_CONFIG=' + Prior.Smoke.value(q) + '\n' + Prior.body(route)


def validate(reference, image):
    from check_ff_stdout_controller_source_1110 import LuaRuntime, DLL, DLL_SHA
    assert H(DLL.read_bytes()) == DLL_SHA
    runtime, records = LuaRuntime(), []
    for route in Prior.ROUTES:
        source = Prior.body(route)
        executable = '\n'.join(line.split('--', 1)[0] for line in source.splitlines())
        assert not re.search(r'\bio\s*[.:]|\bemu\s*[.:]\s*(?:write|save|load)|os\s*\.\s*(?:execute|remove|rename)', executable)
        for form in Prior.FORMS:
            assert controller(reference, reference, form, route) == Prior.controller(reference, form, route)
            for code in dict.fromkeys((reference, image)):
                q = bindings(reference, code, form, route)
                text = controller(reference, code, form, route)
                assert Prior.required_fields(source) <= q['ram'].keys()
                runtime.compile(text)
                records.append(dict(ROM=H(code), form=form, route=route,
                    script_SHA256=H(text.encode()), bytes=len(text.encode())))
    return dict(passed=True, source_compile_only=True, Mesen=False, outputs=0,
        adapter_SHA256=H(Path(__file__).read_bytes()), baseline_controllers_byte_exact=True,
        original_assertions_inputs_and_body_unchanged=True, controllers=records,
        body_SHA256={route:H(Prior.body(route).encode()) for route in Prior.ROUTES})


def native(reference, raw, image, *, downloads=False, route='full', forms=Prior.FORMS, trial_only=False):
    from nightly_patch_guard_v1 import check
    from mesen_session_guard_v1 import require_free_workspace
    from run_stdout_mesen_1110 import run
    target, script = SHARED / 'candidate.nes', SHARED / 'controller.lua'
    assert set(SHARED.iterdir()) == {target, script}
    assert target.read_bytes() == ROM.read_bytes() == raw
    guard = check(ROM)
    assert guard['ROM_sha256'] == H(raw) and not guard['matching_patch_files']
    require_free_workspace(R, ROM, allow_interactive=True)
    original = script.read_bytes()
    try:
        for form in forms:
            launches = (('Downloads', raw, ROM),) if downloads else (
                (('trial', image, target),) if trial_only else
                (('baseline', raw, ROM), ('trial', image, target)))
            for label, code, path in launches:
                if path == target:
                    target.write_bytes(code)
                checked = check(path)
                assert checked['ROM_sha256'] == H(code) and not checked['matching_patch_files']
                script.write_bytes(controller(reference, code, form, route).encode())
                result = run(script, path, SHARED / 'capture', H(code), 240,
                    extra_env={'SMB_STDOUT_IMAGES':'0'}, long_no_capture=True)
                print('SONIC EPOCH ROUTE ' + json.dumps(dict(version=label, form=form, route=route,
                    ROM=H(code), adapter_SHA256=H(Path(__file__).read_bytes()),
                    script_SHA256=result['script_SHA256'], receipt_SHA256=result['receipt_SHA256'],
                    receipt=result['receipt']), separators=(',', ':')), flush=True)
                assert result['passed'] and result['outputs_written'] == 0 and not result['images'], result['receipt']
    finally:
        target.write_bytes(raw)
        script.write_bytes(original)
        assert target.read_bytes() == ROM.read_bytes() == raw and check(ROM) == guard
        assert set(SHARED.iterdir()) == {target, script}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component', required=True)
    parser.add_argument('--proof', type=Path, required=True)
    parser.add_argument('--downloads', action='store_true')
    parser.add_argument('--trial-only', action='store_true')
    parser.add_argument('--route', choices=Prior.ROUTES, default='full')
    parser.add_argument('--form', choices=(*Prior.FORMS, 'both'), default='both')
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    raw, image = Generic.prepare(args.component, args.proof, args.downloads)
    component = importlib.import_module(args.component)
    reference = component.inverse(raw) if args.downloads else raw
    assert H(reference) == PARENT
    def deny(*a, **kw):
        raise AssertionError('Compile-only validation attempted output/process')
    with patch.object(Path, 'write_bytes', deny), patch.object(Path, 'write_text', deny), patch('subprocess.Popen', deny):
        proof = validate(reference, image)
    if args.check_only:
        print(json.dumps(proof, separators=(',', ':')), flush=True)
        return
    native(reference, raw, image, downloads=args.downloads, route=args.route,
        forms=Prior.FORMS if args.form == 'both' else (args.form,), trial_only=args.trial_only)


if __name__ == '__main__':
    main()
