"""Only the finite death handler for Sunny on the installed CF cursor build."""
from hashlib import sha256
import study_sunny_respawn_1215 as trial

BASE = '44cf561dedf14e71121292fc2c53a5fdf3331d8f90e8c84d43c1c7579dfcf7b1'


def compose(raw):
    assert sha256(raw).hexdigest() == BASE
    return trial.change(raw, False)


def inverse(image):
    raw = trial.change(image, True)
    assert compose(raw) == image
    return raw
