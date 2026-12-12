"""Source-owned 181-byte Rogue helper repack, preserving all private RAM.

In-memory only. The six diagnostic/public APIs outside the private helper
region stay fixed. Registered direct callers of moved private readers are
retargeted only at compiled instruction heads. No data/padding/RAM is added.
"""
from functools import lru_cache
import re
import compose_rogue_sky_music_1212 as Sky

ROOT,H,ROM=Sky.ROOT,Sky.H,Sky.ROM
W,T=Sky.Old.T.W,Sky.Old.T
PARENT='78003167dd6b4d6aa5ab60dc10f465769dfd84a023f9c52b9633245ccf80ea3b'
START,END,BANK=0xbd76,0xbe2b,62
off=lambda bank,pc:16+bank*8192+(pc&8191)
NAMES=('RdaBorrow','RdaRelease','RdaRead8002Y','RdaRead8003Y','RdaRead801AY',
       'RdaRead804CY','RdaReadFixedCommon','RdaReadE6Y','RdaReadECY','RdaReadReturn')
ZP=(0x1e,0x23,0x2e,0x2f,0x79,*range(0xe0,0xee))


def helper_source(fast):
    lines=[]
    for name,store,load in (('RdaBorrow','RgAudioCpuZp','RdaZpState'),
                            ('RdaRelease','RdaZpState','RgAudioCpuZp')):
        lines.append(name+':')
        if fast:
            lines.extend([' ldx #13',name+'High:', ' lda $e0,x',f' sta {store}+5,x',
                f' lda {load}+5,x',' sta $e0,x',' dex',f' bpl {name}High',' ldx #4'])
        else:lines.append(' ldx #18')
        lines.extend([name+'Loop:',' ldy ZpAddresses,x',' lda $0000,y',f' sta {store},x',
                      f' lda {load},x',' sta $0000,y',' dex',f' bpl {name}Loop',' rts'])
    lines.extend(['ZpAddresses:','.byte '+','.join('$%02x'%v for v in (ZP[:5] if fast else ZP))])
    for index,value in enumerate((2,3,0x1a,0x4c)):
        lines.extend([f'RdaRead80{value:02X}Y:',f' lda #${value:02x}'])
        if not fast or index<3:lines.append(' bne RdaReadFixedCommon')
    def save():
        return [' php']+([] if fast else [' pla',' sta RdaSavedC'])+[' stx RdsRngDelta',' sty RdsDacDue']
    lines.extend(['RdaReadFixedCommon:',' sta RdaPtr',*save(),' tya',' clc',' adc RdaPtr',
        ' sta RdaPtr',' lda #$80',' adc #0',' sta RdaPtr+1',' jsr RdaReadRomValue',' jmp RdaReadReturn'])
    for name,pointer in (('RdaReadE6Y',0xe6),('RdaReadECY',0xec)):
        lines.extend([name+':',*save(),' tya',' clc',f' adc ${pointer:02x}',' sta RdaPtr',
            f' lda ${pointer+1:02x}',' adc #0',' sta RdaPtr+1',' jsr RdaReadRomValue'])
        if not fast or name=='RdaReadE6Y':lines.append(' jmp RdaReadReturn')
    lines.extend(['RdaReadReturn:',' ldx RdsRngDelta',' ldy RdsDacDue'])
    lines.extend([' pla',' sta RdaSavedC'] if fast else [' lda RdaSavedC'])
    lines.extend([' pha',' plp',' lda RdaReadValue',' rts'])
    return '\n'.join(lines)+'\n'


