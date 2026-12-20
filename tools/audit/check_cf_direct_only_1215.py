"""Run the resident verifier on the direct-run prefix without UI trials."""
import json
import sys
from pathlib import Path
import compose_cf_direct_only_1215 as R
import qualify_cf_history_cursor_1215 as Q


def interrupts(image, name):
    # PutByte and HistoryRun now enter by JMP. Failure has three instructions
    # (CLV, CLC, RTS) and no synthetic return address to discard.
    code, labels = R.Runs.program()
    at = labels['VerifyFailure'] - R.Runs.Base.S.ORIGIN
    assert code[at:at+3] == bytes.fromhex('b81860')
    probe = Q.adapt(Q.ISR, Q.ISR.one, [
        ("_,layouts=C.program();labels=layouts[1]['labels']", "labels=trial_labels"),
        ("labels['VerifyFailure']+5", "labels['VerifyFailure']+3"),
        ("labels['VerifyFailure']+4", "labels['VerifyFailure']+2"),
        ("for i in range(5)", "for i in range(3)"),
        ("if inline or wrap or failed:",
         "if inline or wrap or failed or labels['Literal']<=self.pc<=labels['PutExit']+3:"),
        ("key=(bank,mode,self.pc,ret,lo in(0,255),hi&3==0)",
         "key=(bank,mode,self.pc,ret if wrap else self.sp,inline and lo in(0,255),wrap and hi&3==0)"),
    ])
    probe.__globals__['trial_labels'] = labels
    failure = name if name in ('history','literal') else None
    result = probe(image, 'BURNS' if failure else name, failure)
    result['scope'] = 'Reached decoder instruction heads, bank/mode/stack context, wrap and failure. IRQ masked.'
    print(name, result['reached_cuts'], result['minimum_SP'], flush=True)
    return result


def history_runs():
    # Enter through the real Copy label, never JSR into the new JMP-only body.
    template = bytes((i*37+(i>>5)*13+7)&255 for i in range(65536))
    programs = (R.Runs.Base.program(), R.Runs.program())
    def one(program, count, distance, low, mode, fault, bit):
        code, labels = program
        bus = Q.History.LeafMemory(template)
        ram = bus.data
        ram[0xa000:0xa1e0] = code
        dst = 0xd100 + low
        src = dst-distance
        n = count or 256
        if mode:
            for i in range(n):
                ram[dst+i] = ram[src+i]
            if fault is not None:
                ram[dst+fault] ^= 1
        ram[0x80:0x82] = (distance-1).to_bytes(2,'little')
        ram[0x82] = bit
        ram[0x83:0x85] = dst.to_bytes(2,'little')
        ram[Q.History.Stream.MODE] = mode
        cpu = Q.History.Stream.Z.Base.NesMPU(memory=bus,pc=labels['Copy'])
        cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp = 0x53,254,count,0x30,0xe0
        cpu.stPushWord(0x5aff)
        bus.active = True
        goal = 0x5b00 if fault is not None else labels['NewOffset' if bit&128 else 'Literal']
        for _ in range(5000):
            if cpu.pc == goal:
                break
            cpu.step()
        else:
            raise AssertionError((count,distance,low,mode,fault,hex(cpu.pc)))
        assert int.from_bytes(ram[0x83:0x85],'little') == dst+(n if fault is None else fault)
        assert cpu.sp == (0xde if fault is None else 0xe0)
        assert cpu.y == (0 if fault is None else (n-fault)&255)
        if fault is not None:
            assert not cpu.p&1 and cpu.x == 254
        # On success the next Elias read overwrites A and both run entries
        # overwrite X. Compare the live state at the actual branch boundary.
        return (cpu.p,cpu.y,cpu.sp,ram[0x80:0x8a],ram[0x101+cpu.sp:0x200],
                ram[0xc000:0xe000],bus.events)
    total = faults = 0
    for count in range(256):
        n = count or 256
        for distance,low in ((1,255),(2,0),(255,127),(4095,240)):
            for mode,fault in ((0,None),(128,None),(128,0),(128,n//2),(128,n-1)):
                args = count,distance,low,mode,fault,0x25 | ((count&1)<<7)
                assert one(programs[0],*args) == one(programs[1],*args), args
                total += 1
                faults += fault is not None
    return dict(passed=True,cases=total,faults=faults)


def run(stage):
    raw = Q.Faults.T.ROM.read_bytes()
    image = R.compose(raw)
    assert R.inverse(image) == raw
    path = Path('build/global-lag-1214/dispatch.json')
    ledger = json.loads(path.read_bytes())
    group = ledger.setdefault('cf_direct_checks', {}).setdefault(Q.Faults.H(image), {})
    def save(result):
        group[stage] = dict(result, parent=R.BASE, source=Q.Faults.H(Path(R.Runs.__file__).read_bytes()))
        path.write_text(json.dumps(ledger))
    if stage == 'faults':
        save(Q.Faults.run(raw, image, save))
    elif stage == 'forms':
        forms = Q.adapt(Q.Faults.Q, Q.Faults.Q.forms, [('==1046925','==343900')])
        save(forms(raw, image, lambda rows: save(dict(rows=rows, passed=False))))
    elif stage.startswith('isr-'):
        save(interrupts(image, stage[4:]))
    elif stage == 'runs':
        save(history_runs())
    else:
        raise ValueError(stage)
    print(stage, group[stage]['passed'], flush=True)


if __name__ == '__main__':
    for stage in sys.argv[1:]:
        run(stage)
