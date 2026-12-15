"""Menu-only walking tick in the explicitly released native hint-writer tail.

Only ordinary small Mario and base Mega Man use their authored static walk
records. Other owners, title/options/BGM/lives and pending menu redraws retain
the old return. Luigi's separate dynamic descriptor remains a documented lead.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import argparse,json
import compose_lives_chr_loan_1214 as A
import study_menu_hint_funding_1214 as Funding

H=lambda b:sha256(b).hexdigest()
ROM=Funding.I.ROM
GRANT=Path('docs/qa/bgm-ui-grants-1214.json')
BANK,START,END,HOOK=66,0xabec,0xac7d,0xa564
off=lambda bank,pc:16+bank*8192+(pc&8191)
OLD=bytes.fromhex('a9239daf04a9469db004a9149db104a000ad0260c914f008c90ff004c915d006b9a5ac4c63acc909d006b9a5ac4c63acc912d006b9a5ac4c63acc90dd006b9a5ac4c63acc913d006b9a5ac4c63acc911d006b9a5ac4c63acc90ed006b9a5ac4c63acc901d006b9a5ac4c63acc904d006b9a5ac4c63acc905d006b9a5ac4c63acc90cd006b9a5ac4c63acc903f00bad0973d00cb9a5ac4c63acb9a5ac4c63aca9249db204e8c8c014f0034cd3ab8a186903aaa9009daf048eae0460')
assert len(OLD)==187 and H(OLD)==Funding.OLD_SHA


@lru_cache(None)
def program():
    # MoveAllSpritesOffscreen4:A325 and DrawMetasprite4:A3F1 share their
    # native high target byte. The clear has no ZP or nested-FRC writes.
    source='''
.segment "WALK"
php
txa
pha
tya
pha
lda $0771
beq Menu
Return:
pla
tay
pla
tax
plp
lda #0
rts
Menu:
lda $7307
cmp #2
bne Return
lda $7308
ora $0775
ora $0756
bne Return
lda $0e
and #7
bne Return
lda $6002
beq Mario
cmp #1
bne Return
lda $73dd
bne Return
lda #$92
bne Save
Mario:
lda $730a
bne Return
lda #$1e
Save:
tay
ldx #9
SaveZp:
lda $03,x
pha
dex
bpl SaveZp
lda $06de
pha
sty $03
lda #$a3
sta $016d
lda #$25
sta $016c
lda #$84
jsr $015a
lda $0e
lsr
lsr
lsr
and #3
tax
lda Order,x
clc
adc $03
tax
ldy #0
lda #$f1
sta $016c
lda #$84
jsr $015a
pla
sta $06de
ldx #0
RestoreZp:
pla
sta $03,x
inx
cpx #10
bne RestoreZp
jmp Return
Order:.byte 0,1,2,1
'''
    compiler=A.P.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    p=compiler.assemble(source,{'WALK':(START,END-START)})
    return dict(source=source,image=p['images']['WALK'],symbols=p['symbols'],instructions=p['instructions'])


def allocation():
    q=json.loads(GRANT.read_bytes())['menu_hint_writer_release']
    assert q['granted']and(q['physical_PRG'],q['released_start'],q['released_end_exclusive'],q['released_capacity'])==(BANK,START,END,145)
    assert q['replacement_hex']==Funding.CODE.hex()and q['writer_preimage_SHA256']==H(OLD)
    return q


def transform(raw,reverse=False):
    allocation();p=program();new=Funding.CODE+p['image'].ljust(END-START,b'\xea')
    assert len(new)==len(OLD)
    hook=bytes((0x4c,START&255,START>>8));out=bytearray(raw)
    for at,before,after in((off(BANK,Funding.START),OLD,new),(off(BANK,HOOK),bytes.fromhex('a90060'),hook)):
        if reverse:before,after=after,before
        actual=bytes(out[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Exact granted walking preimage',at,H(actual))
        out[at:at+len(after)]=after
    return bytes(out)


def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=ROM.read_bytes();program_result=program();image=compose(raw)
    assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    q=dict(source_only=True,Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),
        grant_SHA256=H(GRANT.read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        worker_bytes=len(program_result['image']),capacity=145,symbols=program_result['symbols'],
        source=program_result['source'],caller_hook=[BANK,HOOK,HOOK+3],worker=[BANK,START,END],
        source_qualification_pending=True,native_qualification_pending=True,
        supported=['MARIO small ordinary','MEGA MAN small base'],
        static=['LUIGI dynamic guest requires a separate borrowed pointer descriptor; all other current owners retain static previews.'])
    path=a.output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Menu_walk_preview_component_1214']=q
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n');print('MENU_WALK_COMPONENT',q['worker_bytes'],q['candidate_SHA256'],flush=True)
