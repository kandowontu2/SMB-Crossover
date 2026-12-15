"""Strict local child of the source-bound139B common raw cold worker."""
from pathlib import Path
from hashlib import sha256
import study_common_cold_verify_pair_1215 as Build

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
AT=16+123*8192+0xf40
SOURCES={
 'tools/audit/study_common_cold_verify_pair_1215.py':'9cded06627259c7904d8fc6a910b312df550969c66575c6943b3be972226f10e',
 'tools/reference/sonic_sms_compact_cold_worker_1110.py':'9be550fe16764fd0eeef3f429d453883fc26edf1d8f4710423eebc8d04939bd2',
 'tools/reference/bubble_bobble_common_cold_1102_v4.inc':'e2b89372db667cfb7c02c1489bfe53fb73d3f7847703e0e1da698c1840cfe127',
}


def images():
    for name,digest in SOURCES.items():assert H((ROOT/name).read_bytes())==digest,('Frozen recipe',name)
    old,new,program,fit=Build.program()
    assert len(old)==len(new)==139 and old[-2:]==new[-2:]==bytes.fromhex('1860')
    assert program['symbols']['BbColdWorker']==0xaf40 and program['symbols']['BbColdNo']==0xafc9
    return old,new


def compose(raw):
    raw=bytes(raw);old,new=images();actual=raw[AT:AT+139]
    assert actual in(old,new),'Exact common worker preimage'
    return raw[:AT]+new+raw[AT+139:]


def inverse(raw,expected_parent=None):
    raw=bytes(raw);old,new=images();actual=raw[AT:AT+139]
    assert actual in(old,new),'Exact common worker child preimage'
    result=raw[:AT]+old+raw[AT+139:]
    if expected_parent is not None:assert H(result)==expected_parent
    return result
