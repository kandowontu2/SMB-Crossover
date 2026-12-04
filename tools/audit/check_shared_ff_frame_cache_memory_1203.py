"""Compile and bind the dedicated one-byte BSS allocation; no ROM output."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import subprocess

import compose_shared_ff_frame_cache_1203 as C

ROOT = C.ROOT
H = lambda value: sha256(value).hexdigest()
RAM_PROOF = ROOT / 'docs/qa/shared-ff-lease-ram-final-source-1203.json'
RAM_SHA = 'ff3ce0a7af15b79354b63df36abdb71f9c12715e61a1e75b20ad02316f419d47'
PREFIX = ROOT / 'tools/reference/ff_frame_cache_memory_1203'


def qualify(output):
    output = output.resolve()
    assert output.is_relative_to(ROOT / 'build') and output != ROOT / 'build'
    output.mkdir(parents=True, exist_ok=True)
    assert not any(output.iterdir()), 'A declaration build uses an empty owned output'
    blob = RAM_PROOF.read_bytes()
    assert H(blob) == RAM_SHA
    ram = json.loads(blob)
    assert ram['passed'] and ram['allocation_prerequisite_qualified'] and ram['global_all_owner_07EE_exclusion']
    assert ram['candidate_SHA256'] == C.CANDIDATE and ram['proposed_native_byte'] == C.LEASE == 0x7ee
    for name, digest in ram['bindings'].items():
        assert H((ROOT / name).read_bytes()) == digest, name
    tools = ROOT / 'tools/Windows/cc65/bin'
    assembler, linker = tools / 'ca65.exe', tools / 'ld65.exe'
    source, include, config = [PREFIX.with_suffix(suffix) for suffix in ('.s', '.inc', '.cfg')]
    obj, labels = output / 'lease.o', output / 'lease.lbl'
    commands = [
        [str(assembler), '-I', str(include.parent), str(source), '-o', str(obj)],
        [str(linker), '-C', str(config), '-Ln', str(labels), '-o', str(output / 'NUL'), str(obj)]]
    for command in commands:
        subprocess.run(command, check=True, capture_output=True, text=True, cwd=ROOT)
    text = labels.read_text(encoding='utf-8')
    symbols = {name.lstrip('.'): int(address, 16) for address, name in re.findall(r'^al\s+([0-9A-Fa-f]+)\s+(\S+)', text, re.M)}
    assert symbols['FwFrameHeaderLeaseStorage'] == C.LEASE
    assert symbols['__FF_FRAME_CACHE_RAM_SIZE__'] == 1
    assert symbols['__FF_FRAME_CACHE_RAM_RUN__'] == C.LEASE
    assert {p.name for p in output.iterdir()} == {'lease.o', 'lease.lbl'}, 'Unexpected generated artifact'
    receipt = dict(passed=True, source_CPU_only=True, CPU_cases=0, Mesen=False,
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE, RAM_reservation_implemented=True,
        linker_BSS_segment='FF_FRAME_CACHE_RAM', owner='FF frame-header cache',
        field='FwFrameHeaderLeaseStorage', address=C.LEASE, bytes=1,
        initialized_by='Existing FF heartbeat B09C before first admitted scoped read; no power-on assumption.',
        old_native_BSS_end=ram['baseline_metadata']['linker_unallocated_half_open'][0],
        only_07EE_reserved=True, old_fields_or_ROM_bytes_moved=False, ROM_files=0,
        linker_symbols=symbols, object_SHA256=H(obj.read_bytes()), labels_SHA256=H(labels.read_bytes()),
        RAM_prerequisite_SHA256=RAM_SHA, commands=commands,
        bindings={p.relative_to(ROOT).as_posix(): H(p.read_bytes())
                  for p in (RAM_PROOF, source, include, config, assembler, linker, Path(__file__), Path(C.__file__))})
    for path in (obj, labels):
        assert path.resolve().parent == output and path.name in ('lease.o', 'lease.lbl')
        path.unlink()
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.output)
    receipt = args.output / 'receipt.json'
    receipt.write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, BSS_address=result['address'], bytes=1,
                         source_SHA256=H(Path(__file__).read_bytes()), receipt_SHA256=H(receipt.read_bytes())), separators=(',', ':')), flush=True)
