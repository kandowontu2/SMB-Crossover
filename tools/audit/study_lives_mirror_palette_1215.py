"""Guard pending area palettes in the two reset mirrors as well."""
import study_lives_half_reset_1215 as Parent
import study_lives_palette_yield_1215 as Guard


def change(image, reverse):
    old, new = Guard.OLD, Guard.NEW
    assert image.startswith(new, Guard.AT)
    if reverse:
        old, new = new, old
    data = bytearray(image)
    for bank in (109, 110):
        at = 16 + bank*8192 + 0xdc4
        assert data[at:at+len(old)] == old
        data[at:at+len(old)] = new
    return bytes(data)


def compose(raw):
    return change(Parent.compose(raw), False)


def inverse(image):
    return Parent.inverse(change(image, True))
