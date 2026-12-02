"""Bind completed ISR stages across a receipt-only primary-checker append.

The executed primary source hash is retained in each original stage. Only the
used functions/class and their transitive imports/constants may be rebound;
unrelated aggregate serialization does not require another emulator/model run.
"""
import ast
from hashlib import sha256
from pathlib import Path

import check_shared_collision_metadata_isr_1202 as ISR

ROOT=Path(__file__).resolve().parents[2]
EXECUTED_PRIMARY='0142350df1572a9a29e0f8cf65497856a74a92973f95e45162096d2f2aa1a70c'
EXECUTED_ISR='999a73e87064d00b628f100a50ed93688b50929821ece5a8a02e012b062137c6'
PROTOCOL='2b73ef3df44043658612a5f6f094ebe33338ad8ed104649e0cea4f34952a2a5e'
FUNCTIONS={'peek','point','MainTrace','equal_boundary','callback_stop','owning_boundary','run','endpoint'}
H=lambda b:sha256(b).hexdigest()


def protocol():
    path=Path(ISR.T.__file__)
    tree=ast.parse(path.read_text())
    chosen=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in FUNCTIONS]
    assert {n.name for n in chosen}==FUNCTIONS
    used={'C','J','P','N','W','IGNORED'}|{n.id for q in chosen for n in ast.walk(q)
        if isinstance(n,ast.Name)and isinstance(n.ctx,ast.Load)}
    while True:
        previous=len(chosen)
        for node in tree.body:
            if node in chosen:continue
            if isinstance(node,(ast.Import,ast.ImportFrom)):
                names={a.asname or a.name.split('.')[0]for a in node.names}
            elif isinstance(node,(ast.Assign,ast.AnnAssign)):
                targets=node.targets if isinstance(node,ast.Assign)else[node.target]
                names={q.id for t in targets for q in ast.walk(t)if isinstance(q,ast.Name)}
            else:continue
            if names&used:
                chosen.append(node)
                used|={q.id for q in ast.walk(node)if isinstance(q,ast.Name)and isinstance(q.ctx,ast.Load)}
        if len(chosen)==previous:break
    ordered=[n for n in tree.body if n in chosen]
    source=ast.dump(ast.Module(body=ordered,type_ignores=[]),include_attributes=False)
    digest=H(source.encode())
    assert digest==PROTOCOL,'Used ISR protocol/imports/constants changed'
    assert H(Path(ISR.__file__).read_bytes())==EXECUTED_ISR,'Executed ISR checker changed'
    return dict(passed=True,executed_primary_SHA256=EXECUTED_PRIMARY,
        current_primary_SHA256=H(path.read_bytes()),ISR_SHA256=EXECUTED_ISR,
        protocol_SHA256=digest,functions=sorted(FUNCTIONS),
        transitive_imports_and_constants_included=True,model_cases_rerun=0,
        source_CPU_only=True,Mesen=False,output_files=0)


def rebind_stage(stage):
    proof=protocol()
    primary='tools/audit/check_shared_collision_metadata_1202.py'
    isr='tools/audit/check_shared_collision_metadata_isr_1202.py'
    assert stage['passed']and stage['source_CPU_only']and not stage['Mesen']
    assert stage['bindings'][isr]==EXECUTED_ISR
    assert stage['bindings'][primary]in(EXECUTED_PRIMARY,proof['current_primary_SHA256'])
    for path,digest in stage['bindings'].items():
        if path!=primary:assert H((ROOT/path).read_bytes())==digest,('ISR stage dependency changed',path)
    # Do not rewrite the executed stage or pretend it used the appended file.
    return dict(passed=True,original_stage_SHA256=H(__import__('json').dumps(stage,sort_keys=True,
        separators=(',',':')).encode()),protocol=proof,
        executed_bindings_preserved=True,current_primary_append_rebound=True)


if __name__=='__main__':
    import json
    print('METADATA_ISR_PROTOCOL '+json.dumps(protocol(),separators=(',',':')),flush=True)
