"""Replace only the verified wall-art nightly; no backup or release asset."""
from pathlib import Path
import json
import component_madeline_wall_facing_1226 as W
import qualify_deferred_music_native_1226 as Native
import nightly_patch_guard_v1 as Guard

def install():
    B=Native.Lives.T.B;old=B.ROM.read_bytes()
    assert W.H(old)==W.PARENT
    image,source=W.qualify_renderer(old)
    assert W.H(image)==W.FIXED and W.source_parent(image)==old
    qa=Path('docs/qa');proof=json.loads((qa/'madeline-wall-native-1226.json').read_bytes())
    assert proof['passed'] and proof['candidate_SHA256']==W.FIXED
    source['records']=[dict(offset=r['offset'],before=r['before'].hex(),after=r['after'].hex(),role=r['role'])for r in W.plan(old)[0]]
    (qa/'madeline-wall-facing-1226.json').write_text(json.dumps(source,separators=(',',':'))+'\n')
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert target.read_bytes()==old and script.read_bytes().startswith(b'-- Shared Mesen queue idle.')
    report=dict(passed=False,parent_SHA256=W.PARENT,candidate_SHA256=W.FIXED,
        before_patch_guard=Guard.check(B.ROM),source_receipt_SHA256=W.H((qa/'madeline-wall-facing-1226.json').read_bytes()),
        private_native_receipt_SHA256=W.H((qa/'madeline-wall-native-1226.json').read_bytes()),
        ROM_backups_created=False,release_assets_created=False,on_demand_boot_included=False,
        tester_upload='User deferred manual update; Drive plugin unavailable',
        scope='64CHR bytes only; both renderer faces and two native menu/lives/stage controls. No new controller wall traversal or hardware-audio claim.')
    try:
        B.ROM.write_bytes(image);target.write_bytes(image)
        assert B.ROM.read_bytes()==target.read_bytes()==image
        report['after_patch_guard']=Guard.check(B.ROM)
        installed=Native.verify_game(image,names=('MADELINE','CELESTE MARIO'),downloads=True,
            receipt_name='madeline-wall-installed-native-1226.json',roster_source=old)
        assert installed['passed']
        report['installed_native_receipt_SHA256']=W.H((qa/'madeline-wall-installed-native-1226.json').read_bytes())
        report['final_patch_guard']=Guard.check(B.ROM)
        assert target.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes().startswith(b'-- Shared Mesen queue idle.')
        report['passed']=True
    except BaseException as error:
        B.ROM.write_bytes(old);target.write_bytes(old)
        report.update(rolled_back=True,error=str(error));raise
    finally:
        (qa/'madeline-wall-delivery-1226.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('WALL_NIGHTLY_DELIVERED',W.FIXED,flush=True)
    return report

if __name__=='__main__':install()
