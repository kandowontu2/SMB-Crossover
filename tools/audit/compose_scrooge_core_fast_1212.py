"""Specialize Scrooge's constant sweep/status stores, preserving public PCs.

No previous hardware-state assumption, hardware-store elision, score edit,
ZP-loan edit, host/bridge/gate patch, ROM output or emulator is involved.
"""
from functools import lru_cache
from pathlib import Path
import json
import re
import sys

import compose_scrooge_core_1212 as Base

ROOT, H, off = Base.ROOT, Base.H, Base.off
OUT = ROOT / 'build/scrooge-core-fast-1212/receipt.json'


@lru_cache(None)
def program():
    base = Base.program()
    text = base['source']
    old = '''ScP823D:
 lda #$08
ScP823F:
 jsr ScWrite4001abs
ScP8242:
 jsr ScWrite4005abs
ScP8245:
 lda #$0f
ScP8247:
 jsr ScWrite4015abs'''
    assert text.count(old) == 1
    s = Base.Pa.program()['symbols']
    new = '''ScP823D:
 lda #$08
ScP823F:
 jsr ScWriteSweeps
ScP8242:
 nop
 nop
 nop
ScP8245:
 lda #$0f
ScP8247:
 sta $%04x
 sta $%04x
ScFastEnable:
 sta $4015
 stx $741d''' % (s['GuestNativeEnable'], s['GuestCombinedEnable'])
    text = text.replace(old, new)
    sweep = '''ScWriteSweeps:
 sta $%04x
ScFastSweep1:
 sta $4001
 sta $%04x
 sta $%04x
ScFastSweep5:
 sta $4005
 sta $%04x
 lda #0
 sta $%04x
 sta $%04x
 rts
''' % (s['GuestNativeApu'] + 1, s['GuestApuLast'] + 1,
       s['GuestNativeApu'] + 5, s['GuestApuLast'] + 5,
       s['GuestNativeDirty'] + 1, s['GuestNativeDirty'] + 5)
    text, count = re.subn(r'(?ms)^ScWrite4001abs:\n.*?(?=^ScWrite)', lambda m: sweep, text)
    assert count == 1
    for label, following in (('ScWrite4005abs', 'ScWrite4015abs'), ('ScWrite4015abs', 'ScReadD2')):
        text, count = re.subn(r'(?ms)^%s:\n.*?(?=^%s:)' % (label, following), '', text)
        assert count == 1
    p = Base.assemble(text)
    gap = base['symbols']['ScNativeInitTrack'] - p['symbols']['ScNativeInitTrack']
    assert gap >= 0
    text = text.replace('ScNativeInitTrack:', 'ScFastKernelSlack:\n' + ' nop\n' * gap + 'ScNativeInitTrack:', 1)
    p = Base.assemble(text)
    for name in ('ScNativeInitTrack', 'ScNativePlay'):
        assert p['symbols'][name] == base['symbols'][name]
    assert len(p['images']['SC_CORE']) == len(base['images']['SC_CORE'])
    assert text.count('jmp ScUnreachable') == base['source'].count('jmp ScUnreachable')
    observers = [dict(bank=49, PC=p['symbols'][name], register=at, opcode=0x8d,
                      meaning='One original native STA; A is the native register value')
                 for name, at in (('ScFastSweep1', 0x4001), ('ScFastSweep5', 0x4005), ('ScFastEnable', 0x4015))]
    blob = p['images']['SC_CORE']
    for row in observers:
        i = row['PC'] - Base.START
        assert blob[i:i + 3] == bytes((0x8d, row['register'] & 255, row['register'] >> 8))
    result = dict(base, **{k: p[k] for k in ('images', 'symbols', 'instructions')})
    result['symbols'].update({k: v for k, v in base['symbols'].items() if k not in result['symbols']})
    result['instructions'] = [dict(r, bank=49) for r in p['instructions']]
    result.update(source=text, assembly=text, sources=dict(core=text), observer_points=observers,
                  kernel_slack_bytes=gap, kernel_slack=[p['symbols']['ScFastKernelSlack'], p['symbols']['ScNativeInitTrack']])
    result['fragments'] = tuple(dict(row, data=blob) if row['role'] == 'Scrooge C49 core' else row for row in base['fragments'])
    return result


def plan(raw):
    raw = bytes(raw)
    base, p = Base.program(), program()
    before, after = base['images']['SC_CORE'], p['images']['SC_CORE']
    at = off(49, Base.START)
    assert raw[at:at + len(before)] == before, 'Requires the exact frozen C49 Scrooge core'
    return (dict(bank=49, PC=Base.START, offset=at, before=before, after=after,
                 role='Scrooge specialized sweep/status writer'),)


def compose(raw):
    image = bytearray(raw)
    for row in plan(raw):
        image[row['offset']:row['offset'] + len(row['after'])] = row['after']
    return bytes(image)


def inverse(image):
    image = bytes(image)
    before, after = Base.program()['images']['SC_CORE'], program()['images']['SC_CORE']
    at = off(49, Base.START)
    assert image[at:at + len(after)] == after
    raw = image[:at] + before + image[at + len(after):]
    assert compose(raw) == image
    return raw


def structure():
    p = program()
    raw = Base.compose(Base.parent())
    image = compose(raw)
    assert inverse(image) == raw
    print('SCROOGE_FAST_STRUCTURE ' + json.dumps(dict(
        native_init=p['symbols']['ScNativeInitTrack'], native_play=p['symbols']['ScNativePlay'],
        core_bytes=len(p['images']['SC_CORE']), slack=p['kernel_slack_bytes'],
        observers=p['observer_points'], candidate_SHA256=H(image)), separators=(',', ':')), flush=True)


if __name__ == '__main__':
    structure()
