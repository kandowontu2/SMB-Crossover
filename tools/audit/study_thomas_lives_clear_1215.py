"""Private trial. Thomas B011 already clears C000-C7FF before AE35."""
import study_lives_mirror_palette_1215 as parent

AT = 16 + 1024*1024 + 430*1024 - (0xb000-0xae35)
OLD = bytes.fromhex('a060a9009900c0c8d0faa2c3860485039103c8d0fbe604a604e0c5f0034c57aee604e0c890ea')
# Preserve the original final indirect pointer, Y and A. AE5B reloads X.
# CPX #$C8 on the original loop exit also sets carry.
NEW = bytes.fromhex('a9008503a8a2c88604384c5bae') + OLD[13:]


def change(raw, old, new):
    assert raw.startswith(old, AT)
    assert raw.startswith(bytes.fromhex('a2068a9dc2c3'), AT+len(old))
    assert raw.startswith(bytes.fromhex(
        'a200a9009d00c09d00c19d00c29d00c39d00c49d00c59d00c69d00c7e8d0e5'
        '20b3afad02c88d55c0ad06c88d5fc02035ae206aae'), AT+0xb00d-0xae35)
    return raw[:AT]+new+raw[AT+len(old):]


def compose(raw):
    return change(parent.compose(raw), OLD, NEW)


def inverse(raw):
    return parent.inverse(change(raw, NEW, OLD))
