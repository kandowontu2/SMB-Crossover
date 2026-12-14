"""Compare extracted note clocks with the supplied GB executable in PyBoy.

The isolated call loop exists only in an in-memory ROM view. No ROM, RAM,
state, audio, image or capture files are emitted.
"""
from io import BytesIO
from hashlib import sha256
import gbpit_music_1214 as G


def fixture(identifier, voices):
    raw = bytearray(G.original())
    raw[0x100:0x103] = bytes.fromhex('c3 00 3f')
    # Disable interrupts, clear only driver RAM, map its original bank,
    # initialize the original APU and consecutive source channel entries.
    stub = bytearray.fromhex('f3 31 ff df af ea ff ff e0 0f 21 00 dd 06 a0 af 22 05 20 fc 3e 05 ea ff 3f cd 29 0c')
    entry = {4: 0x0c4c, 3: 0x0c4f, 2: 0x0c52}[voices]
    stub.extend((0x3e, identifier, 0xcd, entry & 255, entry >> 8, 0xf3))
    wait = 0x3f00 + len(stub)
    stub.extend(bytes.fromhex('f0 44 fe 90 38 fa cd 00 40'))
    after = 0x3f00 + len(stub)
    stub.append(0x00)
    stub.extend(bytes.fromhex('f0 44 fe 90 30 fa'))
    at = 0x3f00 + len(stub)
    stub.extend((0xc3, wait & 255, wait >> 8))
    raw[0x3f00:0x3f00 + len(stub)] = stub
    return bytes(raw), after


def expected(t, length):
    events = []
    for c in t['channels']:
        for time, pitch, _, _ in c['events']:
            if time < length:
                events.append((time, c['kind'], pitch))
            if c['loop'] and time >= c['loop'][0]:
                while time + c['loop'][1] < length:
                    time += c['loop'][1]
                    events.append((time, c['kind'], pitch))
    return sorted(events)


def verify(tracks, selected=None):
    from pyboy import PyBoy
    report = []
    for index, track in enumerate(tracks):
        if selected is not None and index not in selected:
            continue
        length = max(c['end'] + (c['loop'][1] if c['loop'] else 256) for c in track['channels'])
        raw, after = fixture(track['source_id'], track['voices'])
        p = PyBoy(BytesIO(raw), ram_file=BytesIO(bytes(131072)), rtc_file=BytesIO(),
                  window='null', sound_volume=0, sound_emulated=True, log_level='ERROR')
        p.set_emulation_speed(0)
        context = dict(frame=-1, completed=-1, events=[])
        def begin(ctx):
            ctx['frame'] += 1
        def note(ctx):
            time = ctx['frame']
            if time >= length:
                return
            kind = p.memory[0xdd98]
            pitch = p.register_file.A
            if kind != 3 and pitch & 15 >= 12 or kind == 3 and pitch == 31:
                pitch = -1
            ctx['events'].append((time, kind, pitch))
        def end(ctx):
            if ctx['frame'] < length:
                ctx['events'].append((ctx['frame'], p.memory[0xdd98], -1))
        def complete(ctx):
            ctx['completed'] = ctx['frame']
        p.hook_register(5, 0x4000, begin, context)
        p.hook_register(5, 0x42d4, note, context)
        p.hook_register(5, 0x419c, end, context)
        p.hook_register(0, after, complete, context)
        try:
            for serial in range(length + 300):
                p.tick(1, False, False)
                if context['completed'] >= length - 1:
                    break
            else:
                raise AssertionError(('GB fixture frame bound', index, context['frame'], hex(p.register_file.PC)))
        finally:
            p.stop(save=False)
        want, got = expected(track, length), sorted(context['events'])
        if want != got:
            mismatch = next((i, a, b) for i, (a, b) in enumerate(zip(want, got)) if a != b) if len(want) == len(got) else None
            raise AssertionError(('GB note-clock mismatch', index, len(want), len(got), mismatch,
                                  want[:12], got[:12]))
        digest = sha256(str(got).encode()).hexdigest()
        report.append(dict(track=index, source_id=track['source_id'], frames=length,
                           note_events=len(got), note_hash=digest,
                           scope='Original bank-5 executable called once per GB VBlank; note/rest/end clocks. No captures or files.'))
        print('GB native', index, length, len(got), flush=True)
    return report
