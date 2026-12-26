"""Fund a Colors-only Mode0 entry from the exact duplicate Ensure cold arm."""
from pathlib import Path
from unittest.mock import patch
import argparse
import study_bgm_cold_oam_1225 as Base

ROOT,H,PIN,off=Base.ROOT,Base.H,Base.PIN,Base.off
KEY='BGM_Celeste_scoped_colors_layout_1225'
OLD=bytes.fromhex('8d6a01a9a08d6c01a9b08d6d01a9e2205a01a9018dfd5f4ccbbb')
THUNK=bytes.fromhex('ad7107d005a9008dfd5f209abb4c35bf')
NEW=bytes.fromhex('4cd7bb')+THUNK+bytes([234])*7
COLORS_OLD=bytes.fromhex('209abb4c35bf')
COLORS_NEW=bytes.fromhex('4ca2bbeaeaea')


def records(raw):
    assert H(raw)==PIN and len(OLD)==len(NEW)==26 and len(THUNK)==16
    assert raw[off(81,0xbb9f):off(81,0xbbb9)]==OLD
    assert raw[off(81,0xbbd7):off(81,0xbbf1)]==OLD
    assert raw[off(81,0xbd10):off(81,0xbd16)]==COLORS_OLD
    assert raw[off(81,0xbd16):off(81,0xbd25)]==bytes.fromhex('a5100511051205130514051560eaea')
    assert raw[off(81,0xbb9a):off(81,0xbb9f)]==bytes.fromhex('adfd5fd01a')
    return [dict(offset=off(81,0xbb9f),before=OLD,after=NEW,role='Duplicate26B Ensure cold arm: tail-jump existingEnter funds Colors-only16B thunk'),
        dict(offset=off(81,0xbd10),before=COLORS_OLD,after=COLORS_NEW,role='Existing6B Colors entry redirects only to funded thunk')]


def compose(raw):return Base.apply(raw,records(raw))
def inverse(image):
    raw=bytearray(image)
    for pc,old in ((0xbb9f,OLD),(0xbd10,COLORS_OLD)):raw[off(81,pc):off(81,pc)+len(old)]=old
    raw=bytes(raw);assert H(raw)==PIN and compose(raw)==image
    return raw


def main(output):
    # Native jobs may have installed the independently qualified4D9 child.
    from qualify_bgm_cold_oam_and_colors_1225 import current
    raw,binding=current();image=compose(raw);assert inverse(image)==raw
    q=dict(passed=True,source_only=True,layout_only=True,CPU_executed=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),input_binding=binding,
        borrowed_duplicate_bytes=26,tail_jump_bytes=3,Colors_thunk_bytes=16,reserved_EAs=7,existing_Colors_entry_bytes=6,
        live_BD16_helper_literal=True,original_Ensure_prefix_Warm_Sync_Enter_literal=True,
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in records(raw)],
        contract='Every nonColors Ensure cold/warm path retains semantics through byte-identical existingEnter. Only originalColors Mode0 clearsCmActive before genuineEnsure; Mode1 follows same original active state. No no-variant/context sentinel or other writer changes.',
        pending='Finite entry/ABI, current reader closure and actual CF→Celeste menu/BGM controls; root native qualification remains separate.')
    with patch.object(Base.Prior.Store,'KEY',KEY):Base.Prior.Store.save(output/'receipt.json',q)
    print('BGM_CELESTE_COLORS_LAYOUT',q['candidate_SHA256'],q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
