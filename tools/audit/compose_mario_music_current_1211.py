"""Disjoint Mini/SMB1 Bowser music bridge onto the delivered Chip nightly."""
import compose_mario_native_music_1211 as Mini
import compose_chip_music_standalone_1211 as Chip

ROOT,H=Mini.ROOT,Mini.H
PARENT=Chip.CANDIDATE
CANDIDATE='75bf7fbc2786326bdb2a944aab3945360503dae6e470d57bdd6a7aa4eb583632'
QUALIFIED=False


def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT and Chip.PARENT==Mini.PARENT
    base=Chip.inverse(raw)
    native=Mini.compose(base)
    changes=Mini.extents(base)
    result=bytearray(raw)
    for at,before,after in changes:
        for row in Chip.plan():
            start=row['offset'];end=start+len(row['after'])
            assert at+len(after)<=start or end<=at,'Mini/Chip extent overlap'
        assert raw[at:at+len(before)]==before
        result[at:at+len(after)]=after
    reverse=bytearray(native)
    for row in Chip.plan():
        at=row['offset'];assert reverse[at:at+len(row['before'])]==row['before']
        reverse[at:at+len(row['after'])]=row['after']
    image=bytes(result)
    assert image==bytes(reverse),'Exact composition in both byte orders'
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image,dict(parent_SHA256=PARENT,candidate_SHA256=H(image),
        component_parent=Mini.PARENT,component_candidate=H(native),
        exact_disjoint_both_orders=True,Mini_changed_bytes=407,
        existing_Chip_retained=True,new_RAM=0,ROM_files=0)


def compose(raw):return construction(raw)[0]


def inverse(image):
    image=bytes(image);p=Mini.program();at=Mini.off(Mini.START)
    assert image[at:at+len(p['new'])]==p['new']
    raw=image[:at]+p['old']+image[at+len(p['new']):]
    assert H(raw)==PARENT and compose(raw)==image
    return raw


if __name__=='__main__':
    import json
    raw=Mini.ROM.read_bytes();image,result=construction(raw)
    assert inverse(image)==raw
    print('MARIO_MUSIC_CURRENT '+json.dumps(result,separators=(',',':')),flush=True)
