"""Install a private-native-qualified FF window update; no backup/release."""
from hashlib import sha256
from pathlib import Path
import json

import compose_shared_ff_window_once_1203 as C
from nightly_patch_guard_v1 import check
from mesen_session_guard_v1 import require_free_workspace
from run_sonic_current_empty_cadence_1122 import SHARED

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PROOF=ROOT/'docs/qa/shared-ff-window-source-1203.json'
QA=ROOT/'docs/qa/shared-ff-window-current-native-1203.json'
H=lambda b:sha256(b).hexdigest()


def main():
 proof=json.loads(PROOF.read_text());qa=json.loads(QA.read_text())
 assert proof['passed']and qa['passed']and qa['private_qualification_complete']
 assert qa['source_receipt_SHA256']==H(PROOF.read_bytes())
 assert proof['candidate_SHA256']==qa['candidate_SHA256']==C.CANDIDATE
 for path,digest in qa['bindings'].items():assert H((ROOT/path).read_bytes())==digest,path
 assert not check(ROM)['matching_patch_files']
 raw=ROM.read_bytes();assert H(raw)==C.PARENT
 image=C.compose(raw);assert C.inverse(image)==raw and H(image)==C.CANDIDATE
 target,controller=SHARED/'candidate.nes',SHARED/'controller.lua'
 assert set(SHARED.iterdir())=={target,controller}and target.read_bytes()==raw
 require_free_workspace(ROOT,ROM,allow_interactive=True)
 try:
  ROM.write_bytes(image);target.write_bytes(image)
  after=check(ROM);assert not after['matching_patch_files']and after['ROM_sha256']==H(image)
  assert ROM.read_bytes()==target.read_bytes()==image
 except BaseException:
  ROM.write_bytes(raw);target.write_bytes(raw);raise
 print(json.dumps(dict(installed=True,SHA256=H(image),verified_installed_bytes=True,
  patch_guard_clear=True,backups=0,releases=0,captures=0,actual_Downloads_launch_validation='pending')),flush=True)


if __name__=='__main__':main()
