"""Exact retained FwCheck return-epilogue reference supplement.

The engine, comparators, vectors and completed heartbeat stage stay frozen.
Only the old/new reference census adds the actual unchanged BFF5 epilogue.
"""
import argparse
import ast
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_ff_frame_cache_isr_1203 as Core

C,T,ROOT,OUT,H=Core.C,Core.T,Core.ROOT,Core.OUT,Core.H
CORE_SHA='897603804c4e22d8fdace2ea285ef8425d2dc2d801b4ee44deb87bbf060cd586'


def reference_trace(raw,image):
    assert H(Path(Core.__file__).read_bytes())==CORE_SHA
    epilogue=bytes.fromhex('8da17d8d165168aa682860')
    for code in(raw,image):
        at=C.off(62,0xbff5);assert code[at:at+len(epilogue)]==epilogue
    tree=ast.parse(Path(Core.__file__).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='trace')
    assign=next(n for n in ast.walk(node)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='relevant'for t in n.targets))
    old=ast.dump(assign.value,include_attributes=False)
    extension=ast.parse('p[0]==0xbe and 0xbff5<=p[1]<0xc000',mode='eval').body
    assign.value=ast.BoolOp(op=ast.Or(),values=[assign.value,extension])
    derived=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    namespace=dict(vars(Core));exec(compile(derived,str(Path(__file__).resolve())+'::retained_BFF5_reference','exec'),namespace)
    return namespace['trace'],dict(passed=True,retained_epilogue_PC=[0xbe,0xbff5],bytes=epilogue.hex(),
        source_engine_SHA256=CORE_SHA,original_trace_condition_AST_SHA256=H(old.encode()),
        derived_reference_trace_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        comparator_or_mapper_relaxations=[],new_candidate_cut_domain_unchanged=True,
        prior_failure='Core8976 reached candidateAD1B afterFullCheck with complete5116 pair3/DD. Its old reference census stoppedAA7F and omitted the unchangedBFF5 restoring epilogue. All app/maps matched; orderedprefix lacked a reference. Initialpartialmovement not claimed complete.')


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--stages',nargs='+',default=['movement_miss','head_hit','graphics_hit','end']);ap.add_argument('--limit',type=int);args=ap.parse_args()
    raw=C.Begin.ROM.read_bytes();image,metadata=C.construction(raw);trace,protocol=reference_trace(raw,image)
    with Core.context(image),patch.object(Core,'trace',trace):
        seeds,stop=Core.capture(raw,image);before=Core.execution_bindings();source=Path(__file__).read_bytes()
        for key in args.stages:
            result=Core.stage(raw,image,metadata,key,seeds,stop,args.limit)
            result['actual_phase_checker_SHA256']=H(source);result['frozen_engine_dependency_SHA256']=CORE_SHA
            result['retained_epilogue_phase_protocol']=protocol
            if args.limit is not None:print('FRAME_CACHE_PHASE_SMOKE '+json.dumps(result,separators=(',',':')),flush=True);continue
            data=json.loads(OUT.read_text());assert data['source_SHA256']==CORE_SHA
            assert key not in data['stages'];data['stages'][key]=result
            data['phase_checker_SHA256']=H(source);data['phase_checker_source']=source.decode()
            data['phase_protocol']=protocol;data['bindings'].update(before)
            data['owned_changed_cut_stages_complete']=set(data['stages'])==set(Core.ROOTS)
            assert all(H(Path(p).read_bytes())==h for p,h in before.items())
            assert Path(__file__).read_bytes()==source
            Core.save(data)


if __name__=='__main__':main()
