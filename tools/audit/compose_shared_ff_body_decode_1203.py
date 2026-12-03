"""UNQUALIFIED exact-current FF descriptor arithmetic source recipe.

Only the existing348-byte private function and native expected16-byte build
cookie change. No new RAM, table, cache, caller entry, or output writer.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import study_shared_ff_body_decode_1203 as Study

PARENT='a6bfa900428b902a968fe2dc504d8810395d9b3748f16d7fde3084b7715ae6e0'
CANDIDATE='bd1a355db91d080870f31685ba5391e953784792b4ad38e82ad733d810a4ddd6'
STUDY_SHA256='cbeb359b82171f38a6d3c8926bf5f199e07a994187adc62676d3433337453eaf'
CHR=1048592
PACKET=CHR+893*1024
COOKIE=16+62*8192+(0xaf0e&8191)
START,END=0xb4a3,0xb5ff
KERNEL_START,KERNEL_END=START-0xa000,END-0xa000
H=lambda b:sha256(b).hexdigest()


@lru_cache(maxsize=1)
def program():
 assert H(Path(Study.__file__).read_bytes())==STUDY_SHA256,'Frozen executed study source'
 p=Study.program()
 old=p['old']['images']['CHUNK'];new=p['trial']['images']['CHUNK'].ljust(len(old),b'\xea')
 assert len(old)==len(new)==348
 assert p['old']['used']['CHUNK']==348 and p['trial']['used']['CHUNK']==347
 return dict(old=old,new=new,old_source=p['old_source'],new_source=p['new_source'],
  old_symbols=p['old']['symbols'],new_symbols=p['trial']['symbols'],
  old_instructions=p['old']['instructions'],new_instructions=p['trial']['instructions'])


def kernel(raw):return bytes(raw[PACKET:PACKET+8192])


def cookie(raw):return bytes(raw[COOKIE:COOKIE+16])


def derived_cookie(payload,prefix):
 assert len(payload)==8192 and len(prefix)==4 and prefix[:2]==bytes((0xa7,22))
 return prefix+sha256(payload).digest()[:12]


def extents(raw):
 assert H(raw)==PARENT,'Exact current WWF-delivered parent'
 p=program();old=kernel(raw)
 assert old[KERNEL_START:KERNEL_END]==p['old'],'Actual complete source function'
 before=cookie(raw)
 assert before==derived_cookie(old,before[:4]),'Complete old source-build cookie'
 changed=bytearray(old);changed[KERNEL_START:KERNEL_END]=p['new'];changed=bytes(changed)
 after=derived_cookie(changed,before[:4])
 return ((PACKET+KERNEL_START,p['old'],p['new']),(COOKIE,before,after))


def static_extents(raw):return extents(raw)


def compose(raw):
 raw=bytes(raw);result=bytearray(raw)
 for at,old,new in extents(raw):
  assert raw[at:at+len(old)]==old and len(old)==len(new)
  result[at:at+len(new)]=new
 result=bytes(result)
 assert len(result)==len(raw)==2097168
 assert cookie(result)==derived_cookie(kernel(result),cookie(result)[:4])
 assert {i for i,(a,b)in enumerate(zip(raw,result))if a!=b}=={
  at+i for at,old,new in extents(raw)for i,(a,b)in enumerate(zip(old,new))if a!=b}
 if CANDIDATE is not None:assert H(result)==CANDIDATE
 return result


def inverse(image,expected_parent=None):
 image=bytes(image)
 if CANDIDATE is not None:assert H(image)==CANDIDATE
 assert cookie(image)==derived_cookie(kernel(image),cookie(image)[:4])
 p=program();result=bytearray(image)
 assert kernel(image)[KERNEL_START:KERNEL_END]==p['new']
 result[PACKET+KERNEL_START:PACKET+KERNEL_END]=p['old']
 previous=derived_cookie(kernel(result),cookie(image)[:4])
 result[COOKIE:COOKIE+16]=previous;result=bytes(result)
 assert H(result)==PARENT and compose(result)==image
 if expected_parent is not None:
  assert H(result)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
 return result


def describe(raw):
 image=compose(raw)
 return dict(parent_SHA256=H(raw),candidate_SHA256=H(image),
  parent_kernel_SHA256=H(kernel(raw)),candidate_kernel_SHA256=H(kernel(image)),
  parent_cookie=cookie(raw).hex(),candidate_cookie=cookie(image).hex(),
  cookie_is_complete_8192B_source_SHA256_prefix12=True,code_bytes=348,new_used_bytes=347,
  extra_RAM_or_tables=0,extra_output_files=0,
  extents=[dict(offset=at,bytes=len(old),old_SHA256=H(old),new_SHA256=H(new))
   for at,old,new in extents(raw)],
  changed_bytes=sum(a!=b for a,b in zip(raw,image)),
  source_qualified=False,native_qualified=False)
