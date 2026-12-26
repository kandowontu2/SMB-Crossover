"""Verify a single CHR packet update against the installed visible loader."""
from datetime import datetime,timezone
from pathlib import Path
import json
import capture_budget as budget
from qualify_bgm_quick_1226 import quick,check as verify,QA,PIN,SHA
from qualify_bgm_visible_1226 import H,ROM,SCRIPT,TARGET,guard,observe

ROOT=Path(__file__).resolve().parents[2]
AT=1048592+493*1024+512
JOURNAL=QA/'bgm-quick-records-1226.json'

def compose(raw):
    assert H(raw)==PIN
    data,_=quick.candidate(raw)
    assert H(data)==SHA
    return data

def inverse(image):
    assert H(image)==SHA
    record=json.loads(JOURNAL.read_bytes())
    before=bytes.fromhex(record['before'])
    raw=image[:AT]+before+image[AT+510:]
    assert len(before)==510 and H(raw)==PIN and compose(raw)==image
    return raw

def proof(raw,image):
    JOURNAL.write_text(json.dumps(dict(parent=PIN,candidate=SHA,offset=AT,before=raw[AT:AT+510].hex()),indent=2)+'\n')
    assert inverse(image)==raw
    def read(name):
        v=json.loads((QA/('bgm-quick-'+name+'-1226.json')).read_bytes())
        assert v['parent']==PIN and v.get('private',v.get('candidate'))==SHA
        return v
    assert read('boundaries')['CPU_boundary_samples']==11152
    lives=read('lives')['rows']
    assert len(lives)==9
    for pair in lives.values():
        a,b=pair['baseline'],pair['private']
        assert a['images']==b['images'] and a['exit']==b['exit'] and b['display'] and b['mismatches']==0
        assert b['entry']<=a['entry']
    return read('menu')['runs']

def main():
    raw=ROM.read_bytes()
    image,z=quick.candidate(raw)
    expected=proof(raw,image)
    idle=SCRIPT.read_bytes()
    assert TARGET.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    report=dict(parent=PIN,candidate=SHA,passed=False,path=str(ROM),before=guard.check(ROM),
        manual_tester_upload=True,backup_files=0,releases=0)
    path=QA/'bgm-quick-delivery-1226.json'
    def save():
        path.write_text(json.dumps(report,indent=2)+'\n')
    changed=False
    try:
        with budget.capture_lease():
            observe.Capture.T.B.Native.require_free_workspace(ROOT,ROM,allow_interactive=True)
            assert ROM.read_bytes()==TARGET.read_bytes()==raw and SCRIPT.read_bytes()==idle
            changed=True
            ROM.write_bytes(image)
            TARGET.write_bytes(image)
            report['after']=guard.check(ROM)
        report['installed_runs']=verify(ROM,image,z)
        assert report['installed_runs']==expected
        assert image==ROM.read_bytes()==TARGET.read_bytes() and SCRIPT.read_bytes()==idle
        report.update(passed=True,final_guard=guard.check(ROM),installed_SHA256=H(ROM.read_bytes()))
        save()
    except BaseException as ex:
        if changed:
            ROM.write_bytes(raw)
            TARGET.write_bytes(raw)
        report.update(failure=repr(ex),parent_restored=ROM.read_bytes()==TARGET.read_bytes()==raw)
        save()
        raise
    note=QA/'continuation-current.json'
    data=json.loads(note.read_bytes())
    data['CURRENT_NIGHTLY'].update(sha256=SHA,parent_sha256=PIN,receipt_path=str(path.as_posix()),
        composer='tools/audit/install_bgm_quick_1226.py',public_tester_matches=False,
        verification='Exact Downloads boot and 16 BGM cold starts. Additional lives entry delays accepted pending optimization.')
    data['BGM_1226']=dict(handoff='docs/qa/bgm-visible-1226.md',remaining_percent_floor=10,goal_complete=False)
    note.write_text(json.dumps(data,indent=2)+'\n')
    note=QA/'shared-nightly-current.json'
    data=json.loads(note.read_bytes())
    data['local_delivery_pending_user_upload']=dict(installed_SHA256=SHA,bytes=len(image),path=str(ROM),
        UTC=datetime.now(timezone.utc).isoformat(),reason='User deferred Drive update and will handle it manually.')
    note.write_text(json.dumps(data,indent=2)+'\n')
    print('Verified Downloads',SHA)

if __name__=='__main__':
    main()
