"""Incrementally append typed rows inside the owned bank99 Music Test header.

Inputs are an exact parent image, its current row count, and row descriptions.
This does not read a historical ROM, allocate RAM, assemble code or write files.
Each append costs twelve table bytes plus one length byte and the name length.
"""
import json
import component_quick_menu_1213 as Format

ROOT,H,off=Format.ROOT,Format.H,Format.off
BANK,HEADER_START,HEADER_STOP,TABLES=Format.BANK,Format.HEADER_START,Format.HEADER_STOP,Format.TABLES
read_header=Format.read_header


def tiles(text):
    assert 1<=len(text)<=22 and text==text.strip()
    assert all(c==' ' or 'A'<=c<='Z' or '0'<=c<='9' for c in text)
    return bytes(0x24 if c==' ' else ord(c)-65+10 if c>='A' else int(c) for c in text).ljust(22,b'\x24')


def append(raw,old_count,new_rows):
    """Return an exact replacement journal and typed tables for one or more rows.

    Each row provides name, raw_id, variant_pointer, variant_value, sfx_row.
    The caller binds the parent hash. apply_records supports disjoint overlays.
    """
    raw=bytes(raw);new_rows=tuple(new_rows);count=old_count+len(new_rows)
    assert new_rows and 1<=old_count<count<=128
    old=read_header(raw,old_count);names=list(old['all_names'])
    for row in new_rows:
        assert 0<=row['raw_id']<=255 and 0<=row['variant_value']<=255
        assert 0<=row['variant_pointer']<=65535 and 0<=row['sfx_row']<old_count
        assert row['variant_pointer']>>8 or row['variant_pointer']==0
        names.append(tiles(row['name']))
    packed=[bytes([len(name.rstrip(b'\x24'))])+name.rstrip(b'\x24') for name in names]
    bases={name:HEADER_START+count*i for i,name in enumerate(TABLES)}
    bases['SoundTestMusicBits']=HEADER_START+count*len(TABLES)
    cursor=bases['SoundTestMusicBits']+14;pointers=[]
    for name in packed:pointers.append(cursor);cursor+=len(name)
    assert cursor<=HEADER_STOP,('Owned bank99 header budget exceeded',cursor,HEADER_STOP)
    values={};blob=bytearray()
    for name in TABLES:
        value=bytearray(old['tables'][name])
        for row in new_rows:
            if name=='SoundTestHeroIds':value.append(row['raw_id'])
            elif name=='SoundTestVariantLo':value.append(row['variant_pointer']&255)
            elif name=='SoundTestVariantHi':value.append(row['variant_pointer']>>8)
            elif name=='SoundTestVariantValue':value.append(row['variant_value'])
            else:value.append(old['tables'][name][row['sfx_row']])
        if name=='SoundTestNameLo':value=bytearray(pc&255 for pc in pointers)
        elif name=='SoundTestNameHi':value=bytearray(pc>>8 for pc in pointers)
        assert len(value)==count
        values[name]=bytes(value);blob.extend(value)
    blob.extend(old['music_bits']);blob.extend(b''.join(packed))
    assert len(blob)==cursor-HEADER_START
    records=[]
    def add(pc,after,role):
        after=bytes(after);at=off(BANK,pc);before=raw[at:at+len(after)]
        assert len(before)==len(after)
        if before!=after:records.append(dict(bank=BANK,PC=pc,offset=at,before=before,after=after,role=role))
    add(HEADER_START,blob,f'packed{count}-row Music Test tables and names')
    source=json.loads((ROOT/'docs/qa/ff-music-host-source-1211.json').read_text())['music_test']
    readers=source['lookup_readers'];navigation=source['navigation_bound_sites']
    assert len(readers)==14 and len(navigation)==2
    for reader in readers:
        pc,name=reader['PC'],reader['table'];at=off(BANK,pc)
        assert raw[at:at+3]==b'\xbd'+old['bases'][name].to_bytes(2,'little'),reader
        add(pc,b'\xbd'+bases[name].to_bytes(2,'little'),f'typed {count}-row UI lookup '+name)
    for pc in navigation:
        at=off(BANK,pc);previous=raw[at:at+2]
        assert previous in (bytes((0xa2,old_count-1)),bytes((0xe0,old_count)))
        add(pc,bytes((previous[0],count-1 if previous[0]==0xa2 else count)),f'{count}-row hero navigation bound')
    records.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset'] for a,b in zip(records,records[1:]))
    remaining=HEADER_STOP-cursor
    return dict(records=tuple(records),bases=bases,tables=values,names=names,all_names=names,
        music_bits=old['music_bits'],old=old,lookup_readers=readers,navigation_bound_sites=navigation,
        metadata=dict(count=count,old_count=old_count,new_rows=list(new_rows),
            owned_header_bytes=len(blob),header_stop=HEADER_STOP,header_free_bytes=remaining,
            additional_rows_22_char_names=remaining//35,additional_rows_1_char_names=remaining//14,
            old_rows_names_and_music_bits_preserved=True,new_RAM=0,bank99_only=True,
            source_only=True,ROM_output=False,Mesen=False))


def apply_records(raw,records,reverse=False):
    out=bytearray(raw)
    for row in records:
        before,after=(row['after'],row['before']) if reverse else (row['before'],row['after'])
        at=row['offset'];assert out[at:at+len(before)]==before,row['role']
        assert len(before)==len(after)
        out[at:at+len(after)]=after
    return bytes(out)
