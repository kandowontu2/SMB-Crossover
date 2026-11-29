"""Lossless34-byte Prince cold-header compaction; no decoder or asset edits.

Supports the current private-first47-page carrier in both old and compact
formats. Frozen historical HEAD/TABLE modules are not modified. extract has
the same four-tuple interface; repack accepts exact packed streams when an
external encoder owns a changed stream. Undo gameplay before expanding a
full combined carrier, because expansion needs34 bytes of free space.
"""
from hashlib import sha256
from contextlib import contextmanager
import struct
from unittest.mock import patch

import prince_private_first_1129 as Legacy

Pipe=Legacy.Pipe
Packet=Pipe.Packet
H=lambda data:sha256(data).hexdigest()
PAGES=(*Pipe.PAGES,Pipe.EXTRA_PAGE)
ORDER=Legacy.ORDER
LOADER=Packet.LOADER
BOOT_BYTES=Pipe.Cold.BOOT_BYTES
WORKER=LOADER+BOOT_BYTES
OLD_HEAD=31806
SAVING=34
NEW_HEAD=OLD_HEAD-SAVING
CAPACITY=len(PAGES)*1024
PARENT='f7e26f1e35ff981c8450109d8c065d6fb08cd3480073c83d994c46c7e7017d9e'
OLD_CODE=bytes.fromhex(
 'a0002030c12000c0a0182030c18c6c01a9c08d6d01a901205a01a0082030c12000c0a0102030c1a9bf48a9a2484c00c08c32c2ad3ac28d37c2ad3bc28d38c2ad3cc28d39c2a9918d90c1ac32c2b93dc28daac08503c8b93dc28dabc08504c8b93dc28d33c2c8b93dc28d34c2c8b93dc28d35c2c8b93dc28d36c2c8b93dc28decc0c8b93dc28dedc0a000200bc220edc19103d103d053e603d010e604a504c9dcd008a9808503a9c28504ad35c2d003ce36c2ce35c2ad35c20d36c2d0d0ad90c1c9d1f01aa9d18d90c1ad37c28d3ac2ad38c28d3bc2ad39c28d3cc24c4ac1ad33c28503ad34c285046068681860ad3cc2c910d00bee3ac2a90c8d3cc2200bc2ad0720ee3bc2d003ee3cc260ae3ac2bd6ec28d3051bd5dc28d2351a9008d30512c0220ad3cc28d0620ad3bc28d0620ad072060')
NEW_CODE=bytes.fromhex(
 'a0002030c12000c0a0182030c18c6c01a9c08d6d01a901205a01a0082030c12000c0a0102030c1a9bf48a9a2484c00c08c10c2a202bd18c29d15c2ca10f7a9918d75c1ac10c2a2feb91bc29dacbf9505c8e8d0f4a2fcb91bc29d15c1c8e8d0f6b91bc28decc0c8b91bc28dedc0a00020e9c120cbc19103d103d04ce603d010e604a504c9dcd008a9808503a9c28504ad13c2d003ce14c2ce13c2ad13c20d14c2d0d0ad75c1c9d1f013a9d18d75c1a202bd15c29d18c2ca10f74c43c1ad11c28503ad12c285046068681860ad1ac2c910d00bee18c2a90c8d1ac220e9c1ad0720ee19c2d003ee1ac260ae18c2bd4cc28d3051bd3bc28d2351a9008d30512c0220ad1ac28d0620ad19c28d0620ad072060')
BOOT=bytes.fromhex(
 '08682904f059ad0260c926d052ad7507f04dad7a072918d046ad39011041ade0df0de0bfd039adabc00d0ec6d031a200bdbfd29d00c1dd00c1d024e8d0f2bdbfd39d00c2dd00c2d016e8d0f2bd60d19d00c0dd00c0d008e8e0fed0f04c00c11860')
PREFIX_SHA='3745d6762878a783cfabe97db675c2b5fcece222a59968543c1b4ec0c7833078'
assert len(OLD_CODE)==306 and len(NEW_CODE)==272 and len(BOOT)==97
assert WORKER==31423 and CAPACITY==48128 and ORDER==(0,3,1,2)


def carrier(raw):
    """Read all47 owned pages explicitly; no old offset-based table guess."""
    return b''.join(raw[Packet.CHR+p*1024:Packet.CHR+(p+1)*1024] for p in PAGES)


def cursor(header_size):
    page,offset=divmod(header_size,1024)
    address=0x0c00+offset
    return bytes((page-(len(PAGES)-17),address&255,address>>8))


def layout(data):
    """Authenticate fixed code before using either header's shifted offsets."""
    assert len(data)>=NEW_HEAD
    assert H(data[:WORKER])==PREFIX_SHA,'Prince sprite/decoder/bootstrap prefix'
    marker=data[WORKER+0x30:WORKER+0x33]
    if marker==bytes.fromhex('8c32c2'):
        compact=False
    else:
        assert marker==bytes.fromhex('8c10c2'),'Unknown Prince cold-header format'
        compact=True
    code=NEW_CODE if compact else OLD_CODE
    assert data[WORKER:WORKER+len(code)]==code,'Prince cold-worker preimage'
    head=NEW_HEAD if compact else OLD_HEAD
    assert len(data)>=head
    table=head-34
    assert data[table:head]==bytes(p&255 for p in PAGES[-17:])+bytes(p>>8 for p in PAGES[-17:])
    tail=WORKER+len(code)
    assert data[tail:tail+8]==bytes(8),'Cold-loader initial scratch'
    assert data[tail+8:tail+11]==cursor(head),'Initial packed-stream CHR cursor'
    return dict(compact=compact,header=head,table=table,config=table-32,
                code=len(code),tail=tail)


