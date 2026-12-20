"""In-memory font-slice fixture preserving the original return and live cells."""
from unittest.mock import patch
from pathlib import Path
import json
import study_jay_inner_slice_1215 as old
import study_jay_pending_current_1215 as current
from qualify_cf_history_cursor_1215 import adapt


def kernel():
    make = adapt(old, old.kernel, [
        (' lda $09\n pha\n', ' lda $09\n pha\n txa\n pha\n'),
        ('Return:\n pla\n sta $09', 'Return:\n pla\n tax\n pla\n sta $09'),
        ('Finish:\n lda $03\n bne Failed\n', 'Finish:\n lda $03\n bne Failed\n sta $c038\n'),
        (' sta $07\n jsr Fetch', ' sta $07\n sta $c03a\n jsr Fetch'),
    ])
    code, labels = make()
    assert len(code) <= 257
    return code, labels


def integrated():
    p = current.pending
    s = p.Inputs.S
    raw = s.T.ROM.read_bytes()
    image = current.compose(raw)
    code, labels = kernel()
    print('kernel', len(code), labels, flush=True)
    completed = []
    models = []
    returns = {}
    results = []
    BaseCPU, BaseBus = s.CPU, s.Bus
    context_labels = p.program()[1]

    class Bus(BaseBus):
        overlay = False
        def note(self, at, kind):
            if isinstance(at, int) and at in getattr(self, 'watch', {}):
                tag, pc = self.trace_point
                copying = tag == 1 and (context_labels['SaveSmc'] <= pc < context_labels['SaveSmc']+9 or
                                        context_labels['LoadSmc'] <= pc < context_labels['LoadSmc']+9)
                if not copying:
                    assert kind == 'write', ('Live far-call temporary read', hex(at), tag, hex(pc))
                    self.first_access[at] = (kind, tag, pc)
                    del self.watch[at]
        def __getitem__(self, at):
            self.note(at, 'read')
            if isinstance(at, int) and 0xd000 <= at < 0xd000+len(code) and self.rawtags[2] == 2 and self.overlay and self.jay_active:
                return code[at-0xd000]
            return super().__getitem__(at)
        def __setitem__(self, at, value):
            self.note(at, 'write')
            return super().__setitem__(at, value)

    class CPU(BaseCPU):
        def step(self):
            m = self.memory
            m.trace_point = (m.rawtags[(self.pc-0x8000)//8192] if self.pc >= 0x8000 else 0, self.pc)
            if self.pc == 0xd000 and m.rawtags[2] == 2 and m.jay_active:
                assert bytes(m.ram[2][0x38:0x3d]) == bytes(5)
                if isinstance(m, Bus):
                    m.overlay = True
            if self.pc == 0xb8e6 and m.rawtags[1] == 1 and m.jay_active:
                item = (s.T.regs(self), bytes(m.ram[2][0x38:0x3d]),
                        bytes(m.ram[3][:2240]), bytes(m[0x15a:0x17b]), bytes(m[0x101+self.sp:0x200]),
                        bytes(m[3:10]))
                if isinstance(m, Bus) and m.overlay:
                    assert item[:3] == returns[name][:3] and item[4:] == returns[name][4:]
                    different = {0x15a+i for i,(a,b) in enumerate(zip(item[3], returns[name][3])) if a != b}
                    assert different == {0x162, 0x16c, 0x16d}
                    m.watch = dict.fromkeys(different)
                    m.first_access = {}
                    completed.append(name)
                    models.append(m)
                    m.overlay = False
                else:
                    returns[name] = item
            return super().step()

    def timing(spans, slow, pages):
        inner = spans[pages[0]-1:pages[0]-1+2240//old.QUOTA]
        assert not slow and len(spans) < 322
        print(name, 'max', max(spans), 'inner', max(inner), 'quanta', len(spans), flush=True)

    for name in ('JAY MCCRAY', 'STEVE HERMANN'):
        with patch.object(s, 'CPU', CPU):
            baseline = p.early(image, name, expected=current.reference()[2]['decoded'])
        with patch.object(s, 'CPU', CPU), patch.object(s, 'Bus', Bus):
            result = p.early(image, name, expected=current.reference()[2]['decoded'], inner_fixture=timing)
            assert models[-1].watch == {} and set(models[-1].first_access) == {0x162, 0x16c, 0x16d}
            print(name, 'dead transports', models[-1].first_access, flush=True)
            results.append(dict(name=name, baseline_max_cycles=max(baseline['spans']),
                sliced_max_cycles=max(result['spans']), sliced_quanta=len(result['spans']),
                before_quanta=len(baseline['spans']), output=result['output'],
                first_transport_access=models[-1].first_access,
                original_font_return_registers_stack_zero_page_and_scratch=True,
                font_SHA256=current.H(returns[name][2])))
    assert completed == ['JAY MCCRAY', 'STEVE HERMANN']
    return dict(source_only=True, native_qualified=False, installable=False,
        installed_parent_SHA256=current.H(raw), private_rebased_ROM_SHA256=current.H(image),
        kernel_bytes=len(code), kernel_SHA256=current.H(code), cases=results,
        missing=['PPU transport during visible rendering', 'Real NMI/rendering budget and raster gating',
                 'Source-qualified executable font integration', 'Native controller/timer and portrait/name checks'],
        scope='In-memory overlay only. Source-model quanta fit29780 cycles with current busy blanked NMI. This does not prove real-frame timing or visible loading.')


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    paths=[Path(__file__), Path(old.__file__), Path(current.__file__),
           Path(current.pending.__file__), Path(current.pending.Mount.__file__)]
    hashes={p.as_posix():current.H(p.read_bytes()) for p in paths}
    proof=integrated()
    assert all(current.H(p.read_bytes())==hashes[p.as_posix()] for p in paths)
    proof['sources']=hashes
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/'receipt.json').write_text(json.dumps(proof, indent=2)+'\n')
