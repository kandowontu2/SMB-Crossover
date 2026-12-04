"""Stateless Sonic point-query fast entry; strict C6 memory composition.

The365B owned PointRead envelope and its actual Shape/Sweep JSRs are the only
executable edits. The full public entry remains and every fast reject retries
it. No RAM/cache allocation, ROM writer, installation or emulator API.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
import sonic_sms_native_point_read_1110 as Point
import compose_shared_sonic_snapshot_activation_1202 as Packet

H=lambda data:sha256(data).hexdigest()
PARENT='c6dd7b4d91c5eb5b928efbcbfa92ec5c504931880c5490a8bed6c3e44194e4ba'
CANDIDATE='6fd1e925f289827394ec3e6032a36690bd3f0ac2d5e1f6ef39a56b770bc30909'
QUALIFIED=False
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
START,END=0xb596,0xb703
SOURCE_SHA='fc135d40cb35d115d4854db00b29943b57ee9a454b7cff58f65e2a2e6ddf8eff'
OLD_PAYLOAD='b568ff7b89b0b4529033cf11e3c09f9b894c648a4341333b500a3f7f5a3391f2'

def one(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after)

@lru_cache(None)
def program():
    assert H(Path(Point.__file__).read_bytes())==SOURCE_SHA
    old=Point.build(code=START,scratch=0xc100)
    assert len(old['image'])==END-START==365
    text=Point.SOURCE
    text=one(text,' bpl ClearOutputs\n lda ScreenYHi',' bpl ClearOutputs\n ldy #0\nCheckVerticalHigh:\n lda ScreenYHi')
    before=''' lda ScreenYHi
 beq CheckVerticalLow
 ldx #1
 jmp Reject
CheckVerticalLow:
 lda ScreenYLo
 cmp #32
 bcs CheckVerticalBottom
 ldx #1
 jmp Reject
CheckVerticalBottom:
 cmp #240
 bcc CheckInitialColumns
 ldx #1
 jmp Reject
'''
    after=''' lda ScreenYHi
 bne VerticalNo
 lda ScreenYLo
 cmp #32
 bcc VerticalNo
 cmp #240
 bcc CheckInitialColumns
VerticalNo:
 ldx #1
 jmp Reject
'''
    text=one(text,before,after)
    text=one(text,' cmp #16\n bcc CheckRing\n ldx #4\n jmp Reject\nCheckRing:',
        ' cmp #16\n bcs RingNo\nCheckRing:')
    text=one(text,' beq FormStart\n ldx #4\n jmp Reject\nFormStart:',
        ' beq FormStart\nRingNo:\n ldx #4\n jmp Reject\nFormStart:')
    text=one(text,' lda EndColumnHi\n sbc StartColumnHi\n beq CheckCapacity\n ldx #5\n jmp Reject\nCheckCapacity:',
        ' lda EndColumnHi\n sbc StartColumnHi\n bne InvalidCapacity\nCheckCapacity:')
    text=one(text,' lda QueryColumnHi\n sbc StartColumnHi\n beq CheckOffset\n ldx #6\n jmp Reject\nCheckOffset:',
        ' lda QueryColumnHi\n sbc StartColumnHi\n bne QueryNo\nCheckOffset:')
    text=one(text,' bcc ReadNativeCell\n ldx #6\n jmp Reject\nReadNativeCell:',
        ' bcc ReadNativeCell\nQueryNo:\n ldx #6\n jmp Reject\nReadNativeCell:')
    text=one(text,'Reject:\n stx Status','Reject:\n cpy #0\n beq FullReject\n jmp SonicNativePointRead\nFullReject:\n stx Status')
    text+='''
SonicNativePointFast:
 lda #0
 sta CellYHi
 sta Status
 ldy #1
 jmp CheckVerticalHigh
'''
    definitions={**Point.HOST,**old['fields']}
    source='\n'.join(f'{name}=${value:04x}'for name,value in definitions.items())+'\n'+text
    p=Point.assemble(source,{'POINT':(START,END-START)})
    code=p['images']['POINT'];assert len(code)==362
    assert p['symbols']['SonicNativePointRead']==START
    assert p['symbols']['SonicNativePointFast']==0xb6f3
    assert not any(r['op']in('JSR','PHA','PLA','PHP','PLP','TXS','TSX')for r in p['instructions'])
    writes_y=[r for r in p['instructions']if r['op']in('LDY','TAY','INY','DEY')]
    assert [r['op']for r in writes_y]==['LDY','TAY','TAY','LDY']
    # Before every reject only the entry marker writesY. The sole bodyTAY
    # belongs to successful ReadNativeCell; the other TAY is final C0return.
    return dict(p,source=source,old=old,new=code.ljust(END-START,b'\xea'),
        used=len(code),spare=END-START-len(code),fast=p['symbols']['SonicNativePointFast'])

def kernel_offset(index):
    return Packet.CHR+Packet.CODE_PAGES[index//1024]*1024+index%1024

def construction(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    p=program();k=Packet.kernel(raw)
    assert k[START-0xa000:END-0xa000]==p['old']['image']
    assert H(Packet.payload(raw))==OLD_PAYLOAD
    old_cookie=raw[Packet.COOKIE_AT:Packet.COOKIE_AT+16]
    assert old_cookie==bytes.fromhex('a72b01')+sha256(Packet.payload(raw)).digest()[:13]
    sites=[0xa000+i for i in range(len(k)-2)if k[i:i+3]==bytes.fromhex('2096b5')]
    assert sites==[0xb7ea,0xbaeb],sites
    at=kernel_offset(START-0xa000)
    assert at+365==kernel_offset(END-0xa000)
    result=bytearray(raw);result[at:at+365]=p['new']
    for site in sites:
        call=kernel_offset(site-0xa000)
        result[call:call+3]=bytes((0x20,p['fast']&255,p['fast']>>8))
    new_cookie=old_cookie[:3]+sha256(Packet.payload(result)).digest()[:13]
    result[Packet.COOKIE_AT:Packet.COOKIE_AT+16]=new_cookie
    image=bytes(result)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image,dict(spans=[(at,365),*[(kernel_offset(site-0xa000),3)for site in sites],(Packet.COOKIE_AT,16)],
        actual_Shape_and_Sweep_JSR=sites,full_entry=START,fast_entry=p['fast'],used=p['used'],spare=p['spare'],
        old_cookie=old_cookie.hex(),new_cookie=new_cookie.hex(),new_payload_SHA256=H(Packet.payload(image)))

def compose(raw):return construction(raw)[0]

def inverse(image,expected_parent=PARENT):
    image=bytes(image);p=program();k=Packet.kernel(image)
    assert k[START-0xa000:END-0xa000]==p['new']
    sites=[0xa000+i for i in range(len(k)-2)if k[i:i+3]==bytes((0x20,p['fast']&255,p['fast']>>8))]
    assert sites==[0xb7ea,0xbaeb]
    raw=bytearray(image);at=kernel_offset(START-0xa000)
    raw[at:at+365]=p['old']['image']
    for site in sites:
        call=kernel_offset(site-0xa000);raw[call:call+3]=bytes.fromhex('2096b5')
    old_cookie=bytes.fromhex('a72b01')+sha256(Packet.payload(raw)).digest()[:13]
    raw[Packet.COOKIE_AT:Packet.COOKIE_AT+16]=old_cookie
    raw=bytes(raw);assert H(raw)==expected_parent and compose(raw)==image
    return raw

if __name__=='__main__':
    import json
    raw=ROM.read_bytes();image,layout=construction(raw);assert inverse(image)==raw
    print('SONIC_POINT_LAYOUT '+json.dumps(dict(passed=True,qualified=False,parent_SHA256=PARENT,
        candidate_SHA256=H(image),composer_SHA256=H(Path(__file__).read_bytes()),layout=layout,
        ROM_files=0,Mesen=False),separators=(',',':')),flush=True)
