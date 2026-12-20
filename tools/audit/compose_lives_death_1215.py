"""Isolated death dispatch over the installed reset build."""
from hashlib import sha256
import study_lives_map_init_1215 as M

BASE='6bbd237498f324b4ae9184d1f71258da291b2fc8bd4ece585b7d950a591eb634'
NEW='f9f5e953b734579772dfce80b006b2f15ed3e0076953d95f578030135d29f375'
H=lambda data:sha256(data).hexdigest()

def compose(raw):
    assert H(raw)==BASE
    image=M.timed(raw)
    assert H(image)==NEW
    return image

def inverse(image):
    assert H(image)==NEW
    raw=image[:M.DEATH]+M.OLD+image[M.DEATH+len(M.OLD):]
    assert compose(raw)==image
    return raw
