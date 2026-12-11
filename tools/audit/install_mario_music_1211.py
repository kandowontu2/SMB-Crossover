"""Install native SMB music admissions, verify actual Downloads replay bytes."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import compose_mario_music_current_1211 as C
import run_mario_music_native_1211 as N

ROOT=C.ROOT
SOURCE=ROOT/'docs/qa/mario-music-qualified-1211.json'
PRIVATE=ROOT/'docs/qa/mario-music-private-native-1211.json'
OUT=ROOT/'build/mario-music-delivery-1211/receipt.json'


def install(source_sha):
    assert C.H(SOURCE.read_bytes())==source_sha
    proof=json.loads(SOURCE.read_bytes())
    assert proof['passed'] and proof['source_qualified'] and proof['qualification_complete']
    assert proof['candidate_SHA256']==C.CANDIDATE
    for name,digest in proof['bindings'].items():
        p=Path(name);p=p if p.is_absolute()else ROOT/p
        assert C.H(p.read_bytes())==digest,('Changed music proof input',name)
    assert C.H(PRIVATE.read_bytes())=='3427d381076e601d164dfcc4c32db095e499da3d437685878af8e2fab833662e'
    private=json.loads(PRIVATE.read_bytes());assert private['passed']
    raw=C.Mini.ROM.read_bytes();assert C.H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=N.Q.Base.SHARED/'candidate.nes',N.Q.Base.SHARED/'controller.lua'
    assert set(N.Q.Base.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    guard=N.Q.Base.check(C.Mini.ROM);assert not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_proof=dict(path=SOURCE.relative_to(ROOT).as_posix(),SHA256=source_sha),
        private_proof_SHA256=C.H(PRIVATE.read_bytes()),pre_patch_guard=guard,
        no_backups=True,no_releases=True,captures=0,installer_SHA256=C.H(Path(__file__).read_bytes()),
        scope='Native SMB soundtrack for Mini Mario and SMB1 Bowser; SMB3 Bowser and Rogue controls, existing Chip music retained. Four actual Downloads controller/result hashes must equal private. Source proof covers all12cue/SFX semantics and current-context/IRQ controls, not complete campaign/full-tune waveforms.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        C.Mini.ROM.write_bytes(image);target.write_bytes(image)
        assert C.Mini.ROM.read_bytes()==target.read_bytes()==image
        q['post_patch_guard']=N.Q.Base.check(C.Mini.ROM)
        assert not q['post_patch_guard']['matching_patch_files']
        q['installed']=True
        with patch.object(N,'OUT',OUT):N.run('downloads',list(N.NAMES))
        actual=json.loads(OUT.read_bytes());q['actual_native']=actual
        assert actual['passed'] and actual['mode']=='downloads'
        assert [r['name']for r in actual['cases']]==[r['name']for r in private['cases']]
        for a,b in zip(actual['cases'],private['cases']):
            assert a['result']['receipt_SHA256']==b['result']['receipt_SHA256'],('Actual music receipt',a['name'])
            assert a['result']['script_SHA256']==b['result']['script_SHA256'],('Actual music controller',a['name'])
            assert a['validation']==b['validation']
        q['final_patch_guard']=N.Q.Base.check(C.Mini.ROM)
        assert not q['final_patch_guard']['matching_patch_files']
        assert C.Mini.ROM.read_bytes()==target.read_bytes()==image
        q['passed']=True
    except BaseException as error:
        q['failure']=repr(error)
        if OUT.exists():q.setdefault('actual_native',json.loads(OUT.read_bytes()))
        C.Mini.ROM.write_bytes(raw);target.write_bytes(raw);q['installed']=False
        assert N.Q.Base.check(C.Mini.ROM)==guard
        raise
    finally:
        save()
        print('MARIO_MUSIC_DELIVERY '+json.dumps(dict(passed=q['passed'],installed=q['installed'],
            SHA256=C.H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source-sha',required=True)
    install(ap.parse_args().source_sha)
