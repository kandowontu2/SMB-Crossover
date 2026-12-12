"""Reversible bank99-only PIT0 / GB PIT1 Audio Test registration.

Append row41 to the existing41 rows, using the same owned lookup/name block.
The native menu already saves/restores each registered variant. This module
changes no player, ingress, A102, C46, E43, sound wrapper or SFX cue payload.
"""
from functools import lru_cache

import compose_pit_ingress_1212 as Gate
import ff_music_test_registration_1211 as Prior

ROOT,H,off,PARENT=Gate.ROOT,Gate.H,Gate.off,Gate.PARENT
BANK,COUNT,PIT_ROW,GB_ROW,VARIANT=99,42,13,41,0x5fe0


@lru_cache(None)
def program():
    old=Prior.program();assert old['metadata']['hero_count']==41
    original=Prior.Joint.Old.T.W.Symbols.bundle()['raw']
    names=list(old['all_names'])+[Prior.tiles('GB PIT'.ljust(22))]
    packed=[bytes([len(n.rstrip(b'\x24'))])+n.rstrip(b'\x24')for n in names]
    tables={name:bytes(next(r['after']for r in old['records']if r['PC']==Prior.HEADER_START)[old['bases'][name]-Prior.HEADER_START:old['bases'][name]-Prior.HEADER_START+41])for name in Prior.TABLES}
    bases={name:Prior.HEADER_START+COUNT*i for i,name in enumerate(Prior.TABLES)}
    bases['SoundTestMusicBits']=Prior.HEADER_START+COUNT*len(Prior.TABLES)
    cursor=bases['SoundTestMusicBits']+14;pointers=[]
    for text in packed:pointers.append(cursor);cursor+=len(text)
    assert cursor<=Prior.HEADER_STOP
    values={};blob=bytearray()
    for name in Prior.TABLES:
        value=bytearray(tables[name]+tables[name][PIT_ROW:PIT_ROW+1])
        if name=='SoundTestVariantLo':value[PIT_ROW]=value[GB_ROW]=VARIANT&255
        elif name=='SoundTestVariantHi':value[PIT_ROW]=value[GB_ROW]=VARIANT>>8
        elif name=='SoundTestVariantValue':value[PIT_ROW]=0;value[GB_ROW]=1
        elif name=='SoundTestNameLo':value=bytearray(p&255 for p in pointers)
        elif name=='SoundTestNameHi':value=bytearray(p>>8 for p in pointers)
        assert len(value)==COUNT;values[name]=bytes(value);blob.extend(value)
    oldblob=next(r['after']for r in old['records']if r['PC']==Prior.HEADER_START)
    music=oldblob[old['bases']['SoundTestMusicBits']-Prior.HEADER_START:old['bases']['SoundTestMusicBits']-Prior.HEADER_START+14]
    blob.extend(music);blob.extend(b''.join(packed));assert len(blob)==cursor-Prior.HEADER_START
    rows=[]
    def add(pc,before,after,role):
        before,after=bytes(before),bytes(after);assert len(before)==len(after)
        if before!=after:rows.append(dict(bank=BANK,PC=pc,offset=off(BANK,pc),before=before,after=after,role=role))
    extension=original[off(BANK,Prior.HEADER_START+len(oldblob)):off(BANK,cursor)]
    assert len(oldblob+extension)==len(blob)
    add(Prior.HEADER_START,oldblob+extension,blob,'packed42-row tables and names, explicit PIT0 andGB PIT1')
    for reader in old['metadata']['lookup_readers']:
        pc,name=reader['PC'],reader['table'];previous=next(r['after']for r in old['records']if r['PC']==pc)
        assert previous[0]==0xbd and int.from_bytes(previous[1:],'little')==old['bases'][name]
        add(pc,previous,b'\xbd'+bases[name].to_bytes(2,'little'),'typed UI lookup '+name)
    for pc in old['metadata']['navigation_bound_sites']:
        previous=next(r['after']for r in old['records']if r['PC']==pc)
        assert previous in(bytes((0xa2,40)),bytes((0xe0,41)))
        after=bytes((previous[0],41 if previous[0]==0xa2 else 42))
        add(pc,previous,after,'42-row hero navigation bound')
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    assert all(r['bank']==99 for r in rows)
    return dict(records=tuple(rows),bases=bases,tables=values,all_names=names,music_bits=music,
        metadata=dict(count=COUNT,PIT_row=PIT_ROW,GB_PIT_row=GB_ROW,variant_address=VARIANT,
            packed_bytes=len(blob),old_packed_bytes=len(oldblob),old41_indices_and_display_names_retained=True,
            existing_variant_restore_code_literal=True,existing_name_helper_literal=True,new_RAM=0))


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    rows=program()['records']
    for r in rows:
        at=r['offset'];assert raw[at:at+len(r['before'])]==r['before'],r['role']
    return rows


def apply_rows(image,reverse=False):
    """Compose over root's disjoint host/core journal; check every exact byte."""
    out=bytearray(image)
    for r in program()['records']:
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert out[at:at+len(before)]==before,r['role'];out[at:at+len(after)]=after
    return bytes(out)


def compose(raw):
    plan(raw);return apply_rows(raw)


def inverse(image):
    raw=apply_rows(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw


def parent():return Gate.parent()
