"""Read installed bytes and normalize only the exact reviewed publisher delta."""
from hashlib import sha256
from pathlib import Path
import json

PIN='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
JOURNALS=('music-pair-copy-nightly-qualification-1221.json',
          'karnov-header-hint-nightly-qualification-1221.json',
          'music-literal-batch-nightly-qualification-1221.json',
          'music-literal-inline-nightly-qualification-1221.json',
          'music-shared-fetch-nightly-qualification-1221.json',
          'cf-elias-nightly-qualification-1221.json',
          'lives-next-qualification-1221.json',
          'lives-incremental-match-qualification-1221.json',
          'shared-chr-deadline-qualification-1221.json')


def reverse(raw,journal):
    assert journal['qualified']and H(raw)==journal['image_SHA256']
    spans=journal.get('restore_spans')
    if spans is None:
        row=journal['changed_span']
        spans=[dict(file_start=row['file_half_open'][0],before_hex=row['preimage_hex'],
                    after_hex=row['replacement_hex'])]
    restored=bytearray(raw);previous=0
    for row in spans:
        start=row['file_start'];old=bytes.fromhex(row['before_hex']);new=bytes.fromhex(row['after_hex'])
        assert len(old)==len(new)and previous<=start and start+len(new)<=len(raw)
        assert restored[start:start+len(new)]==new
        restored[start:start+len(new)]=old;previous=start+len(new)
    assert H(restored)==journal['parent_SHA256']
    return bytes(restored)


def normalize(raw):
    for _ in range(10):
        if H(raw)==PIN:return raw
        digest=H(raw)
        for name in JOURNALS:
            path=ROOT/'docs/qa'/name
            if not path.exists():continue
            journal=json.loads(path.read_bytes())
            if journal.get('qualified')and journal.get('image_SHA256')==digest:
                raw=reverse(raw,journal);break
        else:raise AssertionError('Unknown installed image; no qualified exact inverse journal')
    raise AssertionError('Source inverse chain exceeded its fixed bound')


def read():
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    return normalize(raw),H(raw)
