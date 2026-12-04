"""Install the scoped Ground1 music update and replay actual Downloads.

Direct replacement, no backup. Keep the tested parent in process memory for
rollback if actual-path verification fails. No releases or patch publishing.
"""
from pathlib import Path
import argparse
import json
from unittest.mock import patch

import run_parodius_music_pause_native_1204 as Pause
import run_parodius_music_v5_native_1204 as V5

B=Pause.Base
OUT=B.SHARED/'parodius-delivery.json'
PINS={
 'docs/qa/parodius-music-v4-source-smoke-1204.json':'154ff8586e48bcea71d749cb18d052edd5b55fb99bd2441b274e8763a0fc0943',
 'docs/qa/parodius-music-host-lifecycle-source-1204.json':'48ab790bf0c7a568fe21e9476f6c852c5baa879242373a79a7c6393966c01c69',
 'docs/qa/parodius-owner-tag-source-1204.json':'4194013c624148814ead4974ca89dc88d018396d952929446dea279d11a30af2',
 'docs/qa/parodius-ram0-publishers-source-1204.json':'55fd20d23ff1a4dc98b4a42ed7f8e3575fc16dddb0b98ad91421446de7ffa083',
 'docs/qa/parodius-music-native-openings-1204.json':'b374c9dabb20eab0bf0d785c5b033c909ac37c1b299371296b27136da1ab245c',
 'docs/qa/parodius-music-native-pause-1204.json':'2e70d5865af709984c5b49128e0905344eeef8a579164eb6c6351e0e3b178a40',
 'docs/qa/parodius-music-native-controls-1204.json':'a3813e3503f1f141c04a07158d7ca745a4781f92d5ca3f86ae29c4eecd7819d5',
 'docs/qa/parodius-music-v5-native-extended-1204.json':'eaa92ea8933d38bef8fb42b4c84b56cd689d4bf89fa5b1e240423e85eac8faf2',
 'docs/qa/parodius-viper-v5-native-1204.json':'61d956e6e435a246df2334824c4a5c6c8a2cd1cde5710c2ef04248b01af9b101',
}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mapped-replay',type=Path,required=True)
    ap.add_argument('--mapped-replay-sha',required=True)
    ap.add_argument('--host-lifecycle-sha',required=True)
    ap.add_argument('--native-private-sha',required=True)
    args=ap.parse_args()
    replay=args.mapped_replay.resolve()
    assert replay.is_relative_to((B.ROOT/'docs/qa').resolve())
    pins=dict(PINS,**{replay.relative_to(B.ROOT).as_posix():args.mapped_replay_sha})
    host_path='docs/qa/parodius-music-v5-host-lifecycle-1204.json'
    private_path='docs/qa/parodius-music-v5-native-private-1204.json'
    pins[host_path]=args.host_lifecycle_sha
    pins[private_path]=args.native_private_sha
    packets={}
    for name,digest in pins.items():
        p=B.ROOT/name;assert B.H(p.read_bytes())==digest,name
        q=json.loads(p.read_bytes());assert q['passed'],name;packets[name]=q
        # Runtime recipes and the fresh lifecycle source remain immutable.
        for path,sha in q.get('source_SHA256',{}).items()if isinstance(q.get('source_SHA256'),dict)else []:
            assert B.H((B.ROOT/path).read_bytes())==sha,path
    full=packets[replay.relative_to(B.ROOT).as_posix()]
    assert full['candidate_SHA256']==B.PIN and full['parent_SHA256']==B.C.PARENT
    assert set(full['stages'])=={'PENTAROU','OCTOPUS','TWINBEE'}
    assert packets[host_path]['candidate_SHA256']==packets[private_path]['candidate_SHA256']==B.PIN
    raw=B.C.ROM.read_bytes();assert B.H(raw)==B.C.PARENT
    image=B.C.compose(raw);assert B.H(image)==B.PIN and B.C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    guard=B.check(B.C.ROM);assert not guard['matching_patch_files']
    before_script=script.read_bytes()
    expected=packets[private_path]['cases']
    rows=B.Opening.G.Current.Cadence.Previous.roster(raw)
    report=dict(passed=False,installed=False,scope='Three original Parodius Ground1 themes; natural cold/menu/Start and actual Start pause/resume replay on Downloads. Existing other area/event music retained. Not all-stage/all-powerup/lag-free qualification.',
        parent_SHA256=B.H(raw),candidate_SHA256=B.PIN,proofs=pins,cases=[],
        source_SHA256={Path(m.__file__).relative_to(B.ROOT).as_posix():B.H(Path(m.__file__).read_bytes())for m in(B,Pause)},
        installer_SHA256=B.H(Path(__file__).read_bytes()),pre_patch_guard=guard,
        no_backups=True,no_releases=True,captures=0)
    def save():OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    save()
    try:
        B.C.ROM.write_bytes(image);target.write_bytes(image)
        assert B.C.ROM.read_bytes()==target.read_bytes()==image
        after=B.check(B.C.ROM);assert not after['matching_patch_files']
        report['post_patch_guard']=after;report['installed']=True;save()
        for prior in expected:
            name=prior['name'];script.write_text(Pause.controller(raw,rows[name],image),encoding='utf-8')
            result=B.Native.run(script,B.C.ROM,B.SHARED/'capture',B.PIN,100,long_no_capture=True)
            report['cases'].append(dict(name=name,result=result));save()
            assert result['passed']and not result['images']and not result['outputs_written']
            assert result['script_SHA256']==prior['result']['script_SHA256'],('Actual Downloads controller',name)
            assert result['receipt_SHA256']==prior['result']['receipt_SHA256'],('Actual Downloads result',name)
            print('PARODIUS_DOWNLOADS '+json.dumps(dict(name=name,passed=True,
                receipt_SHA256=result['receipt_SHA256'])),flush=True)
        assert B.C.ROM.read_bytes()==target.read_bytes()==image
        report['final_patch_guard']=B.check(B.C.ROM)
        assert not report['final_patch_guard']['matching_patch_files']
        report['passed']=True
    except BaseException as e:
        report['failure']=repr(e)
        B.C.ROM.write_bytes(raw);target.write_bytes(raw);report['installed']=False
        assert B.check(B.C.ROM)==guard
        raise
    finally:
        script.write_bytes(before_script);save()
        assert set(B.SHARED.iterdir())=={target,script,OUT}
        print('PARODIUS_DELIVERY_RECEIPT '+json.dumps(dict(passed=report['passed'],
            installed=report['installed'],SHA256=B.H(OUT.read_bytes()))),flush=True)


if __name__=='__main__':
    with patch.object(B,'C',V5.C),patch.object(B,'PIN',V5.PIN):main()
