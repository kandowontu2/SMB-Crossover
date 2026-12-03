"""Strict696 D6 composition, with both disjoint Scan orders; no writer."""
from hashlib import sha256
from pathlib import Path

import compose_shared_d6_movement_1203 as Prototype
import compose_shared_wwf_scan_current_1203 as Scan

PARENT=Scan.CANDIDATE
CANDIDATE='7b12c71dfd2379d824189a9525663b2f87da3d453a102b719d588cd9a599c2e1'
PROTOTYPE_SHA256='69f819b60b14f3f432b7bddec521f768306501e9d34b1d150bbe3fad8b0471b9'
BASE_CHILD='d018313a9c2f374b39c3d2936a2266be48bde113be9882b423a615ad5ecc8b46'
H=lambda q:sha256(q).hexdigest()
QUALIFIED=False
program=Prototype.program


def static_extents(raw):
 raw=bytes(raw);assert H(raw)==PARENT
 assert H(Path(Prototype.__file__).read_bytes())==PROTOTYPE_SHA256
 base=Scan.inverse(raw);assert H(base)==Prototype.PARENT
 edits=Prototype.static_extents(base);other=Scan.static_extents(base)
 assert sorted(len(old)for at,old,new in edits)==[49,73]
 assert sorted(len(old)for at,old,new in other)==[96,165]
 spans=sorted((at,at+len(old))for at,old,new in(*edits,*other))
 assert all(end<=start for(at,end),(start,stop)in zip(spans,spans[1:]))
 alone=Prototype.compose(base);assert H(alone)==BASE_CHILD
 assert Prototype.transform(raw)==Scan.apply(alone,other)
 return edits


extents=static_extents


def compose(raw):
 raw=bytes(raw);edits=static_extents(raw)
 image=Prototype.transform(raw);assert H(image)==CANDIDATE
 assert Scan.apply(raw,edits)==image
 assert image[1048592:]==raw[1048592:]
 assert Prototype.inverse(image,PARENT)==raw
 return image


def inverse(image,expected_parent=None):
 image=bytes(image);assert H(image)==CANDIDATE
 raw=Prototype.inverse(image,PARENT);assert compose(raw)==image
 if expected_parent is not None:assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
 return raw
