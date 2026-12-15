"""Rogue's late lives palette as a strict child of frozen Ready+funding.

R1 is saved in the existing66 Output frame. The granted9-byte same-bank
tail holds its ordinary return; the granted29-byte Rogue tail selects the
one original palette setup. No new RAM loan or dead-scratch assumption.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json
import compose_lives_ready_1215 as Parent
import compose_rogue_status_partial_1215 as Funding

H=lambda b:sha256(b).hexdigest()
off=Parent.off
RETURN,RETURN_END=0xa3b6,0xa3bf


def source():
    text=Parent.source()
    def replace(a,b):
        nonlocal text
        assert text.count(a)==1,(a,text.count(a));text=text.replace(a,b)
    replace('lda $02f6\ncmp #$a7\nbne NoLoan','bit $02f6\nbpl NoLoan')
    replace('lda #0\nsta $016a\nlda #$25','lda #$25')
    replace('AfterText:\ntxa\npha\ntya\npha','AfterText:\ntya\npha')
    replace('pla\ntay\npla\ntax\nrts\nLoanOffsets:','pla\ntay\nldx #0\nrts\nLoanOffsets:')
    for label in('Restore','Save'):
        replace('ldx #14\n'+label+'Chr:\nldy LoanOffsets,x','ldx #14\nldy #$e3\n'+label+'Chr:')
        replace(label+'Next:\ndex\nbpl '+label+'Chr',label+'Next:\ndey\ntya\nand #3\nbne '+label+'Position\ndey\n'+label+'Position:\ndex\nbpl '+label+'Chr')
    replace('LoanOffsets: .byte $d1,$d2,$d3,$d5,$d6,$d7,$d9,$da,$db,$dd,$de,$df,$e1,$e2,$e3\n','')
    draw='''sta $016a
lda #$14
sta $016c
lda #$bc
sta $016d
lda #$cc
jsr $015a
'''
    replace(draw+'jmp Translate\nReject:','jmp TailDraw\nReject:')
    replace('TailStart:\n','TailDraw:\n'+draw+'TailStart:\n')
    replace('Reject:\njmp Restore','''Reject:
tay
lda #<RoguePalette
sta $016c
lda #>RoguePalette
sta $016d
lda #$f9
jsr $015a
jmp Restore''')
    replace('''lda #<AfterText
sta $016c
lda #>AfterText
sta $016d
lda #$ef
jsr $015a
lda $6002''','''lda $04
pha
lda #<AfterText
sta $016c
lda #>AfterText
sta $016d
lda #$ef
jsr $015a
pla
sta $04
lda $6002''')
    replace('NoDkPalette:\ninc $073f\nlda #0','NoDkPalette:\nlda #0')
    replace('Ordinary:\nlda #7\nsta $079d\ninc $073f\nlda #0\nStoreFlag:\nsta $0775\nplp\nlda #0\nrts','''Ordinary:
lda #7
sta $079d
lda #0
StoreFlag:
inc $073f
jmp ReturnFlag
.segment "ROGUE_LATE"
RoguePalette:
cpy #223
bne RogueDone
lda $5fee
lsr a
bcc RogueDone
lda #$c7
sta $016c
lda #$b2
sta $016d
lda #$83
jsr $015a
dec $073f
RogueDone:
rts
.segment "RETURN"
ReturnFlag:
sta $0775
plp
lda #0
rts''')
    return text


@lru_cache(None)
def program():
    compiler=Parent.Parent.P.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    p=compiler.assemble(source(),{'LIVES':(Parent.CORE,Parent.CORE_END-Parent.CORE),'LIVES_TAIL':(Parent.TAIL,Parent.TAIL_END-Parent.TAIL),
        'READY_EXTRA':(Parent.EXTRA,Parent.EXTRA_END-Parent.EXTRA),'ROGUE_LATE':(Funding.TAIL,Funding.END-Funding.TAIL),'RETURN':(RETURN,RETURN_END-RETURN)})
    z=p['symbols'];assert z['WaitSprites']>>8==z['OutputProxy']>>8==0xbe
    local_source=f'''.segment "LOCAL"
lda $079d
bne $b344
lda #${z['WaitSprites']&255:02x}
Common:
sta $016c
lda #$be
sta $016d
lda #$ef
jsr $015a
beq $b344
nop
ResetNative:
lda #7
sta $079d
inc $073f
rts
'''
    local=compiler.assemble(local_source,{'LOCAL':(0xb325,32)})
    hook=bytes((0x4c,0x40,0xb4,0xa9,z['OutputProxy']&255,0x4c,local['symbols']['Common']&255,local['symbols']['Common']>>8,0xea))
    return dict(images=p['images'],symbols=z,source=source(),local=local['images']['LOCAL'],hook=hook,instructions=p['instructions'])


def allocation():
    q=json.loads(Path('docs/qa/bgm-ui-grants-1214.json').read_bytes())
    grant=q['canonical9_lives_child_1215'];assert grant['granted']
    return grant


def transform(raw,reverse=False):
    allocation();raw=bytes(raw);p=program();old=Parent.program();out=bytearray(raw)
    entries=[(3,0xb325,old['local'],p['local']),(3,0xb43d,old['hook'],p['hook'])]
    for name,bank,start,end in(('LIVES',111,Parent.CORE,Parent.CORE_END),('LIVES_TAIL',111,Parent.TAIL,Parent.TAIL_END),('READY_EXTRA',66,Parent.EXTRA,Parent.EXTRA_END)):
        entries.append((bank,start,old['images'][name].ljust(end-start,b'\xea'),p['images'][name].ljust(end-start,b'\xea')))
    entries.extend(((121,Funding.TAIL,b'\xea'*29,p['images']['ROGUE_LATE'].ljust(29,b'\xea')),
        (66,RETURN,b'\xea'*9,p['images']['RETURN'].ljust(9,b'\xea'))))
    assert raw[off(121,Funding.START):off(121,Funding.TAIL)]==Funding.NEW[:29]
    for bank,pc,before,after in entries:
        assert len(before)==len(after)
        if reverse:before,after=after,before
        at=off(bank,pc);actual=bytes(out[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Exact Rogue lives child preimage',bank,hex(pc),H(actual),H(before))
        out[at:at+len(after)]=after
    assert out[off(66,0xa32c):off(66,RETURN)]==raw[off(66,0xa32c):off(66,RETURN)]
    assert out[1048592:]==raw[1048592:]
    return bytes(out)


def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();code=program()
    raw=Parent.Parent.P.ROM.read_bytes();parent=Funding.compose(Parent.compose(Parent.Names.compose(Parent.Parent.compose(raw,grant=True))))
    image=compose(parent);assert inverse(image,H(parent))==parent and compose(image)==image and inverse(parent)==parent
    q=dict(passed=True,source_only=True,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(parent),candidate_SHA256=H(image),bytes={k:len(v)for k,v in code['images'].items()},
        source=source(),symbols=code['symbols'],grant=allocation(),R1_explicitly_saved_and_restored=True,
        pending=['Current post-A1 X0 source contract; all affected public caller/normal/warm contexts.',
            'Global LSR/A7/bit7 loan dominance and unchanged hold ownership.',
            'Arithmetic15-entry hidden-OAM traversal equals the old table and keeps all Y cells untouched.',
            'MoveAllSprites overwrittenA input; all33SMC/interrupts/stack and next-consumers.',
            'Actual strict raw2/v1 Rogue palette and unchanged Samus/other queues/presentations; full stage and native controls.'])
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Rogue_late_lives_palette_component_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('ROGUE_LATE_COMPONENT',q['bytes'],H(image),flush=True)


if __name__=='__main__':main()
