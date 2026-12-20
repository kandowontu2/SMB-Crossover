"""Private trial. Let NMI consume the area palette before catch-up task 1."""
import study_lives_phase_cost_1215 as Phase

AT = 16 + 127 * 8192 + 0xdc4
OLD = bytes.fromhex('ad7407c906f006a9018d3b011860eaea')
# CMP equality sets C. The ordinary catch-up starts with a clear skip byte
# and the single catch-up continuation clears it again. Verify that invariant.
NEW = bytes.fromhex('ad7407c903f008c906f004ee3b011860')


def swap(raw, old, new):
    assert len(old) == len(new) and raw[AT:AT+len(old)] == old
    return raw[:AT] + new + raw[AT+len(old):]


def compose(raw):
    return swap(Phase.compose(raw), OLD, NEW)


def inverse(image):
    return Phase.inverse(swap(image, NEW, OLD))
