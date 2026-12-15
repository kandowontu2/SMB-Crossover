"""Local same-1KiB Jay/Steve output-tail child and exact source inverse.

Only the existing packet and its three cookie views change. Disjoint installed
children survive both directions. Runtime qualification is recorded separately.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_jay_output_tail_1215 as Build

P=Build.P
H=lambda b:sha256(b).hexdigest()
PINS={Build.__file__:'f33d61f3b61ef8e7016bafbe014bd472b6db36f5b687c1ddcef0dae1d6e6938f',
    Build.Base.__file__:'7d698af772d398eee59ae3cacde289d2d5b0d16868b96a0094aeba95b1fc6142',
    Build.Base.Count.__file__:'c3e76c1ca3f485baefef640addfa8fef34cc5c0bcfa2787219b237a105eb2cde',
    P.__file__:'a39b813263b5d6103a3d729977c30cbc206d29b2bbd88e62d52ec85a16aed608'}
NEW_COOKIE=bytes.fromhex('aa102013f4993c498f19e6c224193b16')
OLD_PUT=bytes.fromhex('a000aecebad0029103d103f0034cb4b98d00a8ee72bad00fee73baad73bac9b8d005a9a88d73bae603d002e60420bfbad02badd0bac96ef024aed0babd2fbb8503bd30bb8504bd31bb20e1b9bd32bb8505bd33bb85068a1869058dd0ba60')
OLD_COUNT=bytes.fromhex('a505d002c606c605a505050660')
OLD_INIT=bytes.fromhex('a9008dd3bae6074c36baeaeaea')

def bindings():
    for path,digest in PINS.items():assert H(Path(path).read_bytes())==digest,path
    P.bindings()

def previous(raw):
    data=bytearray(P.P.carrier(raw));head=bytes(data[:1024])
    assert all(raw[at:at+16]==NEW_COOKIE for at in P.P.COOKIE_SITES)
    assert head[0x39d:0x3ad]==NEW_COOKIE and data[9787:]==b'\xff'*261
    reverse={v:k for k,v in Build.FIELDS.items()}
    for pc,op in Build.Base.graph(head).items():
        if len(op)==3 and int.from_bytes(op[1:],'little')in reverse:
            data[pc-0xb800+1:pc-0xb800+3]=reverse[int.from_bytes(op[1:],'little')].to_bytes(2,'little')
    data[0x36:0x3b]=b'\xea'*5
    data[0x1ff:0x20c]=OLD_INIT
    data[0x261:0x2bf]=OLD_PUT
    data[0x2bf:0x2cc]=OLD_COUNT
    data[0x2cc:0x2d3]=bytes(7)
    for pc,address in ((0xb8fa,0xba72),(0xb8ff,0xba73),(0xb91b,0xba9a),(0xb975,0xba72),(0xb97f,0xba73)):
        data[pc-0xb800+1:pc-0xb800+3]=address.to_bytes(2,'little')
    data[0x39d:0x3ad]=P.NEW_COOKIE
    result=P.mount(raw,data,P.NEW_COOKIE)
    parent=P.inspect(result);assert parent['byte_group']
    expected,info=Build.prototype(result)
    assert expected==bytes(raw),'Exact source-backed output tail, field relocation and three cookie views'
    return result,info

def inspect(raw):
    bindings();raw=bytes(raw)
    if raw[P.P.COOKIE_SITES[0]:P.P.COOKIE_SITES[0]+4]==NEW_COOKIE[:4]:
        prior,info=previous(raw);return dict(output_tail=True,old_parent=prior,**info)
    q=P.inspect(raw);assert q['byte_group'],'Requires the delivered v10 byte-group parent'
    return dict(output_tail=False,parent=q)

def compose(raw):
    raw=bytes(raw);q=inspect(raw)
    if q['output_tail']:return raw
    result,info=Build.prototype(raw);assert info['cookie']==NEW_COOKIE
    return result

def inverse(raw,expected_parent=None):
    raw=bytes(raw);q=inspect(raw);result=q['old_parent']if q['output_tail']else raw
    if expected_parent is not None:assert H(result)==expected_parent
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=P.Codec.ROM.read_bytes();image=compose(raw)
    assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    # One untouched byte outside the owned packet/cookies is a disjoint child.
    foreign=bytearray(raw);foreign[0x40010]^=1;foreign=bytes(foreign)
    other=compose(foreign);assert inverse(other)==foreign and other[0x40010]==foreign[0x40010]
    changed=[i for i,(x,y)in enumerate(zip(raw,image))if x!=y]
    owned=set()
    for page in P.P.PAGES:owned.update(range(P.P.CHR+page*1024,P.P.CHR+(page+1)*1024))
    owned.update(range(P.P.CHR+P.P.WAVE*1024+192,P.P.CHR+(P.P.WAVE+1)*1024))
    for at in P.P.COOKIE_SITES:owned.update(range(at,at+16))
    assert set(changed)<=owned
    assert P.P.carrier(raw)[1024:]==P.P.carrier(image)[1024:]
    q=dict(passed=True,source_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        sources={str(Path(p).as_posix()):v for p,v in PINS.items()},cookie=NEW_COOKIE.hex(),
        local_exact_inverse_idempotent_disjoint=True,encoded8763_bytes_literal=True,
        same_1KiB_kernel=True,seven_scalar_relocations=Build.FIELDS,changed_bytes=len(changed),
        packet_used=9787,capacity=10048,spare=261)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_output_tail_component_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_OUTPUT_TAIL_COMPONENT',H(raw),H(image),q['changed_bytes'],flush=True)

if __name__=='__main__':main()
