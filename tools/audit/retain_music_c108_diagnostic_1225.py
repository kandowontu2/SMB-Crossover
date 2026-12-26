"""Freeze the first periodic-NMI diagnostic with its observer limitations."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
OBSERVER='bebcfddc79a43f15a4d481ab28fb13815fbf2690494892d459f552111744c6e2'


def main(out):
 installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
 before=installed.read_bytes();assert H(before)==PIN
 observer=ROOT/'tools/audit/observe_music_c108_cadence_1225.py'
 assert H(observer.read_bytes())==OBSERVER
 source=ROOT/'build/menu-nmi-copy-publish-1215/receipt.json'
 key='Music_C108_periodic_Start_scaffold_1225';q=json.loads(source.read_bytes())[key]
 assert q['source_SHA256']==OBSERVER and q['stage']=='start10'
 assert q['source_only']and not q['native_qualified']and not q['source_qualified']and not q['passed']
 assert not q['Mesen']and q['ROM_files']==0 and len(q['normal_NMIs'])==19
 assert q['compressed_source_read_count']==q['blocking_control_source_read_count']==9515
 assert q['compressed_source_sequence_SHA256']==q['blocking_control_source_sequence_SHA256']
 assert not q.get('first_counterexample')and not q.get('observer_or_unbound_timing_failure')
 phase=json.loads((out/'receipt.json').read_bytes())['Music_phase_observer_contract_1225']
 assert phase['passed']and phase['cases']==21 and phase['observer_SHA256']==OBSERVER
 rows=[]
 for name,data in [('music-c108-start10-diagnostic-1225.json',q),('music-phase-observer-contract-1225.json',phase)]:
  encoded=(json.dumps(data,indent=2)+'\n').encode();target=ROOT/'docs/qa'/name
  if target.exists():assert target.read_bytes()==encoded
  else:target.write_bytes(encoded)
  rows.append(dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(encoded)))
 result=dict(source_only=True,ROM_files=0,Mesen=False,installed_unchanged=PIN,
  source_SHA256=H(Path(__file__).read_bytes()),observer_SHA256=OBSERVER,proofs=rows,
  scope='First19 modeled periodic NMIs and9515 exact compressed-source reads, not full public-final/source/native qualification.',
  known_observer_limitation='Final Index/Lower/Refill metadata read the restored C-window ROM instead of physical RAM4. In-NMI checks used the actual mapped C4 and are valid. Correct observer before a public-final claim.',
  timing_limits='Source instruction-boundary MMIO, fixed514 DMA and setup phase do not establish hardware reachability, parity or native timing.')
 p=out/'receipt.json';outer=json.loads(p.read_bytes());outer['Music_C108_first_diagnostic_retained_1225']=result
 temp=p.with_suffix('.tmp');temp.write_text(json.dumps(outer,separators=(',',':'))+'\n');temp.replace(p)
 assert installed.read_bytes()==before
 print('C108_FIRST_DIAGNOSTIC_RETAINED',19,9515,OBSERVER,flush=True)


if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
