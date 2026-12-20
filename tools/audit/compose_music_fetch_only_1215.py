"""Isolate the faster generic music reader from private screen changes."""
from hashlib import sha256
import study_music_fetch_1215 as fetch

PARENT = '1478caec166cee2421b5e59a325290b799109c2bb05cc15b144f301a7dec9665'


def compose(raw):
    assert sha256(raw).hexdigest()==PARENT
    return fetch.change(raw)


def inverse(image):
    raw = fetch.restore(image)
    assert sha256(raw).hexdigest()==PARENT
    return raw
