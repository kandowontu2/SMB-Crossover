"""Source-only four-turtle selector in the existing retired C50 host extent.

No score data, Sunny code/archive, ROM file, emulator, or delivery is produced.
The current cartridge uses C50 TnHostTracks, not the proposed JTnTracks table.
"""
from functools import lru_cache
from pathlib import Path
import argparse
import json
import traceback

import component_sunny_joint_host_1212 as Current
import optimize_tmnt_host_1212 as Host
import compose_scrooge_dw_1212 as Dw
from verify_native_relocation import NesMPU

ROOT, H, off, ROM = Current.ROOT, Current.H, Current.off, Current.ROM
PARENT = 'efe9fce7ccf829d76af42cab42ed9e58e0b2a34596bfbb4b466581e9fe97dee7'
OUT = ROOT / 'build/turtle-selector-1213/receipt.json'
NAMES = ('LEONARDO', 'RAPHAEL', 'MICHELANGELO', 'DONATELLO')
ROLES = Host.Host.ROLES
TRACKS = (
    (2, 5, 3, 10, 8, 1, 7, 14, 16, 13, 11, 6),
    (2, 5, 9, 12, 8, 1, 7, 14, 16, 13, 11, 6),
    (2, 5, 3, 12, 8, 1, 7, 14, 16, 15, 15, 6),
    (2, 5, 9, 10, 8, 1, 7, 14, 16, 15, 15, 6),
)
START, LIMIT = 0xC46B, 0xC76F
SOURCE = '''
.segment "TN_VARIANT_SELECTOR"
TnVariantSelector:
php
lda TnVariant
asl a
clc
adc TnVariant
asl a
asl a
adc JParam
tax
lda TnVariantTracks,x
ldx JParam
plp
ora #0
rts
TnVariantTracks:
'''


@lru_cache(None)
def component():
    """Return in-memory selector, six-byte hook and exact current host binding.

    Public helper entry/return and all core APIs stay fixed. At NativeInit,
    A is the selected source-song minus one, X is the original role, Y and
    C/V/D/I are unchanged. The admitted input domain is variants 0..3 and
    roles 0..11, as guarded by the existing A102 host.
    """
    current = Current.program()
    old = Host.program()
    symbols = dict(current['symbols'])
    helper = bytes(old['helper']['images']['TN_HOST_HELPER'])
    assert old['symbols']['TnHostDispatch'] + len(helper) == START
    assert old['symbols']['TnHostReturn'] == 0xC42F
    assert old['symbols']['TnHostTracks'] == 0xC45F
    assert helper[-12:] == bytes(v - 1 for v in TRACKS[0])
    lookup = (b'\xae' + symbols['JParam'].to_bytes(2, 'little') +
              b'\xbd' + old['symbols']['TnHostTracks'].to_bytes(2, 'little'))
    assert helper.count(lookup) == 1
    hook_pc = old['symbols']['TnHostDispatch'] + helper.index(lookup)
    source = SOURCE + '.byte ' + ','.join(str(t - 1) for row in TRACKS for t in row) + '\n'
    assembly = Host.Host.Joint.Kirby.V1.assemble(
        Host.Host.Joint.declarations(symbols) + source,
        {'TN_VARIANT_SELECTOR': (START, LIMIT - START)})
    image = bytes(assembly['images']['TN_VARIANT_SELECTOR'])
    assert len(image) == 73 and START + len(image) <= LIMIT
    hook = b'\x20' + START.to_bytes(2, 'little') + b'\xea' * 3
    assert hook_pc == 0xC41E
    helper_source = Host.one(old['sources']['helper'],
        'ldx JParam\nlda TnHostTracks,x',
        'jsr TnVariantSelector\nnop\nnop\nnop')
    helper_source += source.replace('.segment "TN_VARIANT_SELECTOR"\n', '')
    combined = Host.Host.Joint.Kirby.V1.assemble(
        Host.Host.Joint.declarations(symbols) + helper_source,
        {'TN_HOST_HELPER': (old['symbols']['TnHostDispatch'], LIMIT - old['symbols']['TnHostDispatch'])})
    expected = bytearray(helper)
    index = hook_pc - old['symbols']['TnHostDispatch']
    expected[index:index + 6] = hook
    assert combined['images']['TN_HOST_HELPER'] == bytes(expected) + image
    assert combined['symbols']['TnHostReturn'] == old['symbols']['TnHostReturn']
    return dict(image=image, symbols=dict(symbols, **assembly['symbols']),
        instructions=assembly['instructions'], source=source, assembly=assembly,
        helper=combined, helper_source=helper_source,
        old_helper=helper, hook_pc=hook_pc, hook_before=lookup, hook_after=hook,
        slot=(START, START + len(image)), tracks=TRACKS, names=NAMES, roles=ROLES,
        current=current, old=old)


