"""Aggregate CPU costs of the faster Jay loader; no per-frame/state dumps."""
import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import study_jay_steve_byte_group_1215 as Change

ROOT = Path(__file__).resolve().parents[2]
H = lambda b: sha256(b).hexdigest()


def run(output):
    assert output.resolve() == (ROOT / 'build/global-lag-1214').resolve()
    raw = Change.Codec.ROM.read_bytes()
    image, _ = Change.prototype(raw)
    original = Change.Current.CPU
    # Initialization also creates short-lived helper models. Keep their
    # counters separate and retain only the genuine returned actor model.
    by_model, depth = {}, Counter()
    class Profile(original):
        def step(self):
            pc = self.pc
            tags = self.memory.rawtags
            key = (tags[(pc - 0x8000) // 8192] if pc >= 0x8000 else -1, pc)
            before = self.processorCycles
            counter_before = getattr(self.memory, 'jay_cycles', 0)
            identity = id(self.memory)
            depth[identity] += 1
            result = super().step()
            depth[identity] -= 1
            cycles, calls, processor = by_model.setdefault(identity, (Counter(), Counter(), Counter()))
            if depth[identity] == 0:
                # The source arena can run nested helpers/interrupts during
                # an outer instruction. Attribute its authoritative counter
                # delta once, rather than adding overlapping step timings.
                cycles[key] += getattr(self.memory, 'jay_cycles', 0) - counter_before
                processor[key] += self.processorCycles - before
                calls[key] += 1
            return result
    with patch.object(Change.Current, 'CPU', Profile):
        model, observed = Change.Current.cold(image, 'JAY MCCRAY')
    cycles, calls, processor = by_model[id(model)]
    pages = Counter()
    for (bank, pc), cost in cycles.items():
        pages[(bank, pc & 0xff00)] += cost
    exact = sum(cycles.values()) == observed['total_CPU']
    assert Change.Codec.ROM.read_bytes() == raw
    result = dict(passed=exact, source_only=True, Mesen=False, ROM_files=0,
        installed_SHA256=H(raw), candidate_SHA256=H(image), source_SHA256=H(Path(__file__).read_bytes()),
        prototype_source_SHA256=H(Path(Change.__file__).read_bytes()), total_cycles=observed['total_CPU'],
        attributed_cycles=sum(cycles.values()), processor_delta_sum=sum(processor.values()),
        cycle_accounting_exact=exact,
        instruction_count=sum(calls.values()),
        top_instructions=[dict(bank=bank, PC=pc, cycles=cost, calls=calls[(bank, pc)])
            for (bank, pc), cost in cycles.most_common(40)],
        top_256byte_regions=[dict(bank=bank, PC=pc, cycles=cost) for (bank, pc), cost in pages.most_common(24)],
        scope='Aggregate genuine initialized cold path for the frozen byte-codec candidate. Identifies remaining work only; no new machine optimization or native performance claim.')
    path = output / 'dispatch.json'
    outer = json.loads(path.read_bytes())
    outer['Jay_byte_loading_PC_profile_1215'] = result
    path.write_text(json.dumps(outer))
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    run(parser.parse_args().output)
