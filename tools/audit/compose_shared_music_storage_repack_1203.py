"""Isolated MMC5 soundtrack data relocation; no audio hook/sample/RAM edit.

Exactly seven compact song records change. The old bytes in released source
regions are retained; this module does not mount music or an E-bank image.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import study_music_storage_repack_1203 as S

ROOT=S.ROOT
PARENT='4163414fb60303723f4f65940bf4605416d84728b5ab646ddd35ef9209708a7d'
CANDIDATE='cc781cd2d55992c5ebedc77fe8abcece22fc10522c2a9b269764526a895eacef'
PROOF=ROOT/'docs/qa/music-storage-repack-proposal-1203.json'
PROOF_SHA='ca31d92ec5b4a50ca5118b53f3a6457d9e1bab44f687a160ddcac08138240f26'
STUDY_SHA='fd262f5801bd90492aa4f2d82d5974c148fcbde9e741004dfa268811e7631c88'
CHANGED_RECORDS=(12,13,32,33,34,35,36)
REPACKED_RECORDS=(13,32,33,34,35,36)
TABLE=16+38*8192+252
H=lambda b:sha256(b).hexdigest()


@lru_cache(None)
def proposal():
    assert H(Path(S.__file__).read_bytes())==STUDY_SHA
    blob=PROOF.read_bytes();assert H(blob)==PROOF_SHA
    p=json.loads(blob)
    assert p['passed']and p['parent_SHA256']==PARENT
    assert p['source_owned_funding_proposal_qualified_within_initialized_APIs']
    for name,digest in p['bindings'].items():
        path=Path(name);path=path if path.is_absolute()else ROOT/path
        assert H(path.read_bytes())==digest,('Changed proposal source',name)
    return p


@lru_cache(None)
def asset(bank):
    if 39<=bank<=58:path=ROOT/f'audio/expanded/playlist-{bank-39:02x}.bin'
    elif 100<=bank<=115:path=ROOT/f'audio/full-roster/full-{bank-100:02x}.bin'
    else:raise AssertionError(('No source-music byte ownership',bank))
    return path,path.read_bytes()


def source_bytes(start,end):
    out=bytearray()
    while start<end:
        bank=(start-16)//8192;offset=(start-16)&8191
        _,data=asset(bank);n=min(end-start,len(data)-offset)
        assert n>0,(bank,offset,end-start)
        out.extend(data[offset:offset+n]);start+=n
    return bytes(out)


def root(pointer):
    return (pointer-16)//8192,0xa000+((pointer-16)&8191)


@lru_cache(None)
def plan():
    p=proposal();rows=p['records'];group=p['subset_repack_and_Parodius_geometry']
    placements={12:p['whole_bank_relocation_geometry']['destination_half_open'],
                13:group['optional_additional_Bass13']['new_half_open']}
    placements.update({r['id']:r['new_half_open']for r in group['five_consecutive_streams_right_aligned']['records']})
    assert tuple(sorted(placements))==CHANGED_RECORDS
    entries=[]
    for identity in CHANGED_RECORDS:
        old=rows[identity];begin,end=old['file_half_open'];encoded=source_bytes(begin,end)
        assert H(encoded)==old['old_SHA256']
        stream,parsed=S.parse(encoded,0,old['codec'])
        assert stream.pos==len(encoded)and H(stream.output)==old['decoded_SHA256']
        new=S.repack(bytes(stream.output))if identity in REPACKED_RECORDS else encoded
        if identity in REPACKED_RECORDS:
            assert len(new)==old['optimal_same_codec_bytes']and H(new)==old['repacked_SHA256']
        dest=placements[identity];assert dest[1]-dest[0]==len(new)
        entries.append(dict(id=identity,old_half_open=(begin,end),new_half_open=tuple(dest),new=new,
            old_root=root(begin),new_root=root(dest[0]),decoded_SHA256=H(stream.output),
            old_encoded_SHA256=H(encoded),new_encoded_SHA256=H(new)))
    before=bytes(r['bank']for r in rows)+bytes(int(r['PC'],16)&255 for r in rows)+bytes(int(r['PC'],16)>>8 for r in rows)
    after=bytearray(before)
    for row in entries:
        bank,pc=row['new_root'];identity=row['id']
        after[identity]=bank;after[66+identity]=pc&255;after[132+identity]=pc>>8
    patches=[(TABLE+i*66,before[i*66:(i+1)*66],bytes(after[i*66:(i+1)*66]),name)
        for i,name in enumerate(('UniqueBank66','UniqueLo66','UniqueHi66'))]
    for identity in(12,13):
        row=next(r for r in entries if r['id']==identity);lo,hi=row['new_half_open']
        patches.append((lo,source_bytes(lo,hi),row['new'],f'Record{identity}'))
    group_rows=[r for r in entries if 32<=r['id']<=36]
    assert all(a['new_half_open'][1]==b['new_half_open'][0]for a,b in zip(group_rows,group_rows[1:]))
    lo=group_rows[0]['new_half_open'][0];hi=group_rows[-1]['new_half_open'][1]
    patches.append((lo,source_bytes(lo,hi),b''.join(r['new']for r in group_rows),'Records32Through36'))
    patches=tuple(sorted(patches))
    assert all(a+len(old)<=b for(a,old,_,_), (b,_,_,_)in zip(patches,patches[1:]))
    assert all(len(old)==len(new)for _,old,new,_ in patches)
    return tuple(entries),patches


def static_extents(raw=None):
    patches=plan()[1]
    if raw is not None:
        assert H(raw)==PARENT
        assert all(raw[at:at+len(old)]==old for at,old,_,_ in patches)
    return [(at,old,new)for at,old,new,_ in patches]


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    image=bytearray(raw)
    for at,old,new in static_extents(raw):image[at:at+len(old)]=new
    image=bytes(image)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    image=bytes(image)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    raw=bytearray(image)
    for at,old,new in static_extents():
        assert image[at:at+len(new)]==new
        raw[at:at+len(old)]=old
    raw=bytes(raw);assert H(raw)==PARENT
    if expected_parent is not None:
        assert (H(raw)==expected_parent)if isinstance(expected_parent,str)else raw==bytes(expected_parent)
    return raw


def transform(raw,reverse=False):
    return inverse(raw)if reverse else compose(raw)


def describe(raw):
    raw=bytes(raw);image=compose(raw);entries,patches=plan()
    return dict(parent_SHA256=PARENT,candidate_SHA256=H(image),isolated_data_only=True,
        exact_changed_record_ids=list(CHANGED_RECORDS),repacked_record_ids=list(REPACKED_RECORDS),
        unchanged_encoded_relocated_record_ids=[12],all252_index_bytes_unchanged=True,
        source_proposal_SHA256=PROOF_SHA,source_study_SHA256=STUDY_SHA,
        records=[{k:v for k,v in row.items()if k!='new'}for row in entries],
        patch_data=[dict(offset=at,bytes=len(old),old_hex=old.hex(),new_hex=new.hex(),role=name)for at,old,new,name in patches],
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),ROM_files=0,
        audio_hooks_or_E_image_or_sample_mapping_or_RAM_changes=False,
        decoder_NMI_timing_qualified=False)
