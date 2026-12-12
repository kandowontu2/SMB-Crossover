"""Append Sunny as row 43 in the current MMC5 Music Test/SFX browser.

Source-only bank99 component. It preserves the installed 42 rows and their
tables, re-packs only the owned A5E0..A9FA header block, redirects its typed UI
readers, and raises the two hero-navigation bounds. No ROM is written here.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import compose_pit_ingress_menu_1212 as Pit

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
off=Pit.off
BANK=99
CURRENT_SHA='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
CURRENT_ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
COUNT=43
SUNNY_ROW=42
SUNNY_ID=23
SMB3_MARIO_ROW=27
HEADER_START=Pit.Prior.HEADER_START
HEADER_STOP=Pit.Prior.HEADER_STOP
TABLES=Pit.Prior.TABLES


@lru_cache(None)
def program():
    old=Pit.program()
    assert old['metadata']['count']==42 and old['metadata']['GB_PIT_row']==41
    names=list(old['all_names'])+[Pit.Prior.tiles('SUNNY'.ljust(22))]
    packed=[bytes([len(name.rstrip(b'\x24'))])+name.rstrip(b'\x24') for name in names]
    bases={name:HEADER_START+COUNT*i for i,name in enumerate(TABLES)}
    bases['SoundTestMusicBits']=HEADER_START+COUNT*len(TABLES)
    cursor=bases['SoundTestMusicBits']+14
    pointers=[]
    for name in packed:
        pointers.append(cursor);cursor+=len(name)
    assert cursor<=HEADER_STOP,('owned bank99 header/name space',cursor,HEADER_STOP)

    values={}
    blob=bytearray()
    for name in TABLES:
        prior=old['tables'][name]
        assert len(prior)==42,(name,len(prior))
        value=bytearray(prior)
        if name=='SoundTestHeroIds':value.append(SUNNY_ID)
        elif name in ('SoundTestVariantLo','SoundTestVariantHi','SoundTestVariantValue'):value.append(0)
        elif name=='SoundTestNameLo':value=bytearray(pointer&255 for pointer in pointers)
        elif name=='SoundTestNameHi':value=bytearray(pointer>>8 for pointer in pointers)
        else:value.append(prior[SMB3_MARIO_ROW])
        assert len(value)==COUNT,(name,len(value))
        values[name]=bytes(value);blob.extend(value)
    music=old['music_bits']
    assert len(music)==14
    blob.extend(music);blob.extend(b''.join(packed))
    assert len(blob)==cursor-HEADER_START

    current=CURRENT_ROM.read_bytes()
    assert H(current)==CURRENT_SHA
    old_rows=Pit.program()['records']
    for row in old_rows:
        at=row['offset']
        assert current[at:at+len(row['after'])]==row['after'],row['role']
    old_blob=next(row['after'] for row in old_rows if row['PC']==HEADER_START)
    rows=[]
    def add(pc,before,after,role):
        before,after=bytes(before),bytes(after)
        assert len(before)==len(after)
        if before!=after:
            rows.append(dict(bank=BANK,PC=pc,offset=off(BANK,pc),before=before,after=after,role=role))
    add(HEADER_START,old_blob+current[off(BANK,HEADER_START+len(old_blob)):off(BANK,cursor)],blob,
        'packed43-row tables/names; Sunny ID23 and SMB3 Mario row27 SFX classification')

    for reader in Pit.Prior.program()['metadata']['lookup_readers']:
        pc,name=reader['PC'],reader['table']
        previous=current[off(BANK,pc):off(BANK,pc)+3]
        assert previous[0]==0xbd and int.from_bytes(previous[1:],'little')==old['bases'][name]
        add(pc,previous,b'\xbd'+bases[name].to_bytes(2,'little'),'typed 43-row UI lookup '+name)
    for pc in Pit.Prior.program()['metadata']['navigation_bound_sites']:
        previous=current[off(BANK,pc):off(BANK,pc)+2]
        assert previous in (bytes((0xa2,41)),bytes((0xe0,42)))
        after=bytes((previous[0],42 if previous[0]==0xa2 else 43))
        add(pc,previous,after,'43-row hero navigation bound')
    rows.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset'] for a,b in zip(rows,rows[1:]))
    assert all(row['bank']==BANK for row in rows)
    return dict(records=tuple(rows),bases=bases,tables=values,names=names,music_bits=music,
        metadata=dict(count=COUNT,Sunny_row=SUNNY_ROW,Sunny_raw_hero_id=SUNNY_ID,
            Sunny_variant_pointer=0,Sunny_variant_value=0,SFX_reference_row=SMB3_MARIO_ROW,
            SFX_reference_hero_id=17,common_and_character_SFX_tables_copied=True,
            music_bits_unchanged=True,old42_rows_tables_and_display_names_preserved=True,
            typed_lookup_readers=len(Pit.Prior.program()['metadata']['lookup_readers']),
            navigation_bound_sites=len(Pit.Prior.program()['metadata']['navigation_bound_sites']),
            owned_header_bytes=len(blob),header_stop=HEADER_STOP,new_RAM=0,
            A102_Sunny_kind0_hook_out_of_scope=True,source_only=True,ROM_output=False,Mesen=False))


def plan(raw):
    raw=bytes(raw);assert H(raw)==CURRENT_SHA
    rows=program()['records']
    for row in rows:
        at=row['offset'];assert raw[at:at+len(row['before'])]==row['before'],row['role']
    return rows


def compose(raw):
    out=bytearray(raw)
    for row in plan(raw):
        at=row['offset'];out[at:at+len(row['after'])]=row['after']
    return bytes(out)


def inverse(image):
    out=bytearray(image)
    for row in reversed(program()['records']):
        at=row['offset'];assert out[at:at+len(row['after'])]==row['after'],row['role']
        out[at:at+len(row['before'])]=row['before']
    raw=bytes(out);assert H(raw)==CURRENT_SHA and compose(raw)==image
    return raw


def parent():
    raw=CURRENT_ROM.read_bytes();assert H(raw)==CURRENT_SHA
    return raw
