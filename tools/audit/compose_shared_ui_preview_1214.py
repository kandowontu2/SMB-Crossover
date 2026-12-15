"""Granted34-byte canonical palette/preview leaf for lives and BGM callers.

Names must be composed first. Full is entered by the actual FarCallCommon:
its incoming A equals SafecallA, making the omitted first argument store an
identical-value store. DrawOnly has the complete standard argument store and
may also be called directly while A111 is mapped. No A-dead assumption is used.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json
import compose_roster_canonical_names_1214 as Names
import compose_lives_menu_portraits_1214 as Base

H=lambda b:sha256(b).hexdigest()
BANK,ORIGIN,END=111,0xbf98,0xbfba
GRANT=Path(__file__).resolve().parents[2]/'docs/qa/bgm-ui-grants-1214.json'
off=Base.off
SOURCE='''
.segment "SHARED"
Full:
lda #$c7
sta $016c
lda #$b2
sta $016d
lda #$83
jsr $015a
DrawOnly:
sta $016a
lda #$d5
sta $016c
lda #$aa
sta $016d
lda #$c2
jsr $015a
rts
'''

@lru_cache(None)
def program():
    compiler=Base.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    p=compiler.assemble(SOURCE,{'SHARED':(ORIGIN,END-ORIGIN)})
    image=p['images']['SHARED'];assert len(image)==34
    assert p['symbols']['Full']==ORIGIN and p['symbols']['DrawOnly']==ORIGIN+15
    return dict(image=image,source=SOURCE,symbols=p['symbols'],instructions=p['instructions'])

def allocation(raw):
    q=json.loads(GRANT.read_bytes())['canonical_auxiliary_nested']
    assert q['physical_PRG']==BANK and(q['start'],q['end_exclusive'],q['capacity'])==(ORIGIN,END,34)
    auxiliary=Names.program()[2]
    assert raw[off(BANK,Names.AUX):off(BANK,ORIGIN)]==auxiliary[:ORIGIN-Names.AUX], 'Compose frozen names before shared worker'
    assert auxiliary[ORIGIN-Names.AUX:]==bytes([255])*34
    # Actual target heads; complete all101 callback footprints are recorded
    # separately by the current palette/preview inventory.
    assert raw[off(66,0xaad5):off(66,0xaad5)+18]==bytes.fromhex('8d6a01a9328d6c01a9af8d6d01a9db4c5a01')
    assert raw[off(3,0xb2c7):off(3,0xb2c7)+37]==bytes.fromhex('ad470748ad5b0748a900ae0260d0038d5b07a9028d470720acb4688d5b07688d47074c61b6')
    return q

def transform(raw,reverse=False):
    raw=bytes(raw);allocation(raw);p=program();before=bytes([255])*34;after=p['image']
    if reverse:before,after=after,before
    at=off(BANK,ORIGIN);actual=raw[at:at+34]
    if actual==after:return raw
    assert actual==before,('Exact nested worker preimage',H(actual),H(before))
    result=bytearray(raw);result[at:at+34]=after
    assert result[off(BANK,Names.AUX):at]==raw[off(BANK,Names.AUX):at]
    assert result[1048592:]==raw[1048592:]
    return bytes(result)

def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=Base.ROM.read_bytes();named=Names.compose(raw);image=compose(named);p=program()
    assert inverse(image)==named and Names.inverse(inverse(image))==raw and compose(image)==image
    q=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,
        parent_SHA256=H(raw),named_parent_SHA256=H(named),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),grant_SHA256=H(GRANT.read_bytes()),
        physical_PRG=BANK,span=[ORIGIN,END],bytes=34,image=p['image'].hex(),symbols=p['symbols'],
        entry_contracts=dict(Full='Normal FarCallCommon entry A == SafecallA ($016A). A direct same-bank JSR must establish this same equality first. SetupIntermediate increments ScreenRoutineTask exactly once; caller repays this UI task loan.',
            DrawOnly='Standard argument store included; no A == SafecallA precondition. Caller retains A111 residency for direct JSR.'),
        omission='Only the first STA $016A is omitted. It writes the value already present by the normal FarCallCommon entry contract. No callee-A-dead or dead-projected-temporary assumption.',
        composition='Frozen names FIRST, shared worker SECOND. Inverse worker FIRST, names SECOND. Live names BEFA..<BF98 literal.',
        scope='Granted exact reversible34-byte source composition. Actual entry/transport/interrupt qualification is separate.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['shared_ui_preview_worker_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print(json.dumps(q,separators=(',',':')))

if __name__=='__main__':main()
