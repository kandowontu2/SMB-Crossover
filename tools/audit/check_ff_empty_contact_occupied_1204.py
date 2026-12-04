"""Genuine source-controller enemy spawning and occupied Main continuations."""
import argparse
from collections import Counter
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import check_ff_empty_contact_models_1204 as M

C,T,ROOT,OUT,H=M.C,M.T,M.ROOT,M.OUT,M.H


def qualify(raw,image,name,mode):
    models=[T.Q.P.start(code,name)for code in(raw,image)]
    for m in models:T.N.put(m,CrossoverBehaviorVersion=mode)
    hist=Counter();first=None;occupied=[];retired=set();count=0
    for update in range(280):
        ends=[];costs=[]
        for m in models:
            T.clear(m);trace=T.Trace();cost,_=T.B.main_step(m,1 if first is None else 0,trace)
            ends.append(trace.end);costs.append(cost)
        cells=M.equal(models,raw,image,(name,mode,'natural_enemy',update),ends)
        retired.update(cells);saved=costs[0]-costs[1];hist[saved]+=1;count+=1
        flags=[T.N.get(models[0],'Enemy_Flag',i)for i in range(6)]
        if any(flags):
            row=dict(update=update,enemy_flags=flags,
                enemy_IDs=[T.N.get(models[0],'Enemy_ID',i)for i in range(6)],
                player_world_X=T.N.get(models[0],'Player_PageLoc')*256+T.N.get(models[0],'Player_X_Position'),
                saved=saved)
            if first is None:first=row
            occupied.append(row)
        if first is not None and update>=first['update']+8:break
    assert first is not None,('No genuine source enemy spawn within bound',name,mode,count)
    assert len(occupied)>=2,(name,mode,occupied)
    return dict(passed=True,name=name,behavior_mode=mode,Main_pairs=count,
        genuine_controller_Right_then_release=True,no_enemy_or_owner_state_injection=True,
        first_genuine_enemy=first,occupied_samples=occupied,
        source_cycle_saving_histogram=dict(sorted(hist.items())),
        retired_cells=[f'{p:04X}'for p in sorted(retired)],
        remaining_unwritten_unread=[sorted(m.ff_dead)for m in models],
        mirror_normalized_dead_read_before_overwrite=[m.ff_dead_reads for m in models])


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--names',nargs='+',default=['FF FIGHTER'])
    ap.add_argument('--modes',nargs='+',type=int,default=[0,1]);args=ap.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);q=json.loads(OUT.read_bytes())
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    with T.context(),patch.object(T.W,'ControllerBus',M.WatchBus):
        for name in args.names:
            for mode in args.modes:
                stage=f'occupied_{name}_{mode}';assert stage not in q['stages']
                try:
                    row=qualify(raw,image,name,mode);q['stages'][stage]=row
                    q.setdefault('stage_sources',{})[stage]={p.relative_to(ROOT).as_posix():H(p.read_bytes())
                        for p in(Path(__file__),Path(M.__file__),Path(C.__file__),Path(T.__file__))}
                except Exception as error:q['failure']=dict(stage=stage,type=type(error).__name__,message=str(error));save();raise
                save();print('FF_EMPTY_OCCUPIED '+json.dumps(dict(name=name,mode=mode,Main_pairs=row['Main_pairs'],
                    first=row['first_genuine_enemy'],saved=row['source_cycle_saving_histogram'],
                    receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
