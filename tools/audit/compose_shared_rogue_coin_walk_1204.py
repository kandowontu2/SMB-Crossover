"""Strict b060 Rogue coin-grid traversal component; memory-only composition.

The exploratory assembler source stays frozen.  Qualification is recorded
separately; composing this component does not install or emit a ROM.
"""
from hashlib import sha256
from pathlib import Path
import study_shared_rogue_coin_walk_1204 as Study

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
PARENT=Study.PARENT
CANDIDATE='9790180ebd492a68eb2b30cb8fc042015cd1ca07821811424a1a60992088ae9c'
STUDY='bb197388d9f68a68ca6d09d47b0010084d32bcbf9237cf9df708915b07379074'
BANK=0xdf
START,END=Study.START,Study.PIPE
ROM=Study.ROM

def off(pc):return 16+95*8192+(pc&8191)

def guard(raw,reverse=False):
    assert H(Path(Study.__file__).read_bytes())==STUDY
    assert H(raw)==(CANDIDATE if reverse else PARENT)
    if reverse:assert raw[off(START):off(END)]==Study.program()['code']
    else:assert H(raw[off(START):off(END)])==Study.OLD_SHA
    assert raw[off(0xb50d):off(0xb513)]==bytes.fromhex('20a5b0202b9d')
    assert raw[off(0xb513):off(0xb516)]==bytes.fromhex('ad295c')

def compose(raw):
    raw=bytes(raw);guard(raw)
    result=Study.compose(raw);guard(result,True)
    return result

def inverse(image,expected_parent=PARENT):
    image=bytes(image);guard(image,True)
    # Original source bytes are an explicit small owned-span preimage.
    raw=bytearray(image);raw[off(START):off(END)]=bytes.fromhex(OLD_HEX)
    result=bytes(raw);guard(result)
    assert H(result)==expected_parent
    return result

def static_extents(raw,image):
    guard(raw);guard(image,True)
    assert raw[:off(START)]==image[:off(START)]
    assert raw[off(END):]==image[off(END):]
    return [dict(bank=95,start=START,end=END,bytes=END-START,
                 before=raw[off(START):off(END)].hex(),after=image[off(START):off(END)].hex())]

# Filled from the strict parent, not an archive or unowned padding claim.
OLD_HEX='a9008d365cad0c5c8d315cad0e5c8d335cad0d5c8d325cad365cc9039011c9069017ad325c186d015c8d325c4ca1b4ad325c38ed015c8d325cad365cc906900338e906c903900338e903c901f029b015ad335c38ed025c8d335cad315ce9008d315c4cdfb4ad335c186d025c8d335cad315c69008d315cad325cc9209017c9f0b013a9018d355c2081b0ad375cc9c2f014c9c3f010ee365cad365cc909f0034c6db44c13b520a5b0202b9d'
