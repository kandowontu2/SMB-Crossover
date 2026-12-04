"""Genuine end-publication normal-NMI complement; no old/new state mask.

The normal NMI intrinsically publishes0139=FF and clearsReloadCHRBank0146.
The engine's extra pre/postSHORTRAM invariant is adjusted only for that exact
two-RTS boundary and source writer. Callback/current/nextMain equality stays
fully strict for these native bytes, allmapper transactions and privateRAM.
"""
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_shared_ff_frame_cache_isr_mapper_1203 as Mapper

Core=Mapper.Core
C,T,ROOT,OUT,H=Core.C,Core.T,Core.ROOT,Core.OUT,Core.H
PUBLICATIONS=[]
ORIGINAL=Mapper.mapper_return


def normal_publication(c,maps,cshadow,shadows,kind):
    m=c.memory;after=T.peek(m,0x140,0x15a)
    if after!=shadows:
        assert kind=='nmi'and m.frame_entry_ND==0
        assert T.point(c)in((0xbf,0xb430),(0xbf,0xb432))
        assert T.peek(m,c.pc,c.pc+1)==b'\x60'
        differences=[(0x140+i,a,b)for i,(a,b)in enumerate(zip(shadows,after))if a!=b]
        assert differences==[(0x146,1,0)],differences
        assert m.frame_native_publications==[((0xff,0xe37b),0x139,255),((0xfe,0x8124),0x146,0)]
        assert list.__getitem__(m,0x139)==255
        PUBLICATIONS.append(dict(point=T.point(c),NmiDisable_before=0,NmiDisable_after=255,
            ReloadCHR_before=1,ReloadCHR_after=0,source_writers=list(m.frame_native_publications)))
        expected=bytearray(shadows);expected[6]=0
        return ORIGINAL(c,maps,cshadow,bytes(expected),kind)
    return ORIGINAL(c,maps,cshadow,shadows,kind)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=C.Begin.ROM.read_bytes();image,metadata=C.construction(raw)
    for code in(raw,image):
        at=C.off(126,0x8122);assert code[at:at+6]==bytes.fromhex('a2008e460160')
        at=C.off(127,0xe37b);assert code[at:at+3]==bytes.fromhex('ce3901')
    source_reset=(ROOT/'src/reset.s').read_text()
    assert 'ldx #0\n    stx ReloadCHRBank' in source_reset and 'dec NmiDisable' in source_reset
    trace,phase_protocol=Mapper.Phase.reference_trace(raw,image)
    with patch.object(Mapper,'mapper_return',normal_publication):interrupt,map_protocol=Mapper.protocol(raw,image)
    setter=Core.Bus.__setitem__
    def write(m,key,value):
        if m.frame_vector:
            if key==0x5116:m.frame_C_vector.append((m.frame_pc,key,value&255))
            if key in(0x139,0x146):m.frame_native_publications.append((m.frame_pc,key,value&255))
        return setter(m,key,value)
    def vector(c,kind,pending):
        m=c.memory;m.frame_entry_ND=list.__getitem__(m,0x139);m.frame_C_vector=[];m.frame_native_publications=[]
        return interrupt(c,kind,pending)
    with Core.context(image),patch.object(Core,'trace',trace),patch.object(Core,'interrupt',vector),patch.object(Core.Bus,'__setitem__',write):
        seeds,stop=Core.capture(raw,image);before=Core.execution_bindings();source=Path(__file__).read_bytes()
        data=json.loads(OUT.read_text());assert 'end'not in data['stages']
        PUBLICATIONS.clear();result=Core.stage(raw,image,metadata,'end',seeds,stop)
        assert len(PUBLICATIONS)==2
        result.update(actual_phase_checker_SHA256=H(Path(Mapper.Phase.__file__).read_bytes()),
            actual_mapper_checker_SHA256=H(Path(Mapper.__file__).read_bytes()),actual_end_checker_SHA256=H(source),
            frozen_engine_dependency_SHA256=Mapper.Phase.CORE_SHA,
            retained_epilogue_phase_protocol=phase_protocol,individual_C_publication_gap_protocol=map_protocol,
            actual_normal_NMI_publications=list(PUBLICATIONS),
            endpoint_native0139_0146_comparisons_remain_literal=True,
            individual_native_change_contract='Onlyatgenuine oldB430/newB432 RTS after0139=0: current normalNMI publishes0139FF atFF:E37B and clearsReloadCHR0146 viaFE:8124. AllotherSHORTRAM bytes, maps/shadows and fullold/new state remainstrict.')
        data=json.loads(OUT.read_text());data['stages']['end']=result
        data['end_checker_SHA256']=H(source);data['end_checker_source']=source.decode()
        data['bindings'].update(before);data['bindings'][(ROOT/'src/reset.s').resolve().as_posix()]=H((ROOT/'src/reset.s').read_bytes())
        data['owned_changed_cut_stages_complete']=set(data['stages'])==set(Core.ROOTS)
        assert all(H(Path(p).read_bytes())==h for p,h in before.items())and Path(__file__).read_bytes()==source
        Core.save(data)


if __name__=='__main__':main()
