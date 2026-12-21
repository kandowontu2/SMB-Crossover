"""Exact E55 parent adapter for root's private paired-copy native checks."""
from hashlib import sha256
from pathlib import Path
import study_music_pair_copy_funded_1221 as Study

H=lambda b:sha256(b).hexdigest()
PARENT='e55aeec94f3626f87a65fa40a9eee53f781e0a7a5e24abd719ccedda1032dfec'
CHILD='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
STUDY='c44ad65433d9a3dc3d987fbf1c1e6e1f31503daf12247c22bba69efb3adf0c1a'


def record(raw):
    assert H(raw)==PARENT and H(Path(Study.__file__).read_bytes())==STUDY
    return Study.program()['record']


def compose(raw):
    at,old,new=record(raw)
    assert len(old)==len(new)==512 and raw[at:at+512]==old
    image=raw[:at]+new+raw[at+512:]
    assert H(image)==CHILD
    return image


def inverse(image,raw):
    assert H(image)==CHILD
    at,old,new=record(raw)
    assert image[at:at+512]==new
    restored=image[:at]+old+image[at+512:]
    assert restored==raw
    return restored
