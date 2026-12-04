"""Exact current-music capacity study, without a decoder or ROM mutation.

The proposed escape preserves the 2 KiB history and eight-token flags. A
length field of31 reads a third byte, then adds3 (valid31..252 =>34..255).
Every legacy root must be recoded before this format can be installed.
"""
from array import array
from collections import defaultdict, deque
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import time

import study_music_storage_repack_1203 as Old
import compose_shared_parodius_music_v5_1204 as Current

ROOT=Old.ROOT
PARENT='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
OUT=ROOT/'build/music-storage-capacity-next-1204/receipt.json'
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)


def decode(encoded,count):
    out=bytearray();pos=bits=flags=remaining=distance=0
    while len(out)<count:
        if not remaining:
            if not bits:flags=encoded[pos];pos+=1;bits=8
            match=flags&1;flags>>=1;bits-=1
            if not match:out.append(encoded[pos]);pos+=1;continue
            lo,hi=encoded[pos:pos+2];pos+=2
            distance=1+lo+((hi&7)<<8);length=hi>>3
            if length==31:length=encoded[pos];pos+=1;assert 31<=length<=252
            remaining=length+3
            assert distance<=min(len(out),2048) and 3<=remaining<=255
        out.append(out[-distance]);remaining-=1
    assert pos==len(encoded) and remaining==0
    return bytes(out)


def repack(data):
    n=len(data);maximum=array('H',[0])*n;distances=array('H',[0])*n
    positions=defaultdict(deque)
    for i in range(n):
        prior=positions[data[i:i+3]]
        while prior and i-prior[0]>2048:prior.popleft()
        limit=min(255,n-i);best=distance=0
        if limit>=3:
            for pos in reversed(prior):
                if best and data[pos:pos+best+1]!=data[i:i+best+1]:continue
                k=max(3,best+1)
                while k<limit and data[pos+k]==data[i+k]:k+=1
                if k>best:best=k;distance=i-pos
                if best==limit:break
        maximum[i]=best;distances[i]=distance;prior.append(i)
    costs=[array('I',[0])*(n+1)for _ in range(8)]
    for i in range(n-1,-1,-1):
        m=maximum[i]
        for phase in range(8):
            f=costs[(phase+1)&7];c=1+f[i+1]
            if m>=3:c=min(c,2+min(f[i+3:i+min(m,33)+1]))
            if m>=34:c=min(c,3+min(f[i+34:i+m+1]))
            costs[phase][i]=c+(phase==0)
    encoded=bytearray();i=phase=extended=0
    while i<n:
        if not phase:flag_at=len(encoded);encoded.append(0)
        f=costs[(phase+1)&7];m=maximum[i];choice=1;best=1+f[i+1]
        for k in range(3,m+1):
            value=(2 if k<=33 else 3)+f[i+k]
            if value<=best:choice=k;best=value
        if choice==1:encoded.append(data[i])
        else:
            distance=distances[i]-1;assert 0<=distance<2048
            encoded[flag_at]|=1<<phase
            encoded.extend((distance&255,(((choice-3)if choice<=33 else 31)<<3)|(distance>>8)))
            if choice>=34:encoded.append(choice-3);extended+=1
        i+=choice;phase=(phase+1)&7
    assert len(encoded)==costs[0][0] and decode(encoded,n)==data
    return bytes(encoded),extended


def subtract(spans,excluded):
    result=list(spans)
    for lo,hi in sorted(excluded):
        following=[]
        for a,z in result:
            if hi<=a or lo>=z:following.append((a,z));continue
            if a<lo:following.append((a,lo))
            if hi<z:following.append((hi,z))
        result=following
    return result


