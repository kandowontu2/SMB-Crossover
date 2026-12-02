"""Current-fa6 FF-side qualification; one bounded, fsynced aggregate.

Existing base observations remain explicitly exploratory until their source
protocol/input dependencies are closed. Completed current stages are saved
before another cohort/job. Candidates and cold fixtures stay in memory.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_ff_side_transport_1202 as C
import compose_shared_collision_metadata_1202 as C2
import check_shared_ff_side_transport_1202 as F
import check_shared_ff_side_transport_isr_1202 as ISR
import check_shared_ff_side_ingress_1202 as Ingress

ROOT=F.ROOT
H=lambda data:sha256(data).hexdigest()
DEFAULT=ROOT/'build/shared-next-cost-study-1202/receipt.json'
FROZEN={F:'168bf1b1fcb07a4748ced04260a36ae7ddc5f1f6ae620ec0222802ca83a8e8ee',
 C:'9162ccf8ebba5395d2e49fad2c25594195ee72a47f39dfaa6c96c423b76984cc',
 ISR:'730a0af3ddd6249eb465d7a1c6a0d008980e2d9723737c5608e1646ee997ff75',
 Ingress:'f7326cb64cf064c6db6506182e8cd0225f72e38603a2bf4eff2616b20e27bdee',
 C2:'de0f6a71f6b2a45a2b249ef1ed1690e070e1bdb100e164fb6d2a55ee6455c3b9'}
LEGACY={20:'POPO',21:'ALEX',23:'SUNNY',24:'GOKU',25:'SMB2 MARIO',26:'MR GIMMICK',41:'MINI MARIO'}
NAMES=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
 *LEGACY.values(),'HULK HOGAN','SONIC')


def bindings():
 for module,digest in FROZEN.items():assert H(Path(module.__file__).read_bytes())==digest
 paths={Path(__file__).resolve()}
 for name,module in tuple(sys.modules.items()):
  filename=getattr(module,'__file__',None)
  if not filename:continue
  p=Path(filename).resolve()
  if p.suffix=='.py'and(p.is_relative_to(ROOT)or name.startswith('py65')):paths.add(p)
 for name in('src/mmc5.s','src/music_drivers/audio.s','src/guest_audio.s',
  'src/smb2_roster_common_audio_v9.s','src/tmnt_dispatch.s','src/new_roster_dispatch.s'):
  paths.add(ROOT/name)
 return{p.relative_to(ROOT).as_posix()if p.is_relative_to(ROOT)else p.as_posix():H(p.read_bytes())for p in sorted(paths)}


def save(path,data):
 path=path.resolve();assert path==DEFAULT.resolve()
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',encoding='utf-8',newline='\n')as stream:
  json.dump(data,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())


def load(path):return json.loads(path.read_text())if path.exists()else{}


def start(raw,path):
 assert H(raw)==C.PARENT
 image=C.compose(raw);base=C2.inverse(raw,expected_parent=C.BASE_PARENT)
 assert F.prototype(base)==C.transform(base)
 assert C2.transform(C.transform(base))==image
 assert C.inverse(image,raw)==raw
 for bank in(62,79,89,124,126,127):
  lo=16+bank*8192;assert raw[lo:lo+8192]==base[lo:lo+8192]
 assert F.Header.extract(raw)[0]==F.Header.extract(base)[0]
 old=load(path);current=bindings()
 for name,digest in old.get('flat_bindings',{}).items():assert current.get(name)==digest,('Frozen source drift',name)
 old['flat_bindings']=current;old['formal_parent']=C.PARENT;old['formal_candidate']=C.CANDIDATE
 old.setdefault('formal_stages',{})['commutation']=dict(passed=True,
  actual_parent=H(raw),actual_candidate=H(image),source_base=H(base),base_candidate=H(C.transform(base)),
  both_local_transform_orders_exact=True,C2_whole_FC_dependency_guard_unchanged=True,
  D9_BE_CF_FC_FE_FF_and_all4_private_chunks_byte_identical_to_source_base=True,
  no_arbitrary_parent_API_admission=True)
 save(path,old);return old,base,image


def main_stage(raw,path,names=NAMES):
 data,base,image=start(raw,path);roster=F.T.Q.P.Current.Cadence.Previous.roster(raw)
 for owner,name in LEGACY.items():assert roster[name]['raw']==owner
 stages=data['formal_stages'];done=stages.setdefault('current_Main',dict(passed=False,rows=[],ingress_NmiDisable=[]))
 for name in names:
  if any(row['name']==name for row in done['rows']):continue
  before=bindings();seen=Counter();original=F.at_step
  def observe(cpu):
   m=cpu.memory
   if F.T.point(cpu)==(0xd9,0xbc58)and list.__getitem__(m,0x6002)==22:
    seen[list.__getitem__(m,0x139)]+=1
   return original(cpu)
  with patch.object(F,'prototype',lambda code,version=2:C.compose(code)),patch.object(F,'at_step',observe):
   result=F.main_pairs(raw,(name,))
  after=bindings();assert all(after[k]==v for k,v in before.items())
  data['flat_bindings'].update(after);row=result['rows'][0];done['rows'].append(row)
  done['ingress_NmiDisable'].append(dict(name=name,original_values=dict(seen)))
  done['paired_Main']=sum(r['updates']for r in done['rows'])
  done['separate_cold_menu_Start_images']=2*len(done['rows'])
  done['passed']=set(NAMES)<={r['name']for r in done['rows']}
  done['all_native_0100_017A_live_stack_AXYP_PC_SP_all4WRAM_retained_IO_exact']=True
  save(path,data)
  print('FF_SIDE_CURRENT_DURABLE '+json.dumps(dict(name=name,rows=len(done['rows']),paired_Main=done['paired_Main'],saving_hist=dict(Counter(s['saved']for s in row['samples'])),original_NmiDisable_values=dict(seen))),flush=True)
 return done


def funding_stage(raw,path):
 import check_shared_ff_side_funding_isr_1202 as Funding
 data,base,image=start(raw,path);before=bindings()
 result=Funding.qualify(raw,image)
 after=bindings();assert all(after[k]==v for k,v in before.items())
 data['flat_bindings'].update(after);data['formal_stages']['funding_ISR']=result;save(path,data)
 return result


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',choices=('main','funding_ISR'),required=True)
 p.add_argument('--names',nargs='+');p.add_argument('--output',type=Path,default=DEFAULT);args=p.parse_args()
 raw=F.T.ROM.read_bytes()
 result=main_stage(raw,args.output,args.names or NAMES)if args.stage=='main'else funding_stage(raw,args.output)
 print('FF_SIDE_CURRENT_STAGE '+json.dumps(dict(stage=args.stage,result=result,parent=H(raw),candidate=C.CANDIDATE,
  qualified=False,output=args.output.as_posix(),source_SHA256=H(Path(__file__).read_bytes()),Mesen=False,ROM_copies=0),separators=(',',':')),flush=True)


if __name__=='__main__':main()