def plan(raw):
    """Bind the exact current parent and source-owned C50 preimages."""
    raw = bytes(raw)
    assert H(raw) == PARENT, ('Expected exact current EFE9 parent', H(raw))
    p = component()
    at = off(50, p['old']['symbols']['TnHostDispatch'])
    assert raw[at:at + len(p['old_helper'])] == p['old_helper']
    # A102 is rebuilt from current source, including every relocated table.
    for name, blob in p['current']['a']['images'].items():
        pc = p['current']['slots'][name][0]
        assert raw[off(102, pc):off(102, pc) + len(blob)] == blob, name
    payload = Dw.program()['old']['source_payload']
    at = off(50, START)
    before = raw[at:at + len(p['image'])]
    assert before == payload[START - 0xA000:START - 0xA000 + len(before)], 'Newer C50 owner changed preimage'
    lease_path = ROOT / 'docs/qa/tmnt-dw-retire-1212.json'
    lease = json.loads(lease_path.read_bytes())
    assert lease['passed'] and lease['retirement_granted_for_registered_initialized_owners']
    slot = next(r for r in lease['geometry']['slots'] if r['section'] == 'extra_host_helpers')
    assert slot['bank'] == 50 and slot['C'] == [0xC3DA, LIMIT]
    return (
        dict(bank=50, PC=p['hook_pc'], offset=off(50, p['hook_pc']),
             before=p['hook_before'], after=p['hook_after'], role='Six-byte init lookup hook'),
        dict(bank=50, PC=START, offset=at, before=before, after=p['image'],
             role='Four-turtle source-song selector in existing retired host extent'),
    )


def apply_rows(raw, rows, reverse=False):
    out = bytearray(raw)
    for r in rows:
        before, after = (r['after'], r['before']) if reverse else (r['before'], r['after'])
        at = r['offset']
        assert len(before) == len(after) and out[at:at + len(before)] == before
        out[at:at + len(after)] = after
    return bytes(out)


def apply(raw):
    """Apply only this selector to exact EFE9 bytes, entirely in memory."""
    return apply_rows(raw, plan(raw))


compose = apply


def inverse(image):
    raw = ROM.read_bytes()
    restored = apply_rows(image, plan(raw), True)
    assert H(restored) == PARENT and apply(restored) == image
    return restored


def _run(m, pc, registers, stop=(0x7F00,)):
    c = NesMPU(memory=m, pc=pc)
    c.a, c.x, c.y, c.p = registers
    c.sp = 0xE0
    c.stPushWord(0x7EFF)
    for _ in range(2000):
        if c.pc in stop:
            return c
        assert m[c.pc] != 0, ('Unexpected BRK', hex(c.pc))
        c.step()
    raise AssertionError(('Selector fixture bound', hex(c.pc)))


def finite(p):
    """Execute the assembled selector for every valid pair and all 256 P."""
    m = [0] * 65536
    m[START:START + len(p['image'])] = p['image']
    symbols = p['symbols']
    cases = 0
    for variant, row in enumerate(TRACKS):
        m[symbols['TnVariant']] = variant
        for role, song in enumerate(row):
            m[symbols['JParam']] = role
            for flags in range(256):
                regs = (0xA5, 37, (flags * 53 + role) & 255, flags)
                c = _run(m, START, regs)
                expected = song - 1
                assert (c.a, c.x, c.y, c.sp) == (expected, role, regs[2], 0xE0)
                expected_p = (flags & ~0x82) | (0x02 if expected == 0 else 0)
                assert c.p & 0xCF == expected_p & 0xCF, (variant, role, flags, c.p, expected_p)
                assert m[symbols['TnVariant']] == variant and m[symbols['JParam']] == role
                cases += 1
    return dict(passed=True, cases=cases, variants=4, roles=12, all256P=True,
        A_source_song_minus_one=True, X_original_role=True, Y_and_CVDI_preserved=True,
        no_new_persistent_RAM=True, selector_P_save_bytes=1,
        extra_stack_bytes_at_hook=3, host_pre_driver_peak_extra_bytes=1,
        scope='Actual assembled selector, normal initialized variant0..3/role0..11 only.')


