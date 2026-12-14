"""Six-bit Music Test text, preserving every DK/DK Jr executable byte.

All current glyphs are0..36. Text retains a one-byte decoded length followed
by a little-endian six-bit stream. Music names join the same deduplicated
text pool as hero and SFX names. The row/variant/SFX cue ABI is unchanged.
Only the typed queue readers, retired EffectPointer interior and prior
name renderer change. No ROM or other output is written by this module.
"""
from pathlib import Path
import component_compact_music_menu_1213 as Old

ROOT,H,off,ROM,assemble=Old.ROOT,Old.H,Old.off,Old.ROM,Old.assemble
PARENT='91c643aafd622570c154f84161c8e1263998c59b7ceeed9539dbde2b22f9ecdf'
BANK,START,STOP=99,Old.START,0xaec0
ROW_TABLES,SFX_TABLES=Old.ROW_TABLES,Old.SFX_TABLES

TEXT_SOURCE='''
.segment "TEXT"
PackedLine:
 lda R3
 pha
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
 bne PackedTextPointer
 inc R1
PackedTextPointer:
 lda #0
 sta R3
PackedNext:
 lda R5
 beq PackedPadding
 jsr PackedGlyph
 dec R5
 jmp PackedStore
PackedPadding:
 lda #$24
PackedStore:
 sta VRAM_Buffer1+3,x
 inx
 dec R2
 bne PackedNext
 jmp PackedFinish
.segment "RETIRED_POINTER"
PackedFinish:
 inx
 inx
 inx
 stx VRAM_Buffer1_Offset
 pla
 sta R5
 pla
 sta R3
 lda #0
 sta VRAM_Buffer1,x
 rts
PackedGlyph:
 txa
 pha
 ldx #6
 lda #0
PackedBit:
 pha
 lda R3
 bne PackedHaveByte
 ldy #0
 lda (R0),y
 sta R4
 inc R0
 bne PackedReadReady
 inc R1
PackedReadReady:
 lda #8
 sta R3
PackedHaveByte:
 lsr R4
 pla
 ror a
 dec R3
 dex
 bne PackedBit
 lsr a
 lsr a
 tay
 pla
 tax
 tya
 rts
.segment "MUSIC_LOOKUP"
 ldx SoundTestIndex
 lda MusicLabelLo,x
 sta R0
 lda MusicLabelHi,x
 sta R1
 jmp $a415
'''


def packed(raw):return Old.chunk(raw,0xa3e8,1)==b'\xae'


