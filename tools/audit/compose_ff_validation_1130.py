"""Current FF validation: full16-byte checks and local proven caller factoring."""
from functools import lru_cache
from hashlib import sha256
import check_ff_header_pair_1124 as Pair

H=lambda b:sha256(b).hexdigest()
PARENT='6e67e18ee1821078b5a2fed9e13d56725d7d6341e7651e5fd5f022ff840af088'
CANDIDATE='68cc4977753fa3079a3cf80a15aad25294018ee2e19dd973568e4e754320888c'
off=Pair.offset
GUARDS=(
 (0xb46e,'0848ad0260c916d01ca50fc908d016ad77072901d00fad4a07d00aad0760d00568284c2daa68281860'),
 (0xb5eb,'08206eb49004284c6caf288d6a01a9868d6c01a9958d6d01a9fe4c5a01'),
 (0xb625,'08206eb49004284cbaaf288d6a01a9f58d6c01a9ba8d6d01a9cf4c5a01'),
 (0xaf6c,'08202daab0034c0aac288d6a01a9fe8d6c01a9b98d6d014c0dac'),
 (0xafba,'08202daab0034c0aac288d6a01a99d8d6c01a9ba8d6d014c0dac'),
 (0xac0d,'ada17d48a903205a01084898488a48babd05018da17d8d1651bd04019d0501bd03019d0401bd02019d0301bd01019d0201e89a68aa68a8682860'),
)


@lru_cache(maxsize=1)
def static_extents(raw=None):
    # The three success paths already completed the full current check.
    # Reuse the exact stage saved A/P frame, and retain both standalone host
    # wrappers for callers that have not just passed the stage/header guard.
    return (*Pair.edits(),
            (off(0xb48e),bytes.fromhex('68284c2daa'),bytes.fromhex('4c2faaeaea')),
            (off(0xb5f3),bytes([0x6c]),bytes([0x76])),
            (off(0xb62d),bytes([0xba]),bytes([0xc4])))


def ownership(raw):
    Pair.check_allocation(raw)
    for pc,text in GUARDS:
        code=bytes.fromhex(text)
        assert raw[off(pc):off(pc)+len(code)]==code,(hex(pc),'FF caller/body preimage')
    assert raw[off(0xbff5):off(0xbff5)+11]==bytes([255])*11
    # Match also nonstandard SFC tails: stop at the loaded bank immediate.
    far=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8180):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and
               data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and
               data[i+11]==190 and 0xbff5<=data[i+1]+256*data[i+6]<0xc000):
                far.append((bank,0xa000+i))
    assert not far,far
    pub=raw[16+79*8192:16+80*8192]
    for row in range(144):
        ix=pub[0x1975+row]
        target=pub[0x18e5+row]|pub[0x1a05+ix]<<8
        assert not(pub[0x1a33+ix]==190 and 0xbff5<=target<0xc000)
    page=raw[off(0xa000):off(0xa000)+8192]
    # The sole branch-shaped operand is $90 inside the existing JMP $AF90.
    # Disassemble from the live B4D6 service entry: PHP/JSR/BCC/PLP/JMP.
    assert page[0x14d6:0x14e0]==bytes.fromhex('08206eb49004284c90af')
    for lo,hi in ((0xb48e,0xb493),):
        for pc in range(lo-128,hi+128):
            if page[pc&8191]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                delta=page[(pc+1)&8191]
                target=pc+2+(delta if delta<128 else delta-256)
                assert not(lo<=target<hi and not 0xb46e<=pc<0xb497 and pc!=0xb4de),(hex(pc),hex(target))
        for i in range(8190):
            if page[i]in(0x20,0x4c):
                target=page[i+1]|page[i+2]<<8
                assert not(lo<=target<hi and not 0xb46e<=0xa000+i<0xb497),(hex(i),hex(target))
    return dict(reserved_tail=(62,0xbff5,0xc000),bytes=11,previous_RTS=True,
                no_native_far_prefix_or_same_bank_near_or_public144_target=True,
                all192_lower_and32_upper_RDA_asset_banks_exclude62=True,
                stage_AP_frame='B46E PHP/PHA is the same frame consumed by AA2F',
                trusted_successes=[('B5F2','AF76'),('B62C','AFC4')],
                validation_to_trusted_body='Full B46E check, then only PLP/JMP; no Main header writer',
                standalone_host_wrappers_and_all_rejection_fallbacks_unchanged=True,
                no_new_RAM_or_update_stamp=True)


def compose(raw):
    ownership(raw)
    out=bytearray(raw)
    for at,old,new in static_extents():
        assert raw[at:at+len(old)]==old,(hex(at),'FF validation preimage')
        out[at:at+len(new)]=new
    image=bytes(out)
    if H(raw)==PARENT:assert H(image)==CANDIDATE
    return image


def inverse(image):
    out=bytearray(image)
    for at,old,new in static_extents():
        assert image[at:at+len(new)]==new,(hex(at),'FF validation inverse')
        out[at:at+len(old)]=old
    raw=bytes(out)
    ownership(raw)
    return raw
