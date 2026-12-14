"""Compact current Music Test data without changing its public entry points.

Seven row columns replace twelve: six identity/name columns plus a shared SFX
profile ID. Thirteen existing profiles share six descriptor columns. Each SFX
cue keeps its kind/value followed by a word pointing to a shared packed label.
The unchanged B690 padded renderer serves both hero names and SFX labels.

make(raw, rows) is the reusable packer; rows can be read with read_rows(image)
after compaction. New rows must supply the same typed model as existing rows.
Only the initial compose() is globally bound to the installed 744aed5c parent.
No ROM, assembler object, test fixture or receipt is written by this module.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
import component_quick_menu_1213 as Legacy

H=lambda data:sha256(data).hexdigest()
off=Legacy.off
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='744aed5c5e2e066e4c4d30d62bdd64f2ed891e6385e33e1bbcd3deb716c8f16b'
BANK,COUNT,START,DATA_STOP,CODE,HELPER,HELPER_STOP=99,45,0xa5e0,0xb500,0xb500,0xb690,0xb76e
ROW_TABLES=Legacy.TABLES[:6]+('SoundTestSfxProfile',)
SFX_TABLES=Legacy.TABLES[6:]
NAV=(41333,41338)
RAM=dict(R0=3,R1=4,R2=5,SoundTestHero=0x73c9,SoundTestKind=0x73ca,SoundTestIndex=0x73cb)


def chunk(raw,pc,n):return raw[off(BANK,pc):off(BANK,pc)+n]


def _label(raw,pointer,width):
    n=raw[off(BANK,pointer)]
    assert 0<n<=width
    return chunk(raw,pointer+1,n).ljust(width,b'\x24')


def read_rows(raw,compact=True):
    """Read complete typed identities/cues; valid indices are the public API."""
    count=chunk(raw,NAV[1],2)[1]
    assert 1<=count<=101
    if not compact:
        p=Legacy.read_header(raw,count);tables=p['tables'];names=p['all_names']
        stride=26
        profiles=[tuple(tables[n][i] for n in SFX_TABLES) for i in range(count)]
    else:
        tables={name:chunk(raw,START+count*i,count) for i,name in enumerate(ROW_TABLES)}
        groups=max(tables['SoundTestSfxProfile'])+1;base=START+count*7
        descriptors={name:chunk(raw,base+groups*i,groups) for i,name in enumerate(SFX_TABLES)}
        profiles=[tuple(descriptors[n][tables['SoundTestSfxProfile'][i]] for n in SFX_TABLES) for i in range(count)]
        names=[_label(raw,tables['SoundTestNameLo'][i]|tables['SoundTestNameHi'][i]<<8,22) for i in range(count)]
        stride=4
    rows=[]
    for i,profile in enumerate(profiles):
        total,common,cl,ch,sl,sh=profile
        assert 0<=common<=total<=255
        def cues(pointer,n):
            result=[]
            for k in range(n):
                at=pointer+stride*k;kind,value=chunk(raw,at,2)
                label=_label(raw,int.from_bytes(chunk(raw,at+2,2),'little'),24) if compact else chunk(raw,at+2,24)
                result.append((kind,value,label))
            return tuple(result)
        rows.append(dict(name=names[i],raw_id=tables['SoundTestHeroIds'][i],
            variant_pointer=tables['SoundTestVariantLo'][i]|tables['SoundTestVariantHi'][i]<<8,
            variant_value=tables['SoundTestVariantValue'][i],
            common=cues(cl|ch<<8,common),native=cues(sl|sh<<8,total-common)))
    return rows


SOURCE='''
.segment "READERS"
CompactCount:
 ldx #14
 lda SoundTestKind
 beq CompactCounted
 ldx SoundTestHero
 lda SoundTestSfxProfile,x
 tax
 lda SoundTestSfxCounts,x
 tax
CompactCounted:
 rts
CompactEffectPointer:
 ldx SoundTestHero
 lda SoundTestSfxProfile,x
 tax
 lda SoundTestCommonCounts,x
 sta R2
 lda SoundTestIndex
 cmp R2
 bcs CompactNative
 lda SoundTestCommonLo,x
 sta R0
 lda SoundTestCommonHi,x
 sta R1
 ldx SoundTestIndex
 jmp CompactOffset
CompactNative:
 sec
 sbc R2
 pha
 lda SoundTestSfxLo,x
 sta R0
 lda SoundTestSfxHi,x
 sta R1
 pla
 tax
CompactOffset:
 cpx #0
 beq CompactPointerDone
 clc
 lda R0
 adc #4
 sta R0
 bcc CompactPointerReady
 inc R1
CompactPointerReady:
 dex
 jmp CompactOffset
CompactPointerDone:
 rts
CompactEffectLabel:
 ldy #2
 lda (R0),y
 pha
 iny
 lda (R0),y
 sta R1
 pla
 sta R0
 jmp $a415
CompactTrackLine:
 lda SoundTestKind
 bne CompactPackedLine
 jmp $a444
CompactPackedLine:
 jmp $b690
'''


def _music(raw,compact):
    if not compact:
        p=Legacy.read_header(raw,COUNT)
        return p['music_bits'],chunk(raw,0xa9fa,336)
    # Both immediate-load instruction heads remain fixed in SoundTestQueue.
    pc=chunk(raw,0xa3e8,2)[1]|chunk(raw,0xa3ec,2)[1]<<8
    count=chunk(raw,NAV[1],2)[1]
    ids=chunk(raw,START+6*count,count);groups=max(ids)+1
    return chunk(raw,START+7*count+6*groups,14),chunk(raw,pc,336)


def make(raw,rows):
    """Pack current or extended rows over a legacy or already compact image.

    Code/data preimages are captured from raw. The caller owns its overall
    parent binding and any new identity/playback admission. This API does not
    invent rows, alter variants, or replace a music/SFX player.
    """
    raw=bytes(raw);rows=tuple(rows);count=len(rows)
    assert 1<=count<=101
    compact=chunk(raw,0xa497,1)==b'\x4c'
    if compact:
        prior=read_rows(raw)
        expected=_build(raw,prior,*_music(raw,True))
        for r in expected['records']:
            assert chunk(raw,r['PC'],len(r['after']))==r['after'],('Current compact ABI',r['role'])
    else:
        assert H(raw)==PARENT
    return _build(raw,rows,*_music(raw,compact))


def _build(raw,rows,music_bits,music_names):
    count=len(rows);bases={n:START+count*i for i,n in enumerate(ROW_TABLES)}
    profiles=[];groups=[]
    for row in rows:
        assert len(row['name'])==22 and row['name'].rstrip(b'\x24')
        assert 0<=row['raw_id']<=255 and 0<=row['variant_pointer']<=65535 and 0<=row['variant_value']<=255
        assert row['variant_pointer']==0 or row['variant_pointer']>>8
        pair=(tuple(row['common']),tuple(row['native']))
        if pair not in profiles:profiles.append(pair)
        groups.append(profiles.index(pair))
    assert len(profiles)<=128
    descriptor_start=START+7*count
    for i,n in enumerate(SFX_TABLES):bases[n]=descriptor_start+len(profiles)*i
    bases['SoundTestMusicBits']=descriptor_start+len(profiles)*6
    cursor=bases['SoundTestMusicBits']+14
    name_pointers=[];packed_names=bytearray()
    for row in rows:
        name=row['name'].rstrip(b'\x24');assert 1<=len(name)<=22
        name_pointers.append(cursor+len(packed_names));packed_names.extend(bytes([len(name)])+name)
    cursor+=len(packed_names);bases['SoundTestMusicNames']=cursor;cursor+=336
    cue_groups=[]
    for pair in profiles:
        for cue_list in pair:
            if cue_list and cue_list not in cue_groups:cue_groups.append(cue_list)
    cue_pointers={};cue_bytes=sum(4*len(group) for group in cue_groups)
    for group in cue_groups:cue_pointers[group]=cursor;cursor+=len(group)*4
    labels=[]
    for group in cue_groups:
        for kind,value,label in group:
            assert 0<=kind<=255 and 0<=value<=255 and len(label)==24 and label.rstrip(b'\x24')
            if label not in labels:labels.append(label)
    label_pointers={};label_start=cursor;packed_labels=bytearray()
    for label in labels:
        text=label.rstrip(b'\x24');label_pointers[label]=cursor+len(packed_labels)
        packed_labels.extend(bytes([len(text)])+text)
    cursor+=len(packed_labels)
    assert cursor<=DATA_STOP,('Compact Music Test data budget',cursor,DATA_STOP)
    values={};blob=bytearray()
    for name in ROW_TABLES:
        if name=='SoundTestHeroIds':v=bytes(r['raw_id'] for r in rows)
        elif name=='SoundTestVariantLo':v=bytes(r['variant_pointer']&255 for r in rows)
        elif name=='SoundTestVariantHi':v=bytes(r['variant_pointer']>>8 for r in rows)
        elif name=='SoundTestVariantValue':v=bytes(r['variant_value'] for r in rows)
        elif name=='SoundTestNameLo':v=bytes(p&255 for p in name_pointers)
        elif name=='SoundTestNameHi':v=bytes(p>>8 for p in name_pointers)
        else:v=bytes(groups)
        values[name]=v;blob.extend(v)
    descriptors=[]
    for common,native in profiles:
        cp=cue_pointers.get(common,0);sp=cue_pointers.get(native,0)
        descriptors.append((len(common)+len(native),len(common),cp&255,cp>>8,sp&255,sp>>8))
    for i,name in enumerate(SFX_TABLES):
        values[name]=bytes(d[i] for d in descriptors);blob.extend(values[name])
    assert len(music_bits)==14 and len(music_names)==336
    blob.extend(music_bits);blob.extend(packed_names);blob.extend(music_names)
    for group in cue_groups:
        for kind,value,label in group:blob.extend(bytes((kind,value))+label_pointers[label].to_bytes(2,'little'))
    blob.extend(packed_labels);assert len(blob)==cursor-START
    declarations='\n'.join('%s=$%04x'%v for v in (RAM|bases).items())+'\n'
    code=assemble(declarations+SOURCE,{'READERS':(CODE,HELPER-CODE)})
    executable=code['images']['READERS'];assert len(executable)==117
    body=bytearray(HELPER-START);body[:len(blob)]=blob
    body[CODE-START:CODE-START+len(executable)]=executable
    records=[]
    def add(pc,after,role):
        after=bytes(after);before=chunk(raw,pc,len(after))
        assert len(before)==len(after)
        records.append(dict(bank=BANK,PC=pc,offset=off(BANK,pc),before=before,after=after,role=role))
    add(START,body,'owned packed header/music/SFX data and compact readers; retired payload cleared')
    source=json.loads((ROOT/'docs/qa/ff-music-host-source-1211.json').read_text())['music_test']
    retired={'SoundTestSfxCounts', 'SoundTestCommonCounts','SoundTestCommonLo','SoundTestCommonHi','SoundTestSfxLo','SoundTestSfxHi'}
    for reader in source['lookup_readers']:
        if reader['table'] in retired:continue
        pc,name=reader['PC'],reader['table']
        assert chunk(raw,pc,1)==b'\xbd'
        add(pc,b'\xbd'+bases[name].to_bytes(2,'little'),'typed compact row reader '+name)
    for pc,value in ((NAV[0],count-1),(NAV[1],count)):
        assert chunk(raw,pc,1) in (b'\xa2',b'\xe0')
        add(pc,chunk(raw,pc,1)+bytes([value]),'typed compact navigation bound')
    s=code['symbols']
    add(0xa29a,b'\x4c'+s['CompactCount'].to_bytes(2,'little'),'Count public entry to shared SFX profile')
    add(0xa497,b'\x4c'+s['CompactEffectPointer'].to_bytes(2,'little'),'EffectPointer public entry to compact cues')
    add(0xa40a,b'\x4c'+s['CompactEffectLabel'].to_bytes(2,'little')+b'\xea'*8,'SFX label indirection; no cue API changes')
    add(0xa421,b'\x20'+s['CompactTrackLine'].to_bytes(2,'little'),'typed fixed or padded track label renderer')
    add(0xa3e8,bytes((0xa9,bases['SoundTestMusicNames']&255)),'fixed music-name base low')
    add(0xa3ec,bytes((0xa9,bases['SoundTestMusicNames']>>8)),'fixed music-name base high')
    records.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset'] for a,b in zip(records,records[1:]))
    code_end=CODE+len(executable)
    return dict(records=tuple(records),rows=rows,tables=values,bases=bases,music_bits=music_bits,music_names=music_names,
        code=code,symbols=s,metadata=dict(count=count,SFX_profiles=len(profiles),SFX_cue_records=cue_bytes//4,
            SFX_shared_labels=len(labels),packed_names_bytes=len(packed_names),SFX_label_bytes=len(packed_labels),
            packed_data_bytes=len(blob),data_end=cursor,reader_bytes=len(executable),reader_start=CODE,reader_end=code_end,
            preserved_name_helper=[HELPER,HELPER+70],available_extents=[[cursor,CODE],[code_end,HELPER],[HELPER+70,HELPER_STOP]],
            available_bytes=CODE-cursor+HELPER-code_end+HELPER_STOP-HELPER-70,
            new_RAM=0,bank99_only=True,public_entries_retained=True,existing_row_indices_retained=True,
            max_supported_rows=101,source_only=True,ROM_files=0,Mesen=False))


@lru_cache(None)
def program():return make(parent(),read_rows(parent(),False))


def apply_rows(raw,records,reverse=False):
    out=bytearray(raw)
    for r in records:
        before,after=(r['after'],r['before']) if reverse else (r['before'],r['after'])
        at=r['offset'];assert out[at:at+len(before)]==before,r['role']
        out[at:at+len(after)]=after
    return bytes(out)


def apply(raw,reverse=False):return apply_rows(raw,program()['records'],reverse)
def compose(raw):assert H(raw)==PARENT;return apply(raw)
def inverse(image):
    raw=apply(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw
def parent():
    raw=ROM.read_bytes();assert H(raw)==PARENT;return raw