def host_checks(raw, image, p):
    """Reach actual NativeInit from the unchanged E bridge/C50 dispatcher."""
    s = p['symbols']
    targets = (s['TnNativeInit'], s['TnNativePlay'])
    cases = 0
    for variant, row in enumerate(TRACKS):
        for role, song in enumerate(row):
            for flags in (0, 1, 4, 8, 0x40, 0x80, 0xCF, 0xFF):
                cpus, buses = [], []
                for code in (raw, image):
                    m = Host.Host.Bus(code)
                    m.tags = [0xFE, 0xE6, 0xA6, 0xEE]
                    for name, value in dict(CurrentBankC=0xA6, SelectedCharacter=19,
                            TnVariant=variant, JParam=role, JMode=s['TnInitMode']).items():
                        m[s[name]] = value
                    m[0x7400:0x74BC] = bytes([0xA5]) * 188
                    c = _run(m, s['JTnBridge'], (0xA5, 37, 91, flags), targets)
                    assert c.pc == s['TnNativeInit']
                    assert bytes(m[0x7400:0x74BC]) == bytes(188)
                    cpus.append(c)
                    buses.append(m)
                old, new = cpus
                expected = song - 1
                assert old.a == TRACKS[0][role] - 1 and new.a == expected
                assert (new.x, new.y, new.sp) == (old.x, old.y, old.sp) == (role, 91, 0xCB)
                expected_p = (old.p & ~0x82) | (0x02 if expected == 0 else 0)
                assert new.p & 0xCF == expected_p & 0xCF
                assert buses[0].tags == buses[1].tags == [0xFE, 0xE6, 0xB2, 0xEE]
                assert buses[0].io == buses[1].io == [(0x5116, 0xB2)]
                assert bytes(buses[0][0xDE:0xEC]) == bytes(buses[1][0xDE:0xEC])
                cases += 1
    # Play never enters the replacement lookup, and keeps the identical
    # complete dispatcher behavior, including restores and mapping writes.
    play_cases = 0
    for variant in range(4):
        pair = []
        for code in (raw, image):
            m = Host.Host.Bus(code)
            m.tags = [0xFE, 0xE6, 0xA6, 0xEE]
            for name, value in dict(CurrentBankC=0xA6, TnVariant=variant,
                    JParam=7, JMode=s['TnPlayMode']).items():m[s[name]] = value
            c = Host.Host.execute(m, s['JTnBridge'], s, hooks=True)
            pair.append((c, m))
        (a, ma), (b, mb) = pair
        assert (a.a, a.x, a.y, a.p, a.sp, a.processorCycles) == (b.a, b.x, b.y, b.p, b.sp, b.processorCycles)
        assert bytes(ma) == bytes(mb) and ma.io == mb.io and ma.calls == mb.calls
        play_cases += 1
    return dict(passed=True, actual_bridge_to_NativeInit_cases=cases,
        original_clear188_before_Init=True, native_entry_XY_CVDI_SP_exact=True,
        init_mapper_sequence_literal=True, Play_pairs_exact=play_cases,
        scope='Actual unchanged E110 bridge and C50 host to NativeInit; Play external driver is an explicit contract hook. No score playback/IRQ/native/emulator claim.')


def main(output=OUT):
    q = dict(passed=False, source_only=True, ROM_files=0, Mesen=False,
             installed=False, Sunny_changed=False, score_assets_added=0)
    def save():
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(q, separators=(',', ':')) + '\n')
    try:
        raw = ROM.read_bytes()
        p = component()
        rows = plan(raw)
        image = apply_rows(raw, rows)
        assert apply_rows(image, rows, True) == raw and inverse(image) == raw
        q.update(parent_SHA256=H(raw), selector_only_SHA256=H(image), inverse_exact=True,
            selector_bytes=len(p['image']), selector_slot=p['slot'],
            hook_PC=p['hook_pc'], TnHostReturn_PC=p['old']['symbols']['TnHostReturn'],
            symbols={name: p['symbols'][name] for name in
                     ('TnVariantSelector', 'TnVariantTracks', 'TnVariant', 'JParam',
                      'JTnBridge', 'TnNativeInit', 'TnNativePlay')},
            playlists={name:dict(zip(ROLES, row, strict=True)) for name,row in zip(NAMES,TRACKS,strict=True)},
            journal=[dict(bank=r['bank'], PC=r['PC'], bytes=len(r['after']),
                before_SHA256=H(r['before']), after_SHA256=H(r['after'])) for r in rows])
        q['finite'] = finite(p)
        q['host'] = host_checks(raw, image, p)
        # Everything outside the two narrow C50 rows remains literal.
        unchanged = bytearray(image)
        for r in rows:unchanged[r['offset']:r['offset']+len(r['before'])] = r['before']
        assert bytes(unchanged) == raw
        q.update(passed=True, exact_two_span_change=True,
            unchanged_A102_E110_CHR_header=True,
            old_twelve_byte_table_retained=True, original_helper_bytes=len(p['old_helper']),
            source_SHA256=H(Path(__file__).read_bytes()),
            bindings={Path(m.__file__).name:H(Path(m.__file__).read_bytes()) for m in(Current,Host,Dw)},
            retirement_receipt_SHA256=H((ROOT/'docs/qa/tmnt-dw-retire-1212.json').read_bytes()),
            scope='Source selector and exact C50 preimage/host-entry proof only. Existing native player APIs, A102, E110, Sunny archive/cache cookie, original table, header and CHR are literal. Extra-song graph/read-boundary/playback and full IRQ/native delivery are separate root-owned requirements.')
    except BaseException as exc:
        q['failure'] = dict(error=repr(exc), traceback=traceback.format_exc())
        raise
    finally:
        q['writer_stopped'] = True
        save()
        print('TURTLE_SELECTOR', q['passed'], q.get('selector_bytes'), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    main(parser.parse_args().output)
