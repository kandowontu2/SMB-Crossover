"""Recheck the faster byte format against the current authenticated CF archive."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from hashlib import sha256
import json
import study_cf_cold_byte_codecs_1215 as study
import study_cf_overflow_1215 as installed


if __name__ == '__main__':
    out = Path('build/split-isr-1215')
    raw = study.ROM.read_bytes()
    assert sha256(raw).hexdigest() == '9412b7048459c4cfaeb09302df98e5158126049bc5c9d8506bf920fb8547e5c4'
    assert raw[installed.AT:installed.AT+480] == installed.program()[0]
    assert installed.compose(installed.inverse(raw)) == raw
    out.mkdir(parents=True, exist_ok=True)
    (out/'receipt.json').write_text('{}')
    prefix = raw[study.Repair.AT:study.Repair.AT+512]
    with (patch.object(study, 'PIN', sha256(raw).hexdigest()),
          patch.object(study, 'Prefix', SimpleNamespace(NEW_PREFIX_SHA=sha256(prefix).hexdigest()))):
        result = study.run(out)
    assert study.ROM.read_bytes() == raw
    receipt = json.loads((out/'receipt.json').read_bytes())
    receipt['current_source_binding'] = dict(
        adapter_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
        decoder_source_SHA256=sha256(Path(installed.__file__).read_bytes()).hexdigest(),
        prefix_SHA256=sha256(prefix).hexdigest(),
        installed_ROM_SHA256=sha256(raw).hexdigest())
    (out/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
