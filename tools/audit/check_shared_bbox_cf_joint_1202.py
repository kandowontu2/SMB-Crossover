"""Supplement frozen bbox evidence with the CF decoder on both sides.

Finite classifier/ABI/funding/ownership evidence is reused from the frozen
component proof. Main and bbox interrupt continuations execute again with
the qualified C2 code and cookies present in both actual cold constructors.
"""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_bbox_cf_current_1202 as C
import check_shared_bbox_default_1202 as BBox

NAMES=BBox.COHORTS+('SONIC','SUPER SONIC','BURNS','SMITH','IRON','BEANS')
ISR_NAMES=('MARIO','HULK HOGAN','FF FIGHTER','PRINCE PERSIA','SONIC',
    'LITTLE MAC','SMB3 MARIO','VIC VIPER','LEONARDO','SHINOBI','BUB','DONKEY KONG JR','MINI MARIO',
    'BURNS','SMITH','IRON','BEANS')
ROOT=Path(__file__).resolve().parents[2]


@contextmanager
def descendant():
    # Only the in-process image factory changes. All frozen CPU/comparator,
    # controller, cut collection and continuation functions execute verbatim.
    # The wrapper calls BBox.transform, so this creates no compose recursion.
    with patch.object(BBox.C,'compose',C.compose):
        yield


def bindings():
    result=BBox.bindings()
    for mod in(C,C.CF):
        p=Path(mod.__file__).resolve();result[p.relative_to(ROOT).as_posix()]=C.H(p.read_bytes())
    p=Path(__file__).resolve();result[p.relative_to(ROOT).as_posix()]=C.H(p.read_bytes())
    for path,(digest,_,_)in C.PROOFS.items():result[path.as_posix()]=digest
    return result


def qualify(raw=None,stage='main',names=None):
    base=C.reference(raw);parent=C.CF.compose(base)
    assert C.H(parent)==C.PARENT
    composition=C.composition(base)
    if stage=='composition':proof=composition
    else:
        with descendant():
            if stage=='main':proof=BBox.main_profiles(parent,NAMES if names is None else names)
            elif stage=='ISR':proof=BBox.interrupts(parent,ISR_NAMES if names is None else names)
            elif stage=='headers':proof=BBox.header_negatives(parent)
            else:raise ValueError(stage)
    assert proof['passed']
    return dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_CPU_only=True,Mesen=False,stage=stage,proof=proof,composition=composition,
        bindings=bindings(),frozen_bbox_function_AST=BBox.function_AST(),
        reused_evidence='Frozen bbox414dba finite/ownership/classifier/262144emitter input and formal ISR proof; frozen CF faaa4c decoder/transport/auth/ingress/ISR proof. These independent matrices are not rerun.',
        strict_UI_and_Main_unknown_KIL_trap=True,no_ROM_copies_or_captures=True,files_written=0,
        scope='Joint source supplement only; no native cadence, full1-1 or all-powerup claim.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',choices=('composition','main','ISR','headers'),default='main')
    p.add_argument('--names',nargs='+')
    args=p.parse_args()
    print('BBOX_CF_AGGREGATE '+json.dumps(qualify(stage=args.stage,names=args.names),separators=(',',':')),flush=True)


if __name__=='__main__':main()
