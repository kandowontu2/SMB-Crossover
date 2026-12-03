"""UNQUALIFIED funded D6 movement selector; memory-only strict738 recipe.

Two existing owned functions retain122B total and their public entries.
The six-target120B design redirects only >=37 exceptMini41 to the unchanged
C1 movement/auth entry. All graphics/draw paths and Mini's old15B emitter
remain byte-exact. No writer, installer, RAM or source-packet mutation.
"""
from hashlib import sha256
from pathlib import Path

import study_shared_d6_movement_lease_1203 as Budget

PARENT='7380136e0f7a03008a8fda03f189d2dbb05dca685ad77f8206bf7533038fc06a'
CANDIDATE=None
QUALIFIED=False
H=lambda q:sha256(q).hexdigest()
OFF=lambda tag,pc:16+(tag&127)*8192+(pc&8191)
OLD={
 0xa614:bytes.fromhex('8d6a0108ad0260c929f01dc90ad01dade55f2944c940d01428a9008d6c01a9b48d6d01a9d54c5a01284cd9a34c41a7eaea'),
 0xa73d:bytes.fromhex('8d6a0108ad0260c90ef028c913f014c929f03028a9b08d6c01a9a08d6d01a9dd4c5a0128a9528d6c01a9a38d6d01a9d74c5a0128a9b28d6c01a9a08d6d01a9d14c5a01284cd9a3eaea')}
BANKS={
 0xdd:'d75d74f52925bb8d12298c356ac9531db6bb7e703d02e903fa040eec6e34fb6a',
 0xfc:'e9f425840deb0d1d3e9f0d1af406d84595ddf9afa698a3cf6ed70d6c28a5b409',
 0xcf:'af67d07f10e5f8f7b61107fe6165fdc4de98374c7a8e5383b2decf3d56ceb235',
 0xc1:'a59ce1e2a8b81a4a6d217b0a7908dc000b021b4d74e7de65d9e445911df16178',
 0xd6:'a28b65894a908f86912e71da2295650dea19f3e04ef2618f8b429e9a95da5a22'}
BUDGET_SHA='a35d36ccbae186ed49dad49c4a04707acc8e8c1e7ada22d1b47061b45e15cd44'


def program():
 assert H(Path(Budget.__file__).read_bytes())==BUDGET_SHA
 result=Budget.program(True);assert result['total']==120 and result['available']==122
 return result


def guard(raw,reverse=False):
 chunks=program()['chunks']
 for tag,wanted in BANKS.items():
  at=OFF(tag,0xa000);body=bytearray(raw[at:at+8192])
  if tag==0xd6:
   for pc,old in OLD.items():
    current=chunks[pc]if reverse else old
    assert body[pc&8191:(pc&8191)+len(old)]==current
    body[pc&8191:(pc&8191)+len(old)]=old
  assert H(body)==wanted,('Exact old route/owner dependency',hex(tag))
 assert raw[OFF(0xd6,0xa3d9):OFF(0xd6,0xa3d9)+15]==bytes.fromhex('a9208d6c01a9b48d6d01a9d44c5a01')


def static_extents(raw):
 raw=bytes(raw);guard(raw)
 return tuple((OFF(0xd6,pc),old,program()['chunks'][pc])for pc,old in OLD.items())


def transform(raw,reverse=False):
 raw=bytes(raw);guard(raw,reverse);image=bytearray(raw)
 for pc,old in OLD.items():
  new=program()['chunks'][pc];before,after=(new,old)if reverse else(old,new)
  at=OFF(0xd6,pc);assert raw[at:at+len(before)]==before
  image[at:at+len(after)]=after
 image=bytes(image);guard(image,not reverse)
 assert image[1048592:]==raw[1048592:]
 return image


def compose(raw):
 assert H(raw)==PARENT
 image=transform(raw)
 if CANDIDATE is not None:assert H(image)==CANDIDATE
 return image


def inverse(image,expected_parent=None):
 raw=transform(image,True)
 if expected_parent is not None:assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
 return raw
