"""Unqualified completed-publisher FF cleanup witness; exact fitting draft.

Keeps the first proposal as a negative performance result.  This recipe
accepts prior complete nonnative family81..85 even when its round-robin
cursor wraps0, and accepts family80 only with a nonzero prior cursor.
Scene's80/0 pair always retains the original unused-attribute cleanup.
"""
from pathlib import Path
import study_ff_unused_tag_clean_1204 as Prior

ROOT=Prior.ROOT;PARENT=Prior.PARENT;H=Prior.H


def program(raw):
    old=Prior.program(raw)
    before='''lda $0a
beq ClearUnused
jsr LastBlueDelta
cmp #6
bcc KeepUnused
ClearUnused:
jsr $b679
KeepUnused:
'''
    after='''jsr LastBlueDelta
cmp #6
bcs ClearUnused
ora $0a
bne KeepUnused
ClearUnused:
jsr $b679
KeepUnused:
'''
    assert old['source'].count(before)==1
    source=old['source'].replace(before,after)
    p=Prior.Old.assemble(source,{'CLASSIFY':(0xa289,61),'DELTA':(0xa2c6,6),'MAIN':(0xbecf,273)})
    assert {n:len(v)for n,v in p['images'].items()}==dict(CLASSIFY=61,DELTA=6,MAIN=273)
    assert old['images']['CLASSIFY']==p['images']['CLASSIFY']and old['images']['DELTA']==p['images']['DELTA']
    assert old['symbols']==p['symbols']
    return p


def predicate(last,turn):
    cursor=turn if turn<6 else 0
    delta=last^0x80
    return delta<6 and bool(delta|cursor)


if __name__=='__main__':
    import json
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    p=program(raw)
    assert not predicate(0x80,0)and predicate(0x85,0)
    assert all(not predicate(v,t)for v in(*range(0x80),*range(0x86,256))for t in range(256))
    print('FF_CLEAN_TAG_V2_FIT '+json.dumps(dict(parent=H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        segment_bytes={n:len(v)for n,v in p['images'].items()},new_state_bytes=0,qualified=False,
        previous_proposal='Historical695aeb56 fails to cover normalfamily5/Turn0 idle; not a delivered optimization.',
        typed_witness='81..85 requires completed priorFFPaint;80 requires priorcursor1..5. Scene80/0 and foreign-family values takefullcleanup.',
        unresolved='Actual producer and registered-entry/lifecycle theorem; local callback and interrupt qualification before any image mount.'),separators=(',',':')),flush=True)
