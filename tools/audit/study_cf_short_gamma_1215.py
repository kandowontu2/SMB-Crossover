"""Private CF speed trial retaining the entire 32-byte footer and stream."""
import study_cf_direct_runs_1215 as runs
from hashlib import sha256

base=runs.Base
AT=base.AT
batch=base.F.Batch

def source(src):
    src=runs.inline(src)
    # GetEliasPost receives Z and C from the shift. Zero is the sentinel.
    for start,end in [('Literal','LiteralReady'),('NewOffset','OffsetReady')]:
        at=src.index(start+':')
        pos=src.index(' jsr GetElias\n',at)
        skip=' beq Success\n' if start=='NewOffset' else ''
        assert src.startswith(' jsr GetElias\n'+skip,pos)
        src=src[:pos]+f''' asl $82
 beq {end}Slow
 bcc {end}
{end}Slow:
 jsr GetEliasPost
{skip}{end}:
'''+src[pos+len(' jsr GetElias\n'+skip):]
    for old,new in (
        ('GetElias:\n asl $82\n','GetElias:\n asl $82\nGetEliasPost:\n'),
    ):
        assert src.count(old)==1,old
        src=src.replace(old,new)
    # Keep both branches inside the same CPU page on the hot loop.
    a=src.index('Success:\n')
    b=src.index('StreamWrap:\n')
    loop=src.index('EliasLoop:\n')
    return src[:loop]+src[a:b]+src[loop:a]+src[b:]

def program():
    build=runs.adapt(base,base.program,[('    symbols=dict(','    src=source(src)\n    symbols=dict(')])
    build.__globals__['source']=source
    return build()

def swap(raw,reverse):
    a,b=runs.program()[0],program()[0]
    if reverse:a,b=b,a
    assert len(a)==len(b)==480 and raw[AT:AT+480]==a
    return raw[:AT]+b+raw[AT+480:]

def compose(raw):
    return swap(raw,False)

def inverse(image):
    return swap(image,True)

if __name__=='__main__':
    raw=batch.T.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    a,ca,before=batch.one(raw,runs.program()[1])
    b,cb,after=batch.one(image,program()[1])
    assert batch.T.regs(ca)==batch.T.regs(cb)
    for lo,hi in ((0,0x17b),(0x101+ca.sp,0x8000)):
        assert list.__getitem__(a,slice(lo,hi))==list.__getitem__(b,slice(lo,hi))
    for key in ('ram','rawtags','chr_latches','low_bank','vram','ppuctrl','toggle','buffer',
                'ppu_addr','ppu_log','ppu_reads','joint_io_writes','cf_ordered_RAM'):
        assert getattr(a,key)==getattr(b,key),key
    print(sha256(image).hexdigest(),before['cycles'],after['cycles'],before['cycles']-after['cycles'])