def encode(text):
    text=bytes(text).rstrip(b'\x24');assert 0<len(text)<=24 and max(text)<=36
    bits=sum(value<<(6*i)for i,value in enumerate(text))
    return bytes([len(text)])+bits.to_bytes((6*len(text)+7)//8,'little')


def label(raw,pointer,width):
    n=Old.chunk(raw,pointer,1)[0];assert 0<n<=width
    data=Old.chunk(raw,pointer+1,(6*n+7)//8);bits=int.from_bytes(data,'little')
    glyphs=bytes((bits>>(6*i))&63 for i in range(n));assert max(glyphs)<=36
    return glyphs.ljust(width,b'\x24')


def read_rows(raw):
    if not packed(raw):return Old.read_rows(raw)
    count=Old.chunk(raw,Old.NAV[1],2)[1];assert 1<=count<=101
    tables={name:Old.chunk(raw,START+count*i,count)for i,name in enumerate(ROW_TABLES)}
    groups=max(tables['SoundTestSfxProfile'])+1;base=START+7*count
    descriptors={name:Old.chunk(raw,base+groups*i,groups)for i,name in enumerate(SFX_TABLES)}
    rows=[]
    for i in range(count):
        profile=tables['SoundTestSfxProfile'][i]
        total,common,cl,ch,sl,sh=(descriptors[name][profile]for name in SFX_TABLES)
        def cues(pointer,n):
            result=[]
            for k in range(n):
                cue=Old.chunk(raw,pointer+4*k,4)
                result.append((cue[0],cue[1],label(raw,int.from_bytes(cue[2:],'little'),24)))
            return tuple(result)
        rows.append(dict(name=label(raw,tables['SoundTestNameLo'][i]|tables['SoundTestNameHi'][i]<<8,22),
            raw_id=tables['SoundTestHeroIds'][i],variant_pointer=tables['SoundTestVariantLo'][i]|tables['SoundTestVariantHi'][i]<<8,
            variant_value=tables['SoundTestVariantValue'][i],common=cues(cl|ch<<8,common),native=cues(sl|sh<<8,total-common)))
    return rows


def music(raw):
    if not packed(raw):
        bits,names=Old._music(raw,True)
        return bits,tuple(names[i:i+24]for i in range(0,336,24))
    count=Old.chunk(raw,Old.NAV[1],2)[1]
    groups=max(Old.chunk(raw,START+6*count,count))+1;bits_at=START+7*count+6*groups
    lo=Old.chunk(raw,bits_at+14,14);hi=Old.chunk(raw,bits_at+28,14)
    return Old.chunk(raw,bits_at,14),tuple(label(raw,a|b<<8,24)for a,b in zip(lo,hi))


def make(raw,rows=None):
    raw=bytes(raw);rows=tuple(read_rows(raw)if rows is None else rows);count=len(rows)
    assert 1<=count<=101
    bits,music_names=music(raw);profiles=[];groups=[];cue_groups=[];texts=[]
    for row in rows:
        assert len(row['name'])==22 and 0<=row['raw_id']<=255
        assert 0<=row['variant_pointer']<=65535 and 0<=row['variant_value']<=255
        pair=tuple(row['common']),tuple(row['native'])
        if pair not in profiles:profiles.append(pair)
        groups.append(profiles.index(pair))
        for cue_list in pair:
            if cue_list and cue_list not in cue_groups:cue_groups.append(cue_list)
    for text in [row['name']for row in rows]+[cue[2]for group in cue_groups for cue in group]+list(music_names):
        text=text.rstrip(b'\x24');assert 0<len(text)<=24 and max(text)<=36
        if text not in texts:texts.append(text)
    bases={name:START+count*i for i,name in enumerate(ROW_TABLES)}
    for i,name in enumerate(SFX_TABLES):bases[name]=START+7*count+len(profiles)*i
    bases['SoundTestMusicBits']=START+7*count+6*len(profiles)
    bases['MusicLabelLo']=bases['SoundTestMusicBits']+14;bases['MusicLabelHi']=bases['MusicLabelLo']+14
    cursor=bases['MusicLabelHi']+14;cue_pointers={}
    for group in cue_groups:cue_pointers[group]=cursor;cursor+=4*len(group)
    text_pointers={};encoded=bytearray()
    for text in texts:text_pointers[text]=cursor+len(encoded);encoded.extend(encode(text))
    cursor+=len(encoded);assert cursor<=STOP,('Packed Music Test budget',count,cursor,STOP)
    ptr=lambda text:text_pointers[text.rstrip(b'\x24')]
    descriptors=[]
    for common,native in profiles:
        cp,sp=cue_pointers.get(common,0),cue_pointers.get(native,0)
        descriptors.append((len(common)+len(native),len(common),cp&255,cp>>8,sp&255,sp>>8))
    columns={
        'SoundTestHeroIds':bytes(r['raw_id']for r in rows),
        'SoundTestVariantLo':bytes(r['variant_pointer']&255 for r in rows),
        'SoundTestVariantHi':bytes(r['variant_pointer']>>8 for r in rows),
        'SoundTestVariantValue':bytes(r['variant_value']for r in rows),
        'SoundTestNameLo':bytes(ptr(r['name'])&255 for r in rows),
        'SoundTestNameHi':bytes(ptr(r['name'])>>8 for r in rows),
        'SoundTestSfxProfile':bytes(groups)}
    blob=bytearray().join(columns[name]for name in ROW_TABLES)
    for i,name in enumerate(SFX_TABLES):blob.extend(bytes(d[i]for d in descriptors))
    blob.extend(bits);blob.extend(bytes(ptr(t)&255 for t in music_names));blob.extend(bytes(ptr(t)>>8 for t in music_names))
    for group in cue_groups:
        for kind,value,text in group:blob.extend(bytes((kind,value))+ptr(text).to_bytes(2,'little'))
    blob.extend(encoded);assert len(blob)==cursor-START
    constants=Old.RAM|bases|dict(R3=6,R4=7,R5=8,VRAM_Buffer1=0x4af,VRAM_Buffer1_Offset=0x4ae)
    declarations='\n'.join('%s=$%04x'%item for item in constants.items())+'\n'
    source=Old.SOURCE[:Old.SOURCE.index('CompactTrackLine:')]+'''CompactTrackLine:
 jmp $b690
'''
    reader=assemble(declarations+source,{'READERS':(0xb500,117)})
    text=assemble(declarations+TEXT_SOURCE,{'TEXT':(0xb690,70),'RETIRED_POINTER':(0xa49a,64),'MUSIC_LOOKUP':(0xa3e8,31)})
    records=[]
    def add(pc,data,role):
        data=bytes(data);records.append(dict(bank=BANK,PC=pc,offset=off(BANK,pc),before=Old.chunk(raw,pc,len(data)),after=data,role=role))
    add(START,bytes(blob).ljust(STOP-START,b'\0'),'6-bit typed rows/cues/shared hero/SFX/music text; owned tail cleared')
    add(0xb500,reader['images']['READERS'].ljust(117,b'\xea'),'Retained compact readers with universal packed music/SFX line')
    for name,(pc,cap)in dict(TEXT=(0xb690,70),RETIRED_POINTER=(0xa49a,64),MUSIC_LOOKUP=(0xa3e8,31)).items():
        add(pc,text['images'][name].ljust(cap,b'\xea'),'Source-funded six-bit text '+name)
    lookup=__import__('json').loads((ROOT/'docs/qa/ff-music-host-source-1211.json').read_bytes())['music_test']['lookup_readers']
    for row in lookup:
        if row['table']in SFX_TABLES:continue
        pc=row['PC'];assert Old.chunk(raw,pc,1)==b'\xbd'
        add(pc,b'\xbd'+bases[row['table']].to_bytes(2,'little'),'Typed row reader '+row['table'])
    for pc,value in zip(Old.NAV,(count-1,count)):add(pc,Old.chunk(raw,pc,1)+bytes([value]),'Typed navigation bound')
    for pc,name,op in ((0xa29a,'CompactCount',0x4c),(0xa497,'CompactEffectPointer',0x4c),(0xa40a,'CompactEffectLabel',0x4c),(0xa421,'CompactTrackLine',0x20)):
        add(pc,bytes([op])+reader['symbols'][name].to_bytes(2,'little'),'Retained public compact '+name)
    records.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(records,records[1:]))
    return dict(records=tuple(records),rows=rows,music_bits=bits,music_names=music_names,
        metadata=dict(rows=count,data_bytes=len(blob),data_end=cursor,data_stop=STOP,free_bytes=STOP-cursor,
            unique_texts=len(texts),packed_text_bytes=len(encoded),SFX_profiles=len(profiles),
            cue_records=sum(map(len,cue_groups)),reader_bytes=len(reader['images']['READERS']),
            text_code_bytes={name:len(data)for name,data in text['images'].items()},new_RAM=0,
            unchanged_binaries=[[0xaec0,0xb500],[0xb575,0xb690],[0xb6d6,0xb76e]],
            max_rows=101,new_row_SFX_profiles_are_not_free=True))


def apply(raw,records,reverse=False):return Old.apply_rows(raw,records,reverse)
