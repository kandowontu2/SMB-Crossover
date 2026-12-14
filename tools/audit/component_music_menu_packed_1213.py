"""Four-column Music Test rows; the Ice AD80..<AEC0 image stays literal.

Variant addresses and byte values use independent typed dictionaries. Each
row stores a5-bit address ID and3-bit value ID. Name-high and SFX-profile
share one byte. Three-byte cues store low4-bit kind plus label-high nibble,
value and label-low. The two actual cue callers decode that private format.
Text stores decoded length in its first byte's high5bits and the first three
six-bit glyph bits in its low3bits. No files or ROMs are written here.
"""
import json
import component_music_menu_text_1213 as Prior

ROOT,H,off,ROM,assemble=Prior.ROOT,Prior.H,Prior.off,Prior.ROM,Prior.assemble
Old=Prior.Old
START,STOP,VALUE_HELPER=0xa5e0,0xad74,0xad74
ROWS=('SoundTestHeroIds','VariantPacked','SoundTestNameLo','NameProfile')
SFX_TABLES=Old.SFX_TABLES


def is_packed(raw):return Old.chunk(raw,0xa1f8,1)==b'\x20'


def word(raw,pc):return int.from_bytes(Old.chunk(raw,pc,2),'little')


def layout(raw):
    count=Old.chunk(raw,Old.NAV[1],2)[1]
    if not is_packed(raw):return None
    lo,hi,values,descriptors=word(raw,0xa203),word(raw,0xa401),word(raw,0xad7d),word(raw,0xb511)
    assert lo==START+4*count and 1<=hi-lo<=32 and 1<=descriptors-values<=16
    return count,lo,hi,values,descriptors