def view(at):
    return dict(physical_bank=(at-16)//8192,CPU=f'{0xa000+((at-16)&8191):04X}')


def chip_geometry(raw,records):
    """Packing feasibility over exact declared assets, never arbitrary fill."""
    sources=[]
    for first,count,directory,prefix in((39,20,'expanded','playlist'),(100,16,'full-roster','full')):
        for i in range(count):
            path=ROOT/f'audio/{directory}/{prefix}-{i:02x}.bin';blob=path.read_bytes()
            sources.append((off(first+i,0xa000),off(first+i,0xa000)+len(blob)))
    # Both complete target banks are actual8192-byte source assets.
    for bank in(100,101):
        assert(ROOT/f'audio/full-roster/full-{bank-100:02x}.bin').stat().st_size==8192
    reserved=[(off(43,0xa000),off(43,0xa000)+8192,'CurrentParodiusE43'),
              (off(100,0xa000),off(102,0xa000),'ProposedChipTwoWholeBanks'),
              (off(57,0xb74c),off(57,0xbbb8),'FixedRygarCompressedRecordAuxAndResidual')]
    p=Current.V3.program()
    for row in Current.V3.helper_extents():
        if row['bank']in(42,51,103):
            at=row['offset'];blob=row['after'];assert raw[at:at+len(blob)]==blob
            reserved.append((at,at+len(blob),row['role']))
    for bank,pc,name,kind in((42,0xa819,'OCTOPUS','loop'),(42,0xb16c,'TWINBEE','intro'),
                            (44,0xa000,'OCTOPUS','intro'),(103,0xb17c,'PENTAROU','intro')):
        blob=Current.Data.new_streams()[name,kind][0];at=off(bank,pc)
        assert raw[at:at+len(blob)]==blob
        reserved.append((at,at+len(blob),name+'_'+kind))
    holes=subtract(sources,[(a,z)for a,z,_ in reserved])
    # Adjacent asset slices form the existing incremented-bank stream view.
    merged=[]
    for a,z in sorted(holes):
        if merged and merged[-1][1]==a:merged[-1]=(merged[-1][0],z)
        else:merged.append((a,z))
    # Record39 stays in its old735-byte envelope before fixed369-byte tables.
    # Scrooge stays in its own bank7 source segment, not a funding source.
    fixed={29,39,47};placements=[];remaining=list(merged)
    for row in sorted((r for r in records if r['id']not in fixed),key=lambda r:(-r['new_bytes'],r['id'])):
        n=row['new_bytes'];possible=[(z-a-n,i)for i,(a,z)in enumerate(remaining)if z-a>=n]
        assert possible,('Insufficient contiguous source-owned geometry',row['id'],n)
        _,i=min(possible);a,z=remaining[i];placements.append(dict(id=row['id'],bytes=n,
            file_half_open=[a,a+n],start=view(a),end_file_exclusive=a+n))
        remaining[i]=(a+n,z)
    for identity in fixed:
        row=records[identity];assert row['new_bytes']<=row['old_bytes']
        z=row['old_file_half_open'][1];a=z-row['new_bytes']
        placements.append(dict(id=identity,bytes=row['new_bytes'],file_half_open=[a,z],start=view(a),
            retained_original_envelope=True))
    assert len(placements)==66
    for i,row in enumerate(placements):
        a,z=row['file_half_open']
        assert all(max(a,b)>=min(z,e)for b,e in(row2['file_half_open']for row2 in placements[i+1:]))
        assert not any(max(a,b)<min(z,e)for b,e,name in reserved if name!='FixedRygarCompressedRecordAuxAndResidual')
    free=sum(z-a for a,z in remaining)
    chip=json.loads((ROOT/'docs/qa/chip-dale-original-music-component-1203.json').read_bytes())
    budget=chip['budget'];assert budget['code_and_target_tables']+budget['source_data']==14714
    return dict(capacity_fit=True,lease_granted=False,source_assets_only=True,
        proposed_banks=[dict(physical_bank=100,raw_tag=0xe4,view='A',CPU=['A000','C000']),
                        dict(physical_bank=101,raw_tag=0xe5,view='C',CPU=['C000','E000'])],
        component_bytes=14714,physical_capacity=16384,component_internal_headroom=16384-14714,
        remaining_external_source_fragments_bytes=free,source_pool_bytes=sum(z-a for a,z in merged),
        proposed_stream_placements=sorted(placements,key=lambda r:r['id']),
        reserved_current_Parodius_Rygar_and_target_spans=[dict(file_half_open=[a,z],role=name)for a,z,name in reserved],
        remaining_fragments=[dict(file_half_open=[a,z],bytes=z-a,start=view(a))for a,z in remaining if a<z],
        limitations=['No current ROM mutation, banking hook, RAM/state lease or Chip adapter installation.',
            'All66 legacy records require the new decoder before recoded bytes can be mounted.',
            'Source pool ownership must be requalified for every newly written span; historical14-bank proof is not a global lease.',
            'Original Chip typed data and executable addressing/host adapter must be relinked to these two views.',
            'No new decoder timing, interrupt, full-song or native acceptance is claimed.'])


def qualify(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    at=off(38,0xc000);bank=raw[at+0xfc:at+0x13e];lo=raw[at+0x13e:at+0x180];hi=raw[at+0x180:at+0x1c2]
    assert len(bank)==len(lo)==len(hi)==66
    records=[];started=time.monotonic()
    for identity in range(66):
        pc=lo[identity]|hi[identity]<<8;begin=off(bank[identity],pc)
        kind='ground'if identity==39 else('mask'if bank[identity]>=100 else'legacy')
        stream,parsed=Old.parse(raw,begin,kind);data=bytes(stream.output);encoded,extended=repack(data)
        records.append(dict(id=identity,old_physical_bank=bank[identity],old_CPU=f'{pc:04X}',codec=kind,
            old_file_half_open=[begin,stream.pos],old_bytes=stream.pos-begin,new_bytes=len(encoded),
            saving=stream.pos-begin-len(encoded),decoded_bytes=len(data),extended_copies=extended,
            old_SHA256=H(raw[begin:stream.pos]),encoded_SHA256=H(encoded),decoded_SHA256=H(data),
            complete_token_roundtrip=True,**parsed))
        if identity%16==15:print('LONG_MATCH_PROGRESS '+json.dumps(dict(records=identity+1,elapsed=round(time.monotonic()-started,2))),flush=True)
    assert sum(r['old_bytes']for r in records)==267425
    assert sum(r['new_bytes']for r in records)==244639
    assert all(r['saving']>=0 for r in records)
    geometry=chip_geometry(raw,records)
    names=['src/expanded_audio.s','src/expanded_music.inc','src/full_roster_music.inc',
        'smb1base-mmc5-expanded.cfg','docs/qa/music-storage-repack-proposal-1203.json',
        'docs/qa/music-storage-repack-component-1203.json',
        'docs/qa/parodius-music-placement-source-1203.json',
        'docs/qa/chip-dale-original-music-component-1203.json']
    names +=[f'audio/expanded/playlist-{i:02x}.bin'for i in range(20)]
    names +=[f'audio/full-roster/full-{i:02x}.bin'for i in range(16)]
    paths=[ROOT/name for name in names]+[Path(__file__),Path(Old.__file__),Path(Current.__file__),
        Path(Current.V3.__file__),Path(Current.Data.__file__)]
    bindings={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
    assert raw[off(38,0xcb5e):off(38,0xcb67)]==bytes.fromhex('8a4a4a4a18690385e2')
    return dict(passed=True,study_only=True,source_CPU_only=False,pure_data_model_only=True,
        runtime_funding_lease_qualified=False,decoder_changed=False,ROM_files=0,Mesen=False,
        parent_SHA256=PARENT,bindings=bindings,records=records,actual_song_roots=66,
        current_compressed_bytes=267425,new_compressed_bytes=244639,new_savings=22786,
        decoded_token_bytes=sum(r['decoded_bytes']for r in records),all66_roundtrips_exact=True,
        codec=dict(history_bytes=2048,flag_group_tokens=8,ordinary_match_lengths=[3,33],
            escape_length_field=31,escape_third_byte_range=[31,252],escaped_length_formula='third_byte+3',
            escaped_match_lengths=[34,255],distance_range=[1,2048],new_RAM_bytes=0),
        decoder_proposal=dict(current_bank=38,current_PC_half_open=['CB5E','CB67'],
            current_bytes='8a4a4a4a18690385e2',extra_code_bytes=7,
            assembly='TXA; LSR; LSR; LSR; CMP#31; BNE Known; JSR CBA4; Known: CLC; ADC#3; STA e2',
            exact_code_funding_pending=True,
            contract='Distance e7/e8 already published. RawByte X is dead until CopyLz TAX; Y0. Third byte<=252 keeps ADC#3 carry0 for the following SBC(distance+1). Runtime A/P/mapper/stack proof remains pending.'),
        incompatible_smaller_window_negatives=[dict(window=1024,max_length=66,bytes=340882,growth=73457),
            dict(window=512,max_length=130,bytes=435112,growth=167687)],
        chip_geometry=geometry,elapsed_seconds=round(time.monotonic()-started,2))


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result=qualify(raw);OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('LONG_MATCH_CAPACITY '+json.dumps(dict(passed=True,bytes_saved=result['new_savings'],
        Chip_two_bank_fit=result['chip_geometry']['capacity_fit'],
        extra_external_bytes=result['chip_geometry']['remaining_external_source_fragments_bytes'],
        receipt=str(OUT.relative_to(ROOT)),SHA256=H(OUT.read_bytes()))),flush=True)


if __name__=='__main__':main()
