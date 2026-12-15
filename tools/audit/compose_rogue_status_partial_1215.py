"""Granted29B Rogue status replacement with a29B nested late-helper tail.

The entire58B preimage is exact. A child must restore its29B EA tail before
this parent is inverted. Public144 row138, every message and A0 glyph output
remain live under the normal guarded raw2/RdVariant1 typed producer contract.
"""
from pathlib import Path
import json
import audit_rogue_status_funding_1215 as Audit

ROOT=Path(__file__).resolve().parents[2]
BANK,START,END=Audit.BANK,Audit.START,Audit.END
TAIL=START+len(Audit.NEW)
OLD=Audit.OLD
NEW=Audit.NEW+b'\xea'*29
off=Audit.off
H=Audit.H


def grant():
    q=json.loads((ROOT/'docs/qa/bgm-ui-grants-1214.json').read_bytes())['rogue_status_partial_1215']
    assert q['granted']and q['physical_PRG']==BANK and q['original_half_open']==[START,END]
    assert q['original_SHA256']==H(OLD)and q['replacement_half_open']==[START,TAIL]
    assert q['replacement_hex']==Audit.NEW.hex()and q['released_half_open']==[TAIL,END]and q['capacity']==29
    return q


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168;grant();at=off(BANK,START);data=raw[at:at+58]
    before,after=(NEW,OLD)if reverse else(OLD,NEW)
    if data==after:return raw
    assert data==before,'Exact Rogue58 preimage required; undo nested tail child before this parent'
    image=raw[:at]+after+raw[at+58:]
    assert image[:at]==raw[:at]and image[at+58:]==raw[at+58:]
    return image


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
