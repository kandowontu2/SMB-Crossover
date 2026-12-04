"""Unqualified source-funded FF clean-tag induction, sizing only.

No image composer, ROM writer, allocated state or replacement of delivered
source. Existing palette fields keep their meanings. Every skipped cleanup
requires the separate initialized producer/transition theorem.
"""
from hashlib import sha256
from pathlib import Path
from py65.devices.mpu6502 import MPU
import compose_shared_ff_empty_contact_1204 as Old

ROOT=Old.ROOT
PARENT='c6dd7b4d91c5eb5b928efbcbfa92ec5c504931880c5490a8bed6c3e44194e4ba'
KERNEL='da08bce0d285dfdbaa135cdd243f9b4386c87ed2a3ff394e3910458452f1e33f'
H=lambda q:sha256(q).hexdigest()


def reflow(code,start,end,edits,insert=None,aliases=None):
    insert=insert or{};aliases=aliases or{};out=[];pc=start
    while pc<end:
        out.append('L%04x:'%pc)
        out.append(insert.get(pc,''))
        if pc in edits:
            n,text=edits[pc];out.append(text);pc+=n;continue
        mn,mode=MPU.disassemble[code[pc-0xa000]];n=Old.SIZES[mode]
        assert mn not in('???','BRK')and pc+n<=end
        value=int.from_bytes(code[pc-0xa000+1:pc-0xa000+n],'little')if n>1 else None
        if mode=='rel':
            target=(pc+2+int.from_bytes(code[pc-0xa000+1:pc-0xa000+2],'little',signed=True))&65535
            arg=aliases.get(target,'L%04x'%target)
        elif mode in('abs','abx','aby'):
            arg=aliases.get(value,'L%04x'%value if start<=value<end else'$%04x'%value)
            if mode=='abx':arg+=',x'
            if mode=='aby':arg+=',y'
        elif mode=='imm':arg='#$%02x'%value
        elif mode in('zpg','zpx','zpy'):
            arg='$%02x'%value+(',x'if mode=='zpx'else',y'if mode=='zpy'else'')
        elif mode in('inx','iny'):arg='($%02x,x)'%value if mode=='inx'else'($%02x),y'%value
        elif mode=='acc':arg='a'
        else:assert mode=='imp';arg=''
        out.append(mn.lower()+' '+arg);pc+=n
    assert pc==end
    return'\n'.join(out)+'\n'


def program(raw):
    assert H(raw)==PARENT
    k=Old.kernel(raw);assert H(k)==KERNEL
    assert k[0x1679:0x168b]==bytes.fromhex('bd020229ef9d0202e8e8e8e8ec086cd0ef60')
    assert k[0x1fd6:0x1fdc]==bytes.fromhex('2079b64cc2bf')
    # The classifier's first tile read already supplies bit0 to LSR/BCC;
    # keep shifting that same A instead of loading it twice. The body ADC
    # consumes C1 from CMP2 and retains the old final C0 for values2/3.
    classify=reflow(k,0xa289,0xa2cc,{
        0xa292:(13,'lsr a\nbcc La2b2\nlsr a\nlsr a\nlsr a\nlsr a\nlsr a'),
        0xa2bb:(3,'adc #1')})
    # R7 is original saved/restored transient scratch, unused by the owning
    # classifier/packet/tail. It records the original clamped cursor, not a
    # persistent epoch or a changed meaning of SmFreezeTurn.
    main=reflow(k,0xbecf,0xbfd6,{
        0xbef1:(6,'sty $03\nsty $06'),
        0xbf17:(8,'iny\ntya\nasl a\nasl a\nsta $08'),
        0xbf4f:(2,'tax'),
        0xbf53:(2,'tax')},insert={
        0xbf3f:'stx $0a',
        0xbfc2:'''Unused:
lda $0a
beq ClearUnused
jsr LastBlueDelta
cmp #6
bcc KeepUnused
ClearUnused:
jsr $b679
KeepUnused:
'''},aliases={0xbfd6:'Unused'})
    source='.segment "CLASSIFY"\n'+classify+'''
.segment "DELTA"
LastBlueDelta:
lda $7ffa
eor #$80
rts
.segment "MAIN"
'''+main
    p=Old.assemble(source,{'CLASSIFY':(0xa289,61),'DELTA':(0xa2c6,6),'MAIN':(0xbecf,273)})
    assert {n:len(v)for n,v in p['images'].items()}==dict(CLASSIFY=61,DELTA=6,MAIN=273)
    assert p['symbols']['Lbecf']==0xbecf and p['symbols']['La289']==0xa289
    return p


if __name__=='__main__':
    import json
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    p=program(raw)
    print('FF_CLEAN_TAG_FIT '+json.dumps(dict(parent=H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        segments={n:len(v)for n,v in p['images'].items()},qualified=False,
        preserved_entries=['A289','A2CC','B679','B68B','BECF','BFE0'],
        new_state_bytes=0,remaining_gate='Prior completed palette tuple must imply a clean prior fullPaint; every subsequent bit4 producer must be confined to currentUsed or revoke eligibility. Cold/foreign/invalid tuples execute original18B tail.'),separators=(',',':')),flush=True)
