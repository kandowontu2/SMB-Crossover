"""Private trial bypassing a foreign draw probe for nonzero character IDs."""
import study_lives_palette_yield_1215 as Parent

SITE = 16 + 86 * 8192 + 0x7b4
OLD = bytes.fromhex('8d6a01a9458d6c01a9be8d6d01a9cf205a0108488d6a01a9b08d6c01a9bf8d6d01a99c205a01901568288d6a01a9a08d6c01a9bc8d6d01a902205a0160682860')
# GameCore enters with A == SafecallA. Probe reads owner before using A.
# Nonzero owner returns C clear, and the wrapper restores A/P before RTS.
# Private until scratch readers, alternate entries and interrupts qualify.
NEW = OLD[3:20] + bytes.fromhex('ad0260d027ea') + OLD[23:]
assert len(NEW) == len(OLD) and NEW[22 + 0x27:] == bytes.fromhex('682860')


def change(image, old, new):
    assert image[SITE:SITE+len(old)] == old
    for bank, pos, code in [(126, 0x8426, '8d6a01a9b48d6c01a9a78d6d01a9d6205a01'),
                            (28, 0xbfb0, 'ad0260d030'), (28, 0xbfe5, '1860')]:
        at = 16 + bank*8192 + pos%8192
        assert image.startswith(bytes.fromhex(code), at)
    return image[:SITE] + new + image[SITE+len(old):]


def compose(raw):
    return change(Parent.compose(raw), OLD, NEW)


def inverse(image):
    return Parent.inverse(change(image, NEW, OLD))
