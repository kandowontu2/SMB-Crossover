"""Exact local Prince five-stage codec child; source qualification separate.

Existing47 carriers and cookie only. Temporary helper C26A..<C2BA and wrap
C2C0 have root's scoped source-only authorization. No new ROM/RAM/pages.
PrefixA72602 is retained provisionally for validator/lifetime qualification;
the fourth byte is part of the13-byte digest, never a guessed version.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,struct
import prince_packet_optimal_1129 as Optimal
import study_prince_byte_restore_1215 as Build

P=Build.P
H=lambda b:sha256(b).hexdigest()
OLD_PACKET_SHA='8d84a655b23f45a40094b3b0c555e1050ce8dab4e8965ed1a27ca7fbfc399edb'
OLD_COOKIE=bytes.fromhex('a726021af8985a0e1eb4ab962a0d4cdf')
CHUNKS=('82cdbd9b7da92e75726505ce5eee8a6a14ebbfae62e44c26e2a2bf7afe2ac502',
    'f111e2298140ff97ccff23659759d6a8db610a2619fc86dbb098298291634d29',
    '41fb06488732d906be4d526bdb2f14c09348b125947bd7b6bcf6f4406547b3c1',
    '436023c5b58c2d7c078b26f79340f52bae9222f81409eeba5f20fbdec7bee699')
SOURCES={
    'study_prince_byte_restore_1215.py':'cfaaca8c8fdaa37d5ac1c1d37635f1da18ac9e79377f34051d8c0b874ca7a221',
    'study_prince_byte_group_1215.py':'a254bea06cc6cc3e9a4af19380b3e0c8a0d20981b6719f3233367b5070617dd6',
    'study_cold_byte_codecs_1215.py':'02502f0868f64aadb143fbe51ab14011a27412d830ddfaad98d8c6f427727dc2',
    'prince_packet_optimal_1129.py':'beef0202478a8291aac288d679f7ae8f544eaf9f7378366b2bab565ba91f8ffd',
    'prince_cold_packet_1111.py':'ddaec6fc44b54c9839faac960928436267644444f4867e48476163de9b124213'}
_known={}


def bindings():
    for name,expected in SOURCES.items():assert H(Path(__file__).with_name(name).read_bytes())==expected,('Frozen exact recipe',name)


def mount(raw,payload,cookie):
    assert len(payload)<=48128 and len(cookie)==16
    image=bytearray(raw);image[P.COOKIE:P.COOKIE+16]=cookie;payload=payload.ljust(48128,b'\xff')
    for i,page in enumerate(P.PAGES):
        at=P.CHR+page*1024;image[at:at+1024]=payload[i*1024:(i+1)*1024]
    return bytes(image)


def legacy(raw,q):
    chunks=q['chunks'];assert tuple(map(H,chunks))==CHUNKS
    packed=tuple(Optimal.encode(data)if i==1 else P.Packet.Packet.encode(data)for i,data in enumerate(chunks))
    header=bytearray(q['header_bytes'][:P.Packet.WORKER]);header[P.DECODER:P.DECODER+254]=P.NEW
    rows=((0xc500,0xa000,len(packed[0]),len(chunks[0])),
        (0xe100-len(packed[1]),0xc800,len(packed[1]),len(chunks[1])),
        (0xc300,0xc100,len(packed[2]),len(chunks[2])),
        (0xc280,0xa000,len(packed[3]),len(chunks[3])))
    header.extend(P.Packet.NEW_CODE);header.extend(bytes(8)+P.Packet.cursor(P.HEAD))
    header.extend(struct.pack('<16H',*(v for row in rows for v in row)))
    header.extend(bytes(page&255 for page in P.PAGES[-17:])+bytes(page>>8 for page in P.PAGES[-17:]))
    assert len(header)==P.HEAD
    payload=bytes(header)+b''.join(packed[i]for i in P.ORDER)
    cookie=P.Packet.Packet.cookie(chunks,payload)
    assert cookie==OLD_COOKIE and H(payload.ljust(48128,b'\xff'))==OLD_PACKET_SHA,'Exact legacy encoder reconstruction'
    return mount(raw,payload,cookie)


def inspect(raw):
    bindings();raw=bytes(raw);data=P.Packet.carrier(raw);cookie=raw[P.COOKIE:P.COOKIE+16]
    if H(data)==OLD_PACKET_SHA:
        q=Build.G.CURRENT_INSPECT(raw);assert cookie==OLD_COOKIE
        q['byte_restore']=False;return q
    known=_known.get(H(data))
    if known is not None:
        expected_data,expected_cookie,info=known
        if data==expected_data and cookie==expected_cookie:return dict(info)
    # Bound typed sizes before Python decoding a newly encountered packet.
    rows=tuple(struct.iter_unpack('<4H',data[P.CONFIG+5:P.TABLE+13]))
    assert len(rows)==5 and tuple(r[1]for r in rows[:4])==(0xa000,0xc800,0xc100,0xa000)
    assert tuple(r[3]for r in rows[:4])==(8159,6112,1607,4054)and rows[4]==(0xc000,0xc000,254,254)
    assert all(0<r[2]<=6464 for r in rows[:4])and rows[2][0]+rows[2][2]<=0xc800
    q=Build.inspect_packet(raw);assert tuple(map(H,q['chunks']))==CHUNKS
    old=legacy(raw,q);expected,layout=Build.prototype(old)
    assert expected==raw,'Exact source-backed byte format, helper, rows, prefix and cookie'
    q['byte_restore']=True
    _known[H(data)]=(data,cookie,dict(q))
    return q


def compose(raw):
    raw=bytes(raw);before=inspect(raw)
    if before['byte_restore']:return raw
    image,layout=Build.prototype(raw);q=Build.inspect_packet(image);q['byte_restore']=True
    assert tuple(map(H,q['chunks']))==CHUNKS and layout['used']==48053
    data=P.Packet.carrier(image);_known[H(data)]=(data,q['cookie'],dict(q))
    assert legacy(image,q)==raw
    return image


def inverse(raw,expected_parent=None):
    raw=bytes(raw);q=inspect(raw);result=legacy(raw,q)if q['byte_restore']else raw
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def record(output):
    raw=Build.C.ROM.read_bytes();assert H(raw)==Build.C.INSTALLED
    image=compose(raw);assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    q=inspect(image);changed=[i for i,(a,b)in enumerate(zip(raw,image))if a!=b]
    assert all(P.COOKIE<=at<P.COOKIE+16 or(at-P.CHR)//1024 in P.PAGES for at in changed)
    result=dict(source_only=True,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        sources=SOURCES,changed_bytes=len(changed),cookie=q['cookie'].hex(),prefix=q['cookie'][:3].hex(),
        packet_used=q['used'],spare=48128-q['used'],helper=[0xc26a,0xc2ba],wrap=0xc2c0,
        inverse_exact=True,idempotent=True,decoded_chunks_exact=True,
        pending=['Independent Ready/full16/prefix validator closure','Actual remount/readback faults and retries/retirement',
            'Genuine reached IRQ/NMI and live-helper/source-stage alias proof','Root native current controls'],
        scope='Explicit current immutable four decoded images, exact own47-page preimage and source-backed inverse. Same3-byte cache-layout prefix with new13-byte digest provisionally; no arbitrary corruption/old-savestate or delivered qualification.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Prince_byte_restore_component_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('PRINCE_BYTE_RESTORE_COMPONENT',result['candidate_SHA256'],q['cookie'].hex(),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args();record(args.output)
