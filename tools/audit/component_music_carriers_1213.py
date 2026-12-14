"""Recover two CHR music pages by sharing identical source pages during cold copy."""
from pathlib import Path
import json
from hashlib import sha256
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[2]
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
H=lambda data:sha256(data).hexdigest()
PIN='744aed5c5e2e066e4c4d30d62bdd64f2ed891e6385e33e1bbcd3deb716c8f16b'
OUT=ROOT/'build/music-carriers-1213/mapper.json'
def off(bank,pc):return 16+8192*bank+(pc&8191)
def page(raw,p):return raw[1048592+p*1024:1048592+(p+1)*1024]
OLD=bytes.fromhex('a9038d3051a50438e9c04a4a18699f8d2b512c0220a90c8d0620a9008d0620ad0720a00060')
# Every caller supplies $C0,$C4,...,$DC. Two shifts leave carry clear.
# ($C0 >> 2) + $6F = $9F. Only $A5 becomes $AF (933 -> 943).
# LDY/STY clears the low PPU address and returns Y=0 at the same time.
NEW=bytes.fromhex('a9038d3051a5044a4a696fc9a5d002a9af8d2b512c0220a90c8d0620a0008c0620ad072060')
WWF=bytes([125,126,127,128,129,130,131,132,155,155,133,155,134,135,136,137])
def compose(raw):
    assert page(raw,933)==page(raw,943)==b'\xff'*1024
    assert page(raw,667)==page(raw,512)==bytes(1024)
    out=bytearray(raw)
    for bank,pc,a,b in [(36,0xb589,OLD,NEW),(96,0xdf7a,WWF,WWF.replace(b'\x9b',b'\x00'))]:
        at=off(bank,pc)
        assert len(a)==len(b) and raw[at:at+len(a)]==a
        out[at:at+len(a)]=b
    return bytes(out)

def run(code,hi,flags):
    ram=bytearray(65536)
    ram[4]=hi
    ram[0xb589:0xb589+len(code)]=code
    c=MPU(memory=ram,pc=0xb589)
    c.p=flags
    c.y=77
    for _ in range(35):
        if ram[c.pc]==0x60:break
        c.step()
    assert ram[c.pc]==0x60 and ram[0x5130]==3 and ram[0x2006]==0 and c.y==0
    return ram[0x512b]+768,c.x,c.y,c.sp

if __name__=='__main__':
    raw=ROM.read_bytes()
    assert H(raw)==PIN
    image=compose(raw)
    for i in range(8):
        for flags in range(256):
            if flags&8:continue
            a=run(OLD,192+4*i,flags)
            b=run(NEW,192+4*i,flags)
            assert a[0]==927+i and b[0]==(943 if i==6 else a[0])
            assert a[1:]==b[1:] and page(raw,a[0])==page(image,b[0])
    at=off(96,0xdf7a)
    for i in range(16):
        assert page(raw,512+raw[at+i])==page(image,512+image[at+i])
    q=dict(parent=PIN,candidate=H(image),bowser_page_cases=1024,WWF_rows=16,
           scope='CPU and byte equality only. Full caller and other reader checks pending.')
    OUT.parent.mkdir(exist_ok=True,parents=True)
    OUT.write_text(json.dumps(q)+'\n')
    print(q)
