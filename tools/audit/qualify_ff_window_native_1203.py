"""Bind fresh DAAC baseline, private and real Downloads FF window results."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

import qualify_wwf_proxy_native_1203 as Parse
import compose_shared_ff_window_once_1203 as C

ROOT=Parse.ROOT
NAMES=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
 'MARIO','MINI MARIO','BASS','SONIC','HULK HOGAN')
OCCUPIED=NAMES[:6]
BASELINE=ROOT/'docs/qa/shared-ff-window-parent-baselines-1203.ndjson'
PARENT_QA=ROOT/'docs/qa/shared-wwf-proxy-current-native-1203.json'
ADAPTER='tools/audit/run_ff_window_native_1203.py'
COMPONENT='tools/audit/compose_shared_ff_window_once_1203.py'
H=lambda b:sha256(b).hexdigest()


def merge(bindings,incoming):
 for path,digest in incoming.items():
  assert path not in bindings or bindings[path]==digest,('Conflicting binding',path)
  assert H((ROOT/path).read_bytes())==digest,('Changed binding',path)
  bindings[path]=digest


def baseline(bindings):
 raw=BASELINE.read_bytes();assert raw.endswith(b'\n')
 rows=[json.loads(s)for s in raw.splitlines()]
 assert len(rows)==len(NAMES)+3
 adapter,begin=rows[:2]
 assert adapter['kind']=='adapter'and adapter['adapter']==Path(ADAPTER).name
 merge(bindings,{ADAPTER:adapter['adapter_SHA256'],COMPONENT:adapter['component_SHA256']})
 assert begin['kind']=='begin'and begin['baseline']and not begin['Downloads']
 assert begin['phase']=='openings'and tuple(begin['characters'])==NAMES
 assert begin['parent_SHA256']==begin['image_SHA256']==C.PARENT
 merge(bindings,begin['sources']);out={}
 for index,row in enumerate(rows[2:-1],1):
  assert row['kind']=='native_result'and row['phase']=='openings'and row['index']==index
  r=row['receipt'];name=r['character'];assert name in NAMES and name not in out
  assert row['passed']and r['passed']and not row['images']and not row['outputs_written']
  assert row['ROM_SHA256']==r['ROM_SHA256']==C.PARENT
  assert row['receipt_SHA256']==H(json.dumps(r,sort_keys=True).encode())
  assert Path(row['launch_path']).resolve()==Parse.DOWNLOADS.resolve()
  out[name]=row
 assert set(out)==set(NAMES)
 assert rows[-1]['kind']=='end'and rows[-1]['passed']and rows[-1]['native_results']==len(NAMES)
 return out


def qualify(proof_path,private_path,downloads_path=None):
 proof=json.loads(proof_path.read_text());assert proof['passed']and proof['source_CPU_only']and not proof['Mesen']
 assert proof['parent_SHA256']==C.PARENT and proof['candidate_SHA256']==C.CANDIDATE
 parent=json.loads(PARENT_QA.read_text());assert parent['actual_Downloads_verified']and parent['candidate_SHA256']==C.PARENT
 bindings={};merge(bindings,parent['bindings']);merge(bindings,proof['bindings'])
 # The reader/writer objects also bind non-Python allocation/source inputs.
 # Their exact hashes must agree with the inherited verified dependency set;
 # do not rely solely on the stage runner's imported-module inventory.
 for stage in('readers','writers'):
  pins=proof['stages'][stage]['result']['source_SHA256']
  assert all(bindings.get(path)==digest for path,digest in pins.items()),stage
  merge(bindings,pins)
 before=baseline(bindings)
 with patch.object(Parse,'NAMES',NAMES),patch.object(Parse,'OCCUPIED',OCCUPIED),\
  patch.object(Parse,'ADAPTER',ADAPTER),patch.object(Parse,'COMPONENT',COMPONENT):
  private,private_bindings,errors=Parse.read(private_path,proof,proof_path)
  merge(bindings,private_bindings);assert not errors
  checks=[dict(name=n,passed=True,receipt_SHA256=r['receipt_SHA256'],script_SHA256=r['script_SHA256'])for n,r in private.items()]
  if downloads_path:
   actual,actual_bindings,actual_errors=Parse.read(downloads_path,proof,proof_path,True)
   assert not actual_errors;merge(bindings,actual_bindings)
   for name,row in actual.items():
    assert(row['receipt_SHA256'],row['script_SHA256'])==(private[name]['receipt_SHA256'],private[name]['script_SHA256']),name
    checks.append(dict(name='Downloads/'+name,passed=True,receipt_SHA256=row['receipt_SHA256']))
 costs=[]
 for name in NAMES:
  a=before[name]['receipt'];b=private['openings/'+name]['receipt']
  costs.append(dict(character=name,lag_NMI=[a['native_lag_NMI'],b['native_lag_NMI']],
   cycles_saved_per_update={p:a['inclusive_Main_costs'][p]['cycles']/a['inclusive_Main_costs'][p]['calls']-
    b['inclusive_Main_costs'][p]['cycles']/b['inclusive_Main_costs'][p]['calls']for p in('idle','right')}))
 for path in(proof_path,private_path,BASELINE,PARENT_QA,Path(__file__),*((downloads_path,)if downloads_path else())):
  merge(bindings,{path.resolve().relative_to(ROOT).as_posix():H(path.read_bytes())})
 return dict(passed=True,Mesen=True,source_CPU_only=False,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
  private_qualification_complete=True,actual_Downloads_verified=bool(downloads_path),
  downloads_verification_pending=not bool(downloads_path),source_receipt_SHA256=H(proof_path.read_bytes()),
  source_proof=proof_path.resolve().relative_to(ROOT).as_posix(),bindings=bindings,checks=checks,
  opening_cost_comparisons=costs,captures=0,videos=0,extra_ROM_files=0,backups=0,releases=0,
  scope='Nine Easy1-1 natural opening identities plus naturalGoomba controls for fourFF classes and Mario/Mini; matched private and actualDownloads when final. No full-stage/all-roster/all-powerup/lag-free claim.')


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--proof',type=Path,required=True);ap.add_argument('--journal',type=Path,required=True)
 ap.add_argument('--downloads-journal',type=Path);ap.add_argument('--out',type=Path,required=True)
 a=ap.parse_args();r=qualify(a.proof,a.journal,a.downloads_journal)
 a.out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,SHA256=H(a.out.read_bytes()),checks=len(r['checks']),
  Downloads=r['actual_Downloads_verified'],costs=r['opening_cost_comparisons'])),flush=True)
