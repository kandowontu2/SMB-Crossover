"""Exact-parent native adapter for the separate literal-inline candidate."""
from hashlib import sha256
from pathlib import Path
import study_music_literal_inline_1221 as Study

H=lambda b:sha256(b).hexdigest()
PARENT='0fbd938694a792fd728b280aeba91ffe893fe992731a014f2de26b3e2bc6d36d'
CHILD='4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'
STUDY='af7160c57686274f3abdf02d30b05e5c1ca4342c9e026d5e07e3cdc15abcf715'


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
