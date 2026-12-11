"""Direct Chip/Dale nightly replacement and actual Downloads verification."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

import compose_chip_music_standalone_1211 as C
import run_chip_music_native_1211 as N

SOURCE=C.ROOT/'docs/qa/chip-music-qualified-1211.json'
PRIVATE=C.ROOT/'docs/qa/chip-music-private-native-1211.json'
OUT=C.ROOT/'build/chip-music-delivery-1211/receipt.json'


def install(source_sha):
    assert C.H(SOURCE.read_bytes())==source_sha
    proof=json.loads(SOURCE.read_bytes())
    assert proof['passed'] and proof['source_qualified'] and proof['qualification_complete']
    assert proof['candidate_SHA256']==C.CANDIDATE
    for name,digest in proof['bindings'].items():
        p=Path(name);p=p if p.is_absolute()else C.ROOT/p
        assert C.H(p.read_bytes())==digest,('Changed Chip source proof',name)
    assert C.H(PRIVATE.read_bytes())=='e56cc0e9c23245a4a870f1ac7ae984c720d7fa62455794d5d6601f19c38747ee'
    private=json.loads(PRIVATE.read_bytes());assert private['passed']
    raw=N.Base.ROM.read_bytes();assert C.H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=N.Base.SHARED/'candidate.nes',N.Base.SHARED/'controller.lua'
    assert set(N.Base.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    guard=N.Base.check(N.Base.ROM);assert not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_proof=dict(path=SOURCE.relative_to(C.ROOT).as_posix(),SHA256=source_sha),
        private_proof_SHA256=C.H(PRIVATE.read_bytes()),no_backups=True,no_releases=True,
        captures=0,pre_patch_guard=guard,installer_SHA256=C.H(Path(__file__).read_bytes()),
        scope='Original Rescue Rangers music for Chip and Dale. Actual Downloads original-driver state/APU and controller/result bytes must match the private opening checks. All14 cue/pause/owner behavior and legacy/IRQ checks are source-scoped in the qualified proof; no complete campaign claim.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        N.Base.ROM.write_bytes(image);target.write_bytes(image)
        assert N.Base.ROM.read_bytes()==target.read_bytes()==image
        q['post_patch_guard']=N.Base.check(N.Base.ROM)
        assert not q['post_patch_guard']['matching_patch_files']
        q['installed']=True
        with patch.object(N,'C',C),patch.object(N,'OUT',OUT),patch.object(sys,'argv',[N.__file__,'--mode','downloads']):
            N.main()
        actual=json.loads(OUT.read_bytes());q['actual_native']=actual
        assert actual['passed'] and actual['mode']=='downloads'
        assert [r['name']for r in actual['cases']]==[r['name']for r in private['cases']]
        for a,b in zip(actual['cases'],private['cases']):
            assert a['result']['receipt_SHA256']==b['result']['receipt_SHA256'],('Actual Chip receipt',a['name'])
            assert a['result']['script_SHA256']==b['result']['script_SHA256'],('Actual Chip controller',a['name'])
            assert a['original_source']==b['original_source']
        q['final_patch_guard']=N.Base.check(N.Base.ROM)
        assert not q['final_patch_guard']['matching_patch_files']
        assert N.Base.ROM.read_bytes()==target.read_bytes()==image
        q['passed']=True
    except BaseException as error:
        q['failure']=repr(error)
        if OUT.exists():q.setdefault('actual_native',json.loads(OUT.read_bytes()))
        N.Base.ROM.write_bytes(raw);target.write_bytes(raw);q['installed']=False
        assert N.Base.check(N.Base.ROM)==guard
        raise
    finally:
        save()
        print('CHIP_DELIVERY '+json.dumps(dict(passed=q['passed'],installed=q['installed'],
            SHA256=C.H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source-sha',required=True)
    install(ap.parse_args().source_sha)
