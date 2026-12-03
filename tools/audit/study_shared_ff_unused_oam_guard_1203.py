"""Unfunded FF tail guard sizing only; no image/candidate or proof API.

The earlier cold/idle sample remains bound to its own unchanged study source.
Neither LastBlue range nor a global OAM invariant is qualified here.
"""
from hashlib import sha256
import json
from pathlib import Path

import study_shared_ff_unused_oam_1203 as Study

SAMPLE_SHA256='83916497d1e9ec26b9ffd569706eade3b4d7ccbf902a6af67a41cf4c78ddd9f5'
TEXT='''lda $7ffa
cmp #$81
bcc Slow
cmp #$86
bcs Slow
ldx $6c08
dex
dex
dex
dex
lda $0202,x
ldx $6c08
cpx $6c08
rts
Slow:
lda $0202,x
and #$ef
sta $0202,x
inx
inx
inx
inx
cpx $6c08
bne Slow
rts
'''


def budget(raw):
    assert Study.H(raw)==Study.DAAC
    assert Study.H(Path(Study.__file__).read_bytes())==SAMPLE_SHA256
    bundle=Study.T.W.Symbols.bundle()
    assert Study.T.W.address(bundle,'SmFreezeLastBlue')==0x7ffa
    assert Study.T.W.address(bundle,'RgOamRotation')==0x6c08
    at=1048592+893*1024+0x1679
    assert raw[at:at+18]==Study.OLD
    reset=bytes.fromhex('a200a9009d02029d0102e8e8e8e8d0f4')
    for bank in(119,120,125,127):
        at=16+bank*8192+0x2c6
        assert raw[at:at+len(reset)]==reset
    code,_=Study.Asm.Pipe.Cold.Lift.assemble(TEXT,{},0xb679)
    assert len(code)==46
    return dict(qualified=False,candidate_image_built=False,source_only=True,
        input_SHA256=Study.H(raw),source_SHA256=Study.H(Path(__file__).read_bytes()),
        sample_study_SHA256=SAMPLE_SHA256,assembly=TEXT,code_hex=code.hex(),
        sizing=dict(guard=11,fast_worker=17,original_fallback=18,total=46,
            existing_owned_tail=18,additional_owned_bytes_required=28,
            additional_source_owned_lease_identified=False),
        conditional_cost=dict(fast_guard=12,slow_tax_below81=9,slow_tax_atleast86=13,
            old_54_slot_sample_including_JSR_RTS=1415,
            guarded_fast_including_JSR_RTS=48,unqualified_54_slot_potential_saving=1367),
        hypothetical_guard='81<=SmFreezeLastBlue<86; this is NOT a proved completion witness.',
        unresolved=['Native full-cookie failure may draw/tag world OAM without FF Late cleanup.',
            'Direct/public FwLoad does not itself reset LastBlue; genuine Scene-led recovery must be distinguished.',
            'All relevant attribute producers/retirement and interrupt read/write domains remain obligations.'],
        established_reset_only='Current fixed E2C6 loop explicitly zeroes64attrs; ordinary InitializeMemory skips sprite RAM.',
        interpretation='Sizing only. No fast path is installed or admitted; no cold/foreign/header-fault invariant is inferred from samples.',
        output_files=0,Mesen=False,ROM_copies=0)


if __name__=='__main__':
    print('FF_TAIL_GUARD_BUDGET '+json.dumps(budget(Study.T.ROM.read_bytes()),separators=(',',':')),flush=True)
