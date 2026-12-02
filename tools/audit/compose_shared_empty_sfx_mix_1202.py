"""UNQUALIFIED shared mixer/empty-SFX source candidate; memory bytes only.

The existing MMC5 mixed-channel envelope funds an exact empty-SFX path.
No source delivery, ROM write, emulator, music-rate or guard change API.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re

from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU

PARENT='d553bc2e838f9fd86cf50fdc1d17ca6444d3925660260a8afc0cd8aa70e34992'
CANDIDATE='c54ba09457b398056f353411fbb06db8ec4a50f4fe846b7d0f41ec58a24c4935'
QUALIFIED=False
TAG,START,END,SITE,GUARD=0x9d,0xa58e,0xa92d,0xa532,0xa8f5
BANK_SHA='b1b068f60ccc07c5f6d99b4122aca505bc1660089b0900be4b53eab08964fedf'
OLD_MIXED_SHA='e41213b74c1cc5e604482370066a7b5639cd2e0a5d813335898e011d0ad0b110'
NEW_MIXED_SHA='107b3c1c5cc7345cc08c32552e05194fb5e08872801fb146198a62505c98d2ed'
GUARD_SHA='b12a3ee9374fb54d6927d91ae3b0e759083c6ea96f9c0d516199ea8b6bda00ca'
FIELDS=dict(GuestMixMask=0x72de,GuestMixOwner=0x72e4,GuestMixValue=0x72e3,
 GuestMixChanged=0x72e0,GuestFxApu=0x7292,GuestNativeApu=0x7282,
 GuestApuLast=0x72ca,GuestFxDirty=0x72ba,GuestNativeDirty=0x72aa,
 GuestMixRegister=0x72e2,GuestMixChannel=0x72e1,PauseModeFlag=0x07c7,
 PauseSoundQueue=0x0100,Square1SoundQueue=0x0105,Square2SoundQueue=0x0104,
 NoiseSoundQueue=0x0103,Square1SoundBuffer=0x0156,Square2SoundBuffer=0x0157,
 NoiseSoundBuffer=0x0159,OperMode=0x0771)
EMPTY_FIELDS=('PauseModeFlag','Square1SoundQueue','Square2SoundQueue',
 'NoiseSoundQueue','Square1SoundBuffer','Square2SoundBuffer','NoiseSoundBuffer')
H=lambda data:sha256(data).hexdigest()

def off(pc):
 return 16+(TAG&127)*8192+(pc&8191)

def a(name,index=0):
 return '$%04x'%(FIELDS[name]+index)

def assemble(source,origin):
 """The tested in-memory three-pass assembler; no external build files."""
 lines=[line.split(';',1)[0].strip()for line in source.splitlines()]
 labels={line[:-1]:origin for line in lines if line.endswith(':')}
 asm=Assembler(MPU(memory=[0]*65536))
 for passno in range(3):
  code=bytearray()
  for line in lines:
   if not line:continue
   if line.endswith(':'):labels[line[:-1]]=origin+len(code);continue
   line=re.sub(r'\b([A-Za-z_][A-Za-z_0-9]*)\b',
    lambda m:'$%04x'%labels[m[1]]if m[1]in labels else m[0],line)
   line=re.sub(r'#(\d+)\b',lambda m:'#$%02x'%int(m[1]),line)
   if passno==2 and line[:3].upper()in('BCC','BCS','BEQ','BNE','BMI','BPL','BVC','BVS'):
    delta=int(line.split('$')[1],16)-(origin+len(code)+2)
    assert -128<=delta<=127,('source branch',line,hex(origin+len(code)),delta)
   code.extend(asm.assemble(line,pc=origin+len(code)))
 return bytes(code),labels

def mixed(fold):
 s=[]
 for c in range(4):
  s+=[' lda #0']if c<2 else[' lda '+a('GuestMixMask'),' and #$%02x'%(1<<c)]
  s+=[' sta '+a('GuestMixOwner')]
  for r in range(4):
   i=c*4+r
   if i not in(9,13):
    s+=[' lda '+a('GuestMixOwner'),' beq Native%d'%i,' lda '+a('GuestFxApu',i),' jmp Value%d'%i,'Native%d:'%i,' lda '+a('GuestNativeApu',i),'Value%d:'%i]
    s+=[' sta '+a('GuestMixValue'),' cmp '+a('GuestApuLast',i),' bne Write%d'%i]
    if not(fold and c<2):
     s+=[' lda '+a('GuestMixChanged'),' and #$%02x'%((1<<c)&8),' bne Write%d'%i]
    s+=[' lda '+a('GuestMixOwner'),' beq NativeDirty%d'%i,' lda '+a('GuestFxDirty',i),' jmp Dirty%d'%i,'NativeDirty%d:'%i]
    s+=[' lda '+a('GuestNativeDirty',i)]
    s+=['Dirty%d:'%i]
    s+=[' beq Next%d'%i,'Write%d:'%i,' lda '+a('GuestMixValue'),' sta $%04x'%(0x4000+i),' sta '+a('GuestApuLast',i),'Next%d:'%i]
   s+=[' lda #0',' sta '+a('GuestNativeDirty',i),' sta '+a('GuestFxDirty',i)]
 s+=[' lda #16',' sta '+a('GuestMixRegister'),' lda #4',' sta '+a('GuestMixChannel'),' ldx #15',' ldy #3',' cmp #4',' rts']
 return '\n'.join(s)

def empty_source():
 lines=['EmptySharedSfx:',' lda '+a('OperMode'),' beq FullSharedSfx']
 for i,name in enumerate(EMPTY_FIELDS):
  lines+=[' '+('lda'if i==0 else'ora')+' '+a(name)]
 lines+=[' bne FullSharedSfx',' lda '+a('PauseSoundQueue'),' cmp #1',
  ' beq FullSharedSfx',' lda #0',' ldy #0',' rts',
  'FullSharedSfx:',' jmp $a000']
 return '\n'.join(lines)

@lru_cache(maxsize=1)
def program():
 old,old_labels=assemble(mixed(False),START)
 new,new_labels=assemble(mixed(True),START)
 guard,guard_labels=assemble(empty_source(),START+len(new))
 assert len(old)==927 and len(new)==871 and len(guard)==43
 assert START+len(new)==GUARD and H(old)==OLD_MIXED_SHA
 assert H(new)==NEW_MIXED_SHA and H(guard)==GUARD_SHA
 return dict(old=old,new=new,guard=guard,old_labels=old_labels,
  new_labels=new_labels,guard_labels=guard_labels)

def static_extents(raw=None):
 p=program()
 return ((off(START),p['old'],(p['new']+p['guard']).ljust(END-START,b'\xea')),
  (off(SITE),bytes.fromhex('2000a0'),b'\x20'+GUARD.to_bytes(2,'little')))

def guard(raw,reverse=False):
 assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
 normalized=bytearray(raw[16+29*8192:16+30*8192])
 for at,old,new in static_extents():
  expected=new if reverse else old
  assert raw[at:at+len(expected)]==expected,('Mixer preimage',hex(at),reverse)
  local=at-(16+29*8192)
  normalized[local:local+len(old)]=old
 assert H(normalized)==BANK_SHA,'Exact current native9D ownership/source context'

def transform(raw,reverse=False):
 raw=bytes(raw);guard(raw,reverse);image=bytearray(raw)
 for at,old,new in static_extents():
  before,after=(new,old)if reverse else(old,new)
  image[at:at+len(after)]=after
 result=bytes(image);guard(result,not reverse)
 return result

def compose(raw):
 assert H(raw)==PARENT,'Exact installed d553 parent'
 image=transform(raw);assert H(image)==CANDIDATE
 return image

def inverse(image,expected_parent=None):
 raw=transform(image,True);assert transform(raw)==bytes(image)
 if expected_parent is not None:assert H(raw)==expected_parent
 if H(image)==CANDIDATE:assert H(raw)==PARENT
 return raw

