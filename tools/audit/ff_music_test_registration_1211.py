"""Source-funded41-row MusicTest registration in existing UI99 table storage.

The later code after B76E is NOT padding. Compact the owned A5E0..A9FA
lookup/name data and retire B690..B76E lookup arrays only after redirecting
their exact decoded readers. A padded-name helper uses saved existing R5;
it allocates no RAM and preserves all old22-column displayed names.
"""
from functools import lru_cache
import re
from py65.devices.mpu6502 import MPU

import compose_kirby_smb3_host_1211 as Joint

ROOT,H,off=Joint.ROOT,Joint.H,Joint.off
BANK=99;COUNT=41;HEADER_START=0xa5e0;HEADER_STOP=0xa9fa;HELPER=0xb690;HELPER_STOP=0xb76e
TABLES=('SoundTestHeroIds','SoundTestVariantLo','SoundTestVariantHi','SoundTestVariantValue',
        'SoundTestNameLo','SoundTestNameHi','SoundTestSfxCounts','SoundTestCommonCounts',
        'SoundTestCommonLo','SoundTestCommonHi','SoundTestSfxLo','SoundTestSfxHi')
NAMES=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
HEADER_SHA='1223465c1ab9e0da3a3467a80d3bfbb989d584ca425fbfbddd07e12eb31de484'
LOOKUP_SHA='2cd04031bdf9c6a26a28becb97edd37ad56d43907146e81f99d1a78cd29953eb'
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
BRANCH={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}


def tiles(text):return bytes(0x24 if c==' 'else ord(c)-65+10 for c in text)


