"""Apply only the direct-run CF decoder to the Sunny respawn nightly."""
import study_cf_direct_runs_1215 as Runs
from hashlib import sha256

BASE = '40ec2f546505bb7b4d5daa736472c0e053e9b34e4d2701c0d4c4046c7949d7e8'


def compose(raw):
    assert sha256(raw).hexdigest() == BASE
    return Runs.change(raw, False)


def inverse(image):
    raw = Runs.change(image, True)
    assert compose(raw) == image
    return raw
