"""Private native adapter; transplant only the proved source delta onto nightly.

No installation entry point. Existing independent nightly changes stay literal.
"""
from unittest.mock import patch
from hashlib import sha256
import music_source_pin_1221 as Pin
import study_jay_context_quota92_1221 as Trial

H=lambda b:sha256(b).hexdigest()


def compose(raw):
    base=Pin.normalize(raw)
    class Input:
        @staticmethod
        def read_bytes():return base
    with patch.object(Trial.Parent.Parent.K.P.Inputs.S.T,'ROM',Input):
        child=Trial.compose(base)
        assert Trial.inverse(child,base)==base
    assert H(child)=='d7ecb4cd442805907e9ff83d9b55f8058a89cb32f2e716c8315a90f0151ca96a',H(child)
    image=bytearray(raw)
    for at,(old,new)in enumerate(zip(base,child)):
        if old!=new:
            assert image[at]in(old,new),('Conflicting production change',at)
            image[at]=new
    return bytes(image)
