"""Observe a genuine completed gameplay Main with pending HUD, if available.

Never set pending/HUD/cache/mode. An unavailable producer remains a gap.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,inspect,json
import qualify_music_c108_producer_histories_1225 as B

BASE='8a7ae49ece334d633923bf17e587a5fcb4ddac3e424552e327aada7601ffddee'
KEY='Music_C108_actual_pending_HUD_history_1225'
CAPTURES=[]


class PendingUnavailable(Exception):pass


def classes(active):
    Bus,Base=B.classes(active)
    class CPU(Base):
        def step(self):
            result=super().step();m=self.memory
            if isinstance(m,Bus)and not m.producer_NMI and not CAPTURES:
                idle=B.T.W.address(m.bundle,'IdleLoop')
                if(self.pc,self.sp)==(idle+12,252)and B.N.get(m,'OperMode')==1 and B.N.get(m,'OperMode_Task')==3 and B.N.get(m,'GameEngineSubroutine')==8 and m[0x6002]==18 and m[0x73ed]&128:
                    CAPTURES.append(B.R.Fork.clone(m))
            return result
    return Bus,CPU


def capture_prior(raw,name):
    CAPTURES.clear();m=B.T.Q.P.start(raw,name)
    for _ in range(32):
        if CAPTURES:break
        B.T.B.main_step(m,0,B.R.Probe.I.Hot.Main.Calls())
    if not CAPTURES:raise PendingUnavailable('No naturally completed live Pentarou Main with73EDbit7 during initializedStart+32Mains; no pending/dirty/cache/state edit made.')
    return CAPTURES[0]


def run(output):
    assert B.H(Path(B.__file__).read_bytes())==BASE
    scope=dict(vars(B));scope.update(__file__=__file__,KEY=KEY,classes=classes,capture_prior=capture_prior)
    source=inspect.getsource(B.run)
    changes=[("histories=['SMB2 MARIO','PENTAROU','ROGUE DAWN']if stage=='gameplay'else['KAMIKAZE MARIO','CELESTE MARIO','SONIC','SUPER SONIC']","histories=['PENTAROU']"),
        ('m=T.Q.P.start(raw,history)','m=capture_prior(raw,history)'),
        ('for _ in range(8):main(m,0)',"assert m[0x73ed]&128 and N.get(m,'OperMode')==1 and N.get(m,'OperMode_Task')==3"),
        ("history_kind='Existing initialized gameplay +8Main +publicTerminateGame/title'","history_kind='Genuine completed liveMain pendingHUD fork +publicTerminateGame/title (not controller-earnedGameOver)'")]
    for old,new in changes:
        assert source.count(old)==1,old;source=source.replace(old,new)
    exec(compile(source,__file__+'::pending-HUD-producer-adapter','exec'),scope)
    try:scope['run'](output,'gameplay')
    except PendingUnavailable as error:
        path=output/'receipt.json';q=json.loads(path.read_bytes())[KEY]
        q.update(available=False,availability_gap=str(error),no_synthetic_pending_state=True)
        with patch.object(B.Store,'KEY',KEY):B.Store.save(path,q)
        print('GENUINE_PENDING_HUD_UNAVAILABLE',str(error),flush=True)
        return
    path=output/'receipt.json';q=json.loads(path.read_bytes())[KEY]
    q.update(available=True,frozen_producer_observer_source_SHA256=BASE,
        capture='Passive after-instruction exactIdleLoop+12/SPFC completedMain boundary, actualMode1/task3/core8/raw18 and73EDbit7. Clone authentic currentbus; no state field overwritten.',
        no_synthetic_pending_state=True)
    with patch.object(B.Store,'KEY',KEY):B.Store.save(path,q)
    assert B.H(Path(B.__file__).read_bytes())==BASE
    print('GENUINE_PENDING_HUD_FROZEN',B.H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
