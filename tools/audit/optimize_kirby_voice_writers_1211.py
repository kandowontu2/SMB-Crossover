"""Optional V1 literal typed-voice writers; no allocation or mount by itself."""


def transform(source):
    start=source.index('JWrite0X:\n');stop=source.index('JWriteCX:\n',start)
    generic=source[start:source.index('JWrite4X:\n',start)].replace('JWrite0X:', 'JWriteAllX:',1)
    assert generic.endswith('jmp JEmit\n')
    pieces=[]
    for offset,label in ((0,'JWrite0X'),(4,'JWrite4X'),(8,'JWrite8X')):
        pieces.append(f'''{label}:
php
pha
sta GuestNativeApu+{offset},x
sta ${0x4000+offset:04x},x
sta GuestApuLast+{offset},x
lda #0
sta GuestNativeDirty+{offset},x
pla
plp
rts
''')
    return source[:start]+''.join(pieces)+generic+source[stop:]
