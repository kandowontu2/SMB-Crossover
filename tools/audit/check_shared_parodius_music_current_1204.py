"""Compact strict source execution of the unqualified complete music image.

One aggregate. No ROM/capture/emulator writer. APIcueGround1 is explicit after
genuine cold/menu/Start; hardware DMC timing and allscene coverage are gates.
"""
import argparse
from collections import deque
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_shared_parodius_music_current_1204 as C
import check_shared_empty_sfx_mix_1202 as T
import port_parodius_ordered_music_1203 as P

ROOT=C.ROOT;OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'
H=lambda data:sha256(data).hexdigest()


class AudioCPU(T.AuditCPU):
    last=None
    history=deque(maxlen=48)
    def step(self):
        m=self.memory;here=T.point(self)
        type(self).last=self
        type(self).history.append((*here,self.sp,self.a,self.x,self.y,self.p))
        if getattr(m,'pa23_trace',False):
            m.pa23_last=(*here,self.sp,self.a,self.x,self.y,self.p)
            if here==(0xab,m.pa23_symbols['OM23Tick']):m.pa23_ticks+=1
            if here==(0xab,m.pa23_symbols['OM23WriteApu']):m.pa23_events.append((0x4000+self.x,self.a))
            if here==(0xab,0xf062):m.pa23_universal+=1
        return super().step()


def source_rows(name):
    component=C.Data.inputs()[0];row=next(row for row in component['themes']if row['name']==name)
    stream=next(row for row in row['compiled_streams']if row['kind']=='intro')
    return P.decode(P.unlz(bytes.fromhex(stream['data']),stream['raw_bytes']))[0]


def smoke(image,name,frames=3):
    m=T.Q.P.start(image,name)
    m.pa23_symbols=C.Data.actual_program()[0]['symbols'];m.pa23_trace=True
    m.pa23_ticks=0;m.pa23_events=[];m.pa23_universal=0
    # Declared source API world cue, rather than invented song IDs or patches
    # to physics/menu/owner/header state. The actualStart earned identity.
    T.N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
    expected=source_rows(name);rows=[]
    for i in range(frames):
        m.pa23_events=[];before=m.pa23_ticks
        cycles=T.normal_nmi(m)
        assert m.pa23_ticks==before+1,('Expected one sourceTick',name,i,m.pa23_ticks,before,m.pa23_last)
        assert m.pa23_events==list(expected[i]),('Ordered original source events',name,i,m.pa23_events,expected[i])
        assert T.N.get(m,'XgAudioCharacter')==0xf0
        assert not(T.N.get(m,'XgAudioStatus')&128)
        rows.append(dict(frame=i,NMI_CPU_cycles=cycles,logical_ordered_APU_events=m.pa23_events,
                         E_tag=m.rawtags[3],owner=T.N.get(m,'XgAudioCharacter')))
    return dict(passed=True,name=name,frames=rows,actual_selected=T.N.get(m,'SelectedCharacter'),
        variant=T.N.get(m,'VvVariant'),source_API_Ground1_after_genuine_cold_Start=True,
        strict_official_CPU=True,hardware_DMC_not_modeled=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--names',nargs='+',default=['PENTAROU','OCTOPUS','TWINBEE']);args=ap.parse_args()
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image,journal=C.construction(raw)
    assert C.inverse(image)==raw
    q=dict(passed=False,source_qualified=False,host_integration_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,ROM_files=0,Mesen=False,
        construction=dict(passed=True,inverse_exact=True,journal=C.describe(raw)),stages={},
        source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in
                      (Path(__file__),Path(C.__file__),Path(T.__file__),Path(C.Data.__file__),Path(C.Helpers.__file__))})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save();print('PARODIUS_CONSTRUCTED '+json.dumps(dict(candidate_SHA256=H(image),inverse=True)),flush=True)
    try:
        with T.context(),patch.object(T.N,'NesMPU',AudioCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',AudioCPU):
            for name in args.names:
                q['stages'][name]=smoke(image,name);save()
                print('PARODIUS_SOURCE_SMOKE '+json.dumps(dict(name=name,passed=True)),flush=True)
        q['passed']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        c=AudioCPU.last
        if c is not None:
            q['failure']['CPU']=dict(PC=c.pc,SP=c.sp,A=c.a,X=c.x,Y=c.y,P=c.p,
                tags=c.memory.rawtags,history=list(AudioCPU.history))
        save();raise
    save();print('PARODIUS_SOURCE_SMOKE_DONE '+json.dumps(dict(passed=True,
        receipt_SHA256=H(args.output.read_bytes()),source_qualified=False)),flush=True)


if __name__=='__main__':main()
