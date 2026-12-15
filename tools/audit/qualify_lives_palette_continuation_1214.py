"""Actual lives-to-stage continuation, including palette/CHR loan checks."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_lives_menu_portraits_1214 as Q

H=lambda b:sha256(b).hexdigest()
T=Q.I.T

def state(m):
    return {n:T.N.get(m,n)for n in('OperMode','OperMode_Task','GameEngineSubroutine','ScreenRoutineTask',
        'ScreenTimer','Player_X_Position','Player_Y_Position','NumberofLives','PlayerStatus')}

def one(raw,name):
    old,a=Q.fixture(raw,name,False);new,b=Q.fixture(raw,name,True)
    rows=[];first=None;enemy=None;violations=[]
    with T.context(),patch.object(T.B.Profile,'normal_nmi',Q.I.Hot.normal_nmi):
        for step in range(300):
            ready=all((T.N.get(m,'OperMode'),T.N.get(m,'OperMode_Task'),T.N.get(m,'GameEngineSubroutine'),T.N.get(m,'Player_Y_Position'))==(1,3,8,176)for m in(a,b))
            if ready and first is None:first=step
            pad=1 if first is not None else 0
            for m in(a,b):T.B.main_step(m,pad,Q.I.Hot.Main.Calls())
            if first is None:continue
            palette0,palette1=bytes(a.vram[0x3f00:0x3f20]),bytes(b.vram[0x3f00:0x3f20])
            maps0,maps1=list(a.chr_latches),list(b.chr_latches)
            if palette0!=palette1 or maps0!=maps1:
                violations.append(dict(step=step,palette=[palette0.hex(),palette1.hex()],CHR=[maps0,maps1],state=[state(a),state(b)]))
                break
            assert state(a)==state(b),(name,'native state',state(a),state(b))
            assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),(name,'actor/music continuation',step)
            if any(T.N.get(a,'Enemy_Flag',i)for i in range(6)):
                enemy=step;break
            if step-first>=160:break
    return dict(passed=first is not None and not violations,first_gameplay_update=first,first_enemy_update=enemy,
        terminal=[state(a),state(b)],violations=violations,actual_menu_Start_lives_and_stage=True,
        scope='Paired actual first-lives continuation with original Main/NMI and real parser; no position/health/pose override. Full32palette and12CHRslot comparison at firststage and until firstenemy or160walkupdates.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('names',nargs='*');a=ap.parse_args()
    raw=Q.I.ROM.read_bytes();path=a.output/'receipt.json';allq=json.loads(path.read_bytes());key='lives_menu_stage_continuation_1214'
    q=allq.get(key)
    if q is None or q['ROM_SHA256']!=H(raw):q=dict(ROM_SHA256=H(raw),rows={})
    q.update(source_SHA256=H(Path(__file__).read_bytes()),bridge_source_SHA256=H(Path(Q.Bridge.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    allq[key]=q
    for name in a.names or Q.NAMES:
        q['rows'][name]=one(raw,name);path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
        print('LIVES_STAGE',name,json.dumps(q['rows'][name],separators=(',',':')),flush=True)
if __name__=='__main__':main()
