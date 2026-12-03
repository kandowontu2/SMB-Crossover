"""Bind scoped WWF scan private and Downloads runs to exact current proof."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import compose_shared_wwf_scan_current_1203 as C
import qualify_wwf_proxy_native_1203 as Parse
import qualify_ff_window_native_1203 as Baseline

ROOT=Parse.ROOT
NAMES=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT',
 'MARIO','MINI MARIO','BASS','SONIC','FF FIGHTER','PRINCE PERSIA')
OCCUPIED=NAMES[:9]
BASELINE=ROOT/'docs/qa/shared-wwf-scan-parent-baselines-1203.ndjson'
PARENT_QA=ROOT/'docs/qa/shared-ff-window-current-native-1203.json'
ADAPTER='tools/audit/run_wwf_scan_native_1203.py'
COMPONENT='tools/audit/compose_shared_wwf_scan_current_1203.py'
H=lambda b:sha256(b).hexdigest()
merge=Baseline.merge


def qualify(proof_path,private_path,downloads_path=None):
 proof=json.loads(proof_path.read_text())
 assert proof['passed']and proof['source_CPU_only']and not proof['Mesen']
 assert proof['parent_SHA256']==C.PARENT and proof['candidate_SHA256']==C.CANDIDATE
 parent=json.loads(PARENT_QA.read_text())
 assert parent['passed']and parent['actual_Downloads_verified']and parent['candidate_SHA256']==C.PARENT
 bindings={};merge(bindings,parent['bindings']);merge(bindings,proof['bindings'])
 with ExitStack()as scopes:
  for module,values in((Baseline,dict(C=C,NAMES=NAMES,BASELINE=BASELINE,ADAPTER=ADAPTER,COMPONENT=COMPONENT)),
   (Parse,dict(NAMES=NAMES,OCCUPIED=OCCUPIED,ADAPTER=ADAPTER,COMPONENT=COMPONENT))):
   for name,value in values.items():scopes.enter_context(patch.object(module,name,value))
  before=Baseline.baseline(bindings)
  private,pins,errors=Parse.read(private_path,proof,proof_path)
  assert not errors;merge(bindings,pins)
  checks=[dict(name=n,passed=True,receipt_SHA256=r['receipt_SHA256'],script_SHA256=r['script_SHA256'])for n,r in private.items()]
  if downloads_path:
   actual,pins,errors=Parse.read(downloads_path,proof,proof_path,True)
   assert not errors;merge(bindings,pins)
   for name,row in actual.items():
    assert(row['receipt_SHA256'],row['script_SHA256'])==(private[name]['receipt_SHA256'],private[name]['script_SHA256']),name
    checks.append(dict(name='Downloads/'+name,passed=True,receipt_SHA256=row['receipt_SHA256']))
 costs=[]
 for name in NAMES:
  a=before[name]['receipt'];b=private['openings/'+name]['receipt']
  costs.append(dict(character=name,lag_NMI=[a['native_lag_NMI'],b['native_lag_NMI']],
   cycles_saved_per_update={phase:a['inclusive_Main_costs'][phase]['cycles']/a['inclusive_Main_costs'][phase]['calls']-
    b['inclusive_Main_costs'][phase]['cycles']/b['inclusive_Main_costs'][phase]['calls']for phase in('idle','right')}))
 for path in(proof_path,private_path,BASELINE,PARENT_QA,Path(__file__),Path(Baseline.__file__),*((downloads_path,)if downloads_path else())):
  p=path.resolve();merge(bindings,{p.relative_to(ROOT).as_posix():H(p.read_bytes())})
 return dict(passed=True,Mesen=True,source_CPU_only=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
  private_qualification_complete=True,actual_Downloads_verified=bool(downloads_path),
  downloads_verification_pending=not bool(downloads_path),source_receipt_SHA256=H(proof_path.read_bytes()),
  source_proof=proof_path.resolve().relative_to(ROOT).as_posix(),bindings=bindings,checks=checks,
  opening_cost_comparisons=costs,captures=0,videos=0,extra_ROM_files=0,backups=0,releases=0,
  scope='Twelve Easy1-1 natural opening identities plus naturalGoomba for sixwrestlers and Mario/Mini/Bass. All42 private+actual groups required for final. No full-stage/all-roster/all-powerup/lag-free claim.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--proof',type=Path,required=True);ap.add_argument('--journal',type=Path,required=True)
 ap.add_argument('--downloads-journal',type=Path);ap.add_argument('--out',type=Path,required=True)
 a=ap.parse_args();data=qualify(a.proof,a.journal,a.downloads_journal)
 a.out.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,SHA256=H(a.out.read_bytes()),checks=len(data['checks']),
  Downloads=data['actual_Downloads_verified'],costs=data['opening_cost_comparisons'])),flush=True)
