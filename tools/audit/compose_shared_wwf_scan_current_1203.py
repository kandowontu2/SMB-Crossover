"""Strict current738 WWF scan composition; no writer or qualification claim.

The frozen DAAC prototype changes just165B and its six96B source cookies.
Current738 also contains the independently delivered FF body. Validate the
two disjoint edit sets in both orders instead of loosening a parent pin.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_wwf_scan_used_1203 as Prototype
import compose_shared_ff_window_once_1203 as FF

PARENT=FF.CANDIDATE
CANDIDATE='696eef4ed674ed2a5e86d94e5d11b2bc0d84531e3ec1af8dbc18091e78134f43'
DAAC=FF.PARENT
DAAC_CHILD='96d1db99558f485e4534f510e6ac472cf4ce49573607f8c96e62fb2692099104'
PROTOTYPE_SHA256='694c787f5af6ca7a24d08e28705a36688da00d0c8f64e46b4eb7b2dbbdaaff5d'
H=lambda b:sha256(b).hexdigest()
Prior=Prototype.Prior
START,END=Prototype.START,Prototype.END
program=Prototype.program


def apply(raw,edits,reverse=False):
 result=bytearray(raw)
 for at,old,new in edits:
  before,after=(new,old)if reverse else(old,new)
  assert len(before)==len(after)and bytes(result[at:at+len(before)])==before
  result[at:at+len(after)]=after
 return bytes(result)


def static_extents(raw):
 raw=bytes(raw);assert H(raw)==PARENT
 assert H(Path(Prototype.__file__).read_bytes())==PROTOTYPE_SHA256
 base=FF.inverse(raw);assert H(base)==DAAC==Prototype.PARENT
 edits=Prototype.static_extents(base);ff=FF.static_extents(base)
 assert len(edits)==2 and sorted(len(q[1])for q in edits)==[96,165]
 intervals=sorted((at,at+len(old))for at,old,new in(*edits,*ff))
 assert all(end<=start for(at,end),(start,stop)in zip(intervals,intervals[1:]))
 child=Prototype.compose(base);assert H(child)==DAAC_CHILD
 assert apply(raw,edits)==apply(child,ff)
 assert Prototype.transform(raw)==apply(raw,edits)
 return edits


extents=static_extents


def compose(raw):
 raw=bytes(raw);image=apply(raw,static_extents(raw))
 assert len(image)==len(raw)==2097168
 if CANDIDATE is not None:assert H(image)==CANDIDATE
 return image


def inverse(image,expected_parent=None):
 image=bytes(image)
 assert H(Path(Prototype.__file__).read_bytes())==PROTOTYPE_SHA256
 if CANDIDATE is not None:assert H(image)==CANDIDATE
 raw=Prototype.inverse(image);assert H(raw)==PARENT
 assert compose(raw)==image
 if expected_parent is not None:assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
 return raw


def describe(raw):
 image=compose(raw);assert inverse(image)==bytes(raw)
 return dict(parent_SHA256=H(raw),candidate_SHA256=H(image),
  DAAC_parent_SHA256=DAAC,DAAC_child_SHA256=DAAC_CHILD,
  FF_and_WWF_complete_disjoint_extents_commute=True,
  extents=[dict(offset=a,bytes=len(b),old_SHA256=H(b),new_SHA256=H(c))for a,b,c in static_extents(raw)],
  qualification_claimed=False,ROM_files=0)
