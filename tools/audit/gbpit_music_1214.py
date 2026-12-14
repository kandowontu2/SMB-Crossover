"""Extract the supplied GB Kid Icarus score and adapt it to the shared player."""
from pathlib import Path
from hashlib import sha256
import argparse
import json

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('C:/from laptop/Miyoo Onion Backup/Roms/GB/Kid Icarus - Of Myths and Monsters (USA, Europe).gb')
SHA = '92c1fbf422abb8f09ca7fdbb563d1284108cc042e60e1222422986d9a59f9d97'
OUT = ROOT / 'build/gbpit-music-1214/proof.json'
RECEIPT = ROOT / 'docs/qa/gbpit-music-1214.json'
H = lambda value: sha256(value).hexdigest()
# Source directory IDs and number of consecutive channel entries. The first
# eleven are four-voice music; the final three are original shorter cues.
TRACKS = ((31, 4), (35, 4), (39, 4), (43, 4), (47, 4),
          (51, 4), (55, 4), (59, 4), (63, 4), (67, 4),
          (23, 4), (71, 3), (74, 3), (29, 2))


def original():
    raw = SOURCE.read_bytes()
    assert len(raw) == 131072 and H(raw) == SHA
    return raw


def bank():
    return original()[0x14000:0x18000]


def channel(identifier, raw=None):
    raw = bank() if raw is None else raw
    at = 0x7b8 + identifier * 4
    slot, kind, lo, hi = raw[at:at + 4]
    assert slot % 25 == 0 and slot <= 125 and kind < 4
    pointer = lo | hi << 8
    assert 0x48f4 <= pointer < 0x760a
    cursor = 2
    mark = count0 = count1 = time = 0
    controls = [0] * 16
    controls[0] = raw[pointer - 0x4000 + 2]
    controls[2] = raw[pointer - 0x4000 + 1] & 3
    divider = (raw[pointer - 0x4000] & 15) + 1
    initial_tempo = divider
    seen = {}
    events = []
    reads = set()
    for serial in range(100000):
        key = (cursor, mark, count0, count1, divider, tuple(controls))
        if key in seen:
            start = seen[key]
            assert time > start, ('Zero-time score loop', identifier, cursor)
            return dict(id=identifier, slot=slot, kind=kind, pointer=pointer,
                        events=events, loop=[start, time - start], end=time,
                        commands=serial, reads=reads, initial_tempo=initial_tempo)
        seen[key] = time
        at = pointer - 0x4000 + 2 * cursor
        assert 0 <= at < len(raw) - 1, ('Score cursor', identifier, cursor)
        op, arg = raw[at:at + 2]
        reads.update((at + 0x4000, at + 0x4001))
        cursor = (cursor + 1) & 65535
        if op < 0xa0:
            assert kind == 3 or op & 15 >= 12 or (op >> 4) * 12 + (op & 15) < 96, (identifier, hex(op), cursor)
            note = -1 if kind != 3 and op & 15 >= 12 or kind == 3 and op == 31 else op
            events.append((time, note, arg or 256, tuple(controls)))
            time += (arg or 256) * divider
        elif op == 0xa7:
            time += (arg or 256) * divider
        elif op < 0xb0:
            controls[op & 15] = arg
            if op == 0xaf:
                divider = (arg & 15) + 1
        elif op < 0xc0:
            n = op & 15
            jump = True
            if n:
                value = ((count1 if arg else count0) - 1) & 255
                if not value:
                    jump = False
                elif value & 128:
                    value = n
                if arg:
                    count1 = value
                else:
                    count0 = value
            if jump:
                cursor = arg if arg else mark
        elif op < 0xf0:
            controls[12 if op < 0xd0 else 13] = op * 256 + arg
        elif op == 0xfd:
            mark = cursor
        elif op == 0xff:
            events.append((time, -1, 0, tuple(controls)))
            return dict(id=identifier, slot=slot, kind=kind, pointer=pointer,
                        events=events, loop=None, end=time, commands=serial + 1,
                        reads=reads, initial_tempo=initial_tempo)
    raise AssertionError(('Source score bound', identifier))


def source_tracks():
    raw = bank()
    result = []
    for identifier, voices in TRACKS:
        channels = [channel(i, raw) for i in range(identifier, identifier + voices)]
        assert len({c['kind'] for c in channels}) == len(channels)
        result.append(dict(source_id=identifier, voices=voices, channels=channels))
    return result


def component(cues=None):
    from gbpit_music_player_1214 import compile_tracks
    return compile_tracks(source_tracks(), cues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compile', action='store_true')
    parser.add_argument('--native', action='store_true')
    parser.add_argument('--publish-receipt', action='store_true')
    args = parser.parse_args()
    tracks = source_tracks()
    report = dict(source=SHA, source_recipe_SHA256=H(Path(__file__).read_bytes()),
                  tracks=[dict(id=t['source_id'], voices=t['voices'],
                               events=sum(len(c['events']) for c in t['channels']),
                               channels=[{k: v for k, v in c.items() if k not in ('events', 'reads')} for c in t['channels']])
                          for t in tracks],
                  scope='Static original score-command interpreter; NES instrument adaptation. Native GB timing comparison pending.')
    if args.compile:
        from gbpit_music_player_1214 import compile_tracks, qualify_reader, qualify_host
        from component_fast_music_1214 import encode
        image, entry, writes, obj = compile_tracks(tracks)
        report['nes'] = dict(hash=H(image), entry=entry, compressed=len(encode(image)), helper_bytes=len(writes))
        report['reader'] = qualify_reader(tracks, obj)
        report['host'] = qualify_host(image, entry, writes)
        report['player_recipe_SHA256'] = H((Path(__file__).with_name('gbpit_music_player_1214.py')).read_bytes())
    if args.native:
        from gbpit_music_native_1214 import verify
        report['original_GB'] = verify(tracks)
        report['native_recipe_SHA256'] = H((Path(__file__).with_name('gbpit_music_native_1214.py')).read_bytes())
        report['scope'] = 'Original executable GB note/rest/end clocks, independent-loop 6502 reader, and installed writer-helper host. NES instruments, envelopes, sweep, vibrato, pan and noise timbre are adapted. No Mesen, native MMC5 playback, IRQ, or delivery qualification.'
    report['passed'] = bool(args.compile and args.native)
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if args.publish_receipt:
        RECEIPT.write_bytes(OUT.read_bytes())
    print('GB Pit receipt:', report.get('nes'), 'passed', report['passed'], flush=True)


if __name__ == '__main__':
    main()
