"""Controller-only Sunny native audio checks in five private room entries.

The candidate is the final HUD-composed Sunny image. Room/sky redirects are
temporary in the shared Mesen test ROM and are always restored in finally.
"""
from pathlib import Path
import json

import compose_sunny_music_hud_1212 as Final
import run_sunny_music_native_1212 as Sunny
import run_parodius_rooms_1212 as Rooms

B, H = Sunny.B, Final.H
OUT = Final.ROOT / 'build/sunny-rooms-native-1212/receipt.json'
PREV = B.O.G.Current.Cadence.Previous
SCENES = ((0, 'ground'), (1, 'water'), (2, 'underground'),
          (3, 'castle'), (4, 'sky'))


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


def controller(image, row, room):
    text = Sunny.controller(image, row)
    if room != 0x25:
        text = once(text, 'r(0x754)==5', f'r(0x754)=={room & 31}')
        text = once(text, 'Ordinary 1-1 with two lives', 'Private first area with two lives')
        text = once(text,
            "for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end",
            f"assert(r(0x753)=={room >> 5} and r(0x746)=={3 if room == 0x2b else 0},'Expected scene type and sky flag')")
    text = once(text, 'local row={events={}}',
                'local row={events={},scene={r(0x753),r(0x754),r(0x746)}}')
    text = once(text, '#audio.frames<=192', '#audio.frames<=320')
    PREV.LuaRuntime().compile(text)
    return text


def main():
    raw = B.ROM.read_bytes()
    assert H(raw) == Final.PARENT
    image = Final.compose(raw)
    assert Final.inverse(image) == raw
    roster = PREV.roster(image)
    assert 'SUNNY' in roster
    target, script = B.SHARED / 'candidate.nes', B.SHARED / 'controller.lua'
    assert set(B.SHARED.iterdir()) == {target, script} and target.read_bytes() == raw
    previous = script.read_bytes()
    assert previous.startswith(b'-- Shared Mesen queue idle.')
    guard = B.check(B.ROM)
    assert not guard['matching_patch_files']

    q = dict(passed=False, captures=0, parent_SHA256=H(raw),
        candidate_SHA256=H(image), cases=[],
        scope='Private scene-index starts for ground, water, underground, castle, and sky; sky uses the 1-1 entrance/timer bits. 64 real Main completions per room with actual Sunny API replay. No full room traversal, installed ROM, captures, IRQ/SFX-overlap, or allocation claim.',
        bindings={Path(p).name: H(Path(p).read_bytes()) for p in
            (Path(__file__), Path(Sunny.__file__), Path(Final.__file__),
             Path(Rooms.__file__), Path(Sunny.Observe.__file__) )})

    def save():
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(q, separators=(',', ':')) + '\n', encoding='utf-8')

    try:
        for role, area in SCENES:
            candidate, room = Rooms.scene(image, role)
            assert room == Rooms.Rooms.ROOMS[role]
            target.write_bytes(candidate)
            script.write_bytes(controller(candidate, roster['SUNNY'], room).encode())
            run = B.Native.run(script, target, B.SHARED / 'capture', H(candidate), 120,
                               long_no_capture=True)
            obs = run.pop('receipt')
            assert run['passed'] and not run['images'] and not run['outputs_written'], (
                area, obs.get('reason'), obs.get('sunny'))
            assert obs['measured_Main'] == 64 and obs['script_RAM_writes'] == 0, area
            assert obs['cache']['foreign_tail_reads'] == 0, area
            frames = obs['audio']['frames']
            expected_scene = [room >> 5, room & 31, 3 if room == 0x2b else 0]
            assert len(frames) >= 64 and all(f['scene'] == expected_scene for f in frames[-32:]), area
            replay = Sunny.Observe.compare(obs)
            calls = obs['sunny']['calls']
            play_indices = [r['args'][0] for r in calls if r['kind'] == 'PlaySong']
            assert play_indices and replay['passed'], area
            pitch = [[(at, value) for at, value in f['events']
                      if 0x4000 <= at <= 0x400b and at % 4 >= 2]
                     for f in frames[:64]]
            assert any(pitch), area
            q['cases'].append(dict(area=area, room=room, scene=expected_scene,
                Main=obs['measured_Main'], lag=obs['native_lag_NMI'],
                Sunny_source_replay=replay, PlaySong_indices=play_indices,
                ordered_APU_writes=sum(len(f['events']) for f in frames[:64]),
                pitch_SHA256=H(json.dumps(pitch, separators=(',', ':')).encode()),
                sky_entrance_timer_redirect=(room == 0x2b),
                result=run))
            save()
            print('SUNNY_ROOM', area, room, play_indices, obs['native_lag_NMI'], flush=True)
        q.update(passed=True, source_calls=sum(c['Sunny_source_replay']['calls'] for c in q['cases']))
    except BaseException as error:
        q['failure'] = repr(error)[:1000]
        raise
    finally:
        script.write_bytes(previous)
        target.write_bytes(raw)
        assert B.ROM.read_bytes() == target.read_bytes() == raw and B.check(B.ROM) == guard
        assert set(B.SHARED.iterdir()) == {target, script}
        save()


if __name__ == '__main__':
    main()
