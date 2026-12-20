"""Timing trial. Task 12 keeps its title test. Check Sprite0 flag before use."""
import study_lives_palette_yield_1215 as Parent

BLOCKS = (
    (16+3*8192+0x164a, bytes.fromhex('ee730760'), bytes.fromhex('4c918760')),
    (16+126*8192+0x782, bytes.fromhex('ad1d074e790729016a2e7907208b8dee2507ee730760'),
     bytes.fromhex('ad1d074e79074a2e7907ee2507d003208b8dee730760')),
)


def change(image, reverse):
    data = bytearray(image)
    for at, old, new in BLOCKS:
        if reverse:
            old, new = new, old
        assert data[at:at+len(old)] == old
        data[at:at+len(old)] = new
    return bytes(data)


def compose(raw):
    return change(Parent.compose(raw), False)


def inverse(image):
    return Parent.inverse(change(image, True))
