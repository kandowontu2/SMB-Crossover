"""Private CF cold-reader trial using known literal vs history call sites."""
import study_cf_history_cursor_1215 as Base
import study_lives_mirror_palette_1215 as Parent
from qualify_cf_history_cursor_1215 import adapt


def program():
    build = adapt(Base, Base.program, [('    symbols=dict(', '    src=inline(src)\n    symbols=dict(')])
    build.__globals__['inline'] = inline
    return build()


def direct(src):
    assert src.count(' jsr PutByte\n') == 2
    for old, new in (
        (' ldx #0\n jsr PutByte\n', ' jsr HistoryRun\n'),
        ('PutByte:\n txa\n bpl HistoryRun\n', 'PutByte:\n'),
        (' ldy #1\n jsr EliasSkip\n iny\n bcc Copy\n',
         ' ldy #1\n bcc ShortLength\n tya\n jsr EliasLoop\nShortLength:\n iny\n bcc Copy\n'),
    ):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    return src


def inline(src):
    src = direct(src)
    for old, new in (
        (' jsr PutByte\n', ' jmp PutByte\nLiteralDone:\n'),
        (' jsr HistoryRun\n', ' jmp HistoryRun\nCopyDone:\n'),
        ('HistoryDone:\n tax\n', 'HistoryDone:\n'),
        ('HistoryInlineFinish:\n txa\n ldx #254\n ldy #0\n jmp PutExit\n',
         'HistoryInlineFinish:\n ldy #0\n clv\n asl $82\n jmp CopyDone\n'),
        ('VerifyFailure:\n clv\n pla\n pla\n', 'VerifyFailure:\n clv\n'),
        ('PutExit:\n clv\n asl $82\n rts', 'PutExit:\n clv\n asl $82\n jmp LiteralDone'),
    ):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    return src


def change(image, reverse):
    at = Base.AT
    old, new = Base.program()[0], program()[0]
    if reverse:
        old, new = new, old
    assert image[at:at+480] == old
    return image[:at]+new+image[at+480:]


def compose(raw):
    return change(Parent.compose(raw), False)


def inverse(image):
    return Parent.inverse(change(image, True))


if __name__ == '__main__':
    batch = Base.F.Batch
    raw = batch.T.ROM.read_bytes()
    image = change(raw, False)
    assert change(image, True) == raw
    a, ca, before = batch.one(raw, Base.program()[1])
    b, cb, after = batch.one(image, program()[1])
    assert batch.T.regs(ca) == batch.T.regs(cb)
    for lo, hi in ((0,0x17b),(0x101+ca.sp,0x8000)):
        assert list.__getitem__(a,slice(lo,hi)) == list.__getitem__(b,slice(lo,hi))
    for key in ('ram','rawtags','chr_latches','low_bank','vram','ppuctrl','toggle','buffer',
                'ppu_addr','ppu_log','ppu_reads','joint_io_writes','cf_ordered_RAM'):
        assert getattr(a,key) == getattr(b,key), key
    assert before['cycles'] > after['cycles']
    print(before, after)