@lru_cache(None)
def program():
    b=Joint.Old.T.W.Symbols.bundle();address=lambda n:Joint.Old.T.W.address(b,n)
    bank=b['raw'][off(BANK,0xa000):off(BANK,0xa000)+8192]
    byte=lambda pc:bank[pc-0xa000]
    chunk=lambda pc,n:bank[pc-0xa000:pc-0xa000+n]
    assert H(chunk(HEADER_START,HEADER_STOP-HEADER_START))==HEADER_SHA
    assert H(chunk(HELPER,HELPER_STOP-HELPER))==LOOKUP_SHA
    assert address('SoundTestHeroCount')==37 and address('FfVariant')==0x5fef
    assert address('SoundTestHeroIds')==HEADER_START and address('SoundTestMusicNames')==HEADER_STOP
    assert address('SoundTestSfxCounts')==HELPER and address('SoundTestSfxHi')+37==HELPER_STOP
    old={name:chunk(address(name),37)for name in TABLES};old['SoundTestMusicBits']=chunk(address('SoundTestMusicBits'),14)
    padded=[]
    for i in range(37):
        pointer=old['SoundTestNameLo'][i]|old['SoundTestNameHi'][i]<<8
        assert HEADER_START<=pointer<pointer+22<=HEADER_STOP
        padded.append(chunk(pointer,22))
    padded.extend(tiles(n.ljust(22))for n in NAMES)
    packed=[bytes([len(s.rstrip(b'\x24'))])+s.rstrip(b'\x24')for s in padded]
    bases={name:HEADER_START+COUNT*i for i,name in enumerate(TABLES)}
    bases['SoundTestMusicBits']=HEADER_START+COUNT*len(TABLES)
    cursor=bases['SoundTestMusicBits']+14;pointers=[]
    for text in packed:pointers.append(cursor);cursor+=len(text)
    assert cursor<=HEADER_STOP,('Owned table/name budget',cursor,HEADER_STOP)
    image=bytearray()
    variant=address('FfVariant')
    for name in TABLES:
        if name=='SoundTestHeroIds':value=old[name]+bytes([22]*4)
        elif name=='SoundTestVariantLo':value=old[name]+bytes([variant&255]*4)
        elif name=='SoundTestVariantHi':value=old[name]+bytes([variant>>8]*4)
        elif name=='SoundTestVariantValue':value=old[name]+bytes(range(4))
        elif name=='SoundTestNameLo':value=bytes(p&255 for p in pointers)
        elif name=='SoundTestNameHi':value=bytes(p>>8 for p in pointers)
        else:value=old[name]+bytes([old[name][13]]*4) # Actual existing common-only PIT row.
        assert len(value)==COUNT;image.extend(value)
    image.extend(old['SoundTestMusicBits']);image.extend(b''.join(packed));assert len(image)==cursor-HEADER_START
    # Decode the exact public UI procedures, not arbitrary data lookalikes.
    roots=[address(n)for n in('SoundTestEnter','SoundTestInput','SoundTestBuildPage','SoundTestQueue','SoundTestEffectPointer','SoundTestReset','SoundTestCue')]
    code={};todo=list(roots)
    while todo:
        pc=todo.pop()
        if pc in code:continue
        assert 0xa000<=pc<HEADER_START,('UI code closure',hex(pc))
        op,mode=MPU.disassemble[byte(pc)];assert op not in('BRK','???')
        n=SIZES[mode];value=byte(pc+1)if n==2 else byte(pc+1)|byte(pc+2)<<8 if n==3 else None
        if mode=='rel':value=pc+2+(value if value<128 else value-256)
        code[pc]=dict(op=op,mode=mode,value=value,size=n)
        if op in BRANCH:todo.extend((value,pc+n))
        elif op in('JSR','JMP'):
            assert mode=='abs'
            if 0xa000<=value<HEADER_START:todo.append(value)
            if op=='JSR':todo.append(pc+n)
        elif op not in('RTS','RTI'):todo.append(pc+n)
    records=[]
    def add(pc,after,role):
        records.append(dict(bank=BANK,PC=pc,offset=off(BANK,pc),before=chunk(pc,len(after)),after=bytes(after),role=role))
    add(HEADER_START,image,'packed41-row UI lookup/name block')
    targets={address(name):name for name in(*TABLES,'SoundTestMusicBits')};readers=[];counts=[]
    for pc,q in sorted(code.items()):
        if q['mode']in('abs','abx','aby')and q['value']in targets:
            name=targets[q['value']];assert q['op']=='LDA'and q['mode']=='abx'
            add(pc,bytes([byte(pc)])+bases[name].to_bytes(2,'little'),'UI lookup reader '+name);readers.append(dict(PC=pc,table=name))
        if address('SoundTestInput')<=pc<address('SoundTestRestoreVariant')and q['mode']=='imm'and(q['op'],q['value'])in(('LDX',36),('CPX',37)):
            add(pc,bytes([byte(pc),40 if q['op']=='LDX'else 41]),'UI41 hero navigation bound');counts.append(pc)
    assert len(readers)==14 and len(counts)==2,(readers,counts)
    line=address('SoundTestQueue::Line');calls=sorted(pc for pc,q in code.items()if q['op']=='JSR'and q['value']==line)
    assert len(calls)==3
    add(calls[0],b'\x20'+HELPER.to_bytes(2,'little'),'UI padded-name renderer call')
    symbols={n:address(n)for n in('R0','R1','R2','R3','R4','R5','VRAM_Buffer1','VRAM_Buffer1_Offset')}
    source='''
.segment "FF_UI_NAME"
FfUiName:
 lda R5
 pha
 ldx VRAM_Buffer1_Offset
 lda R3
 sta VRAM_Buffer1,x
 lda R4
 sta VRAM_Buffer1+1,x
 lda R2
 sta VRAM_Buffer1+2,x
 ldy #0
 lda (R0),y
 sta R5
 inc R0
 bne FfUiPointer
 inc R1
FfUiPointer:
 ldy #0
FfUiBytes:
 cpy R5
 bcs FfUiPad
 lda (R0),y
 jmp FfUiStore
FfUiPad:
 lda #$24
FfUiStore:
 sta VRAM_Buffer1+3,x
 inx
 iny
 cpy R2
 bne FfUiBytes
 inx
 inx
 inx
 stx VRAM_Buffer1_Offset
 pla
 sta R5
 lda #0
 sta VRAM_Buffer1,x
 rts
'''
    helper=Joint.Kirby.V1.assemble(Joint.declarations(symbols)+source,{'FF_UI_NAME':(HELPER,HELPER_STOP-HELPER)})
    add(HELPER,helper['images']['FF_UI_NAME'],'name helper in retired lookup arrays')
    records.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(records,records[1:]))
    return dict(records=records,bases=bases,names=NAMES,old_names=padded[:37],all_names=padded,helper=helper,
        metadata=dict(hero_count=41,old_count=37,new_rows=[dict(index=37+i,name=n,raw=22,variant_address=variant,variant=i)for i,n in enumerate(NAMES)],
            owned_blocks=[[HEADER_START,HEADER_STOP],[HELPER,HELPER_STOP]],packed_bytes=len(image),name_helper_bytes=len(helper['images']['FF_UI_NAME']),
            decoded_UI_instruction_heads=len(code),lookup_readers=readers,navigation_bound_sites=counts,
            source_header_SHA256=H(chunk(HEADER_START,HEADER_STOP-HEADER_START)),source_lookup_tail_SHA256=H(chunk(HELPER,HELPER_STOP-HELPER)),
            old37_display_names_preserved=True,new_RAM=0,R5_saved_and_restored=True,bank99_post_B76E_untouched=True))