@lru_cache(None)
def program():
    b=W.Symbols.bundle()
    constants={n:W.address(b,n) for n in ('RgAudioCpuZp','RdaZpState','RdaSavedC','RdsRngDelta',
               'RdsDacDue','RdaPtr','RdaReadRomValue','RdaReadValue')}
    prefix='.setcpu "6502"\n'+''.join(f'{n}=${v:04x}\n' for n,v in constants.items())+'.segment "HELPERS"\n'
    old_source=prefix+helper_source(False);new_source=prefix+helper_source(True)
    old=Sky.Old.assemble(old_source,{'HELPERS':(START,END-START)})
    new=Sky.Old.assemble(new_source,{'HELPERS':(START,END-START)})
    assert len(old['images']['HELPERS'])==len(new['images']['HELPERS'])==181
    assert all(old['symbols'][n]==W.address(b,n) for n in NAMES)
    registered=[(62,W.address(b,'RdaLoadVolume'),'RdaReadECY'),
        (62,W.address(b,'RdaAdvanceNote')+6,'RdaReadE6Y'),
        (62,W.address(b,'RdaLoadNoteY'),'RdaReadE6Y'),
        (62,W.address(b,'RdsAudioFrame')+0x5f,'RdaRelease')]
    registered += [(97,W.address(b,label),name) for label,name in
        (('RdaNBA5C','RdaRead8002Y'),('RdaNBA61','RdaRead8003Y'),
         ('RdaNBB2B','RdaRead801AY'),('RdaNBF2C','RdaRead804CY'))]
    return dict(old=old['images']['HELPERS'],new=new['images']['HELPERS'],old_source=old_source,
        source=new_source,old_symbols=old['symbols'],symbols=new['symbols'],constants=constants,
        old_assembly=old,new_assembly=new,bundle=b,registered=registered)


def journal():
    p=program();rows=[dict(bank=BANK,PC=START,offset=off(BANK,START),before=p['old'],
                          after=p['new'],role='Private helper repack')]
    for bank,pc,name in p['registered']:
        rows.append(dict(bank=bank,PC=pc+1,offset=off(bank,pc+1),
            before=p['old_symbols'][name].to_bytes(2,'little'),after=p['symbols'][name].to_bytes(2,'little'),
            role='Registered direct private helper caller'))
    return tuple(rows)


def plan(raw):
    assert H(raw)==PARENT
    p=program();at=off(BANK,START)
    assert raw[at:at+181]==p['old'],'Exact current helper source preimage'
    rows=[dict(bank=BANK,PC=START,offset=at,before=p['old'],after=p['new'],role='Private helper repack')]
    moved={p['old_symbols'][n]:p['symbols'][n] for n in NAMES if p['old_symbols'][n]!=p['symbols'][n]}
    b=p['bundle'];heads=set()
    for name,s in b['syms'].items():
        if not re.fullmatch(r'RdaN[AB][0-9A-F]{3}',name):continue
        pc=W.address(b,name);loc=W.location(b,name)
        assert(loc-16)//8192==97
        heads.add((97,pc))
    # Three tiny current reader continuations, plus the actual scheduler frame.
    for name,size in (('RdaLoadVolume',6),('RdaAdvanceNote',9),('RdaLoadNoteY',5),('RdsAudioFrame',234)):
        pc=W.address(b,name);stop=pc+size
        while pc<stop:
            op,mode=T.Strict.Strict.disassemble[raw[off(BANK,pc)]]
            assert op not in ('???','BRK'),(name,hex(pc),op)
            heads.add((BANK,pc));pc+=T.SIZES[mode]
        assert pc==stop,(name,hex(pc),hex(stop))
    callers=[]
    for bank,pc in sorted(heads):
        at=off(bank,pc)
        if raw[at] not in (0x20,0x4c):continue
        target=int.from_bytes(raw[at+1:at+3],'little')
        if target not in moved:continue
        before=raw[at+1:at+3];after=moved[target].to_bytes(2,'little')
        rows.append(dict(bank=bank,PC=pc+1,offset=at+1,before=before,after=after,
                         role='Registered direct private helper caller'))
        callers.append([bank,pc,target,moved[target]])
    assert len(callers)>=8,callers
    expected=sorted([bank,pc,p['old_symbols'][name],p['symbols'][name]] for bank,pc,name in p['registered'])
    assert callers==expected,('All compiled direct callers match the source registry',callers,expected)
    assert len({r['offset'] for r in rows})==len(rows)
    assert sorted(rows,key=lambda r:r['offset'])==sorted(journal(),key=lambda r:r['offset'])
    return journal(),callers


def compose(raw):
    image=bytearray(raw)
    for r in plan(raw)[0]:
        at=r['offset'];assert raw[at:at+len(r['before'])]==r['before']
        image[at:at+len(r['after'])]=r['after']
    return bytes(image)


def inverse(image):
    raw=bytearray(image)
    for r in journal():
        at=r['offset'];assert image[at:at+len(r['after'])]==r['after']
        raw[at:at+len(r['before'])]=r['before']
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image
    return raw
