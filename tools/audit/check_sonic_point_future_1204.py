"""Fresh valid-frame retired-cell complement for the Sonic query candidate.

No CPU matrix is relabeled or rerun. Exact observed cells are queried through
the frozen frame/pointer census, then current C6 and Point additions are bound.
"""
from pathlib import Path
import json

import check_sonic_point_vectors_1204 as V
import finalize_ff_empty_contact_1204 as Earlier
import compose_shared_lag_pair_1204 as Lag

C, T, ROOT, H = V.C, V.T, V.ROOT, V.H


def qualify(raw, image, cells):
    assert H(raw) == C.PARENT and H(image) == C.CANDIDATE
    assert C.inverse(image) == raw
    previous = Lag.inverse(raw)
    assert H(previous) == Lag.PARENT
    inherited = Earlier.future(previous, image, cells)
    assert inherited['passed'] and inherited['covered_retired_cells'] == cells
    blocks = [('FF_target_and_empty_sweep', Lag.FF.program()['new'], 0xb700),
              ('Rogue_coin_walk', Lag.Rogue.Study.program()['code'], Lag.Rogue.START)]
    extra = []
    for name, code, start in blocks:
        for pc, mnemonic, mode, value, encoded in Earlier.S.code_rows(code, start):
            assert mnemonic not in ('TSX', 'TXS', 'RTI'), (name, pc, mnemonic)
            assert mode not in ('inx', 'iny', 'ind'), (name, pc, mnemonic, mode)
            if mode in ('abs', 'abx', 'aby') and value < 0x2000:
                domain = Earlier.S.W.domain(mode, value)
                assert not any((at & 0x7ff) in cells for at in domain), (name, pc, value)
            extra.append((name, pc, mnemonic, mode, value))
    program = C.program()
    point = []
    for row in program['instructions']:
        mnemonic, mode, value = row['op'], row['mode'], row['operand']
        assert mnemonic not in ('TSX', 'TXS', 'RTI', 'PHA', 'PLA', 'PHP', 'PLP', 'JSR')
        assert mode not in ('inx', 'iny', 'ind')
        if mode in ('abs', 'abx', 'aby') and value < 0x2000:
            domain = Earlier.S.W.domain(mode, value)
            assert not any((at & 0x7ff) in cells for at in domain), row
        point.append((row['pc'], mnemonic, mode, value))
    assert len(point) > 100
    # The only Point stack use is its unchanged RTS. Both rewritten callers
    # remain ordinary JSRs, preserving the exact same return words and SP.
    for site in (0xb7ea, 0xbaeb):
        old = C.Packet.kernel(raw)[site - 0xa000:site - 0xa000 + 3]
        new = C.Packet.kernel(image)[site - 0xa000:site - 0xa000 + 3]
        assert old == bytes.fromhex('2096b5')
        assert new == bytes((0x20, program['fast'] & 255, program['fast'] >> 8))
    return dict(passed=True, covered_retired_cells=cells,
        freshly_queried_native_private_frame_and_pointer_census=inherited,
        current_added_FF_Rogue_heads=extra, new_Point_heads=point,
        Point_new_indirect_or_explicit_stack_data_reads=0,
        Point_new_JSR_or_stack_depth_changes=0,
        caller_contract='Both existing JSRs retain their exact original return word and caller SP; Point has no push, pull, stored-SP or alternate stack frame. RTS consumes the still-live JSR word.',
        future_first_read='Each observed byte is below actualSP at retirement. Under the retained initialized-pointer/nonwrapped-frame ABI, future live consumption requires prior allocation/write. Remaining-unwritten lists are observations and are not claimed equal or already overwritten.',
        scope='Freshly queried retired cells, canonical registered initialized source APIs and nonnested interrupts. No malformed pointers, forged dispatch descriptors or arbitrary wrapped stack theorem.',
        bindings={**inherited['bindings'], **{str(Path(p).resolve()): H(Path(p).read_bytes())
            for p in (__file__, V.__file__, Earlier.__file__, Lag.__file__,
                      C.__file__, Lag.FF.__file__, Lag.Rogue.__file__)}})


def main():
    raw = C.ROM.read_bytes()
    image = C.compose(raw)
    original = V.OUT.read_bytes()
    data = json.loads(original)
    assert data['passed'] and data['qualification_complete'] and 'future_stack' not in data
    cells = sorted({cell for row in data['rows'] for cell in row['retired_cells']})
    assert cells == [0x1ca, 0x1cc, 0x1cd, 0x1ce, 0x1cf]
    result = qualify(raw, image, cells)
    for name, digest in data['bindings'].items():
        assert H((ROOT / name).read_bytes()) == digest
    assert V.OUT.read_bytes() == original
    data['future_stack'] = result
    data['bindings'].update(result['bindings'])
    data['source_first_read_qualified'] = True
    V.OUT.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    print('SONIC_POINT_FUTURE ' + json.dumps(dict(passed=True, cells=cells,
        remaining_unwritten_unread={row['name']: row['remaining_unwritten_unread'] for row in data['rows']},
        receipt_SHA256=H(V.OUT.read_bytes())), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
