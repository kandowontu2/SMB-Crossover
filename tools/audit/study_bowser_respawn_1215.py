"""Test the finite guest death path for raw 27 in the existing PRG1 envelope."""
import study_sunny_respawn_1215 as sunny
import study_split_five_1215 as five

BASE = '40011eb0cbd9a3106c73bd2dca81461a49eff5d480923f7f988f247a9b253b3d'


def blocks():
    old = sunny.blocks()[1]
    assert old[78:80] == bytes.fromhex('c901') and old[-3:] == b'\xea'*3
    # Move Native to A4FE. After CMP #2, the sole fall-through to One is
    # owner 1. SEC restores CMP #1 carry, LDA #$3a replaces both N and Z.
    new = bytearray(old[:24] + bytes.fromhex('c91bf037') + old[24:78] + b'\x38' + old[80:-3])
    for i in (4,8,15,19,23):
        new[i] += 3
    for i in (45,63,81):
        assert new[i-1] == 0xd0
        new[i] -= 1
    assert len(new) == len(old) == 99
    return old, bytes(new)


def change(raw, reverse):
    old, new = blocks()
    if reverse:
        old, new = new, old
    at = sunny.Map.DEATH
    assert raw[at:at+99] == old
    return raw[:at] + new + raw[at+99:]


def compose(raw):
    return change(five.compose(raw), False)


def inverse(raw):
    return five.inverse(change(raw, True))


if __name__ == '__main__':
    raw = sunny.Map.T.B.ROM.read_bytes()
    image = compose(raw)
    assert inverse(image) == raw
    sunny.Map.check_dispatch(blocks()[1], (23,27,31,41))
    print(sunny.Map.T.H(image))
