"""Unqualified memory-only FF frame-cache candidate, strict ddfd input.

The always-full raw FwCheck remains atAA2D. Exported typed services may reuse
a positive cookie check only inside initialized Main; their former arbitrary
per-call, mid-scope corruption-detection contract is explicitly NOT retained.
Actual source header writers and failed full checks revoke before reuse.
This producer emits no ROM. RAM, lifetime, ISR and native tests are still gates.
"""
from hashlib import sha256
from pathlib import Path
import json

import study_shared_ff_internal_layout_1203 as Layout
import study_shared_ff_frame_scope_1203 as Begin
import study_shared_ff_frame_end_1203 as End

ROOT = Layout.ROOT
PARENT = Begin.PARENT
CANDIDATE = '4163414fb60303723f4f65940bf4605416d84728b5ab646ddd35ef9209708a7d'
CURRENT_PARENT = PARENT
QUALIFIED = False
PATCH_SOURCE = ROOT / 'docs/qa/shared-ff-frame-cache-corrected-main-source-1203.json'
PATCH_SHA256 = '234542c96c9b861484688d1d2ed2b65aae164b0dceb8e4e3b0198b1ab7c03632'
LEASE = 0x07ee
H = lambda b: sha256(b).hexdigest()
off = Begin.off
COLD = frozenset((0xb008, 0xb022, 0xb03c, 0xb070, 0xb08a,
                  0xacc0, 0xacda, 0xacf4, 0xad0e, 0xad28, 0xb0be, 0xae7a))


def construction(raw):
    assert H(raw) == PARENT
    factored, cold, funding = Layout.L.construction(raw)
    image = bytearray(factored)
    assert COLD <= {r['head'] for r in cold}
    for row in cold:
        if row['head'] not in COLD:
            size = 26 if row['kind'].startswith('26B') else 23
            at = off(62, row['head'])
            image[at:at + size] = raw[at:at + size]
    p = Layout.program(LEASE)
    used = []
    for name in ('K0', 'K1', 'K2', 'K3', 'K4', 'UI'):
        start, capacity = p['layout'][name]
        code = p['images'][name]
        if name == 'UI':
            # The existing FF-only pre-OperMode heartbeat begins the scope.
            # Keep the entire fixed E bridge and its genuine E033 interior
            # entry unchanged; Rogue cold code uses that entry directly.
            assert code[:4] == bytes.fromhex('0848a900')
            code = code[:3] + b'\xbf' + code[4:]
        image[off(62, start):off(62, start) + len(code)] = code
        used.append((name, start, len(code)))
    hooks = f'''Lease=${LEASE:04x}
.segment "REJECT"
Reject:
lda #0
sta Lease
tsx
lda $0104,x
jmp $aa75
.segment "INVALIDATE"
Invalidate:
sta Lease
sta $dfe0
rts
'''
    hook = Layout.K.Base.Frozen.assemble(hooks, {'REJECT': (0xb0c3, 12), 'INVALIDATE': (0xae7f, 7)})
    for name, start in (('REJECT', 0xb0c3), ('INVALIDATE', 0xae7f)):
        code = hook['images'][name]
        image[off(62, start):off(62, start) + len(code)] = code
        used.append((name, start, len(code)))
    def change(bank, pc, old, new):
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        assert len(old) == len(new)
        at = off(bank, pc)
        assert raw[at:at + len(old)] == old, ('Exact current hook', bank, hex(pc))
        assert image[at:at + len(old)] == old, ('No overlapping hook', bank, hex(pc))
        image[at:at + len(new)] = new
    # Raw full-check failure always disables reuse, including direct API calls.
    change(62, 0xaa71, 'babd0401', '4cc3b0ea')
    # Each typed zero publication is already preceded by LDA0. Clear first.
    for pc in (0xaacd, 0xab32, 0xabd5):
        assert raw[off(62, pc - 2):off(62, pc)] == b'\xa9\x00'
        change(62, pc, '8de0df', '207fae')
    # Preserve all original live eligibility predicates, replacing only the
    # final checker tail with its same saved-P/A entry in the scoped worker.
    change(62, 0xb48e, '4c2faa', '4cc7ac')
    for head in (0xb056, 0xb0d8, 0xb126, 0xb31c):
        change(62, head + 1, '202daa', '20c5ac')
    # The pre-OperMode FF heartbeat arms before menus or gameplay. It still
    # performs the original full raw check before any scoped consumer runs.
    change(62, 0xb457, '4c24ae', '4c98b0')
    old_end = End.program()
    source = old_end['source'].replace('NewLease=$ffff', f'NewLease=${LEASE:04x}')
    assert source != old_end['source']
    end = Layout.K.Base.Frozen.assemble(source, {'END': (End.START, End.END-End.START)})
    assert len(end['images']['END']) == 45
    at = off(63, End.START)
    image[at:at + 45] = end['images']['END']
    change(63, 0xb453, '2031b4', '2033b4')
    # Every new helper lives in one of these twelve complete factored gates.
    grants = [(row['head'] + 5, row['head'] + 26) for row in cold if row['head'] in COLD]
    common = funding['program']
    for name, code in common['images'].items():
        start, _ = common['leases'][name]
        used.append(('Public' + name, start, len(code)))
    occupied = set()
    for name, start, length in used:
        assert any(lo <= start and start + length <= hi for lo, hi in grants), ('Funding', name)
        assert not occupied.intersection(range(start, start + length)), ('Overlap', name)
        occupied.update(range(start, start + length))
    assert len(occupied) == 216 and len(grants) == 12
    result = bytes(image)
    # Compact changed ranges are sufficient to invert this exact trial; no
    # whole ROM snapshot or source tree is retained by the constructor.
    edits, cursor = [], 0
    while cursor < len(raw):
        if raw[cursor] == result[cursor]:
            cursor += 1
            continue
        start = cursor
        while cursor < len(raw) and raw[cursor] != result[cursor]:
            cursor += 1
        edits.append(dict(offset=start, old=raw[start:cursor].hex(), new=result[start:cursor].hex()))
    recovered = bytearray(result)
    for row in edits:
        at = row['offset']
        recovered[at:at + len(bytes.fromhex(row['old']))] = bytes.fromhex(row['old'])
    assert bytes(recovered) == raw
    return result, dict(input_SHA256=H(raw), candidate_SHA256=H(result), runtime_qualified=False,
        RAM_address_proposed=LEASE, allocation_qualified=False, always_full_raw_entry=0xaa2d,
        typed_public_entry_contract_changed_within_initialized_positive_Main=True,
        scope_initializer='Existing FF pre-OperMode UI heartbeat; first scoped consumer still requires its own successful full check.',
        fixed_E_bridge_and_Rogue_E033_entry_unchanged=True,
        excluded='Unsignalled injected cookie mutation after a successful same-Main check.',
        new_code_bytes=len(occupied), conditional_gate_funders=sorted(COLD),
        helpers=used, changed_bytes=sum(len(bytes.fromhex(r['old'])) for r in edits), edits=edits,
        source_SHA256=H(Path(__file__).read_bytes()), files_written=0)


