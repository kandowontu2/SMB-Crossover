"""Keep the guest clear in its original reset phase, now a separate update."""
import study_lives_reset_mirrors_1215 as Parent
import study_lives_early_roster_1215 as Early


def change(image, reverse):
    (inventory, _, merged), (guest, _, skipped) = Early.blocks()
    location, _, original = Early.Base.L.Stride.blocks()[2]
    assert location == guest
    code = Early.Inventory.program()
    # CPX #125 restores carry. ROR must precede the CPX to preserve flags.
    prefix, suffix = code.split(bytes.fromhex('e07d'))
    assert suffix == bytes([0xea])*4
    marked = prefix + bytes.fromhex('386e3f07e07d')
    assert len(marked) == len(merged)
    data = bytearray(image)
    for at, old, new in ((inventory, merged, marked), (guest, skipped, original)):
        if reverse:
            old, new = new, old
        assert data[at:at+len(old)] == old
        data[at:at+len(old)] = new
    return bytes(data)


def compose(raw):
    return change(Parent.compose(raw), False)


def inverse(image):
    return Parent.inverse(change(image, True))
