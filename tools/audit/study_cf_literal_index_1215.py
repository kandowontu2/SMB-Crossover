"""Rejected literal-index trial. It increased the full load by149142 cycles.

Preserved for source history only. Never compose into a delivered nightly.
"""
import study_cf_short_gamma_1215 as parent

AT = parent.AT
batch = parent.batch


def source(src):
    src = parent.source(src)
    start, end = src.index('PutByte:\n'), src.index('HistoryRun:\n')
    src = src[:start]+'''PutByte:
 tya
 tax
 ldy #0
 bit Mode
 bmi LiteralCompare
LiteralStore:
 lda $2007
 inc $85
 bne LiteralStoreGot
 jsr StreamWrap
LiteralStoreGot:
 sta ($83),y
 iny
 dex
 bne LiteralStore
 beq LiteralFinish
LiteralCompare:
 lda $2007
 inc $85
 bne LiteralCompareGot
 jsr StreamWrap
LiteralCompareGot:
 cmp ($83),y
 bne HistoryBad
 iny
 dex
 bne LiteralCompare
LiteralFinish:
 ldx #1
 jmp HistoryDone
'''+src[end:]
    src = src.replace(' clv\n asl $82\n jmp CopyDone',
                      ' clv\n asl $82\n dex\n bpl LiteralReturn\n jmp CopyDone\nLiteralReturn:\n jmp LiteralDone')
    return src


def program():
    original = parent.runs.Base
    build = parent.runs.adapt(original, original.program,
        [('    symbols=dict(', '    src=source(src)\n    symbols=dict('),
         ('assert len(code)<=480', 'assert len(code)<=480, len(code)')])
    build.__globals__['source'] = source
    return build()


def compose(raw):
    a, b = parent.program()[0], program()[0]
    assert len(a) == len(b) == 480 and raw[AT:AT+480] == a
    return raw[:AT]+b+raw[AT+480:]


def inverse(image):
    a, b = program()[0], parent.program()[0]
    assert image[AT:AT+480] == a
    return image[:AT]+b+image[AT+480:]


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
    print(before['cycles'], after['cycles'], before['cycles']-after['cycles'])
