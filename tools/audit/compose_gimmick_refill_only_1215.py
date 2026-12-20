"""Test the lives cache independently of the private reset scheduler."""
from types import SimpleNamespace
from unittest.mock import patch
import study_gimmick_refill_1215 as refill
import study_music_fetch_1215 as reader

BASE='178c5df26c0050a0f7e19cbfc3a1d20f3ffd2d1f963e62fd73e83f9fd84a3ebd'
CHILD='bc41b081c75e946da232d331d704de47f752ce10b42c65ae699f8ce8224fface'

def apply(image,operation):
    identity=SimpleNamespace(compose=lambda x:x,inverse=lambda x:x)
    with patch.object(refill.mirror,'parent',identity),patch.multiple(refill,BASE=BASE,CHILD=CHILD):
        return reader.change(operation(reader.restore(image)))

def compose(raw):
    return apply(raw,refill.compose)

def inverse(image):
    return apply(image,refill.inverse)

class Scheduled:
    @staticmethod
    def compose(raw):
        return refill.mirror.parent.compose(compose(raw))

    @staticmethod
    def inverse(image):
        return inverse(refill.mirror.parent.inverse(image))
