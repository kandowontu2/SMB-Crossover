"""Root-only diagnostic music comparison in the existing bounded Mesen queue.

Records native APU writes in memory during natural controller openings.
Downloads is untouched. Source/IRQ/lifetime qualification is required before
delivery; this diagnostic is not an installer or a release producer.
"""
import argparse
import json
from pathlib import Path

import compose_shared_music_current_1204 as C
import run_metadata_openings_1202 as O
import run_stdout_mesen_1110 as Native
from nightly_patch_guard_v1 import check

ROOT = C.ROOT
ROM = C.Sonic.ROM
SHARED = ROOT / 'build/smb2-flag-native-1113'
OUT = SHARED / 'music-current-native.json'
NAMES = ('BASS', 'PIT', 'RYGAR', 'LUIGI', 'RYU HAYABUSA',
         'SOPHIA III', 'SCROOGE MCDUCK', 'KIRBY', 'META KNIGHT')
EXTRA = r'''
emu.addMemoryCallback(guarded(function()
 local physical=emu.convertAddress(@@NMI_PC@@)
 if not physical or physical.memType~=emu.memType.nesPrgRom then return end
 local bank=physical.address//8192
 if bank~=43 and bank~=119 and bank~=120 and bank~=125 and bank~=127 then return end
 audio.active=nil
 if r(@@OPER_MODE@@)~=1 or r(@@OPER_MODE_TASK@@)~=3 then return end
 local row={events={}}
 audio.frames[#audio.frames+1]=row
 audio.active=row
 assert(#audio.frames<=192,'Bounded native world audio frames')
end),emu.callbackType.exec,@@NMI_PC@@)
local function audioWrite(address,value)
 local row=audio.active
 if not row then return end
 row.events[#row.events+1]={address,value}
 assert(#row.events<=256,'Bounded ordered hardware audio writes per frame')
end
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x4000,0x4013)
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x4015)
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x4017)
emu.addMemoryCallback(guarded(audioWrite),emu.callbackType.write,0x5000,0x5015)
'''


def controller(raw, row, pin):
    from check_shared_empty_sfx_mix_1202 import W
    bundle = W.Symbols.bundle()
    nmi = W.address(bundle, 'NonMaskableInterrupt')
    for bank in (43, 119, 120, 125, 127):
        at = C.Music.off(bank, 0xfffa)
        assert int.from_bytes(raw[at:at+2], 'little') == nmi
    extra = EXTRA.replace('@@NMI_PC@@', hex(nmi))
    for name, token in (('OperMode', '@@OPER_MODE@@'), ('OperMode_Task', '@@OPER_MODE_TASK@@')):
        extra = extra.replace(token, hex(W.address(bundle, name)))
    assert '@@' not in extra
    text = O.controller(O.G.Current.current_observer_image(raw), row)
    previous = O.G.Current.Cadence.Previous.Timing.PIN
    assert text.count(previous) == 1
    text = text.replace(previous, pin, 1)
    for before, after in (
        ('local function finish(ok,why)', 'local audio={frames={},active=nil}\nlocal function finish(ok,why)'),
        ('phases=phases,terminal=state(),', 'audio=audio,phases=phases,terminal=state(),'),
        ('local function frames(n)', extra+'\nlocal function frames(n)'),
    ):
        assert text.count(before) == 1
        text = text.replace(before, after, 1)
    O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--names', nargs='+', choices=NAMES, default=['BASS'])
    args = ap.parse_args()
    raw = ROM.read_bytes()
    assert C.H(raw) == C.PARENT
    image, bridge = C.construction(raw)
    target, script = SHARED/'candidate.nes', SHARED/'controller.lua'
    assert set(SHARED.iterdir()) == {target, script} and target.read_bytes() == raw
    guard = check(ROM)
    assert not guard['matching_patch_files']
    previous = script.read_bytes()
    rows = O.G.Current.Cadence.Previous.roster(raw)
    data = dict(passed=False, diagnostic_only=True, delivery_qualified=False,
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE, bridge=bridge,
        source_SHA256=C.H(Path(__file__).read_bytes()), cases=[], captures=0)
    def save():
        OUT.write_text(json.dumps(data, separators=(',', ':'))+'\n')
    save()
    try:
        for name in args.names:
            pair = []
            case = dict(name=name, results=pair)
            data['cases'].append(case)
            for mode, code in (('parent', raw), ('candidate', image)):
                pin = C.H(code)
                target.write_bytes(code)
                script.write_bytes(controller(raw, rows[name], pin).encode())
                result = Native.run(script, target, SHARED/'capture', pin, 100, long_no_capture=True)
                pair.append(dict(mode=mode, result=result))
                save()
                assert result['passed'] and not result['images'] and not result['outputs_written']
            frames = [row['result']['receipt']['audio']['frames'] for row in pair]
            assert all(isinstance(v, list) and len(v)>=32 for v in frames), ('Native audio frame count', name)
            count = min(map(len, frames))
            for index in range(count):
                assert frames[0][index]['events'] == frames[1][index]['events'], (
                    'Native ordered APU write sequence', name, index)
            case.update(passed=True, native_APU_prefix_frames=count,
                        recorded_audio_frames=list(map(len, frames)),
                        scope='Exact common natural-world NMI APU prefix; extra frames retained, not silently equated.')
            save()
            print('MUSIC_NATIVE '+json.dumps(dict(name=name, passed=True,
                audio_frames=case['recorded_audio_frames'], compared=count,
                lag=[r['result']['receipt']['native_lag_NMI'] for r in pair]), separators=(',', ':')), flush=True)
        data['passed'] = True
    except BaseException as error:
        data['failure'] = repr(error)
        raise
    finally:
        save()
        script.write_bytes(previous)
        target.write_bytes(raw)
        assert ROM.read_bytes() == target.read_bytes() == raw and check(ROM) == guard
        assert set(SHARED.iterdir()) == {target, script, OUT}
        print('MUSIC_NATIVE_RECEIPT '+C.H(OUT.read_bytes()), flush=True)


if __name__ == '__main__':
    main()
