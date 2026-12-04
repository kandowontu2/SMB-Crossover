"""Current6fd1 five-family steady Main/NMI exclusive cost inventory.

One aggregate only; no component, emulator, controller or global CPU changes.
Counters alone correct DECabs to6. Native DMA/DMC phase/cadence is not modeled.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import study_shared_frame_cache_costs_1203 as P
import compose_shared_sonic_point_read_1204 as C

ROOT=C.ROOT
OUT=ROOT/'build/shared-wwf-constant-services-1204/receipt.json'
NAMES=('MARIO','MINI MARIO','FF FIGHTER','SONIC','HULK HOGAN')
H=lambda b:sha256(b).hexdigest()


def characterize(raw,name):
    assert H(raw)==C.CANDIDATE
    with P.T.context(),patch.object(P.T.B.Profile,'normal_nmi',P.normal_nmi):
        m=P.T.Q.P.start(raw,name)
        for _ in range(16):P.T.B.main_step(m,0,P.T.Trace())
        samples=[]
        for phase,pad in(('idle',0),('Right',1)):
            assert all(P.T.N.get(m,'Enemy_Flag',i)==0 for i in range(6))
            P.NMI_RECORDS=[];P.T.clear(m);tr=P.Cost('Main');main,nmi=P.T.B.main_step(m,pad,tr)
            assert len(P.NMI_RECORDS)==1 and P.NMI_RECORDS[0]['model_cycles']==nmi
            samples.append(dict(phase=phase,Main=tr.result(limit=100),NMI=P.NMI_RECORDS[0],
                ObjectMetasprite=[P.T.N.get(m,'ObjectMetasprite',i)for i in range(24)],
                position=[P.T.N.get(m,k)for k in('Player_X_Position','Player_PageLoc','Player_Y_Position')]))
        P.NMI_RECORDS=None
    return dict(passed=True,name=name,warm_idle_updates=16,samples=samples)


def bindings():
    paths={Path(__file__).resolve()}
    paths.update(Path(m.__file__).resolve()for m in tuple(sys.modules.values())
        if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
        and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts))
    return {str(p):H(p.read_bytes())for p in sorted(paths)}


def main():
    raw=C.ROM.read_bytes();assert H(raw)==C.CANDIDATE
    if OUT.exists():
        data=json.loads(OUT.read_text());assert not data['passed'] and data['source_SHA256']==H(Path(__file__).read_bytes())
    else:data=dict(passed=False,source_CPU_only=True,Mesen=False,current_SHA256=H(raw),
        rows={},planned_names=list(NAMES),source_SHA256=H(Path(__file__).read_bytes()),ROM_files=0,output_files=1,
        scope='Actual separate cold/menu/Start,16idle warm updates then oneidle/oneRight Main and scheduled normalNMI per family. Exclusive costs partition instructions; inclusive children overlap. No asynchronous IRQ, hardware DMA/DMC stalls/native cadence/FPS claim; no proposed/runtime optimization.')
    for name in NAMES:
        if name in data['rows']:continue
        data['rows'][name]=characterize(raw,name);new=bindings()
        for path,digest in data.get('bindings',{}).items():assert new.get(path,digest)==digest
        data['bindings']=new;data['passed']=set(data['rows'])==set(NAMES)
        OUT.parent.mkdir(exist_ok=True)
        with OUT.open('w',encoding='utf-8',newline='\n')as stream:json.dump(data,stream,separators=(',',':'));stream.write('\n')
        print('COMMON_PROFILE '+json.dumps(dict(name=name,completed=list(data['rows']),
            Main=[s['Main']['cycles']for s in data['rows'][name]['samples']],
            NMI=[s['NMI']['cycles']for s in data['rows'][name]['samples']],receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
