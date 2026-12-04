"""Exact isolated seven-record soundtrack composition/content proof.

This performs no source CPU, native/emulator or waveform run. Runtime decoder
per-frame costs and later hook/sample integration remain separate gates.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path

import compose_shared_music_storage_repack_1203 as C

ROOT=C.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/music-storage-repack-source-1203/receipt.json'


def record_table(raw):
    at=C.TABLE
    return [(raw[at+i],raw[at+66+i]|raw[at+132+i]<<8)for i in range(66)]


def point(bank,pc):return 16+8192*bank+(pc&8191)


def qualify(raw):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image=C.compose(raw);metadata=C.describe(raw)
    assert C.inverse(image,raw)==raw and C.transform(image,reverse=True)==raw
    proposal=C.proposal();old_table,new_table=record_table(raw),record_table(image)
    changed=[i for i,(a,b)in enumerate(zip(old_table,new_table))if a!=b]
    assert changed==list(C.CHANGED_RECORDS)
    at=point(38,0xc000);assert raw[at:at+252]==image[at:at+252]
    assert raw[:16]==image[:16]and raw[1048592:]==image[1048592:]
    assert raw[point(38,0xc1c2):point(39,0xa000)]==image[point(38,0xc1c2):point(39,0xa000)]
    patches=C.static_extents(raw);allowed=set()
    for offset,before,after in patches:
        assert raw[offset:offset+len(before)]==before and image[offset:offset+len(after)]==after
        allowed.update(range(offset,offset+len(before)))
    assert all(i in allowed for i,(a,b)in enumerate(zip(raw,image))if a!=b)
    rows=[]
    for identity,(before,after,source)in enumerate(zip(old_table,new_table,proposal['records'])):
        start=point(*before);newstart=point(*after)
        old,oldmeta=C.S.parse(raw,start,source['codec']);new,newmeta=C.S.parse(image,newstart,source['codec'])
        assert bytes(old.output)==bytes(new.output)and oldmeta==newmeta,(identity,'Decoded tokens')
        assert old.pos==source['file_half_open'][1]
        assert H(old.output)==source['decoded_SHA256']
        assert H(image[newstart:new.pos])==(source['repacked_SHA256']if identity in C.REPACKED_RECORDS else source['old_SHA256'])
        if identity not in C.CHANGED_RECORDS:
            assert start==newstart and raw[start:old.pos]==image[newstart:new.pos]
        rows.append(dict(id=identity,old_root=before,new_root=after,
            old_half_open=[start,old.pos],new_half_open=[newstart,new.pos],
            decoded_bytes=len(old.output),decoded_SHA256=H(old.output),
            old_encoded_bytes=old.pos-start,new_encoded_bytes=new.pos-newstart,
            terminal=oldmeta['terminal'],exact_all_decoded_tokens=True))
    # The actual current GroundLoop aftercompressedtoken735 remains indexed
    # data369, followed by its original residual28B; preserve all397 literally.
    g=proposal['records'][39];lo=g['file_half_open'][1]
    assert raw[lo:lo+397]==image[lo:lo+397]
    # Retired/released source bytes stay untouched by this isolated composer.
    release=[proposal['whole_bank_relocation_geometry']['source_half_open'],
        proposal['subset_repack_and_Parodius_geometry']['five_consecutive_streams_right_aligned']['freed_half_open'],
        [proposal['records'][13]['file_half_open'][0],C.plan()[0][1]['new_half_open'][0]]]
    for lo,hi in release:assert raw[lo:hi]==image[lo:hi]
    assert raw[point(43,0xa000):point(44,0xa000)]==image[point(43,0xa000):point(44,0xa000)]
    # Existing used-code tails, E/DMC aliases and everyimmutablepacket remain
    # exact globally because all changed bytes belong only to thesix spans.
    bindings=dict(proposal['bindings'])
    bindings[C.PROOF.relative_to(ROOT).as_posix()]=C.PROOF_SHA
    for path in(Path(C.__file__),Path(__file__)):
        bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    for name,digest in bindings.items():
        path=Path(name);path=path if path.is_absolute()else ROOT/path
        assert H(path.read_bytes())==digest,('Current binding',name)
    return dict(passed=True,source_static_only=True,source_CPU_only=True,new_CPU_cases=0,Mesen=False,
        isolated_composition_qualified=True,runtime_mount_qualified=False,ROM_files=0,
        parent_SHA256=C.PARENT,candidate_SHA256=H(image),bindings=bindings,
        records=rows,actual_records=66,actual_selectors=252,changed_unique_records=changed,
        all_other59_root_records_unchanged=True,all252_index_bytes_unchanged=True,
        all66_decoded_token_streams_exact=True,GroundLoop_auxiliary_and_residual397B_literal=True,
        every_unmodified_stream_encoded_bytes_literal=True,all_data_after_authored_terminals_outside_owned_spans_literal=True,
        unchanged_complete_CHR_and_all_audio_decoder_hook_sample_Ecode_bytes=True,
        old_released_bytes_not_erased_or_repurposed=True,construction=metadata,
        exact_inverse_to_current4163=True,
        free_source_geometry=proposal['subset_repack_and_Parodius_geometry'],
        freed_whole_bank43_source_owned_not_mounted=True,
        source_ownership_scope='Exact promotedca31 proposal: initialized coherentART/registeredpointer/currentmusic API contracts, no arbitrarybadpointer/synthesizedmapper/rawdataexecution or old pre-relocation music savestate.',
        outstanding=['Actual current unchanged6502decoder per-frame/peak/mean costs for sixrepackedrecords plus relocatedcastle12. Exacttokensandcompressionratio do not proveNMIcost.',
            'Root review beforeanyaudiohook/Eimage/samplemap/newRAM/native/Downloads mounting; this composer changes onlyapprovedstreamdata andsevenrecord pointers.'])


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    parser=argparse.ArgumentParser();parser.add_argument('--smoke',action='store_true');args=parser.parse_args()
    raw=C.S.C.Begin.ROM.read_bytes()
    if args.smoke:
        image=C.compose(raw);assert C.inverse(image)==raw
        print('MUSIC_REPACK_COMPOSE '+json.dumps(dict(parent=H(raw),candidate=H(image),extents=len(C.static_extents()),changed_bytes=sum(a!=b for a,b in zip(raw,image))),separators=(',',':')),flush=True)
    else:
        result=qualify(raw);assert not OUT.exists()
        OUT.parent.mkdir(parents=True,exist_ok=True)
        with OUT.open('w',encoding='utf-8',newline='\n')as f:
            json.dump(result,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
        print('MUSIC_REPACK_CONTENT '+json.dumps(dict(passed=True,parent=result['parent_SHA256'],candidate=result['candidate_SHA256'],
            receipt_SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,bindings=len(result['bindings'])),separators=(',',':')),flush=True)
