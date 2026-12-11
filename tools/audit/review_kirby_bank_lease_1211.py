"""Conditional current75bf Kirby retirement/repack and eight-bank lease review.

Only the one aggregate is written. No cartridge, retirement, host hook or bank
grant. Current encoded records are read once and hypothetical copies stay in
memory; their source-owned byte boundaries remain explicit.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Private

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/kirby-bank-lease-review-1211/receipt.json'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='75bf7fbc2786326bdb2a944aab3945360503dae6e470d57bdd6a7aa4eb583632'
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc=0xa000:16+8192*bank+(pc&8191)
LEASE=tuple(range(104,112))
PROTECTED=(100,101,115)
HOST=(off(102,0xb800),off(103))


def merge(spans):
    out=[]
    for a,z in sorted(spans):
        if a==z:continue
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],z))
        else:out.append((a,z))
    return out


def subtract(spans,removed):
    out=list(merge(spans))
    for a,z in merge(removed):
        nxt=[]
        for lo,hi in out:
            if z<=lo or hi<=a:nxt.append((lo,hi));continue
            if lo<a:nxt.append((lo,a))
            if z<hi:nxt.append((z,hi))
        out=nxt
    return out


def overlaps(a,z,b,y):return max(a,b)<min(z,y)


def get_docs():
    paths=dict(space=ROOT/'docs/qa/chip-music-shared-space-1204.json',
        ownership=ROOT/'docs/qa/music-storage-repack-proposal-1203.json',
        codec=ROOT/'docs/qa/music-storage-capacity-next-v2-1204.json',
        current=ROOT/'docs/qa/music-current-qualified-1211.json',
        Chip=ROOT/'docs/qa/chip-music-host-source-1211.json')
    docs={name:json.loads(path.read_bytes()) for name,path in paths.items()}
    assert H(paths['space'].read_bytes())=='82cfd3abadcada2d3f90bc04df0c881714b241e5d2415479e904562dbd919122'
    return docs,{p.relative_to(ROOT).as_posix():H(p.read_bytes()) for p in paths.values()}


def records(raw,docs):
    rows=docs['space']['layout']['all66_proposed_records'];source=docs['ownership']['records']
    assert len(rows)==len(source)==66
    table=raw[off(38,0xc0fc):off(38,0xc0fc)+198]
    selector=raw[off(38,0xc000):off(38,0xc0fc)]
    retired=[];result=[];all_uses=[]
    for row,old in zip(rows,source):
        identity=row['id'];a,z=row['file_half_open'];blob=raw[a:z]
        assert len(blob)==row['bytes'] and H(blob)==row['encoded_SHA256'],('Current encoded source',identity)
        bank=(a-16)//8192;pc=0xa000+((a-16)&8191)
        assert(table[identity],table[66+identity]|table[132+identity]<<8)==(bank,pc)
        owners=sorted({u['family'] for u in old['uses']})
        pure=bool(owners) and set(owners)<={13,14}
        if pure:retired.append(identity)
        for use in old['uses']:
            index=use['table']*63+(use['family']-6)*7+use['role']
            assert 0<=index<252 and selector[index]==identity
            all_uses.append(dict(record=identity,index=index,**use))
        result.append(dict(id=identity,bytes=len(blob),span=[a,z],root=[bank,pc],
            SHA256=H(blob),decoded_SHA256=row['decoded_SHA256'],owners=owners,
            conditional_retirement=pure,uses=old['uses']))
    assert len(all_uses)==252 and len({r['index'] for r in all_uses})==252
    assert retired==list(range(30,38))+list(range(62,66))
    assert sum(r['bytes'] for r in result if r['conditional_retirement'])==114032
    assert sum(1 for r in all_uses if r['record'] in retired)==56
    return result,all_uses,H(table),H(selector)


def cfg_review():
    text=(ROOT/'smb1base-mmc5-expanded.cfg').read_text()
    memories={m.group(1):dict(start=int(m.group(2),16),bytes=int(m.group(3),16),bank=int(m.group(4),16))
        for m in re.finditer(r'(?m)^\s*(\w+):\s*start\s*=\s*\$([\da-f]+),\s*size\s*=\s*\$([\da-f]+)[^\n]*?bank\s*=\s*\$([\da-f]+)',text,re.I)}
    segments=defaultdict(list)
    for name,memory in re.findall(r'(?m)^\s*(\w+):\s*load=(\w+),type=ro;',text):segments[memory].append(name)
    rows=[]
    for bank in (102,*LEASE):
        names=[n for n,m in memories.items() if m['bank']==bank]
        assert len(names)==1
        name=names[0];m=memories[name]
        assert m['start']==0xa000 and m['bytes']==8192
        assert segments[name]==[f'X5_FULL_MUSIC_{bank-100:02X}']
        rows.append(dict(physical_bank=bank,memory=name,declared_current_view='A',
                        segments=segments[name],bytes=8192))
    return dict(passed=True,banks=rows,nonmusic_declared_segments_in_proposed_banks=[],
        caveat='CurrentCFG is source ownership evidence; current exact contents are independently authenticated as field0 music records/fragments. ProposedruntimeC/E views require new source placements and explicit mapper hooks.')


def pack(rows,docs):
    spans=[tuple(r['span']) for r in rows]
    spans += [tuple(r['file_half_open']) for r in docs['space']['layout']['remaining_fragments']]
    pool=merge(spans)
    coverage=[]
    for bank in LEASE:
        a,z=off(bank),off(bank+1)
        n=sum(max(0,min(z,y)-max(a,b)) for b,y in pool)
        assert n==8192,('Unowned byte in proposed whole bank',bank,n)
        coverage.append(dict(bank=bank,bytes=n,encoded_record_ids=[r['id'] for r in rows if overlaps(a,z,*r['span'])]))
    retired={r['id'] for r in rows if r['conditional_retirement']}
    protected=[(off(b),off(b+1)) for b in PROTECTED]
    fixed={29,39,47}
    fixed.update(r['id'] for r in rows if any(overlaps(*r['span'],a,z) for a,z in protected))
    assert not fixed&retired
    remaining=[r for r in rows if r['id'] not in retired]
    removed=protected+[(off(b),off(b+1)) for b in LEASE]+[HOST]
    removed += [tuple(r['span']) for r in rows if r['id'] in fixed]
    available=subtract(pool,removed)
    # One byte at each final pool edge prevents a terminal raw-byte cursor
    # publishing an excluded next bank at an exact8KiB endpoint.
    guarded=[(a,z-1) for a,z in available if z-a>1]
    free=list(guarded);placements=[]
    for row in sorted((r for r in remaining if r['id'] not in fixed),key=lambda r:(-r['bytes'],r['id'])):
        n=row['bytes'];fits=[(z-a-n,i) for i,(a,z) in enumerate(free) if z-a>=n]
        assert fits,('Contiguous remaining-record pack failed',row['id'],n)
        _,i=min(fits);a,z=free[i];free[i]=(a+n,z)
        placements.append(dict(id=row['id'],old_span=row['span'],new_span=[a,a+n],bytes=n,
            new_root=[(a-16)//8192,0xa000+((a-16)&8191)],SHA256=row['SHA256']))
    for row in remaining:
        if row['id'] in fixed:placements.append(dict(id=row['id'],old_span=row['span'],new_span=row['span'],
            bytes=row['bytes'],new_root=row['root'],SHA256=row['SHA256'],retained_fixed=True))
    placements.sort(key=lambda r:r['id'])
    assert len(placements)==54
    for p in placements:
        assert not any(overlaps(*p['new_span'],off(b),off(b+1)) for b in LEASE)
        assert not overlaps(*p['new_span'],*HOST)
    moved=[p for p in placements if p['old_span']!=p['new_span']]
    return dict(passed=True,conditional_only=True,whole_bank_coverage=coverage,
        source_pool_bytes=sum(z-a for a,z in pool),protected_whole_banks=list(PROTECTED),
        protected_record_ids=sorted(fixed),retired_record_ids=sorted(retired),retired_bytes=114032,
        retained_records=54,retained_bytes=sum(r['bytes'] for r in remaining),
        placements=placements,moved_records=len(moved),retained_fixed_records=len(fixed),
        available_contiguous_pool_before_pack=[list(r) for r in guarded],
        remaining_free_fragments=[dict(span=[a,z],bytes=z-a) for a,z in free if a<z],
        spare_source_pool_bytes=sum(z-a for a,z in free),terminal_cursor_guard_bytes=len(available),
        host_proposal=dict(bank=102,CPU_half_open=[0xb800,0xc000],file_half_open=list(HOST),bytes=2048,
            current_sole_owner_record_ids=[r['id'] for r in rows if overlaps(*r['span'],*HOST)]),
        descriptor_updates=[dict(id=p['id'],bank_byte=0xc0fc+p['id'],low_byte=0xc13e+p['id'],high_byte=0xc180+p['id'],
                                 new_root=p['new_root']) for p in moved],
        no_recompression_or_encoded_byte_edits=True,
        constructor_rule='Snapshot all current encoded records before copying, apply this contiguous relocation atomically, and update allthree descriptorbytes per movedID. Leave selectorIDs unchanged. Preservefixed29/39/47 envelopes andall100/101/115 bytes; no streamcrossesleased104..111 orhostslot. Only after newRaw13hostroute isqualified may all12Kirbyrecords/56selectoruses be retired.')


def readers(raw,pool):
    def owner(at):return any(a<=at<z for a,z in pool)
    public=[];q=raw[off(79):off(80)]
    for i in range(144):
        ix=q[0x1975+i];tag=q[0x1a33+ix];target=q[0x18e5+i]|q[0x1a05+ix]<<8
        if tag&127 in (102,*LEASE):public.append([i,tag,target])
    rda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            if raw[bo+i]&127 in (102,*LEASE):rda.append([kind,i,raw[bo+i],raw[ho+i]])
    assert not public and not rda
    chunks,layout,cookie,used=Private.extract(raw)
    domains=[('PRG',raw[16:1048592],16),('CHR',raw[1048592:],1048592)]
    domains += [(f'private{i}',bytes(b),None) for i,b in enumerate(chunks)]
    leads=[]
    for name,data,base in domains:
        for tag in (0xe6,*range(0xe8,0xf0)):
            for suffix in ('205a01','4c5a01','205d01','4c5d01','4c2cfe','20c280','4cc280','20c580','4cc580'):
                pattern=bytes((0xa9,tag))+bytes.fromhex(suffix);pos=0
                while (pos:=data.find(pattern,pos))>=0:
                    at=None if base is None else base+pos
                    leads.append(dict(domain=name,offset=pos,file=at,tag=tag,suffix=suffix,
                        encoded_music_data=at is not None and owner(at)));pos+=1
    unclassified=[r for r in leads if not r['encoded_music_data']]
    assert not unclassified,('Newbank code/map ingress candidate requires source classification',unclassified)
    return dict(passed=True,public144_targets_in_proposed_banks=public,RDA224_in_proposed_banks=rda,
        canonical_literal_SFC_or_map_helper_candidates=leads,unclassified_candidates=unclassified,
        decoded_private_roles_SHA256=[H(bytes(b)) for b in chunks],private_directory_cookie=cookie.hex(),
        current_E_view_domain=[43,119,120,125,127],
        old_nonmusic_reader_scope='Boundcurrentownershipproof: proposedbanksarewhollyauthenticatedrecorddata/fragments, CFGdeclaresonlyfullmusicassets, no public144/RDA224 targets orcanonicaltypedliteralSFC/map-helper publicationleadsoutsideencodedmusic. ActualdynamicApublications are registeredmusic roots/macros, inheritedvalidART/public/private/loaderdomains orlive saved-bank restores. No arbitrary synthesizedmapper/rawdataexecution/pointer contract.',
        remaining=['Actualjointconstructor must close newtypedE publishers andallreader/alias views afterdataretargeting.',
            'CurrentoldKirby/Metacursors anddescriptors cannotbe retired untilactualRaw13/17 ingress/lifecycle qualification; pre-relocation savestates areoutsideABI.'])


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    raw=ROM.read_bytes();assert H(raw)==PARENT
    docs,bindings=get_docs();rows,uses,tableH,selectH=records(raw,docs)
    pool=merge([tuple(r['span']) for r in rows]+[tuple(r['file_half_open']) for r in docs['space']['layout']['remaining_fragments']])
    packing=pack(rows,docs);reader=readers(raw,pool)
    for row in docs['Chip']['construction']['extents']:
        a=row['offset'];assert H(raw[a:a+row['bytes']])==row['after_SHA256'],('CurrentChipjournal',row['role'])
    exclusion=dict(Chip_banks=[dict(bank=b,SHA256=H(raw[off(b):off(b+1)])) for b in PROTECTED],
        Chip_C38_journal=[row for row in docs['Chip']['construction']['extents'] if row['bank']==38],
        Mini=dict(bank=63,CPU_half_open=[0xb448,0xb5df],bytes=407,SHA256=H(raw[off(63,0xb448):off(63,0xb5df)])))
    for path in (Path(__file__),Path(Residency.__file__),Path(Private.__file__),ROOT/'smb1base-mmc5-expanded.cfg',
        ROOT/'src/expanded_audio.s',ROOT/'src/full_roster_music.inc',ROOT/'src/mmc5.s',
        ROOT/'tools/audit/compose_mario_music_current_1211.py',ROOT/'tools/audit/compose_chip_music_standalone_1211.py'):
        bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    result=dict(passed=True,source_funding_review_only=True,runtime_lease_granted=False,retirement_granted=False,
        parent_SHA256=PARENT,ROM_files=0,Mesen=False,output_files=1,records=rows,
        exact66_current_descriptor_table_SHA256=tableH,exact252_selectors_SHA256=selectH,
        pure13_14_selector_uses=[r for r in uses if r['record'] in packing['retired_record_ids']],
        cfg=cfg_review(),packing=packing,reader_review=reader,protected=exclusion,
        proposed_roles=[dict(bank=b,raw_ROM_tag=b|128,view=('A' if b<108 or b==111 else 'C' if b==108 else 'E'),
            role=('Kirbyrawpages0..7' if b<108 else 'Ccore3680Bplusrawpage8D000..E000' if b==108 else 'typedcurrent127Eclone' if b in (109,110) else 'SMB3streamdictionary')) for b in LEASE],
        header=dict(bytes=raw[:16].hex(),mapper=((raw[7]&240)|(raw[6]>>4)),PRG_bytes=1048576,CHR_bytes=1048576,
            banks_before=128,banks_after=128,no_header_change_needed=True),
        E_view_consequences='109/110(rawED/EE)becomenewEviews; eachmustcopycompleteactualcurrent127includingreset/NMI/IRQvectorsandresidentcode, exceptqualifiedsamplepayload/status/universaltransports. OldE43/119/120/125/127remainliteral; noheader/mapper/PRGsizechange. Newrawtagsmustonlybeadmittedbynewownerprotocol, neveroldDMC/public/RDA/ARTinterpretedmetadata.',
        conditional_C38_funding=dict(retired_descriptor_ids=list(range(30,38)),
            candidate_three8B_spans=[[0xc11a,0xc122],[0xc15c,0xc164],[0xc19e,0xc1a6]],
            existing_Chip_guard_and_Mike_relay_literal=True,
            route_obligation='ActualRaw13(bothKirby/Meta)mustleaveoldcompressedroute atthefirstfamilycallbeforeall56oldaliascells; Raw17SMB3isnewseparateroute. TaildiscardmustcheckrealC856return/PHPframe; theotherfamilycalls/publiccallbacks requireexplicitadmissionclosure. IDs62..65remaindormantbuttheirsourcebytesretireonlyunderthesamerouteproof.'),
        needed_before_actual_retirement=['Actualnewhost/driver/mixer/Eowner/pause/resetandnewsourceentryproofs.',
            'Exactnewjointconstructor/inverse, allretainedencodedstreams anddescriptor/alias tableproof; freshregisteredUpdate/NMI/caller/IRQ/nativecontrols.',
            'Source-ownednewbankclone/public/private/RDA/Epublisheraliases andremainingreaders reviewedagainsttheactualcandidate, notthisgeometryproposal.'],
        bindings=bindings,writer_stopped=True)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('KIRBY_BANK_LEASE_REVIEW '+json.dumps(dict(passed=True,SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,
        banks=LEASE,retired=packing['retired_record_ids'],fixed=packing['protected_record_ids'],
        moved=packing['moved_records'],spare=packing['spare_source_pool_bytes'],pool=packing['source_pool_bytes'],
        runtime_lease=False),separators=(',',':')),flush=True)


if __name__=='__main__':main()
