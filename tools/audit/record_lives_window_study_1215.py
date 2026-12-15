"""Export bounded evidence for a real cooperative lives-loading design."""
import argparse
import base64
import io
import json
from hashlib import sha256
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
H = lambda b: sha256(b).hexdigest()
D = lambda q: H(json.dumps(q, sort_keys=True, separators=(',', ':')).encode())


def run(output):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    q = json.loads((output / 'dispatch.json').read_bytes())
    base = '49e805a69f02c5af58a3761c1a3dd593f1f5d5ca2b641cb3dd9b6dd2a02e6094'
    corrected = '0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
    wwf = ('HULK HOGAN', 'TED DIBIASE', 'BAM BAM BIGELOW', 'HONKY TONK MAN', 'RANDY SAVAGE', 'ANDRE THE GIANT')
    observations = {}
    for name in q['lives_native_foot'][base]:
        image = corrected if name in wwf else base
        row = q['lives_native_foot'][image][name]
        assert row['receipt']['passed']
        picture = row['images'][1]
        pixels = Image.open(io.BytesIO(base64.b64decode(picture['base64']))).convert('RGB')
        data = pixels.load(); black = data[255, 239]
        painted = [y for y in range(240) if any(data[x, y] != black for x in range(256))]
        bottom = max(painted)
        assert bottom < 160
        observations[name] = dict(observed_ROM_SHA256=image, picture_SHA256=picture['SHA256'],
            last_nonblack_row=bottom, background_RGB=black)
    assert len(observations) == 101 and max(r['last_nonblack_row'] for r in observations.values()) == 144
    diags = []
    for namespace, source in (
        ('MMC5_blank_band_CPU_diagnostic_1215', 'probe_mmc5_blank_band_cpu_1215.py'),
        ('MMC5_source_window_CPU_diagnostic_1215', 'probe_mmc5_source_window_cpu_1215.py'),
    ):
        observed = q[namespace]
        assert observed['passed'] and observed['installed_unchanged'] and observed['standalone_homebrew']
        assert observed['source_SHA256'] == H((ROOT / 'tools/audit' / source).read_bytes())
        diags.append(dict(aggregate='build/global-lag-1214/dispatch.json', namespace=namespace,
            evidence_SHA256=D(observed), source='tools/audit/' + source, source_SHA256=observed['source_SHA256'],
            diagnostic_ROM_SHA256=observed['diagnostic_ROM_SHA256'],
            image_hashes=[im['SHA256'] for im in observed['images']],
            native_execution=observed['native_execution'], diagnostic=observed['diagnostic'], scope=observed['scope']))
    source_window = q['MMC5_source_window_CPU_diagnostic_1215']['diagnostic']
    assert source_window['source_mismatches'] == 0 and source_window['source_reads'] == dict(count=256, min_line=160, max_line=196)
    installed = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    parent = '9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'
    assert H(installed.read_bytes()) == parent
    grant = ROOT / 'docs/qa/allocations/jay-lives-coroutine-1215.json'
    result = dict(schema='lives-cooperative-study-1215/v1', overall_goal_complete=False,
        installed_ROM_unchanged_SHA256=parent, source_SHA256=H(Path(__file__).read_bytes()),
        previous_turn_classification='Progress: delivered verified9e7 and pushed b7a8b937; source/runtime state changed.',
        retained_lives_band=dict(actors=101, last_painted_row_maximum=144, candidate_blank_begin=160,
            rows=observations, scope='One retained actual initial lives frame per identity, with six corrected WWF images. Source/cold-only descendants keep these pictures under prior explicit closure. This is not a new101 live raster test or proof of every future animation frame.'),
        CPU_diagnostics=diags,
        source_transport_result='Actual standalone CPU with I1/IRQdisabled polls MMC5pending at160, blanks an alreadyblack region, reads255bytes fromCHR8 intoWRAM during160..196, restores synthetic display with identical pixels. Lua performs no emulated writes; installed ROM is untouched.',
        reference=dict(title='NESdev MMC5 register documentation', URL='https://www.nesdev.org/wiki/MMC5',
            relevant_claim='Scanline pending bit can be polled with IRQdisabled. In8x8 mode use5120..5127;5128..512B alone cannot select the source.'),
        source_arena_grant=dict(path=str(grant.relative_to(ROOT)), SHA256=H(grant.read_bytes()),
            scope='Existing RAM1 retired2KiB arena only, max1280B executable kernel plusFIFO/stacks/context; no extraPRG/CHR allocation or production permission.'),
        bootstrap_correction='CurrentA721 stages oneCHR371 header1KiB inRAM3 and separateCHR331 metadata1KiB inRAM2. It is not contiguous2KiB header. Fifth256B must be fetched/independently verified explicitly fromCHR375 beforeexecution; unstagedA400 is invalid.',
        required_next=['Actual source-backed coroutine save/resume with genuine callerframes/inputs, bounded quanta and original header-last/failure semantics.',
            'Jay-only Task0 deferral and correct unmodified native ROM palette/lives picture beforecold work.',
            'Typed realgame Main/NMI/IRQpoll ownership, CHR last-set and full PPUv/t/latch/scroll restoration.',
            'Actual realgame controller/timer/frame tests and allaffectedactor verification beforeanynightly delivery.'],
        notes=['The normal controller-only native runner was not weakened. An attempted Lua-write diagnostic was rejected before emulator launch and replaced by the CPU-driven standalone diagnostic.',
            'No loading-counter masking, artificial controller polls, deleted readback pass or extra hidden hold is proposed.'],
        ROM_files_created=0, capture_videos_or_sequences=0)
    (output / 'lives-cooperative-study-1215.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(records=101, maximum_nonblack_row=144, raster_diagnostics=2,
        source_window=[160, 196], installed_unchanged=True, overall_goal_complete=False)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    run(parser.parse_args().output)
