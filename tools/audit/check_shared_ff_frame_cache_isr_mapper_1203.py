"""Inherited, source-bound shadow-before-hardware C-map NMI gap.

No old/new mapper write is normalized. At two exact corresponding STA5116
instructions, old and new NMI both restore the already-published logicalC3.
All other individual-return maps, shadows and full vector events stay strict.
"""
import argparse
import ast
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_ff_frame_cache_isr_phase_1203 as Phase

Core=Phase.Core
C,T,ROOT,OUT,H=Core.C,Core.T,Core.ROOT,Core.OUT,Core.H
GAPS=[]


def mapper_return(c,maps,cshadow,shadows,kind):
    m=c.memory;after=tuple(m.rawtags)
    assert T.peek(m,0x140,0x15a)==shadows and list.__getitem__(m,0x7da1)==cshadow
    assert all(after[i]==maps[i]for i in(0,1,3))
    if after[2]==maps[2]:return True
    p=T.point(c)
    assert kind=='nmi'and p in((0xbe,0xaa41),(0xbe,0xad02))
    assert c.a==cshadow==after[2]==3 and maps[2]==0xdd
    assert T.peek(m,c.pc-5,c.pc+3)==bytes.fromhex('a9038da17d8d1651')
    assert m.frame_C_vector[-1]==((0xff,0xe407),0x5116,3)
    GAPS.append(dict(point=p,entry_C=maps[2],logical_C=cshadow,returned_C=after[2],
        next_instruction='STA5116',next_A=c.a,last_vector_C_restore=m.frame_C_vector[-1]))
    return True


def protocol(raw,image):
    assert H(Path(Core.__file__).read_bytes())==Phase.CORE_SHA
    for code,pc in((raw,0xaa41),(image,0xad02)):
        at=C.off(62,pc-5);assert code[at:at+8]==bytes.fromhex('a9038da17d8d1651')
    # ExitNMI pulls its saved logicalC and restores only thehardware view.
    for code in(raw,image):
        at=C.off(127,0xe403);assert code[at:at+7]==bytes.fromhex('688da17d8d1651')
    tree=ast.parse(Path(Core.__file__).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='interrupt')
    assertions=[n for n in node.body if isinstance(n,ast.Assert)and'tuple(m.rawtags)'in ast.unparse(n.test)]
    assert len(assertions)==1
    assertion=assertions[0];old=ast.dump(assertion.test,include_attributes=False)
    assertion.test=ast.parse('mapper_return(c,maps,cshadow,shadows,kind)',mode='eval').body
    derived=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]));ns=dict(vars(Core),mapper_return=mapper_return)
    exec(compile(derived,str(Path(__file__).resolve())+'::typed_C_publication_gap','exec'),ns)
    return ns['interrupt'],dict(passed=True,original_individual_mapper_assertion_AST_SHA256=H(old.encode()),
        derived_interrupt_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        source_C_map_gap_points=[[0xbe,0xaa41],[0xbe,0xad02]],signature='a9038da17d8d1651',
        NMI_C_restore_point=[0xff,0xe407],NMI_restore_signature='688da17d8d1651',
        mapper_write_or_value_normalizations=[],retained_all_other_individual_checks=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--stages',nargs='+',default=['head_hit','graphics_hit','end']);args=ap.parse_args()
    raw=C.Begin.ROM.read_bytes();image,metadata=C.construction(raw)
    trace,phase_protocol=Phase.reference_trace(raw,image);interrupt,map_protocol=protocol(raw,image)
    setter=Core.Bus.__setitem__
    def write(m,key,value):
        if m.frame_vector and key==0x5116:m.frame_C_vector.append((m.frame_pc,key,value&255))
        return setter(m,key,value)
    def vector(c,kind,pending):
        c.memory.frame_C_vector=[]
        return interrupt(c,kind,pending)
    with Core.context(image),patch.object(Core,'trace',trace),patch.object(Core,'interrupt',vector),patch.object(Core.Bus,'__setitem__',write):
        seeds,stop=Core.capture(raw,image);before=Core.execution_bindings();source=Path(__file__).read_bytes()
        for key in args.stages:
            assert key not in json.loads(OUT.read_text())['stages']
            GAPS.clear();result=Core.stage(raw,image,metadata,key,seeds,stop)
            result.update(actual_phase_checker_SHA256=H(Path(Phase.__file__).read_bytes()),
                actual_mapper_checker_SHA256=H(source),frozen_engine_dependency_SHA256=Phase.CORE_SHA,
                retained_epilogue_phase_protocol=phase_protocol,individual_C_publication_gap_protocol=map_protocol,
                individually_observed_source_C_gaps=list(GAPS))
            data=json.loads(OUT.read_text());assert data['source_SHA256']==Phase.CORE_SHA
            data['stages'][key]=result;data['mapper_checker_SHA256']=H(source);data['mapper_checker_source']=source.decode()
            data['mapper_protocol']=map_protocol;data['bindings'].update(before)
            data['owned_changed_cut_stages_complete']=set(data['stages'])==set(Core.ROOTS)
            assert all(H(Path(p).read_bytes())==h for p,h in before.items())and Path(__file__).read_bytes()==source
            Core.save(data)


if __name__=='__main__':main()
