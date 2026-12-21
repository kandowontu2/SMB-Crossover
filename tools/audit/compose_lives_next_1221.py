"""Private disjoint clear/Prince/CF bundle; qualification remains separate."""
from hashlib import sha256
from itertools import permutations
import study_prince_flag_immediate_1221 as Prince
import study_shared_lives_clear_pairs_1221 as Clear
import compose_cf_history_fallthrough_1221 as CF

PARENT='47afa4e6af067d9d1f8e15d1901039fd3c2ae21a5fe0639523f21d4f9d56928c'
H=lambda b:sha256(b).hexdigest()


def compose(raw):
    assert H(raw)==PARENT,'Exact current-nightly parent required'
    image=CF.compose(Clear.compose(Prince.compose(raw)))
    assert inverse(image,raw)==raw
    return image


def inverse(image,raw):
    assert H(raw)==PARENT
    prince=Prince.compose(raw)
    restored=Clear.inverse(CF.inverse(image),prince)
    return Prince.inverse(restored,raw)


def disjoint_proof(raw):
    children=(Prince.compose(raw),Clear.compose(raw),CF.compose(raw))
    changes=[{i:new for i,(old,new)in enumerate(zip(raw,child))if old!=new}for child in children]
    assert all(not(set(a)&set(b))for a,b in((changes[0],changes[1]),(changes[0],changes[2]),(changes[1],changes[2])))
    expected=compose(raw)
    for order in permutations(range(3)):
        image=bytearray(raw)
        for component in order:
            for at,value in changes[component].items():image[at]=value
        assert bytes(image)==expected
    return dict(exact_inverse=True,byte_delta_permutations=6,changed_bytes=list(map(len,changes)),
        scope='Six orders of the three exact byte-local deltas; the genuine composer executes Prince, clear, then CF. No arbitrary-input or storage grant.')
