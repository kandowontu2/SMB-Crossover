"""Exact current-parent adapter for the source-only shared music fetch trial."""
from hashlib import sha256
import music_source_pin_1221 as Pin
import study_music_shared_fetch_1221 as Study

H=lambda b:sha256(b).hexdigest()
PARENT='8474de84b684fb47ce6170526451964455ce2adead4cf0db69bb9ff794fd2a5c'
CHILD='0fbd938694a792fd728b280aeba91ffe893fe992731a014f2de26b3e2bc6d36d'


def record(raw):
    assert H(raw)==PARENT
    return Study.program(Pin.normalize(raw))['source_record']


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
