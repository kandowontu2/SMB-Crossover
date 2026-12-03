"""Unqualified current FF per-chunk tile-window calculation, memory only.

The complete existing348-byte body owns the rewrite. Move its reject leaf
near the five admission branches to fund calculating the constant tile-window
once. FfTemp is already zero after the original Find loop; restore that zero
before returning. No new RAM, table, packet, entry or file writer.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re

import compose_shared_ff_body_decode_1203 as Previous

PARENT='daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
CANDIDATE='7380136e0f7a03008a8fda03f189d2dbb05dca685ad77f8206bf7533038fc06a'
QUALIFIED=False
START,END=Previous.START,Previous.END
PACKET,COOKIE=Previous.PACKET,Previous.COOKIE
KERNEL_START,KERNEL_END=Previous.KERNEL_START,Previous.KERNEL_END
H=lambda b:sha256(b).hexdigest()
kernel,cookie,derived_cookie=Previous.kernel,Previous.cookie,Previous.derived_cookie


@lru_cache(maxsize=1)
def program():
 p=Previous.program();old_source=p['new_source'];source=old_source
 empty='Empty:\n lda #0\n sta FfRenderBuffer\n clc\n rts'
 assert source.count(empty)==1
 source=source.replace(empty,'')
 assert source.count(' iny\nFind:')==1
 source=source.replace(' iny\nFind:',' iny\n jmp Find\n'+empty+'\nFind:')
 # After Find, the decremented chunk index is exactly zero. Its existing
 # byte may hold the per-chunk window until the original zero is restored.
 assert source.count('Found:\n lda (R0),y')==1
 source=source.replace('Found:\n lda (R0),y',
  'Found:\n lda FfTemp2\n ror\n ror\n ror\n and #$c0\n sta FfTemp\n lda (R0),y')
 before=''' lda R7
 and #31
 asl
 sta FfRenderBuffer+1,x
 lda FfTemp2
 beq WindowMerged
 ror
 ror
 ror
 and #$c0
WindowMerged:
 ora FfRenderBuffer+1,x
 sta FfRenderBuffer+1,x'''
 after=''' lda R7
 and #31
 asl
 ora FfTemp
 sta FfRenderBuffer+1,x'''
 assert source.count(before)==1
 source=source.replace(before,after)
 assert source.count(' lda R6\n sta FfRenderBuffer\n')==1
 source=source.replace(' lda R6\n sta FfRenderBuffer\n',
  ' lda #0\n sta FfTemp\n lda R6\n sta FfRenderBuffer\n')
 fields=dict(FfSlot=0x5c0f,FfTemp=0x5c0d,FfTemp2=0x5c0e,FfGraphicsBank=0xb3c5,
  FfEntryRecord=0xd028,FfRecordLo=0xd0c6,FfRecordHi=0xd116,FfRenderPage=0x5c7f,
  FF_FIRST_CHR=756,SmChrBank=0x6b08,FfRenderYOffset=0x5c7d,
  FfRectX=0x5c16,FfRectY=0x5c18,PlayerOutlinesOff=0x7eb8,FfRenderBuffer=0x5c40,
  **{f'R{i}':i+3 for i in range(8)})
 pre='\n'.join(f'{k}=${v:04x}'for k,v in fields.items())+'\n.segment "CHUNK"\nFfRenderChunk:\n'
 # Keep the first three long branches, preserving the exact GraphicsBank
 # JSR address and even its retired stack bytes. The two later short reject
 # branches alone fund the change without needing those earlier bytes.
 for long,short in(('jcc','bcc'),('jeq','beq')):
  source=source.replace(f' {long} Empty',f' {short} Empty')
 number=0
 def lower(m):
  nonlocal number
  inv={'jcs':'bcc','jcc':'bcs','jeq':'bne','jne':'beq'}[m[1]]
  label=f'LongSkip{number}';number+=1
  return f' {inv} {label}\n jmp {m[2]}\n{label}:'
 lowered=re.sub(r'(?m)^ (jcs|jcc|jeq|jne) (\w+)\s*$',lower,source)
 built=Previous.Study.assemble(pre+lowered,{'CHUNK':(START,END-START)})
 used=built['used']['CHUNK'];new=built['images']['CHUNK'].ljust(END-START,b'\xea')
 assert used<=348 and len(new)==len(p['new'])==348
 return dict(old=p['new'],new=new,old_source=old_source,new_source=source,
  old_symbols=p['new_symbols'],new_symbols=built['symbols'],used=used,
  new_instructions=built['instructions'])


def extents(raw):
 assert H(raw)==PARENT
 p=program();old=kernel(raw)
 assert old[KERNEL_START:KERNEL_END]==p['old']
 before=cookie(raw);assert before==derived_cookie(old,before[:4])
 changed=bytearray(old);changed[KERNEL_START:KERNEL_END]=p['new']
 after=derived_cookie(bytes(changed),before[:4])
 return ((PACKET+KERNEL_START,p['old'],p['new']),(COOKIE,before,after))


static_extents=extents


def compose(raw):
 raw=bytes(raw);result=bytearray(raw)
 for at,old,new in extents(raw):
  assert raw[at:at+len(old)]==old and len(old)==len(new)
  result[at:at+len(new)]=new
 result=bytes(result)
 assert len(result)==len(raw)==2097168
 assert cookie(result)==derived_cookie(kernel(result),cookie(result)[:4])
 if CANDIDATE is not None:assert H(result)==CANDIDATE
 return result


def inverse(image,expected_parent=None):
 image=bytes(image);p=program();assert kernel(image)[KERNEL_START:KERNEL_END]==p['new']
 assert cookie(image)==derived_cookie(kernel(image),cookie(image)[:4])
 result=bytearray(image);result[PACKET+KERNEL_START:PACKET+KERNEL_END]=p['old']
 result[COOKIE:COOKIE+16]=derived_cookie(kernel(result),cookie(image)[:4]);result=bytes(result)
 assert H(result)==PARENT and compose(result)==image
 if expected_parent is not None:assert H(result)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
 return result


def describe(raw):
 image=compose(raw);p=program()
 return dict(parent_SHA256=H(raw),candidate_SHA256=H(image),used=p['used'],owned_bytes=348,
  extra_RAM_or_tables=0,ROM_files=0,qualified=False,
  old_kernel_SHA256=H(kernel(raw)),new_kernel_SHA256=H(kernel(image)),
  code_source_SHA256=H(Path(__file__).read_bytes()))
