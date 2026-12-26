"""Retain exact source-only C108 evidence; never compose or install a ROM."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
CHILD='bc1c87a07acca526c37ffd1527a5681fa936700c3a7c4584ceb5d07d192546f9'
ROWS=(
 ('build/music-page-wait-1215/receipt.json','Music_C108_pulse_alternative_layout_1225',
  'music-c108-layout-1225.json','study_music_c108_pulse_alternative_1225.py',None),
 ('build/music-page-wait-1215/receipt.json','Music_C108_nonadmitted_public32_1225',
  'music-c108-nonadmitted-1225.json','qualify_music_c108_nonadmitted_1225.py',
  '55f6bfe3876dc308aaa0b73bd245b808cb274c660436598560c233c89b354324'),
 ('build/split-isr-1215/receipt.json','Music_C108_current_reader_exclusion_1225',
  'music-c108-readers-1225.json','audit_c108_music_helper_readers_1225.py',
  'abfbcb566ca533e34066bb9bcf0fed301d86363adb4532e7a0bedea97753c888'))


def main(out):
 installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
 before=installed.read_bytes();assert H(before)==PIN
 rows=[]
 for aggregate,key,name,source,pin in ROWS:
  q=json.loads((ROOT/aggregate).read_bytes())[key]
  assert q['source_only']and not q['Mesen']and q['ROM_files']==0
  assert q.get('candidate_SHA256',q.get('layout_candidate_SHA256'))==CHILD
  assert q['source_SHA256']==H((ROOT/'tools/audit'/source).read_bytes())
  compact=json.dumps(q,separators=(',',':')).encode()
  if pin:assert H(compact)==pin
  if 'nonadmitted'in name:assert q['passed']and q['cases']==32 and q['NMI_executions']==0
  if 'readers'in name:assert q['passed']and q['existing_206B_grant_only']and not q['new_allocation']
  data=(json.dumps(q,indent=2)+'\n').encode();target=ROOT/'docs/qa'/name
  if target.exists():assert target.read_bytes()==data
  else:target.write_bytes(data)
  rows.append(dict(key=key,path=target.relative_to(ROOT).as_posix(),SHA256=H(data),
   canonical_subtree_SHA256=H(compact),source=source,source_SHA256=q['source_SHA256']))
 result=dict(source_only=True,installed_unchanged=True,installed_SHA256=PIN,
  candidate_SHA256=CHILD,source_SHA256=H(Path(__file__).read_bytes()),proofs=rows,
  scope='Layout, full current reader exclusion and nonadmitted public32 only. Admitted NMI, native timing/display/audio and delivery remain unqualified.')
 p=out/'receipt.json';outer=json.loads(p.read_bytes());outer['Music_C108_retained_source_1225']=result
 temporary=p.with_suffix('.tmp');temporary.write_text(json.dumps(outer,separators=(',',':'))+'\n');temporary.replace(p)
 assert installed.read_bytes()==before
 print('C108_SOURCE_RETAINED',len(rows),CHILD,flush=True)


if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