def patch_data():
    """Read only the exact small edit journal from the retained source proof."""
    blob = PATCH_SOURCE.read_bytes()
    assert H(blob) == PATCH_SHA256, 'Frozen source patch journal changed'
    proof = json.loads(blob)
    assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
    assert proof['parent_SHA256'] == PARENT and proof['candidate_SHA256'] == CANDIDATE
    rows = proof['construction']['edits']
    end = 0
    for row in rows:
        at = row['offset']
        old, new = bytes.fromhex(row['old']), bytes.fromhex(row['new'])
        assert len(old) == len(new) > 0 and end <= at and at + len(old) <= 2097168
        end = at + len(old)
    return rows


def inverse(image):
    image = bytes(image)
    assert H(image) == CANDIDATE, 'Only the exact tested candidate is invertible'
    recovered = bytearray(image)
    for row in patch_data():
        at = row['offset']
        old, new = bytes.fromhex(row['old']), bytes.fromhex(row['new'])
        assert recovered[at:at + len(new)] == new
        recovered[at:at + len(new)] = old
    result = bytes(recovered)
    assert H(result) == PARENT
    return result


def compose(raw):
    result, _ = construction(raw)
    assert H(result) == CANDIDATE and inverse(result) == bytes(raw)
    return result


def describe(raw):
    result, proof = construction(raw)
    assert H(result) == CANDIDATE and inverse(result) == bytes(raw)
    return dict(proof, exact_patch_journal=PATCH_SOURCE.relative_to(ROOT).as_posix(),
                exact_patch_journal_SHA256=PATCH_SHA256)


if __name__ == '__main__':
    _, q = construction(Begin.ROM.read_bytes())
    print(json.dumps({k: q[k] for k in ('input_SHA256', 'candidate_SHA256', 'runtime_qualified',
                     'allocation_qualified', 'new_code_bytes', 'changed_bytes', 'source_SHA256')}, separators=(',', ':')), flush=True)
