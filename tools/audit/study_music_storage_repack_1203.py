"""Read-only current soundtrack boundary/dedup/same-codec sizing study.

Never emits a ROM, compressed binary, compiler file or bank allocation.
The sole aggregate is evidence for later ownership/reader qualification.
"""
from array import array
from collections import defaultdict, deque
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import time

import compose_shared_ff_frame_cache_1203 as C

ROOT=C.ROOT
OUT=ROOT/'build/music-storage-repack-source-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()


class LZ:
    def __init__(self,raw,start):
        self.raw,self.start,self.pos=raw,start,start
        self.output=bytearray();self.flags=self.bits=self.remaining=self.distance=0
    def byte(self):
        if not self.remaining:
            if not self.bits:
                self.flags=self.raw[self.pos];self.pos+=1;self.bits=8
            match=self.flags&1;self.flags>>=1;self.bits-=1
            if match:
                lo,hi=self.raw[self.pos:self.pos+2];self.pos+=2
                self.distance=1+lo+((hi&7)<<8);self.remaining=(hi>>3)+3
                assert self.distance<=min(len(self.output),2048)
            else:
                value=self.raw[self.pos];self.pos+=1;self.output.append(value)
                return value
        value=self.output[-self.distance];self.output.append(value);self.remaining-=1
        return value


def parse(raw,start,kind):
    stream=LZ(raw,start);frames=0;commands=0
    for _ in range(2000000):
        op=stream.byte();commands+=1
        terminals=(255,)if kind=='ground'else((255,254)if kind=='mask'else(255,28))
        if op in terminals:
            assert not stream.remaining,'Authored terminal finishes its LZ token'
            return stream,dict(terminal=op,top_level_commands=commands,frames=frames)
        if kind=='ground':
            assert op<149;frames+=1
        elif kind=='mask':
            if op<128:
                assert op;frames+=op
            else:
                assert op in(128,129),op
                mask=stream.byte()|(stream.byte()<<8)
                for _ in range(mask.bit_count()+(op&1)):stream.byte()
                frames+=1
        else:
            if op in(29,):
                count=stream.byte();assert count;frames+=count
            elif op==254:frames+=1
            elif op>=32:pass # Exact immutable C38 macro calls: one top-level byte.
            else:
                assert op<16 or op==21,op
                stream.byte()
    raise AssertionError('Authored initialized stream has no terminal')


def repack(data):
    """Optimal byte count under the unchanged 8-token/2KiB/3..34 codec."""
    n=len(data);maximum=bytearray(n);distances=array('H',[0])*n
    positions=defaultdict(deque)
    for i in range(n):
        key=data[i:i+3];prior=positions[key]
        while prior and i-prior[0]>2048:prior.popleft()
        limit=min(34,n-i);best=0;distance=0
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
            following=costs[(phase+1)&7]
            cost=1+following[i+1]
            if m>=3:cost=min(cost,2+min(following[i+3:i+m+1]))
            costs[phase][i]=cost+(phase==0)
    encoded=bytearray();i=0;phase=0;flag_at=0
    while i<n:
        if not phase:flag_at=len(encoded);encoded.append(0)
        following=costs[(phase+1)&7];m=maximum[i]
        choice=1;best=1+following[i+1]
        for k in range(3,m+1):
            value=2+following[i+k]
            if value<=best:choice=k;best=value
        if choice==1:encoded.append(data[i])
        else:
            distance=distances[i]-1
            assert 0<=distance<2048
            encoded[flag_at]|=1<<phase
            encoded.extend((distance&255,((choice-3)<<3)|(distance>>8)))
        i+=choice;phase=(phase+1)&7
    assert len(encoded)==costs[0][0]
    decoder=LZ(encoded,0)
    restored=bytes(decoder.byte()for _ in range(n))
    assert restored==data and decoder.pos==len(encoded)and decoder.remaining==0
    return bytes(encoded)


def gaps(start,end,intervals):
    cursor=start;out=[]
    for lo,hi in sorted(intervals):
        if hi<=start or lo>=end:continue
        lo=max(lo,start);hi=min(hi,end)
        if cursor<lo:out.append((cursor,lo))
        cursor=max(cursor,hi)
    if cursor<end:out.append((cursor,end))
    return out


