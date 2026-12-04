"""Unqualified strict b060 FF empty-contact prototype, in memory only.

The original weapon update runs first. Only a six-zero enemy-flag sweep can
elide its24 pure failed contacts. No RAM allocation, ROM writer or installer.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
H=lambda b:sha256(b).hexdigest()
PARENT='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
CANDIDATE=None;QUALIFIED=False
PACKET=1048592+893*1024
COOKIE=16+62*8192+0xf0e
KERNEL_SHA='01ec0e521c7648ffcfc9a9ba164ba054e1cb9d053db6dbfcf2f6d11ac1d5c9ef'
OLD=bytes.fromhex('ad0260c916f0034cacb7e00690034cacb7b510d0034cacb710034cacb7b51f2920f0034cacb7b517c906d009b51fc90290034cacb7b517c915900bc92df007c933f0034cacb7b5a5c901f0034cacb7bd4606c91590034cacb70a0aa8b90de28d0d5c1875768d105ca9002c0d5c1002a9ff755d8d115cb5be18790ee290034cacb78d125cb90fe238f90de2186901f01cc941b0188d135cb910e238f90ee2186901f009c941b0058d145c3860')
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)


@lru_cache(None)
def program():
    assert len(OLD)==172
    source='''Fail=$b7ac
.segment "TARGET"
FfHostTarget:
lda $6002
cmp #22
beq Owner
EarlyNo:
clc
rts
Owner:
cpx #6
bcs EarlyNo
lda $10,x
beq EarlyNo
bmi EarlyNo
lda $1f,x
and #$20
bne EarlyNo
lda $17,x
cmp #6
bne ReloadKind
lda $1f,x
cmp #2
bcs EarlyNo
ReloadKind:
lda $17,x
cmp #$15
bcc Kind
cmp #$2d
beq Kind
cmp #$33
bne EarlyNo
Kind:
lda $a5,x
cmp #1
bne EarlyNo
lda $0646,x
cmp #$15
bcs EarlyNo
'''
    # Exact original geometry instructions, with one existing five-byte
    # long-reject idiom shortened to the same fixed failure leaf.
    pc=0xb759
    while pc<0xb7ac:
        i=pc-0xb700;op=OLD[i];mn,mode=MPU.disassemble[op];n=SIZES[mode]
        assert mn not in('???','BRK')
        if OLD[i:i+5]==bytes.fromhex('90034cacb7'):
            source+=f'G{pc:04x}:\nbcs Fail\n';pc+=5;continue
        v=int.from_bytes(OLD[i+1:i+n],'little')if n>1 else None
        if mode=='rel':
            target=pc+2+int.from_bytes(OLD[i+1:i+2],'little',signed=True)
            operand='Fail'if target==0xb7ac else f'G{target:04x}'
        elif mode=='imp':operand=''
        elif mode=='acc':operand='a'
        elif mode=='imm':operand=f'#${v:02x}'
        else:
            operand=f'${v:04x}'if n==3 else f'${v:02x}'
            if mode in('abx','zpx'):operand+=',x'
            if mode in('aby','zpy'):operand+=',y'
        source+=f'G{pc:04x}:\n{mn.lower()} {operand}\n';pc+=n
    source+='''.segment "SWEEP"
FfEmptySweep:
jsr $b030
lda $10
ora $11
ora $12
ora $13
ora $14
ora $15
bne Occupied
pla
pla
lda #$18
ldx #$ff
clc
rts
Occupied:
rts
'''
    p=assemble(source,{'TARGET':(0xb700,144),'SWEEP':(0xb790,26)})
    assert len(p['images']['TARGET'])==144 and len(p['images']['SWEEP'])==26
    code=p['images']['TARGET']+p['images']['SWEEP']+b'\xea\xea'
    assert len(code)==len(OLD)
    return dict(p,new=code)


def kernel(raw):return bytes(raw[PACKET:PACKET+8192])


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    k=kernel(raw);assert H(k)==KERNEL_SHA and k[0x1700:0x17ac]==OLD
    assert k[0x17ac:0x17ae]==bytes.fromhex('1860')and k[0x18a0:0x18a3]==bytes.fromhex('2030b0')
    before=raw[COOKIE:COOKIE+16];assert before==before[:4]+sha256(k).digest()[:12]
    new=bytearray(k);new[0x1700:0x17ac]=program()['new'];new[0x18a0:0x18a3]=bytes.fromhex('2090b7')
    result=bytearray(raw);result[PACKET:PACKET+8192]=new
    result[COOKIE:COOKIE+16]=before[:4]+sha256(new).digest()[:12]
    result=bytes(result)
    if CANDIDATE is not None:assert H(result)==CANDIDATE
    return result


def inverse(image):
    image=bytes(image);k=kernel(image)
    assert k[0x1700:0x17ac]==program()['new']and k[0x18a0:0x18a3]==bytes.fromhex('2090b7')
    assert image[COOKIE:COOKIE+16]==image[COOKIE:COOKIE+4]+sha256(k).digest()[:12]
    old=bytearray(image);old[PACKET+0x1700:PACKET+0x17ac]=OLD
    old[PACKET+0x18a0:PACKET+0x18a3]=bytes.fromhex('2030b0')
    old[COOKIE:COOKIE+16]=image[COOKIE:COOKIE+4]+sha256(kernel(old)).digest()[:12]
    old=bytes(old);assert H(old)==PARENT and compose(old)==image
    return old
