"""Compare a memory-only lag transform on the single native emulator queue."""
import importlib
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import profile_populated_opening_lag_1214 as Populated


def run(module_name, names):
    component = importlib.import_module(module_name)
    raw = T.B.ROM.read_bytes()
    image = component.transform(raw)
    assert component.transform(image, reverse=True) == raw
    rows = T.Q.R.PREV.roster(raw)
    script, target = T.B.SHARED / 'controller.lua', T.B.SHARED / 'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    path = Path('build/global-lag-1214/dispatch.json')
    q = json.loads(path.read_bytes())
    group = q.setdefault('component_native', {}).setdefault(module_name, {})
    if group.get('parent') != T.H(raw) or group.get('image') != T.H(image):
        history = group.get('previous', [])
        if group:
            history.append({key:value for key,value in group.items() if key != 'previous'})
        group.clear()
        group.update(parent=T.H(raw), image=T.H(image), rows={}, previous=history)
    try:
        for name in names:
            result = group['rows'].setdefault(name, {})
            for mode in ('opening', 'ability', 'populated'):
                result[mode] = {}
                for tag, data in (('baseline', raw), ('candidate', image)):
                    target.write_bytes(data)
                    if mode == 'populated':
                        scene = Populated.controller(data, rows[name])
                    else:
                        with T.patch.object(T.Q, 'WATCH', 'qm={}\n'):
                            scene = T.Q.controller(data, rows[name], 0x25)
                        if mode == 'ability':
                            scene = scene.replace('right=pad&1~=0', 'a=ticks>=48 and ticks<52,b=ticks>=8 and ticks<40,right=pad&1~=0')
                    script.write_text(scene, encoding='utf8')
                    response = T.B.Native.run(script, target, T.B.SHARED / 'capture',
                                             T.H(data), 320, long_no_capture=True)
                    observed = response['receipt']
                    assert not response['images'] and not response['outputs_written']
                    observed.pop('audio', None)
                    result[mode][tag] = observed
                    path.write_text(json.dumps(q))
                pair = result[mode]
                print(name, mode, {tag: (o['passed'], o['native_lag_NMI'], o['no_controller_read_frames'], o['inclusive_Main_costs']) for tag, o in pair.items()}, flush=True)
            if hasattr(component, 'footer_controller'):
                target.write_bytes(image)
                observed = T.native(script, target, image, component.footer_controller(image, rows[name]))
                observed.pop('audio', None)
                result['footer'] = observed
                path.write_text(json.dumps(q))
                print(name, 'footer', observed.get('qm'), flush=True)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2:])