def source_orphans(raw,roots,bindings):
    """Identify actual authored-but-unselected tracks from current source data."""
    names=('docs/reference/expanded-playlist.json','docs/reference/expanded-playlist-encoding.json')
    plan,meta=[json.loads((ROOT/name).read_text())for name in names]
    original=b''.join((ROOT/f'audio/expanded/playlist-{i:02x}.bin').read_bytes()for i in range(20))
    assert len(original)==meta['compressed_bytes']==161905
    base=16+39*8192;cursor=0;catalog=[]
    for key,item in list(meta['streams'].items())+[('silent',{})]:
        for segment in('intro','loop')if item.get('verified_loop')else('intro',):
            start=cursor;decoder,proof=parse(original,start,'legacy');cursor=decoder.pos
            catalog.append(dict(capture=key,segment=segment,file_half_open=[base+start,base+cursor],
                bytes=cursor-start,SHA256=H(original[start:cursor]),terminal=proof['terminal']))
    assert cursor==len(original)
    unused=[r for r in catalog if r['file_half_open'][0]not in roots]
    assert [r['capture']for r in unused]==['bass-16','ryu-14']
    assert [r['file_half_open']for r in unused]==[[354187,362765],[414781,423347]]
    for family,row in zip(('bass','ryu'),unused):
        spec=plan[family]['types']['LT_PIPE_BONUS']
        assert spec['capture']==row['capture']
        assert all(v.get('capture')!=row['capture']for k,v in plan[family]['types'].items()if k!='LT_PIPE_BONUS')
        lo,hi=row['file_half_open'];assert H(raw[lo:hi])==row['SHA256']
        row.update(source_role='LT_PIPE_BONUS',source_track=spec['track'],source_song=spec['song'])
    builder=(ROOT/'tools/reference/build_playlist_audio.py').read_text()
    assert "AREAS=['LT_NORMAL','LT_WATER','LT_UNDER_GROUND','LT_CASTLE','LT_COIN_HEAVEN','LT_INTRO','STAR']"in builder
    assert "for spec in p['types'].values():"in builder
    for name in names:bindings[name]=H((ROOT/name).read_bytes())
    return dict(passed=True,original_playlist_stream_segments=len(catalog),
        actual_current_pointer_records_into_playlist=sum(base<=r<base+len(original)for r in roots),
        unused_authored_tracks=unused,unused_authored_track_bytes=sum(r['bytes']for r in unused),
        reason='Capture/builder iterates all playlist types, including LT_PIPE_BONUS, but runtime tables contain seven explicitly named areas and seven events, omitting that separate role. The complete authored segment walk matches every original source asset byte and only these two segments lack a current root.')


