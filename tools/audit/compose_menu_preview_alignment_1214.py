"""Menu-only all101 opaque-foot alignment in explicitly granted intervals.

The source-measured tilebox directory and six bounded owner corrections avoid
visible PPUDATA reads. Compose after the palette-budget parent and invert
before it. Walking's private alternative is not composed with this worker.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import argparse,json
import compose_menu_walk_preview_1214 as Walk
import compose_menu_palette_budget_1214 as Budget

H=lambda b:sha256(b).hexdigest()
START,END=0xabec,0xac7d
EXTRA,EXTRA_END=0xaca5,0xacb5
DATA,DATA_END=0xbcb2,0xbcca
HOOK=0xbb70
BANK=66
GRANT=Walk.GRANT
ROM=Walk.ROM
off=Walk.off
TEXT_OLD=bytes.fromhex('1c0e150e0c1d24240c110a17100e24110e1b1824')
DELTA=bytes([26,0,0,25,0,0,19,0,0,23,0,0,0,8,7,6,7,9,8,8,7,0,7,6])


@lru_cache(None)
def program():
    source='''
.segment "ALIGN"
jsr $bb8e
php
lda $7307
cmp #2
bne Exit
ldx #0
stx $03
Scan:
lda $0200,x
cmp #239
bcs ScanNext
cmp $03
bcc ScanNext
sta $03
ScanNext:
inx
inx
inx
inx
bne Scan
lda $03
sec
sbc #162
tax
cpx #24
bcc Table
lda #7
bne DeltaReady
Table:
lda Deltas,x
DeltaReady:
sta $03
lda $6002
cmp #5
beq Padding192
cmp #27
beq Padding192
cmp #14
beq Force7
cmp #33
beq Force7
cmp #19
beq Turtles
cmp #25
bne Translate
jmp Smb2
Padding192:
cpx #14
bne Translate
cmp #5
beq PlusOne
lda #15
sta $03
bne Translate
Force7:
lda #7
sta $03
bne Translate
Exit:
plp
rts
Turtles:
cpx #22
bne PlusOne
lda #$ff
sta $03
bne Translate
Translate:
ldx #0
Part:
lda $0200,x
cmp #239
bcs PartNext
clc
adc $03
sta $0200,x
PartNext:
dex
dex
dex
dex
bne Part
jmp Exit
.segment "EXTRA"
Smb2:
lda $5fe3
cmp #2
bcc PlusOne
cmp #5
bne Back
PlusOne:
inc $03
Back:
jmp Translate
.segment "DATA"
Deltas:.byte 26,0,0,25,0,0,19,0,0,23,0,0,0,8,7,6,7,9,8,8,7,0,7,6
'''
    compiler=Walk.A.P.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    p=compiler.assemble(source,{'ALIGN':(START,END-START),'EXTRA':(EXTRA,EXTRA_END-EXTRA),'DATA':(DATA,DATA_END-DATA)})
    return dict(source=source,images=p['images'],symbols=p['symbols'],instructions=p['instructions'])


def allocation():
    grants=json.loads(GRANT.read_bytes())
    writer=grants['menu_hint_writer_release'];text=grants['menu_hint_text_release']
    child=grants['menu_palette_drop_nested_alignment']
    assert writer['granted']and(writer['physical_PRG'],writer['released_start'],writer['released_end_exclusive'])==(BANK,START,END)
    assert writer['replacement_hex']==Walk.Funding.CODE.hex()and writer['writer_preimage_SHA256']==H(Walk.OLD)
    assert text['granted']and(text['physical_PRG'],text['start'],text['end_exclusive'])==(BANK,EXTRA,EXTRA+20)
    assert text['preimage_hex']==TEXT_OLD.hex()
    assert child['granted']and(child['physical_PRG'],child['start'],child['end_exclusive'],child['capacity'])==(BANK,DATA,DATA_END,24)
    assert H(Path(Budget.__file__).read_bytes())==child['parent_composer_SHA256'], 'Frozen granted palette parent source'
    assert H(Path(Walk.Funding.__file__).read_bytes())==writer['evidence_source_SHA256'], 'Frozen42-byte hint funding proof'
    return dict(writer=writer,text=text,nested=child)


def transform(raw,reverse=False):
    allocation();raw=bytes(raw);p=program();parent=Budget.program();out=bytearray(raw)
    assert len(parent['drop'])==126,('Bound corrected palette DROP',len(parent['drop']))
    # Parent-owned executable bytes and the two gaps surrounding our nested
    # table stay literal. Its whole153-byte inverse runs only after ours.
    assert raw[off(BANK,0xbc33):off(BANK,0xbc33)+126]==parent['drop']
    assert raw[off(BANK,0xbcb1):off(BANK,DATA)]==b'\xea'
    assert raw[off(BANK,DATA_END):off(BANK,0xbccc)]==b'\xea'*2
    assert raw[off(BANK,0xa564):off(BANK,0xa564)+3]==bytes.fromhex('a90060'), 'Private walking alternative must remain held'
    assert raw[off(BANK,EXTRA_END):off(BANK,EXTRA+20)]==TEXT_OLD[16:]
    writer=Walk.Funding.CODE+p['images']['ALIGN'].ljust(END-START,b'\xea')
    edits=((Walk.Funding.START,Walk.OLD,writer),
           (EXTRA,TEXT_OLD[:16],p['images']['EXTRA']),
           (DATA,b'\xea'*24,p['images']['DATA']),
           (HOOK,bytes.fromhex('208ebb'),bytes((0x20,START&255,START>>8))))
    assert p['images']['DATA']==DELTA and len(p['images']['EXTRA'])==16
    for pc,before,after in edits:
        assert len(before)==len(after)
        if reverse:before,after=after,before
        at=off(BANK,pc);actual=bytes(out[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Exact granted alignment preimage',hex(pc),H(actual),H(before))
        out[at:at+len(after)]=after
    # The protected Sonic guard and its following reserved text suffix cannot
    # be affected by this local transform; neither can any CHR/art byte.
    assert out[off(BANK,END):off(BANK,EXTRA)]==raw[off(BANK,END):off(BANK,EXTRA)]
    assert out[1048592:]==raw[1048592:]
    return bytes(out)


def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--budget-only',action='store_true');a=p.parse_args();v=program()
    result=dict(proposed=True,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),bytes={k:len(v)for k,v in v['images'].items()},
        symbols=v['symbols'],source=v['source'],requires_data_lease=[66,DATA,DATA_END],
        existing_walking_held=True,walking_NotReady_hook_retained_original_A90060=True)
    if not a.budget_only:
        parent=Budget.compose(ROM.read_bytes());image=compose(parent)
        assert inverse(image,H(parent))==parent and compose(image)==image and inverse(parent)==parent
        result.update(granted_data=True,parent_SHA256=H(parent),candidate_SHA256=H(image),source_qualification_pending=True,native_qualification_pending=True,
            parent_composition='PaletteBudget FIRST, Alignment SECOND; inverse Alignment FIRST. Floor after Facing. Walking held.')
    path=a.output/'receipt.json';q=json.loads(path.read_bytes());q['Menu_preview_alignment_budget_1214']=result
    path.write_text(json.dumps(q,separators=(',',':'))+'\n');print('MENU_ALIGNMENT_BUDGET',result['bytes'],flush=True)
