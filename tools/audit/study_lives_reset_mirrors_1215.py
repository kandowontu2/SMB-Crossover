"""Private timing test for the two music banks observed running E410."""
import study_lives_early_music_1215 as Parent
import study_lives_reset_parallel_1215 as Reset


def change(image, reverse):
    old, new = Reset.Old.OLD, Reset.program()
    assert len(old) == len(new) == 45
    assert image.startswith(new, 16 + 127*8192 + 0x410)
    if reverse:
        old, new = new, old
    data = bytearray(image)
    for bank in (109, 110):
        at = 16 + bank*8192 + 0x410
        assert data[at:at+45] == old
        data[at:at+45] = new
    return bytes(data)


def compose(raw):
    return change(Parent.compose(raw), False)


def inverse(image):
    return Parent.inverse(change(image, True))