def reader_constraints(raw,bindings):
    import check_shared_ff_hot_draw_ingress_1203 as Ingress
    import check_shared_empty_sfx_mix_1202 as T
    target_banks={42,43,44,50,51,*range(103,112)}
    e=Ingress.e_domain(raw) # Fresh exact current all128 PRG E-store/data-alias census.
    assert not target_banks&set(e['admitted_E_physical_banks'])
    rda=[]
    for name,count,bo,ho in Ingress.Residency.RDA_TABLES:
        for i in range(count):rda.append((name,i,raw[bo+i]&127,raw[ho+i]))
    assert len(rda)==224 and not any(r[2]in target_banks for r in rda)
    table=raw[16+79*8192:16+80*8192];public=[]
    for i in range(144):
        kind=table[0x1975+i];tag=table[0x1a33+kind]
        pc=table[0x18e5+i]|table[0x1a05+kind]<<8
        assert tag&127 not in target_banks
        public.append((i,tag,pc))
    bundle=T.W.Symbols.bundle();segments=[]
    for bank in sorted(target_banks):
        lo=16+bank*8192;hi=lo+8192
        owner=[q for q in bundle['segs'].values()if q.get('ooffs')and lo<=int(q['ooffs'],0)<hi]
        expected=f'"XG_MUSIC_{bank:02X}"'if bank<100 else f'"X5_FULL_MUSIC_{bank-100:02X}"'
        assert len(owner)==1 and owner[0]['name']==expected
        assert int(owner[0]['start'],0)==0xa000 and int(owner[0]['size'],0)==8192
        segments.append(dict(physical_bank=bank,segment=owner[0]['name'],bytes=8192,
            actual_current_fullbank_SHA256=H(raw[lo:hi]),pure_declared_stream_asset=True))
    # This source capsule is exact but is only a named graphics publication
    # complement, not a blanket proof of every synthesized C-register value.
    art=T.W.location(bundle,'DwResidentGraphicsBanks');values=raw[art:art+18]
    assert not target_banks&set(v&127 for v in values)
    for path in(Path(Ingress.__file__),Path(Ingress.Residency.__file__),
        ROOT/'src/mmc5.s',ROOT/'src/samus.s',ROOT/'src/smb2_roster_audio.s',
        ROOT/'src/smb2_roster_audio_writers.inc',ROOT/'src/cv3_dmc_complete.s',
        ROOT/'src/cv3_dmc_owner.inc',ROOT/'src/bass_source_sfx.s',ROOT/'src/remaining_audio.s',
        ROOT/'smb1base-mmc5-expanded.cfg'):
        bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    return dict(passed=True,scope='Actual source-owned music segments, all66 song roots, registered public144/RDA224 and current complete E/DMC publisher census. Initialized original source APIs only, not arbitrary synthesized mapper or SMC corruption.',
        source_owned_segments=segments,RDA_descriptor_count=224,RDA_targets_in_candidate_banks=0,
        RDA_record_SHA256=H(json.dumps(rda,separators=(',',':')).encode()),public_entries=144,
        public_entries_in_candidate_banks=0,public_descriptor_SHA256=H(json.dumps(public,separators=(',',':')).encode()),
        current_E_and_DMC_mapping=e,existing_DMC_cannot_read_candidate_banks_through_E=True,
        named_resident_graphics_table_hex=values.hex(),named_resident_graphics_target_banks=sorted(set(v&127 for v in values)),
        remaining_before_global_grant=['Confirm no additional initialized non-RDA A/C data borrower or imported sample-window alias of the exact proposed reclaimed spans. The ordinary stream decoder only reads these banks through the66 roots, but pure linked data alone does not prove every unrelated pointer producer. Root must review this admitted-source ownership contract before any patch.'])


