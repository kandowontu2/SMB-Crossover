"""Qualify public flags and actual interrupts after retiring internal V clears."""
from types import SimpleNamespace
import json
from pathlib import Path
import check_cf_short_gamma_1215 as old
import study_cf_overflow_1215 as trial

Q = old.Q
raw = Q.Faults.T.ROM.read_bytes()
image = trial.compose(raw)
R = SimpleNamespace(BASE=Q.Faults.H(raw), compose=trial.compose, inverse=trial.inverse,
    __file__=trial.__file__, Runs=SimpleNamespace(program=trial.program,
        Base=trial.parent.base, __file__=trial.__file__))
code, labels = trial.program()
publish = 0xa000 + code.index(bytes.fromhex('8da17d8d1651'), labels['Run']-0xa000) + 3


def run(stage):
    check = old.check
    path = Path('build/global-lag-1214/dispatch.json')
    def save(result):
        # Reload at commit time so a long source check preserves newer native
        # receipts in the shared aggregate.
        ledger = json.loads(path.read_bytes())
        group = ledger.setdefault('cf_direct_checks', {}).setdefault(Q.Faults.H(image), {})
        group[stage] = dict(result, parent=R.BASE,
            source=Q.Faults.H(Path(trial.__file__).read_bytes()))
        path.write_text(json.dumps(ledger))
    if stage == 'faults':
        save(Q.Faults.run(raw, image, save))
    elif stage == 'forms':
        forms = Q.adapt(Q.Faults.Q, Q.Faults.Q.forms, [('==1046925', '==34524')])
        save(forms(raw, image, lambda rows: save(dict(rows=rows, passed=False))))
    elif stage == 'runs':
        save(check.history_runs())
    elif stage.startswith('isr-'):
        save(check.interrupts(image, stage[4:]))
    else:
        raise ValueError(stage)
    print(stage, 'passed', flush=True)


def verify(stage):
    check = Q.adapt(old, old.verify, [
        ('0xa05a', hex(publish)),
        ('0xa057,0xa05d', f'{hex(publish-3)},{hex(publish+3)}'),
        ('0xa05d', hex(publish+3)),
        ("history.__globals__['installed']=trial.runs", "history.__globals__['installed']=trial.parent"),
        ("history=Q.adapt(check,check.history_runs,[('R.Runs.Base.program()', 'installed.program()')])",
         """history=Q.adapt(check,check.history_runs,[
            ('R.Runs.Base.program()', 'installed.program()'),
            ('return (cpu.p,cpu.y,cpu.sp,',
             'return (cpu.p if fault is not None else cpu.p & ~0x40,cpu.y,cpu.sp,')])"""),
        ("Q.adapt(check,check.run,[('343900','105702')])(stage)", "run(stage)"),
    ])
    check.__globals__.update(trial=trial, R=R, BASE=R.BASE, IMAGE=Q.Faults.H(image), run=run)
    check(stage)


if __name__ == '__main__':
    import sys
    for stage in sys.argv[1:]:
        verify(stage)
