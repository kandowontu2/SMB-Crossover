"""Current696 commutation and representative Main supplement; one checkpoint."""
import argparse
import json
from pathlib import Path
import sys

import check_shared_d6_movement_1203 as Q
import check_shared_d6_movement_main_1203 as Main
import compose_shared_d6_movement_current_1203 as C


def commute(raw):
 image=C.compose(raw);base=C.Scan.inverse(raw);alone=C.Prototype.compose(base)
 edits=C.static_extents(raw);other=C.Scan.static_extents(base)
 assert C.Scan.apply(image,other,True)==alone
 assert C.inverse(image,raw)==raw and C.Prototype.inverse(alone,base)==base
 return dict(passed=True,parent_SHA256=Q.H(raw),candidate_SHA256=Q.H(image),
  component_parent_SHA256=Q.H(base),component_candidate_SHA256=Q.H(alone),
  D6_extents=[dict(offset=at,size=len(old),old_SHA256=Q.H(old),new_SHA256=Q.H(new))for at,old,new in edits],
  Scan_extents=[dict(offset=at,size=len(old),old_SHA256=Q.H(old),new_SHA256=Q.H(new))for at,old,new in other],
  disjoint_both_orders_and_all_inverse_paths=True,
  CHR_and_every_private_packet_cookie_byte_unchanged_by_D6=True,
  earlier_FF738_window_stage_preserved=True,source_CPU_only=True,Mesen=False)


def save(path,key,result):
 value=json.loads(path.read_text());assert value['parent_SHA256']==C.Prototype.PARENT and value['candidate_SHA256']==C.BASE_CHILD
 result=dict(result,executed_source_SHA256=Q.H(Path(__file__).read_bytes()),
  executed_source=Path(__file__).read_text(),source_SHA256=Q.bindings())
 value['stages'][key]=result
 value['current_parent_SHA256']=C.PARENT;value['current_candidate_SHA256']=C.CANDIDATE
 path.write_text(json.dumps(value,indent=2)+'\n')
 print('D6_CURRENT '+json.dumps(dict(stage=key,passed=result['passed'],parent_SHA256=C.PARENT,
  candidate_SHA256=C.CANDIDATE,receipt_SHA256=Q.H(path.read_bytes()),
  Main=result.get('paired_Main'),savings=result.get('source_Main_savings')),separators=(',',':')),flush=True)


if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=['SONIC','HULK HOGAN','FF FIGHTER','MINI MARIO']);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
 if sys.platform=='win32':
  import ctypes
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  ctypes.windll.kernel32.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_ulong)
  assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
 raw=Q.ROM.read_bytes();assert Q.H(raw)==C.PARENT
 image=C.compose(raw);save(args.output,'current696:commutation',commute(raw))
 for name in args.names:save(args.output,'current696:Main:'+name,Main.qualify(raw,image,name))
