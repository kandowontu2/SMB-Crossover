"""Compose qualified shared drawing, audio and parser work over the Nr nightly.

Run producers through run_bounded_build_v1 with an exact two-file output root.
Component CPU receipts and native cadence receipts are separate evidence.
"""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path

import compose_shared_draw_prelude_1130 as Draw
import compose_audio_begin_tail_1130 as Audio
import compose_shared_enemy_parser_1130 as Parser
import compose_shared_nr_public_tail_1130 as Nr
import compose_prince_floor_current_1130 as Floor

H = lambda data: sha256(data).hexdigest()
PARENT = Parser.PARENT
CANDIDATE = '43f503d7ded9edaf65a25e4bb882a64e3e8000375d9022d7667f36bdc225ac66'


def compose(raw):
    assert H(raw) == PARENT, 'Qualified Nr/Prince parent'
    image = Parser.compose(Audio.compose(Draw.compose(raw)))
    assert H(image) == CANDIDATE
    assert inverse(image) == raw
    return image


def inverse(image):
    assert H(image) == CANDIDATE
    raw = Draw.inverse(Audio.inverse(Parser.inverse(image)))
    assert H(raw) == PARENT
    return raw


def receipt(path, module, candidate):
    data = path.read_bytes()
    proof = json.loads(data)
    assert proof['passed']
    assert proof.get('candidate_SHA256', proof.get('candidate')) == candidate
    sources = proof['source_SHA256']
    actual = H(Path(module.__file__).read_bytes())
    assert (sources if isinstance(sources, str) else sources[Path(module.__file__).name]) == actual
    return dict(path=path.as_posix(), SHA256=H(data), source_SHA256=actual,
                canonical_candidate=candidate)


def qualify(raw):
    image = compose(raw)
    parts = Floor.extract(raw)
    assert Floor.extract(image) == parts
    assert image[1048592:] == raw[1048592:]
    assert image[Floor.NATIVE_OFFSET:Floor.NATIVE_OFFSET+33] == raw[Floor.NATIVE_OFFSET:Floor.NATIVE_OFFSET+33]
    components = {
        'drawing': receipt(Path('build/shared-draw-prelude-1130/receipt.json'), Draw, Draw.CANDIDATE),
        'audio': receipt(Path('build/shared-audio-tail-1130/receipt.json'), Audio,
                         'aa2434b617a36f487b7c2c868e8bd1b22f434d34b6472f68e98090624f03c7fb'),
        'parser': receipt(Path('build/shared-enemy-parser-1130/receipt.json'), Parser, Parser.CANDIDATE),
    }
    spans = [list(range(at, at+len(old))) for at, old, _ in Draw.edits()]
    spans += [list(range(at, at+len(old))) for at, old, _ in Parser.static_extents()]
    spans += [list(range(Audio.OFFSET, Audio.OFFSET+3))]
    flat = [at for span in spans for at in span]
    assert len(flat) == len(set(flat)), 'Disjoint owned byte spans'
    allowed = set(flat)
    differences = [i for i, (a, b) in enumerate(zip(raw, image, strict=True)) if a != b]
    assert all(at in allowed for at in differences)
    permutations = 0
    for order in itertools.permutations((Draw.compose, Audio.compose, Parser.compose)):
        trial = raw
        for apply in order:
            trial = apply(trial)
        assert trial == image
        permutations += 1
    floor = Nr.inverse(raw, expected_parent=Floor.CANDIDATE)
    assert Nr.compose(Parser.compose(floor)) == Parser.compose(Nr.compose(floor))
    assert Nr.inverse(inverse(image), expected_parent=Floor.CANDIDATE) == floor
    return image, dict(passed=True, parent_SHA256=H(raw), candidate_SHA256=H(image),
        components=components, exact_inverse=True, compose_orders=permutations,
        Nr_parser_commute=True, all_unowned_native_and_CHR_exact=True,
        Prince_parts_cookie_and_sync_lease_exact=True, changed_bytes=len(differences),
        added_RAM=0, added_ROM_capacity=0, source_SHA256=H(Path(__file__).read_bytes()),
        native_pending=True, installed=False,
        scope='Composition and retained component CPU qualification; native cadence/delivery is recorded separately.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent', type=Path, default=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    image, proof = qualify(args.parent.read_bytes())
    args.output.mkdir(exist_ok=True)
    target = args.output/'candidate.nes'
    if target.exists():
        assert target.read_bytes() == image, 'Never replace a different candidate silently'
    else:
        target.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(proof, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
