"""Self-contained Chip journal; inverse works after its nightly is installed.

The frozen first composer derives its preimage from the installed parent.
This equivalent journal reconstructs every preimage from source, so neither
construction nor inverse depends on which nightly is currently in Downloads.
"""
from functools import lru_cache

import compose_shared_chip_host_1211 as Earlier

ROOT,H,off=Earlier.ROOT,Earlier.H,Earlier.off
PARENT,CANDIDATE=Earlier.PARENT,Earlier.CANDIDATE
Old,program=Earlier.Old,Earlier.program
QUALIFIED=False


def retired_music_preimage(bank,pc,size):
    at=off(bank,pc)
    result=bytearray(Old.Current.Music.old_music(at,at+size))
    for row in Old.Current.Music.plan():
        start=row['offset'];end=start+len(row['after'])
        a,z=max(at,start),min(at+size,end)
        if a<z:result[a-at:z-at]=row['after'][a-start:z-start]
    return bytes(result)


@lru_cache(None)
def plan():
    p=program();funding=Old.funding_program();rows=[]
    def add(bank,pc,before,after,role):
        before,after=bytes(before),bytes(after)
        assert len(before)==len(after)
        rows.append(dict(bank=bank,PC=pc,offset=off(bank,pc),before=before,after=after,role=role))
    add(38,0xc854,funding['original_first_JSR'],funding['new_first_JSR'],'first family call guard')
    for name,pc in (('LOAD',0xc9c6),('DECIDE',0xca74),('FORWARD',0xcab5)):
        after=funding['images'][name]
        add(38,pc,b'\xea'*len(after),after,'retired codec tail '+name)
    add(38,0xcbdf,bytes.fromhex('4c79bd'),bytes.fromhex('4c76a1'),'shared original Mike entry relay')
    for bank,pc,name,role in ((115,0xa176,'ENTRY','Chip entry in retired music hole'),
                              (101,0xddc7,'HOST','Chip host in retired music hole')):
        after=p['host']['images'][name]
        add(bank,pc,retired_music_preimage(bank,pc,len(after)),after,role)
    original=Old.Chip.Core.program()['images']
    for name,after in p['core']['images'].items():
        old=next(k for k,v in Old.Chip.SEGMENTS.items()if v==name)
        pc=Old.Chip.Core.LAYOUT[old][0]
        add(100 if pc<0xc000 else 101,pc,original[old],after,'original driver actual callbacks '+name)
    return tuple(rows)


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    image=bytearray(raw)
    for row in plan():
        at=row['offset'];assert raw[at:at+len(row['before'])]==row['before'],row['role']
        image[at:at+len(row['after'])]=row['after']
    image=bytes(image);assert H(image)==CANDIDATE
    return image


def inverse(image):
    image=bytes(image);assert H(image)==CANDIDATE
    raw=bytearray(image)
    for row in plan():
        at=row['offset'];assert image[at:at+len(row['after'])]==row['after'],row['role']
        raw[at:at+len(row['before'])]=row['before']
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image
    return raw


def qualify(raw):
    raw=bytes(raw)
    assert plan()==Earlier.plan(), 'Exact original source journal identity'
    image=compose(raw)
    assert image==Earlier.compose(raw) and inverse(image)==raw
    return dict(passed=True,parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,
        exact_journal_and_candidate_identity=True,source_derived_preimage=True,
        inverse_independent_of_installed_nightly=True,ROM_files=0)


if __name__=='__main__':
    import json
    print('CHIP_STANDALONE '+json.dumps(qualify(Old.parent()),separators=(',',':')),flush=True)
