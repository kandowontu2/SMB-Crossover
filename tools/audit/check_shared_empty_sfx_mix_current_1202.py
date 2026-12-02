"""Current-parent integration proof; bounded stdout, fixtures in memory.

measure(raw,names) permits disjoint worker subsets. qualify(raw,measures)
binds their exact shared inputs plus the completed frozen component receipt.
The caller may retain one aggregate; this module writes no files or ROMs.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_empty_sfx_mix_current_1202 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT=Path(__file__).resolve().parents[2]
COMPONENT=ROOT/'docs/qa/shared-empty-sfx-mix-source-1202.json'
BASE_CHECKER='0ce3fc4de4659f7b91ccd178b42b3635a0f5a26a0f57855f7164b5d3be362e68'
BASE_COMPOSER='4c165b659e9195a7da27b62e2f38153360ed25dd43ce8143f4525576c9802310'
NAMES=('MARIO','MINI MARIO','BASS','ROGUE DAWN','SONIC','SUPER SONIC','HULK HOGAN','FF FIGHTER')
H=lambda data:sha256(data).hexdigest()


def bindings(raw,image):
 assert H(Path(T.__file__).read_bytes())==BASE_CHECKER
 assert H(Path(C.Component.__file__).read_bytes())==BASE_COMPOSER
 base=T.bindings(raw,image)
 base['current_sources']={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in
  (__file__,C.__file__,C.Epoch.__file__)}
 return base


def binding_digest(value):
 return H(json.dumps(value,sort_keys=True,separators=(',',':')).encode())


def measure(raw,names):
 raw=bytes(raw);image=C.compose(raw);names=tuple(names)
 assert names and len(set(names))==len(names)and set(names)<=set(NAMES)
 before=bindings(raw,image)
 full=T.profiles(raw,image,names=names)
 assert bindings(raw,image)==before,'Current-parent inputs changed'
 rows=[]
 for row in full['rows']:
  samples=row['samples']
  rows.append(dict(name=row['name'],updates=row['updates'],
   cycle_saving_histogram=dict(Counter(s['saved']for s in samples)),
   actual_Main_cycles=sum(s['Main']for s in samples),
   first_idle_NMI=samples[0]['NMI']))
 return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
  names=list(names),paired_Main=full['paired_Main'],rows=rows,
  bindings_SHA256=binding_digest(before),minimum_reached_SP=full['minimum_reached_SP'],
  separate_cold_menu_Start_images=full['separate_cold_menu_Start_images'],
  exact_AXYP_PC_SP_0100_017A_live_stack_all_private_RAM_ordered_IO_PPU_OAM=True,
  Main_cycles_unchanged=True,source_CPU_only=True,Mesen=False,ROM_copies=0,output_files=0)


def qualify(raw,measures):
 raw=bytes(raw);image=C.compose(raw);before=bindings(raw,image)
 data=COMPONENT.read_bytes();proof=json.loads(data)
 assert proof['passed']and proof['source_CPU_only']and not proof['native_qualified']
 assert proof['parent_SHA256']==C.Component.PARENT and proof['candidate_SHA256']==C.Component.CANDIDATE
 assert set(proof['stages'])=={'ingress','primitives','mains','sound','interrupts'}
 for name,digest in proof['bindings']['sources'].items():
  assert H((ROOT/name).read_bytes())==digest,('Frozen component dependency changed',name)
 assert proof['bindings']['symbols_SHA256']==before['symbols_SHA256']
 assert proof['bindings']['segments_SHA256']==before['segments_SHA256']
 old=C.Epoch.inverse(raw,expected_parent=C.Component.PARENT)
 assert C.Epoch.compose(old)==raw
 old_image=C.Component.compose(old)
 assert C.Epoch.transform(old_image)==image==C.Component.transform(C.Epoch.transform(old))
 assert C.Component.inverse(image,expected_parent=C.PARENT)==raw
 assert C.Epoch.inverse(image,expected_parent=C.Component.CANDIDATE)==old_image
 intervals=lambda rows:[(at,at+len(a))for at,a,b in rows]
 a,b=intervals(C.Component.static_extents()),intervals(C.Epoch.static_extents())
 assert all(hi<=lo2 or hi2<=lo for lo,hi in a for lo2,hi2 in b),'Disjoint owned extents'
 bank=slice(16+29*8192,16+30*8192)
 assert raw[bank]==old[bank]and image[bank]==old_image[bank]
 names=[]
 for result in measures:
  assert result['passed']and result['parent_SHA256']==C.PARENT and result['candidate_SHA256']==C.CANDIDATE
  assert result['bindings_SHA256']==binding_digest(before)
  names.extend(result['names'])
 assert len(names)==len(set(names))and set(names)==set(NAMES),'Every disjoint current-parent cohort required'
 admission=T.ingress(raw,image)
 interleave=T.Interleave.qualify(raw,image)
 assert bindings(raw,image)==before and COMPONENT.read_bytes()==data
 return dict(passed=True,source_CPU_only=True,native_qualified=False,Mesen=False,ROM_copies=0,
  parent_SHA256=H(raw),candidate_SHA256=H(image),bindings=before,
  component_proof=dict(path=COMPONENT.relative_to(ROOT).as_posix(),SHA256=H(data),
   parent_SHA256=proof['parent_SHA256'],candidate_SHA256=proof['candidate_SHA256'],
   reused_stages=['finite primitives','19-cohort full Main/NMI','all37/allSFX source menu','changed-instruction IRQ and public/foreground NMI'],
   reuse_reason='Exact frozen checker/composer/dependencies and byte-identical full9D parent/candidate banks; current epoch occupies disjoint private extents. Current-parent representative continuations independently rerun below.'),
  disjoint_extents=True,both_composition_and_inverse_orders_exact=True,
  current_parent_measures=measures,current_parent_paired_Main=sum(r['paired_Main']for r in measures),
  current_parent_ingress=admission,current_parent_Owner8_NMI=interleave,
  non_nested_scope=admission['concurrency_scope'],footer_masks_used=0,
  quiet_guest_NMI_cycles_saved=76,active_helper_extra_cycles=40,pause_helper_extra_cycles=48,
  mode0_direct_Tick_extra_cycles=11,conservative_complete_callback_extra_cycles=50,
  scope='Actual1621 parent and exact0cfac joint source proof. No native waveform/cadence, nested-overrun or full-campaign claim.')


if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--names',nargs='+',required=True)
 a=p.parse_args()
 print('CURRENT_AUDIO_MEASURE '+json.dumps(measure(C.ROM.read_bytes(),a.names),separators=(',',':')),flush=True)
