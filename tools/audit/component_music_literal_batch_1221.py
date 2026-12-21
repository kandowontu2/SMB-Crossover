"""Exact-parent native adapter for the separate same-page literal batch."""
from hashlib import sha256
from pathlib import Path
import study_music_literal_batch_1221 as Study

H=lambda b:sha256(b).hexdigest()
PARENT='4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'
CHILD='eb201b4054cd091ac5a72ebd9c299730454b1b9c4dc263d6b89bb27a9f3287b5'
STUDY='641fb1adaeb22e04758911c41190826bef89cfed6c62988dd6a8a1dd14cef3bb'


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
