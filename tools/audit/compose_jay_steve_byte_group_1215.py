"""Local source-reconstructing Jay/Steve byte-codec child and exact inverse.

Preserves disjoint descendants. No reference-ROM copies or new allocation.
Runtime/fault/interrupt qualification remains separate from this recipe.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_jay_steve_byte_group_1215 as Build
import measure_prince_lzdict_1102_v9 as Old

P,Codec=Build.Packet,Build.Codec
H=lambda b:sha256(b).hexdigest()
SOURCE='92ba843df56c67f7b3ca8ce802dd73e17ab612d14c952e8feeea3be8486b9008'
ENCODER='02502f0868f64aadb143fbe51ab14011a27412d830ddfaad98d8c6f427727dc2'
NEW_COOKIE=bytes.fromhex('aa10201069771c8ddde4832ff40c01dc')
RESTORE={0x103:b'\xad',0x107:b'\x03',0x10b:bytes.fromhex('2036ba'),0x132:bytes.fromhex('20ffb9'),
    0x135:bytes.fromhex('b02020ffb9b008a20820e8b94c51b9a20420e8b94a4a4a4aaabdd7ba'),
    0x157:bytes.fromhex('a20820e8b98dd4baa20820e8b948290f1869038dd6ba684a4a4a4a8dd5ba'),
    0x1e8:P.NEW}

def bindings():
    assert H(Path(Build.__file__).read_bytes())==SOURCE
    assert H(Path(Codec.__file__).read_bytes())==ENCODER

def mount(raw,data,cookie):
    assert len(data)<=P.CAPACITY and len(cookie)==16
    data=bytes(data).ljust(P.CAPACITY,b'\xff');image=bytearray(raw)
    for i,page in enumerate(P.PAGES):
        at=P.CHR+page*1024;image[at:at+1024]=data[i*1024:(i+1)*1024]
    at=P.CHR+P.WAVE*1024+192;image[at:at+832]=data[9216:]
    for at in P.COOKIE_SITES:image[at:at+16]=cookie
    return bytes(image)

def previous(raw):
    data=P.carrier(raw)
    assert all(raw[at:at+16]==NEW_COOKIE for at in P.COOKIE_SITES)
    assert data[0x39d:0x3ad]==NEW_COOKIE and data[9787:]==b'\xff'*(P.CAPACITY-9787)
    decoded=Codec.decode(data[1024:9787],10855)
    packed=Old.encode(decoded);assert len(packed)==8839
    head=bytearray(data[:941])
    for at,old in RESTORE.items():head[at:at+len(old)]=old
    head[0x39d:0x3ad]=P.COOKIE
    canonical=bytes(head)+packed
    cookie=P.following(canonical.ljust(P.CAPACITY,b'\xff'))
    head[0x39d:0x3ad]=cookie
    result=mount(raw,bytes(head)+packed,cookie)
    check=P.inspect(result);assert check['decoded']==decoded and check['used']==9780
    expected,info=Build.prototype(result)
    assert expected==bytes(raw),'Exact source-backed byte-group packet/three cookie views'
    return result,info

def inspect(raw):
    bindings();raw=bytes(raw)
    if raw[P.COOKIE_SITES[0]:P.COOKIE_SITES[0]+4]==bytes.fromhex('aa102010'):
        prior,info=previous(raw);return dict(byte_group=True,old_parent=prior,**info)
    old=P.inspect(raw);return dict(byte_group=False,old=old)

def compose(raw):
    raw=bytes(raw);q=inspect(raw)
    if q['byte_group']:return raw
    image,info=Build.prototype(raw);assert info['cookie']==NEW_COOKIE and info['used']==9787
    return image

def inverse(raw,expected_parent=None):
    raw=bytes(raw);q=inspect(raw);result=q['old_parent']if q['byte_group']else raw
    if expected_parent is not None:assert H(result)==expected_parent
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Codec.ROM.read_bytes();image=compose(raw)
    assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    base=Build.parent();reference=compose(base)
    assert H(reference)=='3d5796f80d027f1e2ef69a693059a78ad654088f2659118f5ffedb6e3a4b25c0'
    q=dict(passed=True,source_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),reference_0a43_candidate_SHA256=H(reference),
        source_SHA256=H(Path(__file__).read_bytes()),prototype_source_SHA256=SOURCE,encoder_source_SHA256=ENCODER,
        local_forward_and_exact_inverse=True,idempotent=True,legacy_packed_bytes_reconstructed=8839,
        new_packed_bytes=8763,header_bytes=1024,packet_used=9787,capacity=P.CAPACITY,spare=261,
        three_cookie_views=NEW_COOKIE.hex(),helper_within_original_1KiB_mount=True)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_Steve_byte_group_component_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('JAY_BYTE_COMPONENT',q['parent_SHA256'],q['candidate_SHA256'],flush=True)

if __name__=='__main__':main()
