"""Private CF decoder trial. No change to compressed bytes or allocations."""
import re
import compose_cf_cold_source_fast_1215 as Parent

F=Parent.Frozen
S=F.Stream
AT=Parent.AT

def program():
    src=F.sources()[1]
    # Every subsequent history run computes both source bytes anew.
    # Failure still advances the fetched cursor, using HistoryAdvance.
    lo=src.index('HistoryInlineDst:')
    hi=src.index('HistoryInlineFinish:')
    src=src[:lo]+'HistoryInlineDst:\n'+src[hi:]
    src=src.replace('HistoryFullPage:\n inc $84\n inc $88','HistoryFullPage:\n inc $84')
    # X is FE at Copy. Preserve the borrow from the preceding bit read.
    lo=src.index('Copy:\n')
    hi=src.index(' jsr PutByte',lo)
    src=src[:lo]+'''Copy:
 lda $83
 sbc $80
 sta $87
 lda $84
 sbc $81
 sta $88
 ldx #0
'''+src[hi:]
    src=src.replace(' bpl HistoryRun\n bit Mode',' bpl HistoryRun\n ldx #254\n bit Mode')
    for op in ('sta','cmp'):
        src=src.replace(' ldx #254\n '+op+' ($85,x)',' '+op+' ($85,x)')
    symbols=dict(Directory=S.DIRECTORY,Mode=S.MODE,SavedC=S.SAVED_C,
        BankIndex=S.BANK,Page=S.PAGE,Result=S.RESULT,Init=S.INIT)
    text=re.sub(r'\b(Init|Directory)\+(\d+)',lambda m:'$%04x'%(symbols[m[1]]+int(m[2])),src)
    code,labels=S.Z.Base.Asm.assemble(text,S.ORIGIN,symbols)
    assert len(code)<=480
    return code.ljust(480,b'\xff'),labels

def compose(raw):
    assert Parent.compose(raw)==raw
    return raw[:AT]+program()[0]+raw[AT+480:]

def inverse(image):
    assert image[AT:AT+480]==program()[0]
    raw=image[:AT]+Parent.program()[0][1][:480]+image[AT+480:]
    assert compose(raw)==image
    return raw

def run():
    raw=F.Batch.T.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    a,ca,left=F.Batch.one(raw,Parent.program()[1][1]['labels'])
    b,cb,right=F.Batch.one(image,program()[1])
    assert F.Batch.T.regs(ca)==F.Batch.T.regs(cb)
    for lo,hi in ((0,0x17b),(0x101+ca.sp,0x8000)):
        assert list.__getitem__(a,slice(lo,hi))==list.__getitem__(b,slice(lo,hi))
    for name in ('ram','rawtags','chr_latches','low_bank','vram','ppuctrl','toggle','buffer','ppu_addr','ppu_log','ppu_reads','joint_io_writes','cf_ordered_RAM'):
        assert getattr(a,name)==getattr(b,name),name
    assert left['cycles']>right['cycles']
    print(Parent.H(image),left,right,flush=True)

if __name__=='__main__':run()
