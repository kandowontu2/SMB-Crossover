"""Move only the shared WWF ROM ColdPortrait origin below WORLD.

One immediate operand,24→48, in the existing89-byte WfColdBody service.
All art, colors, menu/BGM publishers, gameplay and acquired packets stay literal.
"""
from pathlib import Path
from hashlib import sha256
import check_shared_tail_residency_1130 as Residency

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
BANK,START,END,PC=96,0xbfa6,0xbfff,0xbfe3
off=lambda b,p:16+b*8192+(p&8191)
OLD=bytes.fromhex('a9c18da17d8d1651ade85f2907aabdaadb201eb5ade85f2907aabd98db8503bd9edb8504bda4db8da17d8d1651ad75008507a90085088506adbd001869188509a9016900850a8d6a01a9ba8d6c01a9a58d6d01a984205a0160')
NEW=OLD[:PC-START]+bytes((48,))+OLD[PC-START+1:]
assert len(OLD)==len(NEW)==89 and OLD[PC-START]==24
NAMES=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT')

def ownership(raw):
    code=raw[off(BANK,START):off(BANK,END)];assert code in(OLD,NEW),'Exact current shared WWF ColdBody89B'
    block=raw[off(BANK,0xa000):off(BANK,0xa000)+8192]
    direct=[0xa000+i for i in range(8190)if block[i]in(0x20,0x4c)and int.from_bytes(block[i+1:i+3],'little')==START]
    assert direct==[0xb67a],('Sole actual ColdPortrait caller',direct)
    assert block[0x1646:0x164c]==bytes.fromhex('08488a489848')
    assert block[0x1677:0x1681]==bytes.fromhex('4c34b920a6bf384c24b6')
    descriptor=block[0x17dc+17*3:0x17dc+18*3];assert descriptor==bytes.fromhex('46b6e0')
    assert all(block[0x17dc+i*3:0x17dc+i*3+3]!=bytes((START&255,START>>8,0xe0))for i in range(36))
    public=[];table=raw[off(79,0xa000):off(79,0xa000)+8192]
    for row in range(144):
        i=table[0x1975+row];tag=table[0x1a33+i];pc=table[0x18e5+row]|table[0x1a05+i]<<8
        if tag&127==BANK and START<=pc<END:public.append((row,pc))
    rda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            if raw[bo+i]&127==BANK and raw[ho+i]==0xbf:rda.append((kind,i))
    assert not public and not rda,(public,rda)
    source=ROOT/'tools/reference/wwf_roster_cold_v1.s';text=source.read_text().split('WfColdBody:\n',1)[1]
    assert 'lda Player_Y_Position\n clc\n adc #24\n sta R6'in text
    recipe=ROOT/'tools/audit/join_wwf_roster_bounded_v1.py';joined=recipe.read_text()
    assert 'WfColdPortrait:\n SaveRuntime\n jsr WfColdIdentity\n jcc WfRuntimeReturnC\n jsr WfColdBody\n sec\n jmp WfReturnPending'in joined
    return dict(passed=True,physical_PRG=BANK,owned_service=[START,END],operand_PC=PC,old_origin_add=24,new_origin_add=48,
        public17=[0xe0,0xb646],sole_internal_body_caller=direct,other_public144_or_RDA224_body_ingress=[public,rda],
        original89_SHA256=H(OLD),source_SHA256=H(source.read_bytes()),recipe_SHA256=H(recipe.read_bytes()),
        scope='Source-authored shared ColdPortrait/service17 only. Current menu/BGM route uses A4 indices18..23; gameplay WfDrawBody has its separate+36 anchor. Actual six-owner caller/menu/BGM/stage controls qualify those reachability contracts.')

def transform(raw,reverse=False):
    raw=bytes(raw);ownership(raw);before,after=(NEW,OLD)if reverse else(OLD,NEW)
    at=off(BANK,START)
    if raw[at:at+89]==after:return raw
    assert raw[at:at+89]==before
    out=bytearray(raw);out[off(BANK,PC)]=after[PC-START]
    assert sum(x!=y for x,y in zip(raw,out))==1
    return bytes(out)

def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result
