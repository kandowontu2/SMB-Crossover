"""Append Quick Man after Sunny in the installed 43-row Music Test browser.

Like component_sunny_menu_1212, this only repacks the owned bank99 header,
redirects its typed readers and raises the two navigation bounds. The existing
single-byte variant transaction saves/restores FmAlts for Quick Man. Root's
gameplay component must distinguish row43 from Bass/Roll when FmAlts is stale.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='00b68b6c6e0cf9e0796f8af43e3e61fee86077a298c702a6b32dd97f44e092dd'
H=lambda data:sha256(data).hexdigest()
BANK,OLD_COUNT,COUNT,QUICK_ROW,QUICK_ID,FM_ALTS=99,43,44,43,9,0x5fe5
BASS_ROW,ROLL_ROW=17,18
HEADER_START,HEADER_STOP=0xa5e0,0xa9fa
TABLES=('SoundTestHeroIds','SoundTestVariantLo','SoundTestVariantHi','SoundTestVariantValue',
        'SoundTestNameLo','SoundTestNameHi','SoundTestSfxCounts','SoundTestCommonCounts',
        'SoundTestCommonLo','SoundTestCommonHi','SoundTestSfxLo','SoundTestSfxHi')


def off(bank,pc):return 16+bank*8192+(pc&8191)
def tiles(text):return bytes(0x24 if c==' 'else ord(c)-65+10 for c in text)


def read_header(raw,count):
    bases={name:HEADER_START+count*i for i,name in enumerate(TABLES)}
    bases['SoundTestMusicBits']=HEADER_START+count*len(TABLES)
    tables={name:raw[off(BANK,bases[name]):off(BANK,bases[name])+count] for name in TABLES}
    names=[]
    for i in range(count):
        pc=tables['SoundTestNameLo'][i]|tables['SoundTestNameHi'][i]<<8
        length=raw[off(BANK,pc)]
        assert 0<length<=22 and HEADER_START<=pc<pc+1+length<=HEADER_STOP
        names.append(raw[off(BANK,pc+1):off(BANK,pc+1)+length]+b'\x24'*(22-length))
    music=raw[off(BANK,bases['SoundTestMusicBits']):off(BANK,bases['SoundTestMusicBits'])+14]
    return dict(bases=bases,tables=tables,all_names=names,music_bits=music)


@lru_cache(None)
def program():
    raw=ROM.read_bytes();assert H(raw)==PARENT
    old=read_header(raw,OLD_COUNT)
    assert old['all_names'][42]==tiles('SUNNY'.ljust(22))
    assert old['all_names'][BASS_ROW]==tiles('BASS'.ljust(22))
    assert old['all_names'][ROLL_ROW]==tiles('ROLL'.ljust(22))
    names=old['all_names']+[tiles('QUICK MAN'.ljust(22))]
    packed=[bytes([len(name.rstrip(b'\x24'))])+name.rstrip(b'\x24') for name in names]
    bases={name:HEADER_START+COUNT*i for i,name in enumerate(TABLES)}
    bases['SoundTestMusicBits']=HEADER_START+COUNT*len(TABLES)
    cursor=bases['SoundTestMusicBits']+14;pointers=[]
    for name in packed:pointers.append(cursor);cursor+=len(name)
    assert cursor<=HEADER_STOP
    values={};blob=bytearray()
    for name in TABLES:
        prior=old['tables'][name];value=bytearray(prior)
        if name=='SoundTestHeroIds':value.append(QUICK_ID)
        elif name=='SoundTestVariantLo':value.append(FM_ALTS&255)
        elif name=='SoundTestVariantHi':value.append(FM_ALTS>>8)
        elif name=='SoundTestVariantValue':value.append(32)
        elif name=='SoundTestNameLo':value=bytearray(p&255 for p in pointers)
        elif name=='SoundTestNameHi':value=bytearray(p>>8 for p in pointers)
        else:value.append(prior[BASS_ROW])
        assert len(value)==COUNT
        values[name]=bytes(value);blob.extend(value)
    blob.extend(old['music_bits']);blob.extend(b''.join(packed))
    assert len(blob)==cursor-HEADER_START
    rows=[]
    def add(pc,after,role):
        after=bytes(after);at=off(BANK,pc);before=raw[at:at+len(after)]
        if before!=after:rows.append(dict(bank=BANK,PC=pc,offset=at,before=before,after=after,role=role))
    add(HEADER_START,blob,'packed44-row tables/names; Quick Man raw9 FmAlts32')
    # Bound to the original decoded procedure closure, not byte-pattern scans.
    source=json.loads((ROOT/'docs/qa/ff-music-host-source-1211.json').read_text())['music_test']
    readers=source['lookup_readers'];navigation=source['navigation_bound_sites']
    assert len(readers)==14 and len(navigation)==2
    for reader in readers:
        pc,name=reader['PC'],reader['table'];at=off(BANK,pc)
        assert raw[at:at+3]==b'\xbd'+old['bases'][name].to_bytes(2,'little'),reader
        add(pc,b'\xbd'+bases[name].to_bytes(2,'little'),'typed 44-row UI lookup '+name)
    for pc in navigation:
        at=off(BANK,pc);previous=raw[at:at+2]
        assert previous in (bytes((0xa2,42)),bytes((0xe0,43)))
        add(pc,bytes((previous[0],43 if previous[0]==0xa2 else 44)),'44-row hero navigation bound')
    rows.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset'] for a,b in zip(rows,rows[1:]))
    return dict(records=tuple(rows),bases=bases,tables=values,names=names,all_names=names,
        music_bits=old['music_bits'],old=old,lookup_readers=readers,navigation_bound_sites=navigation,
        metadata=dict(count=COUNT,Quick_Man_row=QUICK_ROW,Quick_Man_raw_hero_id=QUICK_ID,
            Quick_Man_variant_pointer=FM_ALTS,Quick_Man_variant_value=32,SFX_reference_row=BASS_ROW,
            old43_rows_preserved=True,owned_header_bytes=len(blob),header_stop=HEADER_STOP,
            new_RAM=0,source_only=True,ROM_output=False,Mesen=False,
            stale_FmAlts_Bass_Roll_dispatch_requires_root_gameplay_component=True))


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    for row in program()['records']:
        at=row['offset'];assert raw[at:at+len(row['before'])]==row['before'],row['role']
    return program()['records']


def apply(raw,reverse=False):
    """Apply exact parent preimages, also over root's disjoint gameplay patch."""
    out=bytearray(raw)
    for row in program()['records']:
        before,after=(row['after'],row['before']) if reverse else (row['before'],row['after'])
        at=row['offset'];assert out[at:at+len(before)]==before,row['role']
        out[at:at+len(after)]=after
    return bytes(out)


def compose(raw):plan(raw);return apply(raw)
def inverse(image):
    raw=apply(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw
def parent():
    raw=ROM.read_bytes();assert H(raw)==PARENT;return raw
