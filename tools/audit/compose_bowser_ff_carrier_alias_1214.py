"""Redirect Bowser's FF-only row6 from shared943 to protected BT page925.

This removes only Bowser's943 reader. Page925 stays byte exact and protected.
It does not declare943 globally free; CF's current loader still reads it.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import compose_bowser_warm_header_1214 as B
M = B.M

PARENT = '0371b08c6c9f804914af54f1ad8fe98f4949fe74791eafef517e48071a2323a2'
BANK, START, CHANGE, END = 36, 0xB589, 0xB599, 0xB5AE
OLD = bytes.fromhex('a9038d3051a5044a4a696fc9a5d002a9af8d2b512c0220a90c8d0620a0008c0620ad072060')
H = lambda b: sha256(b).hexdigest()
off = lambda pc: 16 + BANK * 8192 + (pc & 8191)
page = lambda raw, n: raw[1048592 + n * 1024:1048592 + (n + 1) * 1024]


def transform(raw, reverse=False):
    expected = bytearray(OLD)
    if reverse: expected[CHANGE - START] = 0x9D
    assert raw[off(START):off(END)] == expected
    assert page(raw, 925) == page(raw, 943) == b'\xff' * 1024
    at = off(CHANGE)
    image = raw[:at] + bytes((0xAF if reverse else 0x9D,)) + raw[at + 1:]
    assert image[1048592:] == raw[1048592:]
    return image


def compose(raw):
    if raw[off(CHANGE)] == 0x9D:
        assert transform(transform(raw, True)) == raw
        return bytes(raw)
    return transform(raw)


def inverse(image, expected_parent=None):
    raw = transform(image, True)
    assert transform(raw) == image
    if expected_parent is not None: assert H(raw) == expected_parent
    return raw


def qualify(raw, image):
    W, N, Watch = M.source_classes(); bundle = W.Symbols.bundle()
    models = [Watch(dict(bundle, raw=code)) for code in (raw, image)]
    counts, source_rows = Counter(), []
    for row, destination_hi in enumerate(range(0xC0, 0xE0, 4)):
        observed = []
        for status in range(256):
            result = []
            for index, m in enumerate(models):
                B.fields(m, 0); M.clear(m); m[4] = destination_hi; m.buffer = 0x5A
                c = M.invoke(m, START, BANK, p=status)
                result.append(((c.a, c.x, c.y, c.p, c.sp, c.pc),
                               bytes(list.__getitem__(m, slice(0, 0x17B))),
                               bytes(list.__getitem__(m, slice(0x101 + c.sp, 0x200))),
                               tuple(map(bytes, m.ram)), tuple(m.rawtags),
                               tuple(m.ppu_log), m.ppu_addr, m.toggle, m.buffer, c.processorCycles))
                wanted = (925 if index else 943) if row == 6 else 927 + row
                assert m.chr_latches[11] == wanted
                observed.append(wanted)
            assert result[0] == result[1], ('Bowser alias mapper ABI', row, status)
            counts['mapper_all256P'] += 1
        source_rows.append(dict(row=row, destination_hi=destination_hi,
                                original=observed[0], candidate=observed[1]))
    forms = []
    for form in (0, 8):
        pair = []; cold = []; endpoints = []
        for code in (raw, image):
            m = Watch(dict(bundle, raw=code)); B.fields(m, form)
            m.ram[3][:] = b'\x9d' * 8192; m.header_watch = True; M.clear(m)
            c = M.invoke(m, 0xBF20, 68)
            assert c.p & 1 and m.ppu_reads == 16400 and not m.violations and not m.blocked
            source_pages = (927, 928, 929, 930, 931, 932, 943, 934)
            payload = b''.join(page(code, p) for p in source_pages)
            assert bytes(m.ram[3][:0x1FE0]) == payload[:0x1FE0]
            assert bytes(m.ram[3][0x1FE0:0x1FF0]) == B.HEADER
            B.construct(m)
            assert m.ram[3][0x1E26] == 0xB7 and m.ram[3][0x1E29] == (5 if form else 34)
            assert not m.violations
            cold.append(dict(cycles=c.processorCycles, buffered_reads=m.ppu_reads,
                             ready=m.ram[3][0x1E26], health=m.ram[3][0x1E29],
                             current_output_SHA256=H(bytes(m.ram[3]))))
            pair.append(m); endpoints.append(M.state(c))
        assert cold[0] == cold[1] and endpoints[0] == endpoints[1]
        released = []
        for m in pair:
            B.fields(m, form); M.clear(m); M.invoke(m, 0xB334, 88)
            assert m.ram[3][0x1FE0] == 0
            reads = m.ppu_reads; M.clear(m); c = M.invoke(m, 0xBF20, 68); B.construct(m)
            assert c.p & 1 and m.ppu_reads - reads == 16400 and not m.violations
            assert bytes(m.ram[3][0x1FE0:0x1FF0]) == B.HEADER
            released.append(M.state(c))
        assert released[0] == released[1]
        forms.append(dict(form=form, cold=cold, actual_retire_reload_reconstruct_exact=True))
    assert compose(B.compose(raw)) == B.compose(compose(raw))
    return dict(passed=True, mapper_cases=dict(counts), actual_eight_rows=source_rows,
                forms=forms, same_cpu_cycles=True, all_final_payload_header_and_caller_bytes_exact=True,
                page925_protected_and_unchanged=True, all_CHR_bytes_unchanged=True,
                commutes_with_Bowser_warm_header=True, source_only=True, Mesen=False,
                scope='All256P across all8 actual mapper rows; real source BwLoad/readback/full-header/raw-WRAM3 constructor and retire/load/reconstruct for both forms. Only transient physical source943→925 differs, with all1024 bytes equal. Existing typed forced-blank/SEI loader contract retained; no new IRQ/NMI timing or global943-free claim.')


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); current = M.ROM.read_bytes()
    raw = inverse(current, PARENT) if current[off(CHANGE)] == 0x9D else current
    assert H(raw) == PARENT
    image = compose(raw); assert compose(image) == image and inverse(image, PARENT) == raw
    result = dict(parent_SHA256=H(raw), candidate_SHA256=H(image), source_SHA256=H(Path(__file__).read_bytes()),
                  changed_byte=dict(physical_PRG=BANK, CPU=CHANGE, original=0xAF, candidate=0x9D),
                  original_source_page=943, new_source_page=925, same_page_SHA256=H(page(raw, 925)),
                  proof=qualify(raw, image), installed=False, ROM_files=0)
    path = args.output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['bowser_FF_carrier_alias_1214'] = result
    path.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('parent_SHA256', 'candidate_SHA256')}))


if __name__ == '__main__': main()
