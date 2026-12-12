"""Verify the two compact test records and replay them from Downloads."""
import json
from pathlib import Path
import run_ff_class_music_1211 as Native

C, B = Native.C, Native.N.Base
SOURCE = '1b39f40741022ac7231ce1a4a1d5b3cd80884d15c0ce4a5ea4084d77ef76944d'
PRIVATE = 'a84ef0aa1bf6c7ccb1a3af87d2e97ff57921f556cacdfeca05e835dcb160dece'
OUT = C.ROOT/'build/ff-class-music-delivery-1211/receipt.json'


def proof(kind,digest):
    data = (C.ROOT/f'docs/qa/ff-class-music-{kind}-1211.json').read_bytes()
    assert C.H(data) == digest
    q = json.loads(data)
    assert q['passed'] and q['parent_SHA256']==C.PARENT and q['candidate_SHA256']==Native.PIN
    for path,h in q['bindings'].items():
        assert C.H(Path(path).read_bytes())==h,path
    return q


def main():
    s = proof('source',SOURCE)['stages']
    private = proof('native',PRIVATE)
    assert s['vectors']['vectors']==200 and len(s['menu']['requests'])==56
    assert all(len(s[n]['cues'])==14 and s[n]['SFX_bits']==24 for n in C.NAMES)
    assert len(s['loops'])==14 and private['mode']=='candidate'
    assert len(private['cases'])==5 and len(private['cases'][-1]['rows'])==41
    rom = B.ROM
    target,script = B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}
    guard = B.check(rom)
    raw = rom.read_bytes()
    assert not guard['matching_patch_files'] and C.H(raw)==C.PARENT and target.read_bytes()==raw
    image = C.compose(raw)
    assert C.H(image)==Native.PIN and C.inverse(image)==raw
    q = dict(passed=False,installed=False,source_SHA256=SOURCE,private_SHA256=PRIVATE,
             installer_SHA256=C.H(Path(__file__).read_bytes()),parent_SHA256=C.PARENT,
             candidate_SHA256=Native.PIN,pre_guard=guard,backups=0,releases=0,captures=0)
    try:
        rom.write_bytes(image)
        target.write_bytes(image)
        q['post_guard'] = B.check(rom)
        assert not q['post_guard']['matching_patch_files'] and rom.read_bytes()==image
        actual = q['actual'] = Native.run('downloads',OUT)
        assert actual['passed'] and len(actual['cases'])==5
        for a,b in zip(actual['cases'],private['cases']):
            assert a['name']==b['name'] and a['original_source']==b['original_source']
            for key in ('script_SHA256','receipt_SHA256','emulator_SHA256','ROM_SHA256'):
                assert a['result'][key]==b['result'][key], (key,a['name'])
        q['final_guard'] = B.check(rom)
        assert not q['final_guard']['matching_patch_files']
        assert rom.read_bytes()==target.read_bytes()==image and set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True,exact_controller_replays=5)
    except BaseException as error:
        q['failure']=repr(error)
        rom.write_bytes(raw)
        target.write_bytes(raw)
        assert B.check(rom)==guard and rom.read_bytes()==target.read_bytes()==raw
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('FF_CLASS_DELIVERY',q['installed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
