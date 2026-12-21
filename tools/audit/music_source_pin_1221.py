"""Read installed bytes and normalize only the exact reviewed publisher delta."""
from hashlib import sha256
import audit_jay_pre_lives_constructors_1215 as P

PIN='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
H=lambda b:sha256(b).hexdigest()


def read():
    raw=P.Sunny.ROM.read_bytes();installed=H(raw)
    if installed!=PIN:
        import study_jay_menu_deadline_1215 as Deadline
        raw=Deadline.local(raw,True)
    assert H(raw)==PIN,'Unknown installed image; exact source normalization failed'
    return raw,installed
