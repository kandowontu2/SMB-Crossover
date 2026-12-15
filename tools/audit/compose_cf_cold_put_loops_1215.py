"""Current v7 CF440B cold prefix, memory-only exact compose/inverse.

Only the existing512B prefix in CHR935 changes. Directory/state/init bytes,
all compressed bytes, art950..958, cookies and resident code remain literal.
Undo this prefix layer before older CF archive/art/tail transforms.
"""
import struct
import study_cf_cold_put_loops_1215 as Prototype

Base,Stream=Prototype.Base,Prototype.Stream
AT=Base.AT
OLD_PREFIX_SHA='b868deffd3885aa9bd716649ac018642b0b88e17176f75dda3f44942e8763481'
NEW_PREFIX_SHA='af17cc04ccef48c9a05ee010c0ffc1077ea1c743ad2a072027db6350815e7d01'
ART_SHA='520b197e51b9ce7af4cd689c4a5d480f46037c7ee7dee1503e2c79ff620b610f'
H=Prototype.H


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168
    current=raw[AT:AT+512];digest=H(current)
    assert digest in(OLD_PREFIX_SHA,NEW_PREFIX_SHA),'Exact current v7 CF prefix required'
    directory=tuple(tuple(r)for r in struct.iter_unpack('3B',current[480:489]))
    original,_,length=Stream.program(directory)
    assert length==351 and H(original)==OLD_PREFIX_SHA
    canonical=raw[:AT]+original+raw[AT+512:]
    candidate,_,meta=Prototype.program(canonical)
    assert meta['code_bytes']==440 and H(candidate[AT:AT+512])==NEW_PREFIX_SHA
    assert raw==(canonical if digest==OLD_PREFIX_SHA else candidate),'Only original/qualified full prefix accepted'
    assert H(raw[AT+15360:AT+24576])==ART_SHA,'Current authentic CF body/shot atlas'
    result=canonical if reverse else candidate
    assert result[:AT]==raw[:AT]and result[AT+512:]==raw[AT+512:]
    assert result[AT+480:AT+512]==raw[AT+480:AT+512]
    return result


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
