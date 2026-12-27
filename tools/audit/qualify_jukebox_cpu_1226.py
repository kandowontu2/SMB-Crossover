"""Bounded, in-memory controls and timing checks for the sound-test jukebox.

The foreground browser is intercepted only at its existing FarCall entry.
These tests check the new scheduler and packet writer. They make no claim
about native cold loading, visibility, interrupt transport or delivery.
"""
from pathlib import Path
from collections import Counter
import json
from py65.devices.mpu6502 import MPU
import component_jukebox_1226 as J


class Memory(list):
    def __init__(self, image):
        super().__init__([0] * 65536)
        self[0xa000:0xc000] = J.span(image, 98, 0xa000, 8192)


def qualify(raw, promoted_aliases=(1,)):
    records, info = J.plan(raw, promoted_aliases=promoted_aliases)
    image = J.apply(raw, records)
    symbols = info['symbols']
    m = Memory(image)
    r = J.RAM
    calls = []

    def put(**kwargs):
        for key, value in kwargs.items():
            m[r[key]] = value

    def get(key):
        return m[r[key]]

    def invoke(label, *, p=0x20, a=0, x=0, y=0, browser=None):
        c = MPU(memory=m, pc=symbols[label])
        c.a, c.x, c.y, c.p, c.sp = a, x, y, p, 0xdf
        c.stPushWord(0x799f)
        for _ in range(6000):
            if c.pc == 0x79a0:
                assert c.sp == 0xdf
                return c
            if c.pc == 0x015a:
                assert (c.a, m[0x16c], m[0x16d]) == (0x8e, 0xec, 0xa2)
                calls.append((get('Hero'), get('Kind'), get('Index'), get('Pressed')))
                if browser:
                    browser()
                c.pc = c.stPopWord() + 1
                continue
            c.step()
        raise AssertionError(('Jukebox CPU bound', label, hex(c.pc)))

    def reset():
        m[r['Clock']:r['Clock']+8] = bytes(8)
        m[0x73ba:0x73d1] = bytes(23)
        m[0x4ae:0x503] = bytes(85)
        put(Menu=8, Buttons=0, Pressed=0, Pending=0)
        calls.clear()

    # Initial footer waits for both fields, then publishes one full packet.
    for offset, head in ((1, 0), (0, 0x23), (7, 0x23), (0, 0)):
        reset()
        put(Offset=offset, Buffer=head)
        prior = bytes(m[0x4ae:0x503])
        invoke('Hook')
        assert len(calls) == 1 and calls[0][3] == 0
        if offset or head:
            assert bytes(m[0x4ae:0x503]) == prior and get('Flags') == 0x80
        else:
            expected = bytes((0x23, 0x23, 20)) + J.tiles(J.FOOTER) + b'\0'
            assert bytes(m[0x4af:0x4af + len(expected)]) == expected
            assert get('Offset') == 23 and get('Flags') == 0

    # The chord is edge-triggered. Select alone still reaches the browser.
    chord_cases = 0
    for buttons, pressed in ((0xa0, 0xa0), (0xa0, 0x80), (0xa0, 0x20),
                             (0xa0, 0), (0x20, 0x20), (0x80, 0x80),
                             (0xf0, 0xf0), (0xb0, 0x90)):
        reset()
        put(Initialized=1, Clock=117, Last=117, Buttons=buttons, Pressed=pressed)
        invoke('Hook')
        enabled = buttons == 0xa0 and bool(pressed & 0xa0)
        assert bool(get('Flags') & 1) == enabled
        assert get('Pressed') == pressed and len(calls) == 1
        assert calls[0][3] == (0x10 if enabled else pressed)
        chord_cases += 1

    # Repeated Main calls at one physical frame must not advance the timer.
    reset()
    put(Initialized=1, Flags=1, Clock=250, Last=250)
    for frame in range(1, 7201):
        put(Clock=(250 + frame) & 255)
        invoke('Hook')
        invoke('Hook')
        assert get('TimerHi') * 256 + get('TimerLo') == frame % 7200, (frame, get('TimerHi'), get('TimerLo'), get('Flags'), calls[-2:])
        if frame < 7200:
            assert calls[-1][3] == 0
            assert not any(call[3] == 0x80 for call in calls[-2:])
        else:
            assert [call[3] for call in calls[-2:]] == [0x10,0x80]
    automatic = [call for call in calls if call[3] == 0x80]
    assert len(automatic) == 1

    # Due playback waits for an empty packet. It must not append to a queue.
    due_cases = 0
    for offset, head in ((1, 0), (0, 0x23), (7, 0x23)):
        reset()
        put(Initialized=1, Flags=1, TimerHi=28, TimerLo=32,
            Offset=offset, Buffer=head, Clock=9, Last=9)
        prior = bytes(m[0x4ae:0x503])
        for _ in range(3):
            invoke('Hook')
        assert bytes(m[0x4ae:0x503]) == prior
        assert get('TimerHi') == 28 and get('TimerLo') == 32
        assert not any(call[3] == 0x80 for call in calls)
        put(Offset=0, Buffer=0)
        invoke('Hook')
        assert calls[-1][3] == 0x10 and get('TimerHi') == 255
        put(Pending=128)
        for _ in range(3):
            invoke('Hook')
            assert calls[-1][3] == 0 and get('TimerHi') == 255
        put(Pending=127)
        invoke('Hook')
        assert calls[-1][3] == 0x80 and get('TimerHi') == get('TimerLo') == 0
        due_cases += 1

    # Sampling near a byte wrap and a delayed Main both retain elapsed ticks.
    delta_cases = 0
    for last in (0, 1, 127, 250, 255):
        for delta in (0, 1, 2, 127, 255):
            reset()
            put(Initialized=1, Flags=1, Last=last, Clock=(last + delta) & 255,
                TimerHi=6, TimerLo=239)
            invoke('Hook')
            assert get('TimerHi') * 256 + get('TimerLo') == 6 * 256 + 239 + delta
            delta_cases += 1

    # Status/footer publication is atomic under each pending/enabled state.
    footer_cases = 0
    for flags in (0x40, 0x41, 0x80, 0x81, 0xc0, 0xc1):
        reset()
        put(Flags=flags)
        invoke('Footer')
        glyphs,address,text = 20,0x2323,J.FOOTER
        if flags & 1:
            text = text[:-3] + 'ON '
        expected = address.to_bytes(2, 'big') + bytes((glyphs,)) + J.tiles(text) + b'\0'
        assert bytes(m[0x4af:0x4af + len(expected)]) == expected
        assert get('Offset') == glyphs + 3 and get('Flags') == flags & 1
        footer_cases += 1

    # Every nonzero seed terminates and excludes only unpromoted aliases.
    reset()
    seen_heroes, seen_tracks = Counter(), Counter()
    for seed in range(256):
        put(Random=seed, Clock=seed, TimerHi=28, TimerLo=32)
        invoke('Pick',x=seed)
        hero, track = get('Hero'), get('Index')
        assert 0 <= hero < 75 and hero not in set(J.ALIASES) - set(promoted_aliases)
        assert 0 <= track < 7 and get('Kind') == 0 and get('Pressed') == 0x10
        seen_heroes[hero] += 1
        seen_tracks[track] += 1

    # B/Start disable. Leaving mode8 clears initialization and restores input.
    reset()
    put(Initialized=1, Flags=1, Pressed=0x10)
    invoke('Hook')
    assert not get('Flags') & 1 and get('Pressed') == 0x10
    put(Initialized=1, Flags=1, Pressed=0x40)
    invoke('Hook', browser=lambda: put(Menu=7))
    assert get('Initialized') == get('Flags') == 0 and get('Pressed') == 0x40
    return dict(passed=True, parent_SHA256=J.H(raw), component_SHA256=J.H(Path(J.__file__).read_bytes()),
                promoted_aliases=list(promoted_aliases), chord_cases=chord_cases,
                physical_timer_frames=7200, duplicate_Main_calls_per_frame=2,
                automatic_transitions=1, occupied_queue_cases=due_cases,
                wrap_and_delayed_Main_cases=delta_cases, footer_cases=footer_cases,
                random_seed_cases=256, reachable_hero_rows=sorted(seen_heroes),
                reachable_track_indices=sorted(seen_tracks),
                scope='Counter and packet writer CPU execution. Browser intercepted at its actual descriptor, with no real UI packet cost in the counter loop. Occupied queue and deferred-detail admission tested separately. Native timing remains separate.')


if __name__ == '__main__':
    raw = Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result = qualify(raw)
    print(json.dumps(result, separators=(',', ':')))