def inspect(raw):
    data=carrier(raw)
    info=layout(data)
    header=data[:info['header']]
    rows=tuple(struct.iter_unpack('<4H',header[info['config']:info['table']]))
    packed,pos=Pipe.split_packed(data,len(header),rows,ORDER)
    chunks=tuple(Packet.decode(value,row[3]) for value,row in zip(packed,rows,strict=True))
    assert data[pos:]==b'\xff'*(len(data)-pos),'Prince carrier tail'
    cookie=Packet.cookie(chunks,data[:pos])
    assert raw[Packet.COOKIE:Packet.COOKIE+16]==cookie,'Prince packet cookie'
    return dict(info,header_bytes=header,rows=rows,packed=tuple(packed),
                chunks=chunks,cookie=cookie,used=pos)


def extract(raw):
    """Drop-in result interface for terrain observers using Loader.extract."""
    p=inspect(raw)
    return p['chunks'],p['rows'],p['cookie'],p['used']


@contextmanager
def compatibility():
    """Adapt historical observer reads without changing any format constants.

    Build.Pipe and the controls' Trial both reference this exact Pipe module.
    Earlier carriers keep their original extractor. Compact images are read
    directly, even when expanding their current gameplay payload cannot fit.
    """
    previous=Pipe.extract
    def adaptive(raw):
        data=carrier(raw)
        marker=data[WORKER+0x30:WORKER+0x33]
        current=(data[WORKER:WORKER+len(OLD_CODE)]==OLD_CODE)
        if marker==bytes.fromhex('8c10c2') or current:
            return extract(raw)
        return previous(raw)
    with patch.object(Pipe,'extract',adaptive):
        yield


def header_format(header,compact):
    info=layout(header)
    if info['compact']==compact:return bytes(header)
    following=NEW_CODE if compact else OLD_CODE
    result=bytearray(header[:WORKER]+following+header[info['tail']:])
    tail=WORKER+len(following)
    result[tail+8:tail+11]=cursor(len(result))
    layout(result)
    return bytes(result)


def _mount(raw,header,packed,chunks):
    payload=bytes(header)+b''.join(packed[i] for i in ORDER)
    assert len(payload)<=CAPACITY,('Prince carrier capacity',len(payload),CAPACITY)
    image=bytearray(raw)
    cookie=Packet.cookie(chunks,payload)
    image[Packet.COOKIE:Packet.COOKIE+16]=cookie
    for i,page in enumerate(PAGES):
        at=Packet.CHR+page*1024
        image[at:at+1024]=payload[i*1024:(i+1)*1024].ljust(1024,b'\xff')
    return bytes(image)


def transform(raw,reverse=False):
    p=inspect(raw)
    assert p['compact']==reverse,'Header transform already applied or absent'
    header=header_format(p['header_bytes'],not reverse)
    image=_mount(raw,header,p['packed'],p['chunks'])
    q=inspect(image)
    assert (q['rows'],q['packed'],q['chunks'])==(p['rows'],p['packed'],p['chunks'])
    return image


def compose(raw):
    assert H(raw)==PARENT,'Current FF parent'
    image=transform(raw)
    assert inverse(image)==raw
    return image


def inverse(image):
    return transform(image,reverse=True)


def repack(raw,chunks,rows=None,*,packed=None,compact=None):
    """Preserve unchanged bitstreams; allow supplied exact changed encodings.

    Keep compact=True while reversing a gameplay component whose old-header
    form cannot fit. Only then call inverse to restore the old carrier.
    """
    p=inspect(raw)
    chunks=tuple(chunks)
    rows=tuple(rows or p['rows'])
    assert len(chunks)==len(rows)==4
    if packed is None:
        packed=tuple(p['packed'][i] if value==p['chunks'][i] else Packet.encode(value)
                     for i,value in enumerate(chunks))
    packed=tuple(packed)
    assert len(packed)==4
    assert all(Packet.decode(value,len(chunk))==chunk for value,chunk in zip(packed,chunks,strict=True))
    config=list(rows)
    for i in range(4):
        start=0xe100-len(packed[1]) if i==1 else rows[i][0]
        config[i]=(start,rows[i][1],len(packed[i]),len(chunks[i]))
    assert config[0][:2]==(0xc500,0xa000)
    assert config[1][1]==0xc800 and config[2][:2]==(0xc300,0xc100)
    assert config[3][:2]==(0xc280,0xa000)
    assert 0<len(packed[0])<=0xdc00-0xc280
    assert 0<len(packed[1])<=0xdc00-0xc280
    assert 0<len(packed[2])<=0xdc00-0xc300
    assert 0<len(packed[3])<=0xdc00-0xc280
    header=bytearray(header_format(p['header_bytes'],p['compact'] if compact is None else compact))
    at=layout(header)['config']
    struct.pack_into('<16H',header,at,*(v for row in config for v in row))
    image=_mount(raw,header,packed,chunks)
    q=inspect(image)
    assert (q['chunks'],q['rows'],q['packed'])==(chunks,tuple(config),packed)
    return image


def static_extents(raw):
    """Actual changed file spans, including only cookie and owned carrier."""
    image=transform(raw)
    extents=[]
    for at in range(len(raw)):
        if raw[at]!=image[at]:
            if extents and extents[-1][1]==at:extents[-1][1]+=1
            else:extents.append([at,at+1])
    assert all(Packet.COOKIE<=a<b<=Packet.COOKIE+16 or
               all((at-Packet.CHR)//1024 in PAGES for at in range(a,b))
               for a,b in extents)
    return tuple(map(tuple,extents))

