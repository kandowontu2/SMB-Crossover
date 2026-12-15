"""Root-only native probe of a frozen, uninstalled Jay/Steve prototype.

The reversible adapter exists only in this process. No backup ROM or public
composer qualification is implied by the adapter's in-memory inverse.
"""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

import capture_lives_native_1214 as Capture
import study_jay_steve_byte_group_1215 as Prototype

ROOT = Path(__file__).resolve().parents[2]
H = lambda b: sha256(b).hexdigest()


def main(output, source_sha):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    source = Path(Prototype.__file__)
    assert H(source.read_bytes()) == source_sha, 'Freeze prototype source before native probe'
    before = Capture.T.B.ROM.read_bytes()
    image, layout = Prototype.prototype(before)
    token = '_root_private_jay_byte_native_1215'
    adapter = ModuleType(token)
    def compose(raw):
        assert raw == before
        return image
    def inverse(raw):
        assert raw == image
        return before
    adapter.compose, adapter.inverse = compose, inverse
    with patch.dict(sys.modules, {token: adapter}):
        Capture.main(['--canonical', '--transition', '--settled', '--foot',
            '--component', token, 'JAY MCCRAY', 'STEVE HERMANN'])
    assert Capture.T.B.ROM.read_bytes() == before and H(source.read_bytes()) == source_sha
    path = output / 'dispatch.json'
    records = json.loads(path.read_bytes())
    rows = records['lives_native_foot'][H(image)]
    summary = {}
    for name in ('JAY MCCRAY', 'STEVE HERMANN'):
        receipt = rows[name]['receipt']
        assert receipt['passed'] and receipt['native_execution']['ROM_SHA256'] == H(image)
        assert receipt['qm']['name_matches_canonical_menu'] and receipt['qm']['stage_display_contract']['passed']
        summary[name] = {key: receipt['qm'][key] for key in
            ('confirm_to_lives_frames', 'lives_to_stage_frames', 'stage_Main_costs')}
    binding = dict(passed=True, installed=False, source_only=False, controller_only=True,
        parent_SHA256=H(before), candidate_SHA256=H(image), prototype_source_SHA256=source_sha,
        runner_source_SHA256=H(Path(__file__).read_bytes()), header_bytes=len(layout['header']),
        packet_used=layout['used'], spare=layout['spare'], cookie=layout['cookie'].hex(), rows=summary,
        inverse_scope='In-memory exact-image adapter for this private test only. Production local inverse, source/fault/interrupt qualification and delivery remain separate.')
    records.setdefault('Jay_byte_private_native_binding_1215', {})[H(image)] = binding
    path.write_text(json.dumps(records))
    print(json.dumps(binding), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--source-sha', required=True)
    args = parser.parse_args()
    main(args.output, args.source_sha)
