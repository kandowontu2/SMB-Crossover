"""Exact complete Main scopes for the source-owned FF draw transport rewrite.

The observation hook records actual completed SFC frames. Three removed old
5115 writes are identified within each selected22 scope, never by a broad I/O
mask. Retired stack history remains explicit for the independent reader gate.
"""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import check_shared_ff_hot_draw_callback_1203 as B
import check_shared_ff_hot_draw_callbacks_1203 as F

C,T=B.C,B.T
H=lambda q:sha256(q).hexdigest()
SOURCE=Path(__file__).read_bytes()
FF=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
CONTROLS=('RASH','ZITZ','BASS','ROLL','MARIO','MINI MARIO','SONIC','PRINCE PERSIA')
PHASES=(('idle',0,18),('Right',1,4),('A',128,2),('B',64,2),('release',0,2))


def reset(m):
    assert not getattr(m,'hot_pending',[]),'Cannot clear an unfinished callback'
    m.hot_pending=[];m.hot_scopes=[];m.hot_removed=set()


def at_step(c):
    m=c.memory
    if not hasattr(m,'joint_io_writes'):return
    if not hasattr(m,'hot_pending'):reset(m)
    for item in tuple(m.hot_pending):
        if(c.pc,c.sp)!=item['stop']:continue
        indexed=[(i,v)for i,(a,v)in enumerate(m.joint_io_writes[item['begin']:],item['begin'])if a==0x5115]
        values=[v for i,v in indexed]
        assert m.rawtags[1]==item['saved']and list.__getitem__(m,0x145)==item['saved']
        removed=()
        if item['owner']==22:
            if H(m.bundle['raw'])==C.PARENT:
                assert values[:2]==[0xfc,0xcf]and values[-2:]==[0xcf,item['saved']],values
                removed=(indexed[0][0],indexed[1][0],indexed[-2][0]);assert len(set(removed))==3
                m.hot_removed.update(removed)
            else:
                assert H(m.bundle['raw'])==C.CANDIDATE
                assert values[0]==0xbe and values[-1]==item['saved'],values
        m.hot_scopes.append(dict(owner=item['owner'],entry=item['entry'],stop=item['stop'],
            saved=item['saved'],maps=values,removed=[m.joint_io_writes[i]for i in removed],
            cycles=c.processorCycles-item['cycle'],endpoint=T.regs(c)))
        m.hot_pending.remove(item)
    if T.point(c)!=(C.TAG,C.START):return
    assert not m.hot_pending,'The frontend cannot recursively enter itself'
    stop,saved=B.callback_stop(c)
    m.hot_pending.append(dict(begin=len(m.joint_io_writes),entry=T.regs(c),stop=stop,
        saved=saved,owner=list.__getitem__(m,0x6002),cycle=c.processorCycles))


@contextmanager
def observation():
    old_step=T.AuditCPU.step;old_clear=T.J.clear
    def step(c):at_step(c);return old_step(c)
    def clear(m):old_clear(m);reset(m)
    with patch.object(T.AuditCPU,'step',step),patch.object(T.J,'clear',clear):yield


class Trace(T.Trace):
    def run(self,c,stop):
        T.execute(c,stop)
        at_step(c)
        self.end=T.regs(c);c.memory.joint_last_Main=self.end


def compare(a,z,label,endpoints):
    assert not a.hot_pending and not z.hot_pending,(label,'Unfinished callback')
    assert len(a.hot_scopes)==len(z.hot_scopes),(label,'Actual callback count')
    removed=[]
    for old,new in zip(a.hot_scopes,z.hot_scopes):
        for key in('owner','entry','stop','saved','endpoint'):
            assert old[key]==new[key],(label,key,old[key],new[key])
        maps=list(old['maps'])
        if old['owner']==22:
            assert maps[:2]==[0xfc,0xcf]and maps[-2:]==[0xcf,old['saved']]
            maps=maps[2:];del maps[-2]
            assert old['removed']==[(0x5115,0xfc),(0x5115,0xcf),(0x5115,0xcf)]
            removed.extend(old['removed'])
        else:assert not old['removed']and not new['removed']
        assert maps==new['maps'],(label,'Every retained mapping',old,new)
    original=a.joint_io_writes
    try:
        a.joint_io_writes=[v for i,v in enumerate(original)if i not in a.hot_removed]
        T.equal(a,z,label,endpoints)
    finally:a.joint_io_writes=original
    sp=endpoints[0][4]
    cells=[i for i in range(0x17b,0x200)if list.__getitem__(a,i)!=list.__getitem__(z,i)]
    assert all(i<=0x100+sp for i in cells),(label,'All differences retired',cells,sp)
    return cells,removed


