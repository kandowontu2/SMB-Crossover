"""Install only an exact, source-qualified and privately native-tested image.

Replace the existing Downloads nightly and shared candidate directly. Rollback
uses the parent bytes already in memory; no backup or extra ROM file is made.
Actual Downloads checks are a separate required delivery step after install.
"""
import argparse
import json
from pathlib import Path

from run_shared_source_candidate_1202 import H, prepare, Current
from nightly_patch_guard_v1 import check
from mesen_session_guard_v1 import require_free_workspace


def install(component, source_proof, native_qa):
    raw, image = prepare(component, source_proof, False)
    qa = json.loads(native_qa.read_text(encoding='utf-8'))
    assert qa['private_qualification_complete']
    assert (qa['parent_SHA256'], qa['candidate_SHA256']) == (H(raw), H(image))
    assert qa['source_proof_SHA256'] == H(source_proof.read_bytes())
    assert Path(qa['source_proof']).resolve() == source_proof.resolve()
    for name, digest in qa['bindings'].items():
        assert H(Path(name).read_bytes()) == digest, ('Native dependency binding', name)
    assert qa['checks'] and all(row['passed'] for row in qa['checks'])
    timing = Current.Cadence.Previous.Timing
    rom, work = timing.ROM, timing.SHARED
    target, script = work/'candidate.nes', work/'controller.lua'
    assert set(work.iterdir()) == {target, script}
    assert target.read_bytes() == rom.read_bytes() == raw
    assert not check(rom)['matching_patch_files']
    require_free_workspace(Path.cwd(), rom, allow_interactive=True)
    try:
        rom.write_bytes(image)
        target.write_bytes(image)
        assert rom.read_bytes() == target.read_bytes() == image
        guard = check(rom)
        assert guard['ROM_sha256'] == H(image) and not guard['matching_patch_files']
    except BaseException:
        rom.write_bytes(raw)
        target.write_bytes(raw)
        raise
    return dict(passed=True, installed=True, parent_SHA256=H(raw), candidate_SHA256=H(image),
        new_ROM_files=0, backups=0, captures=0, releases=0,
        verification='Installed byte-exact; actual Downloads launch checks remain required.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component', required=True)
    parser.add_argument('--proof', type=Path, required=True)
    parser.add_argument('--native-qa', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(install(args.component, args.proof, args.native_qa)), flush=True)
