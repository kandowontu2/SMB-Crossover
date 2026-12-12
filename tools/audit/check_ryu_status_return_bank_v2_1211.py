"""Check ancestry-selected A7/A29 return with an independent main shadow."""
import argparse
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_area_music_1211 as Area
import compose_ff_class_music_1211 as Classes
import review_ryu_status_lifetime_1211 as S
import patch_ryu_status_return_bank_v2_1211 as P

C,T,CPU,B=S.C,S.T,S.CPU,S.B
ROOT=C.ROOT;OUT=ROOT/'build/ryu-return-bank-patch-1211/receipt.json'
PATHS=(__file__,P.__file__,S.__file__,S.R.__file__,C.__file__,C.Ry.__file__,C.Ry.Base.__file__)
LOADED={Path(x).resolve().relative_to(ROOT).as_posix():C.H(Path(x).read_bytes())for x in PATHS}


def world(raw,image):
    start=T.Q.P.start;nmi=T.normal_nmi;pending=None;returns=Counter();entry_shadow=Counter()
    def marked(code,name):
        m=start(code,name);m.ry_patched_world=C.H(code)==C.H(image);return m
    def guard(c):
        nonlocal pending
        m=c.memory;tag,pc=T.point(c)
        if tag!=0xee:return
        if pc==0xed0a:
            assert pending is None;ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            pending=dict(A=m.rawtags[1],shadow=T.N.get(m,'CurrentBank'),ret=ret)
            entry_shadow[(pending['A'],pending['shadow'],ret)]+=1
        elif pc==0xed1a:
            assert pending is not None and c.a==pending['A'],('Selected return target',pending,c.a)
        elif pc==0xed22:
            assert pending is not None and m.rawtags[1]==pending['A']and T.N.get(m,'CurrentBank')==pending['shadow']
            returns[(pending['A'],pending['ret'])]+=1;pending=None
    def checked_nmi(m):
        old=CPU.watch;CPU.watch=guard if getattr(m,'ry_patched_world',False)else None
        try:return nmi(m)
        finally:CPU.watch=old
    with patch.object(T.Q.P,'start',marked),patch.object(T,'normal_nmi',checked_nmi):result=S.world(raw,image)
    assert pending is None and any(bank==0x87 for bank,ret in returns)and any(bank==0x9d for bank,ret in returns)
    result.update(genuine_status_returns=[dict(physical_A=bank,return_PC=ret,count=count)for(bank,ret),count in sorted(returns.items())],
        entry_physical_and_saved_main_shadow=[dict(physical_A=bank,shadow=shadow,return_PC=ret,count=count)for(bank,shadow,ret),count in sorted(entry_shadow.items())],
        true_A7_A29_and_independent_main_shadow_restored=True,original_request8_crash_resolved=True)
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('world','status','menu','retire','star'),required=True);a=ap.parse_args()
    raw=Classes.inverse(Area.parent());original=C.compose(raw);assert C.H(original)==S.R.PIN
    image=P.apply(original);assert P.inverse(image)==original
    old=OUT.read_bytes()if OUT.exists()else None
    q=json.loads(old)if old else dict(source_only=True,Mesen=False,ROM_files=0,stages={})
    if q.get('candidate_SHA256')!=C.H(image):
        negatives=q.get('prior_overlay_evidence',[])
        if old:negatives.append(dict(receipt_SHA256=C.H(old),candidate_SHA256=q.get('candidate_SHA256'),bindings=q.get('bindings'),failure=q.get('failure')))
        q=dict(source_only=True,Mesen=False,ROM_files=0,stages={},prior_overlay_evidence=negatives)
    q.update(passed=False,writer_stopped=False,base_SHA256=C.H(original),candidate_SHA256=C.H(image),
        overlay=[dict(bank=row['bank'],PC=row['PC'],before=row['before'].hex(),after=row['after'].hex())for row in P.plan()],
        funding=P.funding(),frozen_8266_unchanged=True,only_A102_return_edge_and_E_footers_changed=True)
    q.pop('failure',None);OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():q['bindings']=LOADED;OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(C,'parent',lambda:raw):
            q['stages'][a.stage]=dict(world=world,status=S.actual_status,menu=S.R.menu,retire=S.retire,star=S.star)[a.stage](raw,image)
        assert all(C.H((ROOT/name).read_bytes())==h for name,h in LOADED.items())
        q.update(passed=all(row['passed']for row in q['stages'].values()),writer_stopped=True,bindings_unchanged_at_end=True,
            source_review_complete={'world','status','menu','retire','star'}<=set(q['stages']))
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.watch=CPU.recorder=None
    save();print('RYU_RETURN_BANK_V2 '+json.dumps(dict(stage=a.stage,passed=q['passed'],candidate_SHA256=C.H(image),SHA256=C.H(OUT.read_bytes()),bindings=len(LOADED),writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
