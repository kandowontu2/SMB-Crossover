"""Route Sunny to the existing finite guest death sequence."""
import study_lives_map_init_1215 as Map
import study_cf_direct_runs_1215 as Parent


def blocks():
    stub = bytes(Map.DEATH)+Map.OLD+bytes.fromhex('ad4a07c9f0')
    return tuple(Map.timed(stub, sunny)[Map.DEATH:Map.DEATH+99] for sunny in (False,True))


def change(image, reverse):
    old, new = blocks()
    if reverse:
        old, new = new, old
    at = Map.DEATH
    assert image[at:at+99] == old
    return image[:at]+new+image[at+99:]


def compose(raw):
    return change(Parent.compose(raw), False)


def inverse(image):
    return Parent.inverse(change(image, True))
