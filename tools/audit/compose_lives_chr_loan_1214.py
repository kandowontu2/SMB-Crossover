"""Complete stateless lives publisher with a bounded OAM-tail CHR loan.

Original32-byte timer function factors into bank-aware relays. Lives text
is the source-bound30-byte A1 packet. Sprite/mode context is retained only
in invisible OAM tile/attribute/X cells, then restored before stage parsing.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import argparse,json
import compose_lives_menu_portraits_1214 as P

H=lambda b:sha256(b).hexdigest()
BANK,ORIGIN,END=P.BANK,P.ORIGIN,0xbefa
TAIL,TAIL_END=0xbfba,0xbffa
LOCAL,LOCAL_END,OLD=P.LOCAL,P.LOCAL_END,P.OLD
off=P.off
DEPENDENCIES={
    # Whole immutable helper banks include the actual indexed sprite/color
    # tables. Canonical-name composition owns neither bank.
    (76,0xa000,0xc000):'8f4c9e5a3dd9db470a8c6dfac4242be20ce625468af946e6a6394f3629634e17',
    (91,0xa000,0xc000):'175d7f632d0acbf0a61f08132456bf80473e546d4fe7621fb925d0bbf8e83751',
    # Original DrawPlayer, DisplayIntermediate, text copier and31-byte
    # WorldLives template. Names' B12E/B1DC ingress is outside this span.
    (3,0xb345,0xb775):'cd6ffc3e05b1ed2b88232bd31ab8c3335b7d625a265fb774b49c26a9c91ffeeb',
}
PRE_FAST_LOCAL=bytes.fromhex('a91ad0008d6c01a9be8d6d01a9ef4c5a01eaeaeaeaeaeaa9804c29b3eaeaea60')
PRE_FAST_SHA256='638df3f08566946bcddea8d2f7be3496fc2bd2bc0774023c3846b5ad9caa42ac'

def source():
    text=P.SOURCE
    old='''lda $079d
bne WaitDone
sta $016a'''
    new='''lda $079d
bne WaitDone
php
txa
pha
lda $073f
cmp #7
bne NoLoan
lda $6002
sec
sbc #35
cmp #8
bcs NoLoan
tax
lda PortraitIndex,x
bmi NoLoan
lda $02f6
cmp #$a7
bne NoLoan
ldx #14
RestoreChr:
ldy LoanOffsets,x
lda $0210,y
sta $73e0,x
cpx #12
bcs RestoreNext
lda $0200,y
sta $0147,x
RestoreNext:
dex
bpl RestoreChr
lda #0
sta $02f6
inc $0146
NoLoan:
pla
tax
plp
lda #0
sta $016a'''
    assert text.count(old)==1;text=text.replace(old,new)
    old='''ldx #0
SaveZp:
lda $03,x
pha
inx
cpx #8
bne SaveZp'''
    assert text.count(old)==1;text=text.replace(old,'lda $03\npha')
    start=text.index('sta $0a\nldx #0\nScanQueue:')
    end=text.index('cmp #33\nbeq GetSu',start)
    text=text[:start]+'''ldx #30
stx $04ae
pha
ldx #14
SaveChr:
ldy LoanOffsets,x
lda $73e0,x
sta $0210,y
cpx #12
bcs SaveNext
lda $0147,x
sta $0200,y
SaveNext:
dex
bpl SaveChr
lda #$a7
sta $02f6
pla
'''+text[end:]
    old='''ldx #7
RestoreZp:
pla
sta $03,x
dex
bpl RestoreZp'''
    assert text.count(old)==1;text=text.replace(old,'pla\nsta $03')
    text+='LoanOffsets: .byte $d1,$d2,$d3,$d5,$d6,$d7,$d9,$da,$db,$dd,$de,$df,$e1,$e2,$e3\n'
    # The pure GetSu publisher overwrites A at AFD6 before any read. Retain
    # the preceding FRC argument because this callee has no A input.
    old='GetSu:\nlda #0\nsta $016a\n'
    assert text.count(old)==1;text=text.replace(old,'GetSu:\n')
    old='Translate:\nldx #0\nPart:'
    index='PortraitIndex:\n.byte 4,3,24,25,$ff,17,$ff,33\n'
    assert text.count(index)==1;text=text.replace(index,'')
    assert text.count(old)==1;text=text.replace(old,'''Translate:
jmp TailStart
'''+index+'''
.segment "LIVES_TAIL"
TailStart:
ldx #0
Part:''')
    return text

@lru_cache(None)
def program():
    compiler=P.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    text=source();p=compiler.assemble(text,{'LIVES':(ORIGIN,END-ORIGIN),'LIVES_TAIL':(TAIL,TAIL_END-TAIL)})
    z=p['symbols'];assert z['WaitSprites']>>8==z['AfterText']>>8==0xbe
    local_source=f'''.segment "LOCAL"
lda $079d
bne $b344
lda #${z['WaitSprites']&255:02x}
bne Common
Common:
sta $016c
lda #$be
sta $016d
lda #$ef
jmp $015a
'''
    a=compiler.assemble(local_source,{'LOCAL':(LOCAL,23)})
    local=a['images']['LOCAL'].ljust(23,b'\xea')+bytes((0xa9,z['AfterText']&255,0x4c,a['symbols']['Common']&255,a['symbols']['Common']>>8))+b'\xea'*3+b'\x60'
    assert len(local)==32
    return dict(image=p['images']['LIVES'],tail=p['images']['LIVES_TAIL'],local=local,source=text,symbols=z|a['symbols'],instructions=p['instructions'])

def allocation(raw):
    q=json.loads(P.GRANT.read_bytes());assert q['granted'] and q['physical_PRG']==BANK
    assert any(o['start']==ORIGIN and o['end_exclusive']==END and o['capacity']==224 for o in q['owners'])
    assert any(o['start']==TAIL and o['end_exclusive']==TAIL_END and o['capacity']==64 and 'portrait' in str(o).lower() for o in q['owners']), 'Explicit64-byte portrait tail assignment required'
    assert H(raw[off(BANK,0xa000):off(BANK,ORIGIN)])==q['qualification']['data']['pool_SHA256']
    for (bank,start,end),digest in DEPENDENCIES.items():
        assert H(raw[off(bank,start):off(bank,start)+end-start])==digest,('Lives publisher dependency changed',bank,start,end)
    return q

def transform(raw,reverse=False):
    allocation(raw);p=program();blob=p['image'];out=bytearray(raw)
    for at,before,after in((off(3,LOCAL),OLD,p['local']),(off(BANK,ORIGIN),bytes([255])*len(blob),blob),(off(BANK,TAIL),bytes([255])*len(p['tail']),p['tail'])):
        if reverse:before,after=after,before
        actual=bytes(out[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Lives-CHR exact owned preimage',at,H(actual),H(before))
        out[at:at+len(after)]=after
    return bytes(out)
def compose(raw,*,grant=False):
    assert grant,'Explicit current PRG111 portrait grant required'
    return transform(raw)
def inverse(raw,expected_parent=None,*,grant=False):
    assert grant,'Explicit current PRG111 portrait grant required'
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=P.ROM.read_bytes();p=program()
    q=dict(source_only=True,ROM_files=0,Mesen=False,proposed_capacity=[224,64],bytes=[len(p['image']),len(p['tail'])],
        ROM_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),source=p['source'],symbols=p['symbols'],
        image=p['image'].hex(),tail=p['tail'].hex(),local=p['local'].hex(),allocation_qualified=False,
        loan=dict(CurrentCHRBank12='OAMslots52..55 tile/attr/X',X5ChrMetadata15='OAMslots56..60 tile/attr/X; modes12+specialUpper+hudUpper+wide',
            valid='OAMslot61attr=A7',all_saved_Y_cells_untouched=True),
        typed_A1_packet_bytes=30,dependency_SHA256={f'{b}:{s:04X}..{e:04X}':d for(b,s,e),d in DEPENDENCIES.items()},
        scope='Proposed source only pending revised split/actual owner and continuation tests.')
    grant=json.loads(P.GRANT.read_bytes())
    if any(o['start']==TAIL and o['end_exclusive']==TAIL_END and 'portrait' in str(o).lower() for o in grant['owners']):
        image=compose(raw,grant=True);assert inverse(image,H(raw),grant=True)==raw and compose(image,grant=True)==image
        q.update(allocation_qualified=True,candidate_SHA256=H(image))
        prior=bytearray(image);prior[off(3,LOCAL):off(3,LOCAL_END)]=PRE_FAST_LOCAL
        assert H(prior)==PRE_FAST_SHA256
        q['fast_wait_delta']=dict(predecessor_SHA256=H(prior),only_changed_span=[3,LOCAL,LOCAL_END],
            predecessor_local=PRE_FAST_LOCAL.hex(),final_local=p['local'].hex(),all_private_helper_bytes_exact=True,
            qualification='Native relay matrix/actual caller+ISR qualifications required. First-lives and stage predecessor evidence is recorded separately, never relabelled.')
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes())
    predecessor=allq.get('lives_chr_loan_source_1214',{})
    if predecessor.get('candidate_SHA256')==PRE_FAST_SHA256:
        assert all(n in predecessor['rows']and predecessor['rows'][n]['passed']and predecessor['rows'][n]['continuation']['passed']for n in('GETSU FUMA','SHINOBI','METAL STORM','DONKEY KONG JR','PRINCE PERSIA','EXCITEBIKE'))
        allq['lives_chr_loan_pre_fast_stage_1214']=predecessor
    allq['lives_chr_loan_1214']=q
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
    print(json.dumps({k:q.get(k)for k in('bytes','proposed_capacity','allocation_qualified','candidate_SHA256')},separators=(',',':')))
if __name__=='__main__':main()
