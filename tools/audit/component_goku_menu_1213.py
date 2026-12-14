"""Register Goku as Music Test row45 over the installed Quick Man nightly."""
from functools import lru_cache
from pathlib import Path
import component_sound_test_append_1213 as Append

ROOT,H,off,read_header,TABLES=Append.ROOT,Append.H,Append.off,Append.read_header,Append.TABLES
BANK,HEADER_START,HEADER_STOP=Append.BANK,Append.HEADER_START,Append.HEADER_STOP
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='d908c53272151bbb1030ef389f5f5c42965c063f09f55b37094bac383934f761'
OLD_COUNT,COUNT,GOKU_ROW,GOKU_ID,FM_ALTS,PIT_ROW=44,45,44,24,0x5fe5,13
ROW=dict(name='GOKU',raw_id=GOKU_ID,variant_pointer=FM_ALTS,variant_value=0x80,sfx_row=PIT_ROW)


@lru_cache(None)
def program():
    raw=parent();p=Append.append(raw,OLD_COUNT,[ROW])
    assert p['old']['all_names'][43]==Append.tiles('QUICK MAN')
    assert p['old']['tables']['SoundTestHeroIds'][PIT_ROW]==6
    assert p['old']['all_names'][PIT_ROW]==Append.tiles('PIT')
    p['metadata'].update(Goku_row=GOKU_ROW,Goku_raw_hero_id=GOKU_ID,
        Goku_variant_pointer=FM_ALTS,Goku_variant_value=0x80,SFX_reference_row=PIT_ROW)
    return p


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    for row in program()['records']:
        at=row['offset'];assert raw[at:at+len(row['before'])]==row['before'],row['role']
    return program()['records']


def apply(raw,reverse=False):return Append.apply_records(raw,program()['records'],reverse)
def compose(raw):plan(raw);return apply(raw)
def inverse(image):
    raw=apply(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw
def parent():
    raw=ROM.read_bytes();assert H(raw)==PARENT;return raw
