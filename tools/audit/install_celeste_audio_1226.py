"""Deliver the qualified Celeste packet directly to the existing nightly."""
from pathlib import Path
from datetime import datetime,timezone
import json
import component_celeste_trill_1226 as C
import verify_celeste_audio_1226 as V
import nightly_patch_guard_v1 as Guard
import capture_budget as Budget

ROOT=Path(__file__).resolve().parents[2]
QA=ROOT/'docs/qa'
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
SHA='e27b1ed23e2a059a0908c4555956f0c675deb3a89d1094d5154c8065c9718f65'

def inverse(image):
    q=json.loads((QA/'celeste-chase-packet-1226.json').read_bytes())
    assert C.H(image)==q['candidate']==SHA
    data=bytearray(image)
    for r in q['records']:
        a=r['offset'];before=bytes.fromhex(r['before'])
        assert C.H(data[a:a+len(before)])==r['after_SHA256']
        data[a:a+len(before)]=before
    assert C.H(data)==C.PIN
    return bytes(data)

def main():
    raw=ROM.read_bytes();image,z=C.build(raw)
    assert C.H(image)==SHA and inverse(image)==raw
    packet=json.loads((QA/'celeste-chase-packet-1226.json').read_bytes())
    native=json.loads((QA/'celeste-trill-all-cues-1226.json').read_bytes())
    cpu=json.loads((QA/'celeste-trill-cpu-1226.json').read_bytes())
    assert packet['passed']and packet['candidate']==SHA
    assert native['complete']and native['candidate']==SHA and len(native['rows'])==14
    assert native['rows'][3]['observed_song_IDs']==[27]
    assert cpu['passed']and len(cpu['rows'])==14 and len(cpu['native_SFX'])==12
    assert cpu['candidate']==C.H(C.build(raw,chase=False)[0])
    B=V.Probe.Old.B.B.C.T.B
    Lives=V.Probe.Old.B.B.C
    script=B.SHARED/'controller.lua';target=B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    receipt=dict(parent=C.PIN,candidate=SHA,passed=False,before=Guard.check(ROM),
        backup_files=0,releases=0,tester_upload_deferred_to_user=True,physical_audio_retest_pending=True)
    assert receipt['before']['passed']
    path=QA/'celeste-audio-delivery-1226.json';changed=False
    try:
        with Budget.capture_lease():
            B.Native.require_free_workspace(ROOT,ROM,allow_interactive=True)
            assert ROM.read_bytes()==target.read_bytes()==raw
            changed=True;ROM.write_bytes(image);target.write_bytes(image)
            receipt['after']=Guard.check(ROM)
            assert receipt['after']['passed']
        receipt['installed_cues']=V.verify(image,'celeste-audio-installed-cues-1226.json',installed=True,cues=(0,3))
        roster=Lives.T.Q.R.PREV.roster(image)
        script.write_text(Lives.controller(image,roster['CELESTE MARIO'],transition=True,settled=True),encoding='utf-8')
        try:r=B.Native.run(script,ROM,V.Probe.OUT/'capture',SHA,180)
        finally:script.write_bytes(idle)
        assert r['passed']and len(r['images'])==2,r['receipt'].get('reason')
        m=r['receipt']['qm'];contract=Lives.stage_display_contract('CELESTE MARIO',roster['CELESTE MARIO'],m['menu_name_tiles'],m['stage_top_name_row'],m['stage_hud_values'])
        assert contract['passed']
        old=json.loads((QA/'bgm-lives-installed-1226.json').read_bytes())['rows']['CELESTE MARIO']
        images=[i['SHA256']for i in r['images']]
        assert images[0]==old['images'][0],('Lives portrait changed',images,old['images'])
        receipt['installed_gameplay']=dict(script=r['script_SHA256'],emulator=r['emulator_SHA256'],
            images=images,previous_images=old['images'],entry=m['confirm_to_lives_frames'],exit=m['lives_to_stage_frames'],display=contract)
        assert ROM.read_bytes()==target.read_bytes()==image and script.read_bytes()==idle
        receipt.update(passed=True,final_guard=Guard.check(ROM),installed_SHA256=SHA)
        path.write_text(json.dumps(receipt,indent=2)+'\n')
    except BaseException as e:
        if changed:ROM.write_bytes(raw);target.write_bytes(raw)
        script.write_bytes(idle)
        receipt.update(failure=repr(e),parent_restored=ROM.read_bytes()==target.read_bytes()==raw)
        path.write_text(json.dumps(receipt,indent=2)+'\n')
        raise
    note=QA/'continuation-current.json';data=json.loads(note.read_bytes())
    data['CURRENT_NIGHTLY'].update(sha256=SHA,parent_sha256=C.PIN,receipt_path=path.relative_to(ROOT).as_posix(),
        composer='tools/audit/install_celeste_audio_1226.py',public_tester_matches=False,
        verification='Fourteen private Celeste BGM cues, exact decoded banks, two installed cues, lives and stage. Hardware audio retest pending.')
    data['CELESTE_AUDIO_1226']=dict(handoff='docs/qa/celeste-hardware-audio-1226.md',usage_floor_cancelled_by_user=True,
        physical_report='NES/N8 Pro trill persists in every tested Celeste song on 380ABE94. New status-independent pulse transport requires hardware retest.')
    data={'CURRENT_SESSION':dict(handoff='docs/qa/celeste-hardware-audio-1226.md',usage_floor='Cancelled explicitly by user',
        next='Physical NES/N8 Pro listening retest of updated Celeste audio. Source phase transport fixed; channel-status hypothesis remains unconfirmed on hardware.'),**data}
    note.write_text(json.dumps(data,indent=2)+'\n')
    note=QA/'shared-nightly-current.json';data=json.loads(note.read_bytes())
    data['local_delivery_pending_user_upload']=dict(installed_SHA256=SHA,bytes=len(image),path=str(ROM),
        UTC=datetime.now(timezone.utc).isoformat(),reason='User deferred Drive upload and will update the tester file manually.')
    note.write_text(json.dumps(data,indent=2)+'\n')
    print('DELIVERED',SHA,receipt['installed_gameplay']['entry'],flush=True)

if __name__=='__main__':main()
