"""Apply the direct-run regression suite to the short gamma decoder."""
import sys
from types import SimpleNamespace
from unittest.mock import patch
import check_cf_direct_only_1215 as check
import study_cf_short_gamma_1215 as trial

BASE='8af0efdcf440797ed04345a06db0559fb0d260c47973b8891a961791e1168426'
IMAGE='40011eb0cbd9a3106c73bd2dca81461a49eff5d480923f7f988f247a9b253b3d'
Q=check.Q
R=SimpleNamespace(BASE=BASE,compose=trial.compose,inverse=trial.inverse,__file__=trial.__file__,
    Runs=SimpleNamespace(program=trial.program,Base=trial.base,__file__=trial.__file__))

def verify(stage):
    raw=Q.Faults.T.ROM.read_bytes()
    assert Q.Faults.H(raw)==BASE and Q.Faults.H(trial.compose(raw))==IMAGE
    prior=Q.ISR.Prior
    probe=Q.adapt(prior,prior.probe,[('assert(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches))==maps',
        '''actual=(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches))
    if c.pc==0xa05a:
        # The preceding STA updated CurrentBankC. Busy NMI maps that
        # shadow early. The interrupted STA must converge on the same tag.
        assert bytes(m[k] for k in range(0xa057,0xa05d))==bytes.fromhex('8da17d8d1651')
        assert original.a==m[0x7da1] and original.a in (1,2,3)
        expected=list(maps[0])
        expected[2]=original.a
        assert actual==(tuple(expected),*maps[1:])
        if variant=='actual':
            control=Clone.clone(original.memory)
            sibling=CPU(memory=control,pc=c.pc)
            sibling.a,sibling.x,sibling.y,sibling.sp,sibling.p=c.a,c.x,c.y,c.sp,c.p
            sibling.step()
            resumed=Clone.clone(m)
            replay=CPU(memory=resumed,pc=c.pc)
            replay.a,replay.x,replay.y,replay.sp,replay.p=c.a,c.x,c.y,c.sp,c.p
            replay.step()
            assert T.regs(replay)==T.regs(sibling) and replay.pc==0xa05d
            assert resumed.rawtags==control.rawtags and tuple(resumed.rawtags)==tuple(expected)
    else:
        assert actual==maps,(hex(c.pc),maps,actual,m[0x7da1])''')])
    with patch.object(check,'R',R),patch.object(prior,'probe',probe):
        history=Q.adapt(check,check.history_runs,[('R.Runs.Base.program()', 'installed.program()')])
        history.__globals__['installed']=trial.runs
        interrupts=Q.adapt(check,check.interrupts,[("labels['Literal']<=","labels['Run']<=")])
        with patch.object(check,'history_runs',history),patch.object(check,'interrupts',interrupts):
            Q.adapt(check,check.run,[('343900','105702')])(stage)

if __name__=='__main__':
    for stage in sys.argv[1:]:
        verify(stage)