def encode(text):
    text=bytes(text).rstrip(b'\x24');assert 0<len(text)<=24 and max(text)<=36
    bits=sum(v<<(6*i)for i,v in enumerate(text))
    return bytes([(len(text)<<3)|(bits&7)])+(bits>>3).to_bytes((6*len(text)-3+7)//8,'little')


def label(raw,pc,width):
    first=Old.chunk(raw,pc,1)[0];n=first>>3;assert 0<n<=width
    bits=(first&7)|(int.from_bytes(Old.chunk(raw,pc+1,(6*n-3+7)//8),'little')<<3)
    data=bytes((bits>>(6*i))&63 for i in range(n));assert max(data)<=36
    return data.ljust(width,b'\x24')


def read_rows(raw):
    if not is_packed(raw):return Prior.read_rows(raw)
    count,lo,hi,values,desc=layout(raw)
    tables={name:Old.chunk(raw,START+count*i,count)for i,name in enumerate(ROWS)}
    groups=max(x&15 for x in tables['NameProfile'])+1
    descriptor={name:Old.chunk(raw,desc+groups*i,groups)for i,name in enumerate(SFX_TABLES)}
    out=[]
    for i in range(count):
        variant=tables['VariantPacked'][i];aid,vid=variant&31,variant>>(4 if Old.chunk(raw,VALUE_HELPER+6,1)==b'\xea' else 5);profile=tables['NameProfile'][i]&15
        total,common,cl,ch,sl,sh=(descriptor[name][profile]for name in SFX_TABLES)
        def cues(pc,n):
            result=[]
            for k in range(n):
                kind,value,low=Old.chunk(raw,pc+3*k,3)
                result.append((kind&15,value,label(raw,low|((0xa0|(kind>>4))<<8),24)))
            return tuple(result)
        name=tables['SoundTestNameLo'][i]|((0xa0|(tables['NameProfile'][i]>>4))<<8)
        out.append(dict(name=label(raw,name,22),raw_id=tables['SoundTestHeroIds'][i],
            variant_pointer=Old.chunk(raw,lo+aid,1)[0]|Old.chunk(raw,hi+aid,1)[0]<<8,
            variant_value=Old.chunk(raw,values+vid,1)[0],common=cues(cl|ch<<8,common),native=cues(sl|sh<<8,total-common)))
    return out


def music(raw):
    if not is_packed(raw):return Prior.music(raw)
    count,_,_,_,desc=layout(raw);profiles=Old.chunk(raw,START+3*count,count)
    groups=max(x&15 for x in profiles)+1;base=desc+6*groups
    lows,highs=Old.chunk(raw,base+14,14),Old.chunk(raw,base+28,14)
    return Old.chunk(raw,base,14),tuple(label(raw,lo|hi<<8,24)for lo,hi in zip(lows,highs))


SOURCE=Old.SOURCE[:Old.SOURCE.index('CompactTrackLine:')]
SOURCE=SOURCE.replace('lda SoundTestSfxProfile,x\n tax','lda NameProfile,x\n and #15\n tax')
SOURCE=SOURCE.replace('adc #4','adc #3')
SOURCE=SOURCE.replace(''' iny
 lda (R0),y
 sta R1''',''' ldy #0
 lda (R0),y
 lsr a
 lsr a
 lsr a
 lsr a
 ora #$a0
 sta R1''')
TEXT=Prior.TEXT_SOURCE[:Prior.TEXT_SOURCE.index('.segment "MUSIC_LOOKUP"')]
TEXT=TEXT.replace(' lda (R0),y\n sta R5\n inc R0',' lda (R0),y\n sta R4\n lsr a\n lsr a\n lsr a\n sta R5\n inc R0')
TEXT=TEXT.replace(' lda #0\n sta R3',' lda #3\n sta R3').replace(' jmp PackedStore',' bcc PackedStore')
ACCESS='''
.segment "MUSIC_LOOKUP"
MusicLookup:
 ldx SoundTestIndex
 lda MusicLabelLo,x
 sta R0
 lda MusicLabelHi,x
 sta R1
 jmp $a415
VariantHigh:
 lda VariantPacked,x
 sta R2
 and #31
 tax
 lda VariantHi,x
 rts
CompactTrackLine:
 jmp $b690
.segment "OLD_COUNT"
NameHigh:
 lda NameProfile,x
 lsr a
 lsr a
 lsr a
 lsr a
 ora #$a0
 rts
.segment "KIND"
CueKind:
 and #15
 sta SoundTestCueKind
 rts
.segment "VALUE"
VariantValue:
 lda R2
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 tax
 lda VariantValues,x
 rts
'''


def variant_partition(addresses,rows):
    """Choose the 16 low pointers and up to 16 high pointers together."""
    from functools import lru_cache
    values={p:set() for p in addresses}
    for r in rows:values[r['variant_pointer']].add(r['variant_value'])
    def fits(upper):
        return len(set(addresses)-upper)==16 and all(
            len(set().union(*(vs for p,vs in values.items() if (p in upper)==high)))<=8
            for high in (False,True))
    legacy={0x730a,0x73dd,0x73df}
    if fits(legacy):return legacy
    if 16<len(addresses)<=32:
        # Place the widest selectors first. Memoize equivalent assignments
        # so duplicate value sets need not enumerate every pointer subset.
        order=sorted(addresses,key=lambda p:-len(values[p]))
        masks=[sum(1<<v for v in values[p]) for p in order]
        @lru_cache(None)
        def place(i,low,a,b):
            if low>16 or len(order)-i+low<16 or max(a.bit_count(),b.bit_count())>8:
                return None
            if i==len(order):return ()
            high=place(i+1,low,a,b|masks[i])
            if high is not None:return (order[i],)+high
            return place(i+1,low+1,a|masks[i],b)
        result=place(0,0,0,0)
        if result is not None:return set(result)
    raise ValueError('No two eight-value dictionaries fit these variant pointers')

def make(raw,rows=None):
    raw=bytes(raw);rows=tuple(read_rows(raw)if rows is None else rows);n=len(rows)
    assert 1<=n<=101
    bits,names=music(raw);profiles=[];ids=[];cue_groups=[];addresses=[];values=[];texts=[]
    for row in rows:
        assert len(row['name'])==22 and 0<=row['raw_id']<=255 and 0<=row['variant_value']<=255
        assert 0<=row['variant_pointer']<=65535
        if row['variant_pointer']not in addresses:addresses.append(row['variant_pointer'])
        if row['variant_value']not in values:values.append(row['variant_value'])
        pair=tuple(row['common']),tuple(row['native'])
        if pair not in profiles:profiles.append(pair)
        ids.append(profiles.index(pair))
        for group in pair:
            if group and group not in cue_groups:cue_groups.append(group)
    # In expanded menus bit 4 selects both the pointer group and the
    # parity of the value index. Each group still has eight choices.
    expanded=len(values)>8
    access=ACCESS
    if expanded:
        upper=variant_partition(addresses,rows)
        addresses.sort(key=lambda p:p in upper)
        assert len(set(addresses)-upper)==16
        values=[]
        for parity in (0,1):
            choices=list(dict.fromkeys(r['variant_value'] for r in rows
                if (r['variant_pointer'] in upper)==bool(parity)))
            assert len(choices)<=8
            if not parity:values=[0]*16
            values[parity::2]=choices+[0]*(8-len(choices))
        access=ACCESS.replace(' lsr a\n tax\n lda VariantValues',' nop\n tax\n lda VariantValues')
        assert access!=ACCESS
    assert len(addresses)<=32 and len(profiles)<=16
    def packed_variant(r):
        i=addresses.index(r['variant_pointer'])
        pool=values[i>>4::2] if expanded else values
        return i|(pool.index(r['variant_value'])<<5)
    for text in [r['name']for r in rows]+[cue[2]for group in cue_groups for cue in group]+list(names):
        text=text.rstrip(b'\x24')
        if text not in texts:texts.append(text)
    bases={name:START+n*i for i,name in enumerate(ROWS)}
    bases['VariantLo']=START+4*n;bases['VariantHi']=bases['VariantLo']+len(addresses)
    bases['VariantValues']=bases['VariantHi']+len(addresses);desc=bases['VariantValues']+len(values)
    for i,name in enumerate(SFX_TABLES):bases[name]=desc+len(profiles)*i
    bases['SoundTestMusicBits']=desc+6*len(profiles)
    bases['MusicLabelLo']=bases['SoundTestMusicBits']+14;bases['MusicLabelHi']=bases['MusicLabelLo']+14
    cursor=bases['MusicLabelHi']+14;cue_pointers={}
    for group in cue_groups:cue_pointers[group]=cursor;cursor+=3*len(group)
    encoded=bytearray();pointers={}
    for text in texts:pointers[text]=cursor+len(encoded);encoded.extend(encode(text))
    cursor+=len(encoded);assert cursor<=STOP,('Packed menu permanent Ice boundary',n,cursor,STOP)
    ptr=lambda text:pointers[text.rstrip(b'\x24')]
    assert all(0xa000<=pc<0xb000 for pc in pointers.values())
    columns=dict(SoundTestHeroIds=bytes(r['raw_id']for r in rows),
        VariantPacked=bytes(map(packed_variant,rows)),
        SoundTestNameLo=bytes(ptr(r['name'])&255 for r in rows),
        NameProfile=bytes(ids[i]|((ptr(r['name'])>>8)&15)<<4 for i,r in enumerate(rows)))
    blob=bytearray().join(columns[name]for name in ROWS)
    blob.extend(bytes(a&255 for a in addresses));blob.extend(bytes(a>>8 for a in addresses));blob.extend(values)
    for i in range(6):
        for common,native in profiles:
            cp,sp=cue_pointers.get(common,0),cue_pointers.get(native,0)
            blob.append((len(common)+len(native),len(common),cp&255,cp>>8,sp&255,sp>>8)[i])
    blob.extend(bits);blob.extend(bytes(ptr(t)&255 for t in names));blob.extend(bytes(ptr(t)>>8 for t in names))
    for group in cue_groups:
        for kind,value,text in group:
            assert 0<=kind<=15 and 0<=value<=255
            pc=ptr(text);blob.extend(bytes((kind|((pc>>8)&15)<<4,value,pc&255)))
    blob.extend(encoded);assert len(blob)==cursor-START
    constants=Old.RAM|bases|dict(R3=6,R4=7,R5=8,SoundTestCueKind=0x73ce,VRAM_Buffer1=0x4af,VRAM_Buffer1_Offset=0x4ae)
    declaration='\n'.join('%s=$%04x'%item for item in constants.items())+'\n'
    slots=dict(READERS=(0xb500,117),TEXT=(0xb690,70),RETIRED_POINTER=(0xa49a,64),
        MUSIC_LOOKUP=(0xa3e8,31),OLD_COUNT=(0xa29d,12),KIND=(0xa40d,8),VALUE=(VALUE_HELPER,12))
    a=assemble(declaration+SOURCE+TEXT+access,slots);records=[]
    def add(pc,data,role):
        data=bytes(data);records.append(dict(bank=99,PC=pc,offset=off(99,pc),before=Old.chunk(raw,pc,len(data)),after=data,role=role))
    add(START,bytes(blob).ljust(STOP-START,b'\0'),'Four row columns, typed dictionaries, 3B cues and packed text')
    for name,(pc,cap)in slots.items():add(pc,a['images'][name].ljust(cap,b'\xea'),'Source-owned packed reader '+name)
    lookup=json.loads((ROOT/'docs/qa/ff-music-host-source-1211.json').read_bytes())['music_test']['lookup_readers']
    redirects={'SoundTestVariantHi':('VariantHigh',0x20),'SoundTestVariantLo':('VariantLo',0xbd),
        'SoundTestVariantValue':('VariantValue',0x20),'SoundTestNameHi':('NameHigh',0x20)}
    for row in lookup:
        name,pc=row['table'],row['PC']
        if name in SFX_TABLES:continue
        if name in redirects:
            target,opcode=redirects[name];address=a['symbols'].get(target,bases.get(target))
        else:address,opcode=bases[name],0xbd
        add(pc,bytes([opcode])+address.to_bytes(2,'little'),'Typed packed field '+name)
    for pc,value in zip(Old.NAV,(n-1,n)):add(pc,Old.chunk(raw,pc,1)+bytes([value]),'Typed navigation')
    for pc,name,opcode in((0xa29a,'CompactCount',0x4c),(0xa497,'CompactEffectPointer',0x4c),(0xa40a,'CompactEffectLabel',0x4c),(0xa421,'CompactTrackLine',0x20)):
        add(pc,bytes([opcode])+a['symbols'][name].to_bytes(2,'little'),'Retained public '+name)
    # The sole Input consumer stores decoded kind. Queue's separate packed
    # label reader is source-owned above; no other raw cue-pointer API is added.
    needle=bytes.fromhex('200da4'if is_packed(raw)else'8dce73');body=Old.chunk(raw,0xa23c,0xa272-0xa23c)
    places=[0xa23c+i for i in range(len(body)-2)if body[i:i+3]==needle];assert len(places)==1
    add(places[0],b'\x20'+a['symbols']['CueKind'].to_bytes(2,'little'),'Actual Input packed-kind consumer')
    records.sort(key=lambda r:r['offset']);assert all(x['offset']+len(x['after'])<=y['offset']for x,y in zip(records,records[1:]))
    return dict(records=tuple(records),rows=rows,music_bits=bits,music_names=names,
        metadata=dict(rows=n,data_bytes=len(blob),data_end=cursor,data_stop=STOP,free_bytes=STOP-cursor,
            variant_addresses=len(addresses),variant_values=values,SFX_profiles=len(profiles),
            cue_records=sum(map(len,cue_groups)),unique_texts=len(texts),text_bytes=len(encoded),
            code_bytes={k:len(v)for k,v in a['images'].items()},new_RAM=0,
            permanent_Ice=[0xad80,0xaec0],permanent_Ice_bytes=320,variant_value_helper=[0xad74,0xad80],
            bounds=dict(rows=101,variant_addresses=32,distinct_variant_values=16 if expanded else 8,SFX_profiles=16)))


def apply(raw,records,reverse=False):return Old.apply_rows(raw,records,reverse)
