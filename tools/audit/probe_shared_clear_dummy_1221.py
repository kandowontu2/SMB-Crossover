"""Root current-clear native dummy-bus gate; three controls, no PNG files."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import study_shared_lives_clear_pairs_1221 as Component
import probe_lives_shared_controls_1221 as Controls

ROOT=Path(__file__).resolve().parents[2]
ORIGINAL=Controls.Extended.controller


def controller(*args,**kwargs):
    text=ORIGINAL(*args,**kwargs);marker='local hardwareNmiStart=nil'
    assert text.count(marker)==1
    hook='''
local clearActive=false
qm.clear_dummy={calls=0,returns=0,reads={}}
local function clearBank(a)
 local p=emu.convertAddress(a)
 return p and p.memType==emu.memType.nesPrgRom and p.address//8192==10
end
emu.addMemoryCallback(guarded(function(a)
 if clearBank(a)and lifeArmed then
  assert(not clearActive,'No recursive clear');clearActive=true
  qm.clear_dummy.calls=qm.clear_dummy.calls+1
 end
end),emu.callbackType.exec,0xa240)
emu.addMemoryCallback(guarded(function(a)
 if clearActive and clearBank(a)then clearActive=false;qm.clear_dummy.returns=qm.clear_dummy.returns+1 end
end),emu.callbackType.exec,0xa263)
emu.addMemoryCallback(guarded(function(a)
 if clearActive and ((a>=0x5f07 and a<=0x5f50)or(a>=0x6771 and a<=0x67d3))then
  local key=string.format('%04x',a);qm.clear_dummy.reads[key]=(qm.clear_dummy.reads[key]or 0)+1
 end
end),emu.callbackType.read,0x5f07,0x67d3)
'''
    return text.replace(marker,hook+'\n'+marker,1)


def run(out):
    path=out/'receipt.json';previous=json.loads(path.read_bytes())if path.exists()else None
    baseline=ROOT/'docs/qa/clear-current-installed-1221.json'
    blob=(ROOT/'build/clear-current-installed-1221/receipt.json').read_bytes()
    baseline.write_bytes(blob)
    with patch.object(Controls,'NAMES',('MEGA MAN','SAMUS ARAN','LINK')),\
        patch.object(Controls.Extended,'controller',controller):
        q=Controls.run(out,Component,baseline)
    expected={f'{at:04x}'for lo,hi in((0x5f07,0x5f51),(0x6771,0x67d4))for at in range(lo,hi)}
    assert len(expected)==173
    checks={}
    for name,row in q['controls'].items():
        p=row['qm']['clear_dummy'];reads=p['reads']
        checks[name]=dict(passed=p['calls']==p['returns']==1 and set(reads)==expected and all(v==1 for v in reads.values()),
            calls=p['calls'],returns=p['returns'],actual_read_count=sum(reads.values()),unique_read_addresses=len(reads))
    q.update(private_only=True,installable=False,dummy_read_checks=checks,
        producer_SHA256=Component.H(Path(__file__).read_bytes()),composer_SHA256=Component.H(Path(Component.__file__).read_bytes()),
        scope='Actual Mesen indexed-store dummy reads from the new biased addresses. Exact menu/card/name/interval controls continue into24 stage frames and16 Main completions. No all-roster/zero-lag claim.')
    if previous:q['superseded_observer']=dict(producer_SHA256=previous.get('producer_SHA256'),checks=previous.get('dummy_read_checks'),reason='The old0770 mode filter did not observe a call. Use the actual controller Start admission; zero observed calls never qualified the bus gate.')
    q['passed']=q['passed']and all(c['passed']for c in checks.values())
    blob=(json.dumps(q,indent=2)+'\n').encode();(out/'receipt.json').write_bytes(blob)
    (ROOT/'docs/qa/shared-clear-dummy-native-1221.json').write_bytes(blob)
    assert q['passed'],checks
    print('SHARED_CLEAR_NATIVE_BUS',checks,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