def canonical_packet_and_borrowers(raw,readers,bindings):
    """Fresh finite source-entry/publisher census; no speculative raw decoding."""
    import check_shared_ff_gate_funding_readers_1203 as Authority
    import check_shared_ff_body_readers_1203 as Music
    import check_shared_empty_sfx_mix_1202 as T
    private=Authority.Private.inspect(raw)
    target_banks={q['physical_bank']for q in readers['source_owned_segments']}
    domains=[('all_current_native_PRG',raw[16:1048592]),('all_current_CHR_source',raw[1048592:])]
    domains += [(f'current_decoded_Prince_role{i}',q)for i,q in enumerate(private['chunks'])]
    ledgers=[]
    for name,blob in domains:
        far=[];literal=[]
        for i in range(len(blob)-14):
            if(blob[i]==blob[i+5]==blob[i+10]==0xa9
                and blob[i+2:i+5]==bytes.fromhex('8d6c01')
                and blob[i+7:i+10]==bytes.fromhex('8d6d01')
                and blob[i+11]&127 in target_banks
                and blob[i+12]in(0x20,0x4c)
                and blob[i+13:i+15]in(bytes.fromhex('5a01'),bytes.fromhex('2cfe'))):
                far.append((i,blob[i+11],blob[i+1]|blob[i+6]<<8))
        for bank in target_banks:
            for suffix in('8d45018d1551','8da17d8d1651','8d1551','8d1651','20c280'):
                pattern=b'\xa9'+bytes([bank|128])+bytes.fromhex(suffix)
                pos=0
                while(at:=blob.find(pattern,pos))>=0:literal.append((at,bank,suffix));pos=at+1
        assert not far and not literal,(name,far,literal)
        ledgers.append(dict(domain=name,bytes=len(blob),SHA256=H(blob),canonical_far_setups=far,
            literal_A_C_mapper_or_80C2_borrow_setups=literal))
    # Actual initialized root construction: four selector-index tables and
    # their compact record loader. No historical symbol-table offset guess.
    bundle=T.W.Symbols.bundle();reader_code=raw[16+38*8192:16+39*8192]
    calls=[]
    for base in(0xc000,0xc03f,0xc07e,0xc0bd):
        pattern=b'\xbd'+base.to_bytes(2,'little')+bytes.fromhex('20c2c1')
        hits=[i for i in range(8192-len(pattern)+1)if reader_code[i:i+len(pattern)]==pattern]
        assert len(hits)==1
        calls.append(dict(index_table_PC=base,caller_PC=0xc000+hits[0],bytes=pattern.hex()))
    assert reader_code[0xb33:0xb35]==bytes.fromhex('a000')
    assert reader_code[0xb12:0xb16]==bytes.fromhex('a000b1de')
    # Delivered RawByte inherits Y0 fromLzByte; macro-only direct read has
    # its separate local LDY0. RawByte wraps the typed A-stream pointer and
    # advances hardware5115 only; preserve the existing shadow convention.
    rawbyte=bytes.fromhex('b1deaae6ded017e6dfa5dfc9c0d00fa9a085dfee396fad396f09808d15518a60')
    assert reader_code[0xba4:0xba4+len(rawbyte)]==rawbyte
    assert bytes.fromhex('c9c0')in rawbyte and bytes.fromhex('a9a085df')in rawbyte
    assert bytes.fromhex('ee396f')in rawbyte and bytes.fromhex('8d1551')in rawbyte
    assert bytes.fromhex('8d1651')not in rawbyte and bytes.fromhex('8d1751')not in rawbyte
    outline=(ROOT/'src/player_outlines.s').read_text()
    assert 'lda CurrentBankC\n  cmp OutlineSourceBank'in outline
    assert 'lda R0+1\n  cmp #$c0'in outline and 'cmp #$e0'in outline
    # Native descriptor data and outline caches inherit their coherent ART
    # maps; they do not treat the currently mapped music A stream as C-art.
    # All registered raw-ROM page providers are covered by the fresh224-row
    # RDA census above. Native guest code/data sources are their own linked
    # original segments; these14whole segments contain only declared music.
    paths=[Path(Authority.__file__),Path(Authority.Private.__file__),Path(Music.__file__),
        ROOT/'src/player_outlines.s',ROOT/'src/expanded.s',ROOT/'src/gradius_audio.s',
        ROOT/'src/music_drivers/audio.s',ROOT/'src/sound_test.s',
        ROOT/'src/smb2_roster_audio.s',ROOT/'src/rogue_dawn_audio_reader_v6.s']
    for path in paths:bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    return dict(passed=True,canonical_and_literal_domains=ledgers,
        native144_and_RDA224_references_in_reclaimed_banks=0,
        private_loader_directory=dict(rows=[list(q)for q in private['rows']],
            cookie=private['cookie'].hex(),carrier='Exact47 declaredCHR pages, authenticated current bootstrap/descriptor/cookie, not nativePRG banks43/44/50/51/103..111',
            physical_CHR_pages=list(Authority.Private.PAGES),used=private['used'],
            decoded_roles_SHA256=[H(q)for q in private['chunks']],
            code_loader='Current loader layout() authenticates bootstrap/code before using its four shifted descriptor offsets; extract reads only those exact PPU-backed source roles. No whole-tree recovery.'),
        compact_music_pointer_loaders=calls,
        RawByte=dict(bank=38,PC=0xcba4,bytes=rawbyte.hex(),SHA256=H(rawbyte),
            source_pointer='Only current DE/DF + AudioBank record/loop publication. Y0; stream boundary and freshhistory proven for all66 records.',
            LzByte_Y0_PC=0xcb33,macro_direct_Y0_PC=0xcb12,A_hardware_map_only=True,no_C_or_E_map=True),
        initialized_borrower_induction=[
            'All14reclaimed source segments are exclusively linked XG/X5 music assets, byte-exact against actual4163. They expose no native/PPU/private callable code or nonmusic directory field.',
            'Current canonical SFC/public144/private4/code-image literal bank publications contain no claimant to these14 nativeROM banks. Numeric operand/data triples are not promoted into fabricated executable edges.',
            'All224 initialized RDA page roots and the actual18-row resident ART publisher table exclude these14 banks. Native/private descriptors retain their existing initialized valid-pose/index and coherent ART-map ABI; saved bank/pointer restores reproduce that prior typed view.',
            'A song record is the only declared typed source of these nativeROM banks. Its current RawByte is A-only; neither borrowing C/E nor an imported CPU executing a C-linked native segment changes that into a C/E music-data alias.',
            'Every actual E/DMC publisher/helper/lookup is freshly bound by the full current source census; no existing sample E view uses these14banks. C-resident imported drivers keep their own declared source/data maps; no literal borrower to these14banks exists in any current native/CHR/decodedPrince code image.',
            'Outline caches key their existing descriptor plusCurrentC and admit only nativeC000..<E000 art. They consume the preceding typed ART view, not arbitrary A-music pointers.'],
        admitted_source_ownership_complete=True,
        excluded_domains=['Arbitrary synthesized mapper values, corruptSMC/pointer/index, malformed music/pose/record stream, entering rawdata/interiors as code, or importing an old savestate retaining a pre-relocation music cursor.'],
        outstanding_runtime_and_permission='This qualifies the source-owned funding proposal within current initialized source APIs; Root must review/grant isolated composition, then separately qualify relocated/repacked runtime/mapper/APU/cold/ownership/ISR/native behavior. No runtime funding lease, bank edit or installation is implied.')


