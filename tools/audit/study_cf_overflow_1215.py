"""Keep public overflow clear while retiring dead clears between decoder runs."""
import study_cf_short_gamma_1215 as parent

AT, batch = parent.AT, parent.batch


def source(src):
    src = parent.source(src)
    for old, new in (
        (' clv\n asl $82\n', ' asl $82\n'),
        ('Success:\n', 'Success:\n clv\n'),
        (' lda BankIndex\n clc\n adc #1\n', ' ldy BankIndex\n iny\n tya\n'),
        (' ldx #192\n cmp #2\n bne Destination\n ldx #197\n',
         ' ldx #192\n lsr\n bcs Destination\n ldx #197\n'),
        (' lda BankIndex\n asl\n clc\n adc BankIndex\n',
         ' lda BankIndex\n asl\n adc BankIndex\n'),
    ):
        assert src.count(old) == (2 if old.startswith(' clv') else 1), old
        src = src.replace(old, new)
    return src


def program():
    original = parent.runs.Base
    build = parent.runs.adapt(original, original.program,
        [('    symbols=dict(', '    src=source(src)\n    symbols=dict(')])
    build.__globals__['source'] = source
    return build()


def change(raw, reverse):
    a, b = parent.program()[0], program()[0]
    if reverse:
        a, b = b, a
    assert len(a) == len(b) == 480 and raw[AT:AT+480] == a
    return raw[:AT]+b+raw[AT+480:]


def compose(raw):
    return change(raw, False)


def inverse(image):
    return change(image, True)


if __name__ == '__main__':
    raw = batch.T.ROM.read_bytes()
    image = compose(raw)
    assert inverse(image) == raw
    a, ca, before = batch.one(raw, parent.program()[1])
    b, cb, after = batch.one(image, program()[1])
    assert batch.T.regs(ca) == batch.T.regs(cb)
    for lo, hi in ((0, 0x17b), (0x101+ca.sp, 0x8000)):
        assert list.__getitem__(a, slice(lo, hi)) == list.__getitem__(b, slice(lo, hi))
    for key in ('ram', 'rawtags', 'chr_latches', 'low_bank', 'vram', 'ppuctrl', 'toggle', 'buffer',
                'ppu_addr', 'ppu_log', 'ppu_reads', 'joint_io_writes', 'cf_ordered_RAM'):
        assert getattr(a, key) == getattr(b, key), key
    print(parent.runs.Base.Parent.H(image), before['cycles'], after['cycles'], before['cycles']-after['cycles'])
