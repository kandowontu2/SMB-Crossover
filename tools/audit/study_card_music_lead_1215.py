"""Private timing trial. Title and music-return flags require qualification."""

AT = 16+3*8192+0x162c
OLD = bytes.fromhex('ad3607c901d005a90b8d74074c61b6ad7107d00aa9134c35b6a9fa2026b84c918760')
# Keep the title palette path separate. Task 11 sets up the area request,
# task 12 still advances the mode. The normal music call returns Z set.
NEW = bytes.fromhex('ae3607cad005a90b8d7407208b8df025ad7107d009a913d0efa9fa2026b84c948760')


def change(raw,before,after):
    assert len(before)==len(after) and raw.startswith(before,AT)
    assert raw[AT-0x3f0:AT-0x3ee]==(b'\x3b\xb6' if before==OLD else b'\x3c\xb6')
    data=bytearray(raw)
    data[AT:AT+len(after)]=after
    data[AT-0x3f0]=0x3c if after==NEW else 0x3b
    return bytes(data)


def compose(raw):
    return change(raw,OLD,NEW)


def inverse(image):
    return change(image,NEW,OLD)
