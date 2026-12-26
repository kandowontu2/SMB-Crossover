"""Separate exact-FarCall-flags revision of the retained04af layout.

Keep original Down CMP4 so wrap carry reaches the real FarCall unchanged.
The same34+23+2 envelopes are the entire ownership domain.
"""
from pathlib import Path
from unittest.mock import patch
import argparse
import study_options_cursor_and_bgm_guard_1225 as B

ROOT,PIN,H,off=B.ROOT,B.PIN,B.H,B.off
KEY='Options_cursor_and_BGM_exact_flags_layout_1225'
BASE_SOURCE='c31d0fbc49f0002b81e997b4ecb926516ddcbb6cbcf58d9fd76d2ec8ddad5f3f'
NAV_CODE=bytes.fromhex('adb97eae0873e008f008186901c9044c10a738e90129038db97ea928d02f')


def records(raw):
    assert H(Path(B.__file__).read_bytes())==BASE_SOURCE and len(NAV_CODE)==30
    rows=B.records(raw);rows[0]=dict(rows[0],after=NAV_CODE+B.NAV_BEFORE[len(NAV_CODE):])
    return rows


def compose(raw):return B.apply(raw,records(raw))


def inverse(image):
    restored=bytearray(image)
    spans=((66,B.NAV_PC,B.NAV_BEFORE,NAV_CODE+B.NAV_BEFORE[len(NAV_CODE):]),
        (66,B.COMMON_PC,B.COMMON_BEFORE,B.COMMON_AFTER),(14,B.GUARD_PC,B.GUARD_BEFORE,B.GUARD_AFTER))
    for bank,pc,before,after in spans:
        at=off(bank,pc);assert restored[at:at+len(after)]==after
        restored[at:at+len(before)]=before
    restored=bytes(restored);assert H(restored)==PIN and compose(restored)==image
    return restored


def layout(raw):
    q=B.layout(raw);image=compose(raw);assert inverse(image)==raw
    q.update(source_SHA256=H(Path(__file__).read_bytes()),candidate_SHA256=H(image),
        retained_predecessor=dict(source_SHA256=BASE_SOURCE,candidate_SHA256=q['candidate_SHA256'],
            key=B.KEY,classification='Layout-only predecessor changedDownwrapC beforeFarCall; retained unexecuted, not used as the qualification candidate.'),
        unused_NAV_tail7_literal=False,unused_NAV_tail4_literal=True,
        Down_wrap_C='Original CMP4 retained before shared AND3. Both preserveV/D/I; common finalLDA94 defines identicalNZ. Up originalSEC/SBC borrowC retained.',
        records=[dict(bank=r['bank'],PC=f"{r['PC']:04X}",offset=r['offset'],before=r['before'].hex(),after=r['after'].hex(),role=r['role'])for r in records(raw)])
    assert image[off(66,B.NAV_PC)+30:off(66,B.NAV_PC)+34]==raw[off(66,B.NAV_PC)+30:off(66,B.NAV_PC)+34]
    return q


def main(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();q=layout(raw)
    with patch.object(B.Store,'KEY',KEY):B.Store.save(output/'receipt.json',q)
    print('OPTIONS_EXACT_FLAGS_LAYOUT',q['candidate_SHA256'],q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