def qualify(raw,name='FF FIGHTER'):
    image=C.compose(raw);pending=set();hist=Counter();samples=[]
    with observation(),T.context(),patch.object(T.J.Scan,'CompleteMain',Trace),\
            patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        models=[T.Q.P.start(code,name)for code in(raw,image)]
        cold_end=[m.joint_last_Main for m in models]
        cells,removed=compare(*models,(name,'Separate cold/menu/Start'),cold_end)
        pending.update(cells)
        cold=dict(endpoints=cold_end,retired=cells,callbacks=len(models[0].hot_scopes),removed=removed)
        for phase,pad,count in PHASES:
            for update in range(count):
                traces=[Trace(),Trace()];cost=[]
                for m,tr in zip(models,traces):
                    T.clear(m);cost.append(T.B.main_step(m,pad,tr))
                cells,removed=compare(*models,(name,phase,update),[tr.end for tr in traces])
                pending.update(cells)
                assert cost[0][1]==cost[1][1],(name,phase,update,'NMI cost unchanged',cost)
                saving=cost[0][0]-cost[1][0];hist[saving]+=1
                scopes=models[0].hot_scopes
                samples.append(dict(phase=phase,update=update,Main=[q[0]for q in cost],NMI=cost[0][1],
                    saving=saving,callbacks=len(scopes),selected22_callbacks=sum(q['owner']==22 for q in scopes),
                    removed_mapper_events=removed,retired=cells,
                    callback_cycles=[[q['cycles']for q in m.hot_scopes]for m in models]))
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),name=name,pairs=len(samples),
        separate_cold_menu_Start_images=2,cold=cold,samples=samples,cycle_saving_histogram=dict(hist),
        actual_callback_count=sum(q['callbacks']for q in samples),
        full_AXYP_PC_SP_0100_017A_live_stack_all_private_RAM_ordered_IO_PPU_OAM=True,
        exact_3_mapper_removals_per_completed_selected22_scope=True,other_IO_all_strict=True,
        retired_pending_union=sorted(pending),future_stack_reader_gate_required=True,
        observed_retired_history_not_claimed_overwritten=True,
        source_CPU_only=True,Mesen=False,ROM_files=0,output_files=0,
        timing='Frozen py65 DECabs3 rather than6 retained equally. This frontend adds/removes no DECabs; source deltas separate from native cadence.',
        source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,B.__file__,F.__file__,C.__file__)})


def flush(name,result,before):
    assert Path(__file__).read_bytes()==SOURCE
    assert all(H(Path(p).read_bytes())==h for p,h in before.items())
    data=json.loads(F.OUTPUT.read_text());assert data['candidate_SHA256']==C.CANDIDATE
    assert name not in data['stages'],'Completed stage is immutable'
    data['stages'][name]=dict(result=result,executed_checker_SHA256=H(SOURCE),
        executed_checker_source=SOURCE.decode(),bindings=before,pre_post_python_dependencies_verified=True)
    with F.OUTPUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FF_HOT_MAIN_STAGE '+json.dumps(dict(stage=name,SHA256=H(F.OUTPUT.read_bytes()),
        bytes=F.OUTPUT.stat().st_size,pairs=result['pairs'],histogram=result['cycle_saving_histogram'])),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--names',nargs='+',default=['FF FIGHTER'])
    args=parser.parse_args();raw=B.parent_input()
    for name in args.names:
        before=F.bindings();result=qualify(raw,name);flush('Main_'+name.replace(' ','_'),result,before)
