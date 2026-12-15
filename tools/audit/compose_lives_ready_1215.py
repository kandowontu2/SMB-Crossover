"""Two-phase lives visibility using the explicit Proto84-byte child lease.

Names and the qualified six-portrait layer precede this local transform.
All old actor/music constructors and picture publishers are retained.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json
import compose_lives_chr_loan_1214 as Parent
import compose_roster_canonical_names_1214 as Names
import study_lives_proto_name_funding_1215 as Funding

H=lambda b:sha256(b).hexdigest()
off=Parent.off
GRANT=Path('docs/qa/bgm-ui-grants-1214.json')
CORE,CORE_END=Parent.ORIGIN,Parent.END
TAIL,TAIL_END=Parent.TAIL,Parent.TAIL_END
EXTRA,EXTRA_END=Names.WORKER+16,Names.WORKER+100


def source():
    text=Parent.source()
    start=text.index('WaitSprites:');end=text.index('txa\npha\nlda $073f',start)
    text=text[:start]+'''WaitSprites:
php
lda $0775
beq Expired
lda $04af
ora $0146
bne Pending
sta $0775
lda #7
sta $079d
Pending:
plp
lda #0
rts
Expired:
'''+text[end:]
    old='''lda $6002
sec
sbc #35
cmp #8
bcs NoLoan
tax
lda PortraitIndex,x
bmi NoLoan
'''
    assert text.count(old)==1;text=text.replace(old,'')
    old='''Reset:
lda #7
sta $079d
inc $073f
WaitDone:
rts
AfterText:
php
pha
'''
    assert text.count(old)==1;text=text.replace(old,'lda #1\nrts\nAfterText:\n')
    old='''lda $03
pha
lda $073f
cmp #6
bne Reject
'''
    assert text.count(old)==1;text=text.replace(old,'lda $03\npha\nlsr $02f6\nldx #30\nstx $04ae\n')
    assert text.count('ldx #30\nstx $04ae\npha\nldx #14')==1
    text=text.replace('ldx #30\nstx $04ae\npha\nldx #14','pha\nldx #14')
    old='''pla
tax
pla
plp
jmp Reset'''
    assert text.count(old)==1;text=text.replace(old,'pla\ntax\nrts')
    table='PortraitIndex:\n.byte 4,3,24,25,$ff,17,$ff,33\n'
    assert text.count(table)==1;text=text.replace(table,'')
    text=text.replace('.segment "LIVES_TAIL"','.segment "LIVES_TAIL"\n'+table)
    # Both native relay entries use the existing A111 common setup. The
    # extra tail relay is standard FarCall, not a new context or code loan.
    marker='.segment "LIVES_TAIL"'
    at=text.index(marker)
    text=text[:at]+'''OutputProxy:
lda #<Output
sta $016c
lda #>Output
sta $016d
lda #$c2
jmp $015a
'''+text[at:]
    text+='''
.segment "READY_EXTRA"
Output:
php
lda $073f
cmp #6
bne Ordinary
lda #<AfterText
sta $016c
lda #>AfterText
sta $016d
lda #$ef
jsr $015a
lda $6002
cmp #28
bne NoDkPalette
txa
pha
tya
pha
ldy #51
lda #$a3
sta $016c
lda #$bc
sta $016d
lda #$cc
jsr $015a
pla
tay
pla
tax
NoDkPalette:
inc $073f
lda #0
sta $079d
lda #1
bne StoreFlag
Ordinary:
lda #7
sta $079d
inc $073f
lda #0
StoreFlag:
sta $0775
plp
lda #0
rts
'''
    return text


@lru_cache(None)
def program():
    compiler=Parent.P.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    p=compiler.assemble(source(),{'LIVES':(CORE,CORE_END-CORE),'LIVES_TAIL':(TAIL,TAIL_END-TAIL),'READY_EXTRA':(EXTRA,EXTRA_END-EXTRA)})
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
    assert len(local['images']['LOCAL'])==32 and local['symbols']['ResetNative']==0xb33c
    hook=bytes((0x4c,0x40,0xb4,0xa9,z['OutputProxy']&255,0x4c,local['symbols']['Common']&255,local['symbols']['Common']>>8,0xea))
    return dict(images=p['images'],symbols=z|{'NativeCommon':local['symbols']['Common']},source=source(),local=local['images']['LOCAL'],hook=hook,instructions=p['instructions'])


def allocation():
    q=json.loads(GRANT.read_bytes())['lives_proto_nested_1215']
    assert q.get('granted'), 'Explicit source-only Proto compact-leaf/lives84 grant'
    assert len(Funding.CODE)==16 and EXTRA_END-EXTRA==84
    return q


def transform(raw,reverse=False):
    allocation();raw=bytes(raw);p=program();old=Parent.program();out=bytearray(raw)
    expected_name=Names.program()[1][:100]
    new_name=Funding.CODE+p['images']['READY_EXTRA'].ljust(84,b'\xea')
    edits=((3,0xb325,old['local'],p['local']),
        (3,0xb43d,bytes.fromhex('203cb3a9008d750760'),p['hook']),
        (111,CORE,old['image'].ljust(CORE_END-CORE,b'\xff'),p['images']['LIVES'].ljust(CORE_END-CORE,b'\xea')),
        (111,TAIL,old['tail'].ljust(TAIL_END-TAIL,b'\xff'),p['images']['LIVES_TAIL'].ljust(TAIL_END-TAIL,b'\xea')),
        (66,Names.WORKER,expected_name,new_name))
    for bank,pc,before,after in edits:
        assert len(before)==len(after)
        if reverse:before,after=after,before
        at=off(bank,pc);actual=bytes(out[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Exact ready child preimage',bank,hex(pc),H(actual),H(before))
        out[at:at+len(after)]=after
    assert out[off(66,EXTRA_END):off(66,Names.WORKER_END)]==raw[off(66,EXTRA_END):off(66,Names.WORKER_END)]
    assert out[1048592:]==raw[1048592:]
    return bytes(out)


def compose(raw,*,grant=True):
    assert grant
    return transform(raw)
def inverse(raw,expected_parent=None,*,grant=True):
    assert grant
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();v=program()
    raw=Parent.P.ROM.read_bytes();parent=Names.compose(Parent.compose(raw,grant=True));image=compose(parent)
    assert inverse(image,H(parent))==parent and compose(image)==image and inverse(parent)==parent
    result=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,native_qualified=False,
        source_SHA256=H(Path(__file__).read_bytes()),base_SHA256=H(raw),parent_SHA256=H(parent),candidate_SHA256=H(image),
        bytes={k:len(v)for k,v in v['images'].items()},symbols=v['symbols'],source=v['source'],
        grants=allocation(),source_contracts_pending=['GlobalLife marker invalidation dominates selected-free task7 restore.',
            'NormalWait task5/7: Flag1/Timer0 is only the new life pending state. Native nonzero timer path stays13cycles.',
            'RawAXYP/liveframe/33SMC, actual queueHead/Reload gate, real normal/busyNMI, music and true stage repayment remain qualification gates.',
            'DK uses existing76:BCA3/Y51 palette-only tail with noR0/R1/CHR/OAM writes. Rogue/Thomas remain separate.'])
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Lives_ready_component_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('LIVES_READY_COMPONENT',result['bytes'],H(image),flush=True)


if __name__=='__main__':main()
