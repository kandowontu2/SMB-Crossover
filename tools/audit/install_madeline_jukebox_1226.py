"""Deliver only the qualified Madeline/jukebox candidate, with rollback."""
from pathlib import Path
import json
import compose_madeline_jukebox_1226 as C
import qualify_madeline_native_1226 as Native
import nightly_patch_guard_v1 as Guard


EXPECTED='76cea6c832738d62a6451f1a5fe139ce46b6806fe0ea0c327ce099e9dcae7bb5'


def install():
    B=Native.Lives.T.B
    old=B.ROM.read_bytes()
    assert C.H(old)==C.Art.PIN,'Installer requires the pinned previous nightly'
    image,meta,records=C.build(old,flag_address=0x7ffc,flag_mask=128,
        carrier_evidence='madeline-source-qualification-1226.json and native checks')
    assert C.H(image)==EXPECTED and C.inverse(image,records)==old
    root=Path(__file__).resolve().parents[2]
    evidence={}
    for filename in ('madeline-native-1226.json','madeline-bgm-native-1226.json',
                     'madeline-jukebox-combined-native-1226.json','madeline-route-source-1226.json'):
        value=json.loads((root/'docs/qa'/filename).read_bytes())
        assert value['passed'] and value['candidate_SHA256']==EXPECTED,filename
        evidence[filename]=C.H((root/'docs/qa'/filename).read_bytes())
    source=json.loads((root/'docs/qa/madeline-source-qualification-1226.json').read_bytes())
    music=json.loads((root/'docs/qa/madeline-music-source-1226.json').read_bytes())
    assert source['passed'] and music['passed']
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert target.read_bytes()==old and script.read_bytes().startswith(b'-- Shared Mesen queue idle.')
    before_guard=Guard.check(B.ROM)
    composition=C.receipt(meta,records)
    composition.update(native_qualified=True,source_only=False,qualified_for_delivery=True,
        evidence=evidence,installed=False,
        verified_scope='All102 compiled menu starts; native four-character menu/lives/stage entry controls; four Madeline songs plus two primary music controls; combined two-minute jukebox and no-blink checks. Physics preserved. No new full-stage/hardware-audio claim.')
    composition_path=root/'docs/qa/madeline-composition-1226.json'
    composition_path.write_text(json.dumps(composition,separators=(',',':'))+'\n')
    report=dict(candidate_SHA256=EXPECTED,parent_SHA256=C.H(old),passed=False,
        before_patch_guard=before_guard,release_assets_created=False,ROM_backups_created=False,
        tester_upload='Deferred by user',on_demand_boot_included=False,
        simultaneous_two_players_included=False,evidence=evidence)
    delivery_path=root/'docs/qa/madeline-jukebox-delivery-1226.json'
    try:
        # Directly replace the one user-requested filename. No backup file.
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        assert B.ROM.read_bytes()==target.read_bytes()==image
        report['after_patch_guard']=Guard.check(B.ROM)
        installed=Native.verify(('MADELINE','MARIO'),downloads=True,
            receipt_name='madeline-installed-native-1226.json')
        assert installed['passed']
        report['installed_native_receipt_SHA256']=C.H((root/'docs/qa/madeline-installed-native-1226.json').read_bytes())
        report['final_patch_guard']=Guard.check(B.ROM)
        assert B.ROM.read_bytes()==target.read_bytes()==image
        assert script.read_bytes().startswith(b'-- Shared Mesen queue idle.')
        composition['installed']=True
        composition_path.write_text(json.dumps(composition,separators=(',',':'))+'\n')
        report['passed']=True
    except BaseException as error:
        B.ROM.write_bytes(old)
        target.write_bytes(old)
        report['rolled_back']=True
        report['failure']=str(error)
        raise
    finally:
        delivery_path.write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('DELIVERED',EXPECTED,str(B.ROM),flush=True)
    return report


if __name__=='__main__':install()
