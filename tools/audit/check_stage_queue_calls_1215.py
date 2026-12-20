"""Trace the real menu-to-stage caller and cut the relocated music request."""
from unittest.mock import patch
import sys
import qualify_lives_ready_1215 as q
import study_stage_tokens_1215 as trial


def interrupt(c, kind, switches):
    t = q.T
    m = q.ISR.clone(c.memory)
    assert q.N.get(m, 'NmiDisable') == 255 and not c.p & 4
    cpu = q.N.NesMPU(memory=m, pc=c.pc)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp = c.a,c.x,c.y,c.p,c.sp
    def state():
        return (t.regs(cpu), t.peek(m,0x101+c.sp,0x200), t.peek(m,0x15a,0x17b),
                q.ISR.loan(m), tuple(m.rawtags[:3]), m.upper, tuple(m.chr_latches))
    before = state()
    old, request = m.rawtags[3], m[0x101]
    cpu.irq() if kind == 'IRQ' else cpu.nmi()
    minimum = cpu.sp
    for _ in range(200000):
        if (cpu.pc,cpu.sp) == (c.pc,c.sp):
            break
        assert m[cpu.pc]
        minimum = min(minimum,cpu.sp)
        cpu.step()
    else:
        raise AssertionError('ISR did not resume')
    assert before == state() and not m.blocked, (kind,hex(c.pc))
    writes = [(hex(a),v) for a,v in m.joint_io_writes if a in (0x2006,0x2007,0x4014)]
    if kind == 'IRQ':
        assert all(a == '0x2006' for a,v in writes), writes
    else:
        assert not writes, (kind,hex(c.pc),old,m.rawtags[3],request,m[0x101],len(writes),writes[:12])
    if old != m.rawtags[3]:
        # The music driver can switch E on consumption of an area request.
        # Require a matching parent transition and identical sound writes.
        assert kind == 'NMI' and request and m[0x101] == 0 and c.pc < 0xe000
        audio = tuple((a,v) for a,v in m.joint_io_writes if 0x4000<=a<=0x4015 or 0x5000<=a<=0x5015)
        switches.add((old,m.rawtags[3],request,audio))
    return minimum


def observe(image, name, cuts):
    _, m = q.capture(image, name)
    events = []
    minimum = 255
    heads = []
    switches = set()
    class CPU(q.F.CurrentAuditCPU):
        def step(self):
            nonlocal minimum
            if self.memory is m and (self.pc == 0xb64a or 0x8782 <= self.pc < 0x8798 or self.pc == 0x8d8b):
                bank, pc = q.T.point(self)
                if bank == (0x83 if pc == 0xb64a else 0xfe):
                    assert m[0x771] == 1
                    heads.append(pc)
                    if pc in (0xb64a, 0x8782, 0x8d8b):
                        events.append((hex(pc), m[0x773], m[0x73f], m[0x725], m[0x779]))
                    if cuts:
                        for kind in ('IRQ','NMI'):
                            minimum = min(minimum, interrupt(self, kind, switches))
            return super().step()
    with q.T.context(), patch.object(q.T.B.Profile,'normal_nmi',q.F.P.normal_nmi), \
            patch.object(q.N,'NesMPU',CPU), patch.object(q.T.Q.P.O.UI.F,'NesMPU',CPU):
        for i in range(260):
            q.T.B.main_step(m, 0, q.I.Hot.Main.Calls())
            if m[0x773] == 3:
                break
        else:
            raise AssertionError(name)
        immediate = tuple(m.rawtags)
        q.T.B.main_step(m, 0, q.I.Hot.Main.Calls())
        print('Before first stage update', immediate, 'after', tuple(m.rawtags), flush=True)
    print(name, events, 'final', m[0x725], m[0x779], 'cuts', len(heads)*2 if cuts else 0, minimum, flush=True)
    return events, (m[0x725],m[0x779],m[0x71d],m[0x773],m[0x73f],tuple(m.rawtags),tuple(m.chr_latches),switches)


def check(raw, image, name):
    old, a = observe(raw, name, True)
    new, b = observe(image, name, True)
    assert a == b and a[0] == 1, (name,a,b)
    assert [e[0] for e in old] == ['0xb64a','0x8782','0x8d8b']
    assert [e[0] for e in new] == ['0xb64a','0x8d8b','0x8782']
    assert old[0] == new[0] and old[1] == new[2]
    assert all(e[3] == 0 for e in old+new)


if __name__ == '__main__':
    raw = q.I.ROM.read_bytes()
    image = trial.compose(raw)
    assert trial.inverse(image) == raw
    for name in (s for s in sys.argv[1:] if not s.startswith('--')):
        check(raw,image,name)
