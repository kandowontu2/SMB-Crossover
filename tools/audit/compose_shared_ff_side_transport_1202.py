"""UNQUALIFIED source recipe for the selected22 FF-side transport.

Current production parent is exactfa6. The exact0cfac base is admitted only
by local transform for source provenance/commutation. No install or writer.
The FC classifier/key trap and the full BE:B42A owner remain byte-exact.
"""
from hashlib import sha256

BASE_PARENT='0cfac45ac9036a29206896dfd84d770e9d086dfd7d1d6edfe04bc1795986b003'
BASE_CANDIDATE='23b3dd886dd4a71a3be9d473082fc47d7cdaeaadf52a948361cb20c168292c54'
PARENT='fa6f40db424c2999b37823461e02111f6e84bb275b919df56e1a4c9cdfcfa7a7'
CANDIDATE='a40030f3404651d74c82eaf23aa67103395b9f9b546e37883866ec8dab04600f'
TAG=0xd9
ROWS=((0xa968,'a9d98d6c01a9aa4c23aa','c916f04ba9d94c6faaea'),
 (0xa9b7,'eaeaea','4c98aa'),
 (0xaa6a,'a95e8d6c01a9a88d6d01a9cf4c5a01','a95e4c91a98d6c01a9aa4c23aaeaea'),
 (0xaa93,'a9828d6c01a9a88d6d01a9cf4c5a01','a9824c91a9a92a8d6c01a9b44cd2aa'),
 (0xaacd,'a9b18d6c01a9a88d6d01a9cf4c5a01','a9b14c91a98d6d01a9be4c78bceaea'))
H=lambda data:sha256(data).hexdigest()
off=lambda pc:16+(TAG&127)*8192+(pc&8191)


def static_extents(raw=None):
 return tuple((off(p),bytes.fromhex(a),bytes.fromhex(b))for p,a,b in ROWS)


def ownership(raw):
 assert H(raw)in(BASE_PARENT,PARENT),'Exact admitted FF-side parent'
 for at,old,new in static_extents():
  assert len(old)==len(new)and raw[at:at+len(old)]==old
 assert raw[off(0xa991):off(0xa991)+13]==bytes.fromhex('8d6c01a9a88d6d01a9cf4c5a01')
 assert raw[16+62*8192+0x142a:16+62*8192+0x142d]==bytes.fromhex('4cd6b4')


def transform(raw,reverse=False):
 raw=bytes(raw);digest=H(raw)
 if reverse:assert digest in(BASE_CANDIDATE,CANDIDATE)
 else:ownership(raw)
 result=bytearray(raw)
 for at,old,new in static_extents():
  before,after=(new,old)if reverse else(old,new)
  assert raw[at:at+len(before)]==before
  result[at:at+len(after)]=after
 result=bytes(result)
 pairs={BASE_PARENT:BASE_CANDIDATE,PARENT:CANDIDATE}
 assert H(result)==({v:k for k,v in pairs.items()}if reverse else pairs)[digest]
 if reverse:ownership(result)
 return result


def compose(raw):
 assert H(raw)==PARENT,'Delivery recipe requires currentfa6 parent'
 image=transform(raw);assert transform(image,True)==raw
 return image


def inverse(image,expected_parent=None):
 raw=transform(image,True);assert transform(raw)==image
 if expected_parent is not None:
  assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
 return raw


def describe():
 return dict(parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,source_base_parent=BASE_PARENT,
  source_base_candidate=BASE_CANDIDATE,owned_extents=5,owned_bytes=58,
  new_RAM_bytes=0,scope='Unchanged D9side guard low-owner path, SelectedCharacter22 only',
  retained_owner='BE:B42A unchanged veneer/full active16-byte-cookie/backend/native fallback',
  FC_CF_private_packets_and_cookies_unchanged=True,each_reached_funder_extra_cycles=3,
  source_qualified=False,native_qualified=False)
