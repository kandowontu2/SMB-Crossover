"""Verify the restored palette entry against the installed split-reset ROM."""
import json
import sys
from pathlib import Path
import check_card_palette_entry_1215 as palette
import check_lives_reset_comparison_1215 as compare
import install_verified_nightly_v1 as installer
import study_card_entry_1215 as trial

OUT=installer.ROOT/'build/global-lag-1214'
PROOF='card-entry-qualification-1215.json'
PARENT='45b6e440c7994d07471f546851ce4818fefcea2efeb2deb8ba475404fa951ad5'
CHILD='e36fdb22edb9fa7f343ddb0187ba51157aaf825f1b4aeaca55007511c4e46048'


def source(raw,image):
    assert installer.H(raw)==PARENT and installer.H(image)==CHILD
    assert trial.inverse(image)==raw
    at=16+8192*3+0x12c7
    assert image.startswith(bytes.fromhex(
        'ad470748ad5b0748a900ae0260d0038d5b07a9028d470720acb4688d5b07688d47074c61b6'),at)
    assert image.startswith(bytes.fromhex('c7b2c1b2'),trial.f.TABLE)
    for owner in range(256):
        for task,end in ((1,0xb2db),(2,0xb688)):
            a,_=trial.f.test(raw,task,end,owner)
            b,_=trial.f.test(image,task,end,owner)
            # Task 2 pushes the relocated private JSR return two bytes earlier.
            if task==2:
                assert a[5][:2]==[(0x1dd,0xb2),(0x1dc,0xc5)]
                assert b[5][:2]==[(0x1dd,0xb2),(0x1dc,0xc3)]
                a[5][1]=b[5][1]
            assert a==b,(owner,task,a[:5],b[:5])
    print('512 setup and map comparisons passed',flush=True)


def qualify():
    raw=installer.T.B.ROM.read_bytes()
    image=trial.compose(raw)
    source(raw,image)
    if '--source-only' in sys.argv:
        return
    rows=json.loads((OUT/'dispatch.json').read_bytes())['lives_native_foot']
    roster=installer.T.Q.R.PREV.roster(image)
    controls={}
    frames={}
    for name,entry in rows[CHILD].items():
        a,b=compare.read(rows[PARENT][name],PARENT),compare.read(entry,CHILD)
        assert a['images']==b['images'],name
        assert all(x<=y for x,y in zip(b['frames'],a['frames'],strict=True)),(name,a,b)
        frames[name]=b['frames']
        if name in ('MARIO','ROGUE DAWN','SAMUS ARAN','PROTO MAN','BURNS','SMB3 MARIO'):
            r=entry['receipt']
            q=r['qm']
            controls[name]=dict(candidate=dict(native_execution=r['native_execution'],
                canonical_menu_lives_HUD_and_bottom199_passed=True,stage_Main_costs=q['stage_Main_costs'],
                confirm_to_lives_frames=q['confirm_to_lives_frames'],lives_to_stage_frames=q['lives_to_stage_frames']))
    print(len(frames),'matching starts',list(map(sum,zip(*frames.values()))),flush=True)
    if '--progress' in sys.argv:
        return
    assert len(frames)==len(roster)==101 and set(frames)==set(roster) and len(controls)==6
    evidence=palette.verify()
    paths=[Path(m.__file__) for m in (installer,installer.Lives,trial,trial.f,compare,palette,palette.browse)]
    paths.append(Path(__file__))
    proof=dict(qualified=True,installed=False,parent_SHA256=PARENT,image_SHA256=CHILD,
        sources=[dict(path=p.resolve().relative_to(installer.ROOT).as_posix(),SHA256=installer.H(p.read_bytes())) for p in paths],
        private_native_controls=controls,missed_frames=frames,paired_browser_and_rogue=evidence,
        scope='101 matched menu/card pairs and canonical names through four stage updates. 72 music browser OAM and palette comparisons. No claim of lag-free gameplay.')
    (OUT/PROOF).write_text(json.dumps(proof,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        installer.install(installer.ROOT/'docs/qa'/PROOF,trial,OUT,'card-entry-delivery-1215.json')
    else:
        qualify()
