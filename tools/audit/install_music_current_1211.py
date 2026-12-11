"""Install qualified MMC5 music storage, replay the actual Downloads context.

Direct replacement only, no backup file, releases or captures. Failure restores
the original held in memory. Every private controller/result hash must repeat.
"""
import argparse
import json
from pathlib import Path

import compose_shared_music_current_1204 as C
import finalize_music_current_1211 as F
import run_music_current_native_1204 as Native

SOURCE = C.ROOT/'docs/qa/music-current-qualified-1211.json'
OUT = C.ROOT/'build/music-current-delivery-1211/receipt.json'


def install(source_sha):
    assert C.H(SOURCE.read_bytes()) == source_sha
    proof = json.loads(SOURCE.read_bytes())
    assert proof['passed'] and proof['source_qualified'] and proof['qualification_complete']
    assert proof['candidate_SHA256'] == C.CANDIDATE
    for name, digest in proof['bindings'].items():
        path = Path(name)
        if not path.is_absolute():
            path = C.ROOT/path
        assert C.H(path.read_bytes()) == digest, ('Changed delivery dependency', name)
    raw = Native.ROM.read_bytes()
    assert C.H(raw) == C.PARENT
    image = C.compose(raw)
    assert C.inverse(image) == raw
    target, script = Native.SHARED/'candidate.nes', Native.SHARED/'controller.lua'
    assert set(Native.SHARED.iterdir()) == {target,script} and target.read_bytes() == raw
    original_script = script.read_bytes()
    guard = Native.check(Native.ROM)
    assert not guard['matching_patch_files']
    private = []
    for name in ('music-current-native-bass-1204','music-current-native-families-1204','music-current-native-controls-1204'):
        path = C.ROOT/('docs/qa/'+name+'.json')
        assert C.H(path.read_bytes()) == F.PROOFS[name]
        data = json.loads(path.read_bytes())
        assert data['passed']
        private.extend(data['cases'])
    assert len(private) == 18
    roster = Native.O.G.Current.Cadence.Previous.roster(raw)
    report = dict(passed=False, installed=False, parent_SHA256=C.PARENT,
        candidate_SHA256=C.CANDIDATE, source=dict(path=SOURCE.relative_to(C.ROOT).as_posix(),SHA256=source_sha),
        actual_cases=[], pre_patch_guard=guard, no_backup_files=True,
        no_releases=True, captures=0, installer_SHA256=C.H(Path(__file__).read_bytes()),
        scope='Exact storage/decoder component and dormant original Chip data; eighteen actual Downloads openings must reproduce the private controller/result bytes. No new Chip host route or SMB3 soundtrack is claimed.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    save()
    try:
        Native.ROM.write_bytes(image)
        target.write_bytes(image)
        assert Native.ROM.read_bytes() == target.read_bytes() == image
        report['post_patch_guard'] = Native.check(Native.ROM)
        assert not report['post_patch_guard']['matching_patch_files']
        report['installed'] = True
        save()
        for case in private:
            name = case['name']
            expected = case['results'][1]['result']
            text = Native.controller(raw,roster[name],C.CANDIDATE)
            script.write_bytes(text.encode())
            actual = Native.Native.run(script,Native.ROM,Native.SHARED/'capture',
                C.CANDIDATE,100,long_no_capture=True)
            report['actual_cases'].append(dict(name=name,result=actual))
            save()
            assert actual['passed'] and not actual['images'] and not actual['outputs_written']
            assert actual['receipt_SHA256'] == expected['receipt_SHA256'], ('Actual Downloads receipt',name)
            assert actual['script_SHA256'] == expected['script_SHA256'], ('Actual Downloads controller',name)
            print('MUSIC_DOWNLOADS '+json.dumps(dict(name=name,passed=True,
                APU_frames=case['native_APU_prefix_frames'],receipt_SHA256=actual['receipt_SHA256']),
                separators=(',',':')),flush=True)
        report['final_patch_guard'] = Native.check(Native.ROM)
        assert not report['final_patch_guard']['matching_patch_files']
        assert Native.ROM.read_bytes() == target.read_bytes() == image
        report['passed'] = True
    except BaseException as error:
        report['failure'] = repr(error)
        Native.ROM.write_bytes(raw)
        target.write_bytes(raw)
        report['installed'] = False
        assert Native.check(Native.ROM) == guard
        raise
    finally:
        script.write_bytes(original_script)
        save()
        assert set(Native.SHARED.iterdir()) == {target,script}
        print('MUSIC_DELIVERY '+json.dumps(dict(passed=report['passed'],installed=report['installed'],
            SHA256=C.H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-sha',required=True)
    install(ap.parse_args().source_sha)
