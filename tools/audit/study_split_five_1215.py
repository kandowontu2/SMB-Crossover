"""Cover the two additional E410 copies observed on actual roster Start."""
import study_lives_split_zero_1215 as first


def extra(raw, reverse):
    data = bytearray(raw)
    old, new = first.reset.Old.OLD, first.program()
    assert len(old) == len(new) == 45
    if reverse:
        old, new = new, old
    for bank in (43, 125):
        offset = 16 + 8192*bank + 0x410
        assert raw[offset:offset+45] == old
        data[offset:offset+45] = new
    return bytes(data)


def compose(raw):
    return extra(first.compose(raw), False)


def inverse(raw):
    return first.inverse(extra(raw, True))


if __name__ == '__main__':
    import sys
    raw = first.reset.Old.C.Lives.ROM.read_bytes()
    image = compose(raw)
    assert inverse(image) == raw
    print(first.reset.Old.C.H(image))
    first.compare(raw, image, '--full' in sys.argv)