def subset_and_Parodius(records,bindings):
    pos=lambda n:dict(physical_bank=(n-16)//8192,PC=f'{0xa000+((n-16)&8191):04X}')
    group=[records[i]for i in range(32,37)]
    assert all(a['file_half_open'][1]==b['file_half_open'][0]for a,b in zip(group,group[1:]))
    savings=sum(r['savings']for r in group);assert savings==2110
    start=group[0]['file_half_open'][0];end=group[-1]['file_half_open'][1]
    cursor=start+savings;subset=[]
    for row in group:
        length=row['optimal_same_codec_bytes']
        subset.append(dict(id=row['id'],old_half_open=row['file_half_open'],new_half_open=[cursor,cursor+length],
            old_root=pos(row['file_half_open'][0]),new_root=pos(cursor),savings=row['savings'],
            new_encoded_SHA256=row['repacked_SHA256'],decoded_SHA256=row['decoded_SHA256'],uses=row['uses']))
        cursor+=length
    assert cursor==end and all(r['old_root']!=r['new_root']for r in subset)
    assert pos(start)==dict(physical_bank=103,PC='B17C')and pos(start+savings)==dict(physical_bank=103,PC='B9BA')
    bass=records[13];right=bass['file_half_open'][1]-bass['optimal_same_codec_bytes']
    assert bass['savings']==105 and pos(right)==dict(physical_bank=44,PC='A966')
    path=ROOT/'docs/qa/character-music-audit-components-1203.json';blob=path.read_bytes()
    assert H(blob)=='d730f44f0ff67a543cd5afbe886f2d27d4f4f7695b41b8102724e81cd15e4866'
    bindings[path.relative_to(ROOT).as_posix()]=H(blob)
    component=json.loads(blob)['components']['Parodius'];new_streams=[]
    for theme in component['themes']:
        for row in theme['compiled_streams']:
            old=bytes.fromhex(row['data']);assert len(old)==row['packed_bytes']and H(old)==row['SHA256']
            decoder=LZ(old,0);plain=bytes(decoder.byte()for _ in range(row['raw_bytes']))
            assert decoder.pos==len(old)and not decoder.remaining
            packed=repack(plain)
            new_streams.append(dict(name=theme['name'],kind=row['kind'],old=len(old),new=len(packed),
                savings=len(old)-len(packed),raw_token_SHA256=H(plain),new_SHA256=H(packed),fits_old_2301B_prefix=len(packed)<=2301))
    assert new_streams[0]['new']==2316 and not new_streams[0]['fits_old_2301B_prefix']
    return dict(proposal_only=True,runtime_funding_lease_qualified=False,
        five_consecutive_streams_right_aligned=dict(records=subset,bytes_freed=savings,
            source_half_open=[start,end],freed_half_open=[start,start+savings],
            freed_native_span='physical67:B17C..<B9BA',exact_five_unique_root_retargets=True,
            all_other_source_record_roots_unchanged=True,decoder_and_RAM_unchanged=True),
        optional_additional_Bass13=dict(old_half_open=bass['file_half_open'],new_half_open=[right,bass['file_half_open'][1]],
            old_root=pos(bass['file_half_open'][0]),new_root=pos(right),new_encoded_SHA256=bass['repacked_SHA256'],
            decoded_SHA256=bass['decoded_SHA256'],savings=105,expanded_free_prefix='physical2C:A000..<A966 (2406B)'),
        new_Parodius_same_codec_sizing=new_streams,
        all_three_geometry_original_component_streams=dict(
            E_mirror='Wholephysical2B onlyafter unchangedBasscastle relocation; preserve currentfixedE127 code/vectors and allFE11+islands. Root/Prince independently own sample-slot permission/adapter.',
            fixed_E_sample_slot_capacity=3281,new_sample_bytes=1281,adapter_bytes=448,table_bytes=18,Pentarou_loop_bytes=1496,
            sample_slot_spare=38,
            other_data=[dict(span='physical2A:A819..<C000',capacity=6119,streams=['SharedOctopusTwinBeeLoop2425','TwinBeeIntro2528'],spare=1166),
                dict(span='physical2C:A000..<A966 (requires optionalBass13)',capacity=2406,streams=['OctopusIntro2353'],spare=53),
                dict(span='physical67:B17C..<B9BA (fiveKirby/Meta-family record repacks)',capacity=2110,streams=['PentarouIntro1696'],spare=414)],
            relocated_Bass_castle_destination_spare=532,
            live_recompressed_records=6,additional_unchanged_relocated_records=1,
            no_source_content_removed=True,
            route_acquire_finish_hook_and_persistent_DMC_safety='Not granted or qualified by this sizing proposal; all remain with Root/Prince integration.'),
        geometry_limit='Five full-roster repacks alone provide enough totalbytes but do not make2353B Octopus intro fit2301B old2Cprefix. Evenoptimal newOctopus intro is2316, still15B too large. OptionalBass13 repack closes that exact fragment constraint withoutnewcodec orRAM.')


def study(raw):
    raw=bytes(raw)
    if H(raw)==C.PARENT:raw=C.compose(raw)
    assert H(raw)==C.CANDIDATE
    off=lambda bank,pc:16+bank*8192+(pc&8191)
    at=off(38,0xc000);rows=raw[at:at+252]
    banks=raw[at+252:at+318];low=raw[at+318:at+384];high=raw[at+384:at+450]
    assert len(set(rows))==66 and max(rows)==65
    roots=[off(b,l|h<<8)for b,l,h in zip(banks,low,high)]
    assert len(set(roots))==66
    bindings={};assets=[]
    for family,first,pattern,count in(('expanded',39,'playlist',20),('full-roster',100,'full',16)):
        for j in range(count):
            path=ROOT/f'audio/{family}/{pattern}-{j:02x}.bin';blob=path.read_bytes()
            start=off(first+j,0xa000)
            if first+j!=57:assert raw[start:start+len(blob)]==blob,(family,j)
            else:
                # The source-owned GroundLoop transform is exactly the declared1132B.
                lo=0x174c;hi=0x1bb8
                assert raw[start:start+lo]==blob[:lo]and raw[start+hi:start+len(blob)]==blob[hi:]
            bindings[path.relative_to(ROOT).as_posix()]=H(blob)
            assets.append(dict(path=path.relative_to(ROOT).as_posix(),start=start,end=start+len(blob),bytes=len(blob)))
    for name,pc in(('scrooge-intro',0xa000),('scrooge-loop',0xa029)):
        path=ROOT/f'audio/expanded/{name}.bin';blob=path.read_bytes();start=off(7,pc)
        assert raw[start:start+len(blob)]==blob
        bindings[path.relative_to(ROOT).as_posix()]=H(blob)
        assets.append(dict(path=path.relative_to(ROOT).as_posix(),start=start,end=start+len(blob),bytes=len(blob)))
    records=[];occupied=[];seen_encoded={};seen_decoded={};started=time.monotonic()
    for identity,start in enumerate(roots):
        uses=[dict(table=t,family=j//7+6,role=j%7)for t in range(4)for j in range(63)if rows[t*63+j]==identity]
        kind='ground'if identity==39 else('mask'if banks[identity]>=100 else'legacy')
        stream,parsed=parse(raw,start,kind);old=raw[start:stream.pos]
        new=repack(bytes(stream.output))
        assert len(new)<=len(old)
        extra=369 if kind=='ground'else 0
        if kind=='ground':
            assert len(old)==735 and stream.pos==off(57,0xba2b)
        occupied.append((start,stream.pos+extra))
        alias=seen_encoded.get(new);decoded_alias=seen_decoded.get(bytes(stream.output))
        seen_encoded.setdefault(new,identity);seen_decoded.setdefault(bytes(stream.output),identity)
        records.append(dict(id=identity,bank=banks[identity],PC=f'{(low[identity]|high[identity]<<8):04X}',
            file_half_open=[start,stream.pos],owned_auxiliary_bytes=extra,codec=kind,uses=uses,
            old_compressed_bytes=len(old),decoded_token_bytes=len(stream.output),optimal_same_codec_bytes=len(new),
            savings=len(old)-len(new),old_SHA256=H(old),repacked_SHA256=H(new),decoded_SHA256=H(stream.output),
            encoded_alias_of=alias,decoded_alias_of=decoded_alias,**parsed))
        if(identity+1)%16==0:print('MUSIC_REPACK_PROGRESS '+json.dumps(dict(records=identity+1,elapsed=round(time.monotonic()-started,2))),flush=True)
    for index,(lo,hi)in enumerate(occupied):
        assert not any(max(lo,a)<min(hi,b)for a,b in occupied[index+1:]),'No authored stream interiors alias'
    uncovered=[]
    for asset in assets:
        for lo,hi in gaps(asset['start'],asset['end'],occupied):
            uncovered.append(dict(path=asset['path'],file_half_open=[lo,hi],bytes=hi-lo,SHA256=H(raw[lo:hi]),
                note='Not reached by any of66 current song roots. This alone is NOT global code/data/RDA non-reader proof.'))
    authored=source_orphans(raw,roots,bindings)
    readers=reader_constraints(raw,bindings)
    canonical=canonical_packet_and_borrowers(raw,readers,bindings)
    readers['remaining_before_global_grant']=[]
    readers['source_contract_closure']=canonical
    castle=records[12]
    assert castle['bank']==42 and castle['PC']=='A819'and castle['old_compressed_bytes']==8034
    destination=authored['unused_authored_tracks'][1]['file_half_open']
    assert destination[1]-destination[0]==8566>=8034
    relocation=dict(study_only=True,source_record=12,source_half_open=castle['file_half_open'],bytes=8034,
        destination_half_open=[destination[0],destination[0]+8034],unchanged_encoded_bytes=True,
        exact_record_uses=castle['uses'],source_record_SHA256=castle['old_SHA256'],
        entire_freed_bank=dict(physical_bank=43,bytes=8192,
            justification='Original1915B prefix belongs only to record12; remaining6277B is authored unselected Bass16. Move record12 whole, then this entire declared music bank has no current song-root reader.'),
        secondary_stream_space=dict(physical_bank=44,PC_half_open=[0xa000,0xa8fd],bytes=2301),
        no_same_codec_recompression_required_for_this_plan=True,
        current_runtime_modified=False,root_approval_required_before_any_bank_edit=True)
    subsets=subset_and_Parodius(records,bindings)
    for name in('src/expanded_audio.s','src/expanded_music.inc','src/full_roster_music.inc',
        'tools/reference/build_playlist_audio.py','tools/reference/build_new_roster_audio.py',
        'tools/reference/native_audio_frame_token_1110_v1.s','tools/audit/prove_native_audio_frame_token_1110_v1.py',
        'tools/audit/check_shared_ff_body_readers_1203.py',Path(C.__file__).relative_to(ROOT).as_posix(),
        Path(__file__).relative_to(ROOT).as_posix()):bindings[name]=H((ROOT/name).read_bytes())
    return dict(passed=True,study_only=True,qualified_runtime_funding_lease=False,
        source_owned_funding_proposal_qualified_within_initialized_APIs=True,ROM_files=0,Mesen=False,
        parent_SHA256=C.CANDIDATE,bindings=bindings,actual_song_roots=66,selector_rows=252,records=records,
        used_stream_bytes=sum(r['old_compressed_bytes']for r in records),
        new_same_codec_bytes=sum(r['optimal_same_codec_bytes']for r in records),
        same_codec_savings=sum(r['savings']for r in records),
        whole_compressed_stream_aliases=[r['id']for r in records if r['encoded_alias_of']is not None],
        occupied_auxiliary_bytes=sum(r['owned_auxiliary_bytes']for r in records),
        declared_source_asset_bytes=sum(r['bytes']for r in assets),uncovered_source_asset_ranges=uncovered,
        uncovered_source_asset_bytes=sum(r['bytes']for r in uncovered),
        authored_orphan_proof=authored,source_reader_constraints=readers,
        whole_bank_relocation_geometry=relocation,
        subset_repack_and_Parodius_geometry=subsets,
        decoder_contract=dict(history_bytes=2048,match_distance_half_open=[1,2049],match_lengths_half_open=[3,35],
            flag_group_tokens=8,exact_decoded_tokens_preserved=True,no_added_RAM_or_decoder_required_for_repack=True,
            root_retarget_records=66,RawByte='A000..BFFF, wraps C000→A000 and advances physicalROM bank',
            immutable_macro_records='C38 C4B0..<C858; unchanged,222 typedrecords/32entryboundedstack',
            special_ground='Root39 retains735B compressed frameIDs +369B indexed voice data. The following28B are non-FF residual source bytes, NOT presumed padding. Indexed BA2B/BAC0/BB18 readers remain fixed; no relocation grant.'),
        required_before_any_mount=['Independent no-code/no-other-data/no-RDA reader closure for specific reclaimed intervals.',
            'Retarget exact66 source roots and preserve every macro pointer,bank-crossing byte and GroundLoop fixed tables.',
            'Preserve external caller/mixer state, source orderedAPU and SFX/pause/stop/ownership; qualify realchangedNMI timing and persistentDMC mapping.',
            'Keep all existing live nonmusic bank tails, especially playlist13 afterits6257B, untouched.'],
        elapsed_seconds=round(time.monotonic()-started,2))


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    result=study(C.Begin.ROM.read_bytes())
    if OUT.exists():
        prior=json.loads(OUT.read_bytes());assert prior['study_only']and not prior['qualified_runtime_funding_lease']
        result['superseded_owned_unqualified_study_SHA256']=H(OUT.read_bytes())
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with OUT.open('w',encoding='utf-8',newline='\n')as f:
        json.dump(result,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    print('MUSIC_REPACK_STUDY '+json.dumps(dict(passed=True,study_only=True,qualified_runtime_funding_lease=False,
        parent_SHA256=result['parent_SHA256'],roots=66,selectors=252,
        same_codec_savings=result['same_codec_savings'],authored_orphan_bytes=result['authored_orphan_proof']['unused_authored_track_bytes'],
        five_consecutive_record_savings=2110,optional_Bass13_savings=105,
        receipt_SHA256=H(OUT.read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),bytes=OUT.stat().st_size,
        bindings=len(result['bindings']),elapsed_seconds=result['elapsed_seconds']),separators=(',',':')),flush=True)
