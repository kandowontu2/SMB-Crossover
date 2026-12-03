"""Fresh valid-frame reader query for the complete observed FF cell union.

This does not rerun or relabel a CPU matrix. All original remaining-unread
lists are preserved in their immutable stages; the source induction covers
their future first read without claiming that they were overwritten.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import ast
import copy
import json
import os

import check_shared_ff_hot_draw_stack_1203 as Stack
import check_shared_ff_hot_draw_callback_1203 as B
import check_shared_ff_hot_draw_callbacks_1203 as F
import check_shared_d6_movement_stack_1203 as Actor

C=Stack.C
H=lambda q:sha256(q).hexdigest()
SOURCE=Path(__file__).read_bytes()
STACK_SHA='4fbe0c68f73e4ebb4e174f48199ac9edc5742c6c878d57b556a05260db0afb1a'
ACTOR_SHA='be531e01fc01a0349ed2b85e8a786bdb3dd5b23f4aa5d020b9c290243221e6bb'
FF=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
CONTROLS=('RASH','ZITZ','BASS','ROLL','MARIO','MINI MARIO','SONIC','PRINCE PERSIA')


def actor_arrays(bundle,census,cells):
    """Execute exactly the frozen peer's source/array clause, not its D6 edit."""
    assert H(Path(Actor.__file__).read_bytes())==ACTOR_SHA
    parsed=ast.parse(Path(Actor.__file__).read_text())
    function=next(q for q in parsed.body if isinstance(q,ast.FunctionDef)and q.name=='qualify')
    start=next(i for i,q in enumerate(function.body)if isinstance(q,ast.Assign)
        and any(isinstance(n,ast.Name)and n.id=='indexed'for n in q.targets))
    end=next(i for i,q in enumerate(function.body[start:],start)if isinstance(q,ast.With))
    body=copy.deepcopy(function.body[start:end])
    body+=ast.parse("result=indexed_namespace['indexed_data'](bundle,census)\nresult['fresh_native_actor_layout_slots']=declared\nresult['fresh_native_actor_layout_total']=sum(n for name,n in declared)\nreturn result").body
    derived=ast.FunctionDef(name='actor_arrays_clause',args=ast.arguments(posonlyargs=[],
        args=[ast.arg(arg=q)for q in('bundle','census','cells')],kwonlyargs=[],kw_defaults=[],defaults=[]),
        body=body,decorator_list=[])
    tree=ast.fix_missing_locations(ast.Module(body=[derived],type_ignores=[]))
    namespace=dict(vars(Actor));namespace['tree']=ast.parse(Path(Stack.S.__file__).read_text())
    exec(compile(tree,str(Path(__file__).resolve())+'::frozen_actor_source_clause','exec'),namespace)
    result=namespace['actor_arrays_clause'](bundle,census,cells)
    result['frozen_actor_clause_source_SHA256']=ACTOR_SHA
    result['fresh_actor_clause_AST_SHA256']=H(ast.dump(tree,include_attributes=False).encode())
    result['scope']='Unchanged declared25-slot native object layout, Enemy0..5 and CPX6/CPY7 raw aliases from frozen peer source clause; no D6 selector/candidate or CPU matrix result reused.'
    return result


def qualify(raw,data):
    assert H(Path(Stack.__file__).read_bytes())==STACK_SHA
    assert data['parent_SHA256']==C.PARENT and data['candidate_SHA256']==C.CANDIDATE
    stages=data['stages'];assert all(q['result']['passed']for q in stages.values())
    required={'frontend','ingress','prefix_admission'}
    required.update('Main_'+q.replace(' ','_')for q in(*FF,*CONTROLS))
    for prefix in('callbacks_','ISR_prefix_','ISR_pending_'):
        required.update(prefix+q.replace(' ','_')for q in FF)
    required.update('ISR_foreign_prefix_'+q.replace(' ','_')for q in('RASH','SONIC','PRINCE PERSIA','HULK HOGAN'))
    assert required<=set(stages),sorted(required-set(stages))
    cells=set();observed={}
    for name,stage in stages.items():
        result=stage['result']
        local=set(result.get('retired_pending_union',()))
        local.update(result.get('retired_removed_Y_cell',()))
        if local:observed[name]=sorted(local);cells.update(local)
    with patch.object(Stack.S,'indexed_data',lambda bundle,census:actor_arrays(bundle,census,tuple(sorted(cells)))):
        result=Stack.qualify(raw,cells=tuple(sorted(cells)))
    assert set(result['covered_retired_cells'])==cells
    result.update(observed_stage_retired_cells=observed,
        original_CPU_remaining_unread_lists_preserved_verbatim=True,
        CPU_matrices_not_repeated_or_relabelled=True,
        source_SHA256={**result['source_SHA256'],str(Path(__file__).resolve()):H(SOURCE),
            str(Path(Actor.__file__).resolve()):ACTOR_SHA},
        exact_frozen_reader_helper_SHA256=STACK_SHA,
        fresh_actor_source_clause_required_for_expanded_01BB_range=True,
        previous_attempt='70154 correctly stopped before receipt write on newly in-range BD/BE actor-array references. No passed CPU stage or frozen helper was edited; this source-only complement adds the already peer-reviewed native object index clauses.')
    return result


def main():
    raw=B.parent_input();before=F.bindings();original=F.OUTPUT.read_bytes();data=json.loads(original)
    assert 'stack_final'not in data['stages']
    result=qualify(raw,data)
    assert F.OUTPUT.read_bytes()==original,'Sole-writer input changed'
    assert Path(__file__).read_bytes()==SOURCE and all(H(Path(p).read_bytes())==h for p,h in before.items())
    after=F.bindings();assert all(after[p]==h for p,h in before.items())
    data['stages']['stack_final']=dict(result=result,input_aggregate_SHA256=H(original),
        executed_checker_SHA256=H(SOURCE),executed_checker_source=SOURCE.decode(),bindings=after,
        pre_post_existing_dependencies_verified=True,post_runtime_module_union_explicit=True)
    with F.OUTPUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FF_HOT_STACK_FINAL '+json.dumps(dict(passed=True,SHA256=H(F.OUTPUT.read_bytes()),
        bytes=F.OUTPUT.stat().st_size,covered=result['covered_retired_cells'])),flush=True)


if __name__=='__main__':main()
