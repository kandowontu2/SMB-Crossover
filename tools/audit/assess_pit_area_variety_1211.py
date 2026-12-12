"""Existing-project-only Pit/GB Pit score and MMC5 layout assessment.

No game/NSF soundtrack extraction, emulator, ROM output, git or publication.
The recovery archive index is read without restoring any indexed object.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

import compose_area_music_1211 as Area
import compose_ff_class_music_1211 as Classes

ROOT=Classes.ROOT
OUT=ROOT/'build/pit-area-variety-assessment-1211/receipt.json'
PIN='470ba0d6115bb0a65901cdf27979ecda68fb81e2bc1196ec0aefe0fca5ca756d'
H=lambda b:sha256(b).hexdigest()
off=Classes.off


def current470():
    raw=Classes.Joint.ROM.read_bytes()
    if H(raw)==PIN:return raw
    if H(raw)==Classes.PARENT:return Classes.compose(raw)
    raw=Area.parent();assert H(raw)==PIN
    return raw


def archived_pit_audio():
    path=ROOT/'build/_recovery/legacy-sources-2026-10-31.zip'
    with ZipFile(path)as archive:index=archive.read('index.json')
    rows=json.loads(index)
    candidates=[]
    for row in rows:
        name=row['path'].lower()
        if not('pit'in name or'icarus'in name):continue
        if not('audio'in name or'music'in name or name.endswith(('.nsf','.nsfe','.gbs'))):continue
        if not name.endswith(('.csv','.json','.nsf','.nsfe','.gbs','.bin','.s','.inc')):continue
        candidates.append(row)
    unique=defaultdict(list)
    for row in candidates:unique[(row['sha256'],row['bytes'])].append(row['path'])
    results=[]
    for (digest,size),names in unique.items():
        # Source .s/.inc copies contain art/host code, not a hidden score;
        # retain representative audio manifests/captures/container inputs.
        important=[n for n in names if n.lower().endswith(('.csv','.nsf','.nsfe','.gbs'))]
        if important:results.append(dict(SHA256=digest,bytes=size,paths=important[:4],aliases=len(names)))
    return dict(indexed_entries=len(rows),index_bytes=len(index),index_SHA256=H(index),matching_audio_named_entries=len(candidates),
        unique_capture_or_music_container_objects=results,objects_restored=0,
        scope='Index names/hashes only; no archive object was extracted or assumed to be a complete extra score.')


def main():
    image=current470();assert H(image)==PIN
    path=ROOT/'docs/qa/kirby-bank-lease-review-1211.json';authority=json.loads(path.read_bytes())
    assert H(path.read_bytes())=='04a9c786ae216440bdc29e2910f9d43203deccca6f4462808510d1c680182201'
    records={r['id']:r for r in authority['records']};placements={r['id']:r for r in authority['packing']['placements']}
    tables=[]
    for index,name in enumerate(('area_intro','area_loop','event_intro','event_loop')):
        values=list(image[off(38,0xc000+63*index):off(38,0xc000+63*index)+7])
        tables.append(dict(name=name,CPU=0xc000+63*index,records=values))
    assert tables[0]['records']==[0]*7 and tables[1]['records']==[38]*7
    assert tables[2]['records']==[48,48,49,49,48,49,0]
    assert tables[3]['records']==[48,48,49,49,48,49,38]
    active=[]
    for identity in (0,38,48,49):
        spec=placements[identity];lo,hi=spec['new_span'];assert H(image[lo:hi])==spec['SHA256']
        active.append(dict(id=identity,bytes=spec['bytes'],span=[lo,hi],SHA256=spec['SHA256'],
            decoded_SHA256=records[identity]['decoded_SHA256'],owners=records[identity]['owners'],uses=records[identity]['uses']))
    encoding_path=ROOT/'docs/reference/expanded-playlist-encoding.json';encoding=json.loads(encoding_path.read_bytes())
    pit=encoding['streams']['pit'];assert pit['verified_loop']['period']==2497
    # Inventory only project-local music containers. No external download or
    # cartridge is opened, and no new track is converted/captured.
    containers=[]
    for base in(ROOT/'reference',ROOT/'audio'):
        for source in base.rglob('*'):
            if source.is_file()and source.suffix.lower()in('.nsf','.nsfe','.gbs'):
                data=source.read_bytes();title=data[14:46].rstrip(b'\0').decode('latin1')if data[:5]==b'NESM\x1a'else None
                containers.append(dict(path=source.relative_to(ROOT).as_posix(),bytes=len(data),SHA256=H(data),title=title))
    assert not any('icarus'in(str(row['path'])+' '+str(row['title'])).lower()or'pit'in str(row['title']).lower()for row in containers)
    # Preserve the conservative whole FF47/48 reservation. The accepted DW
    # allocations are exactly inside the old source-owned free pool.
    free=[list(r['span'])for r in authority['packing']['remaining_free_fragments']]
    occupied=[(off(47,0xc000),off(49,0xa000))]
    occupied += [(r['offset'],r['offset']+len(r['after']))for r in Classes.Parent.plan()if r.get('source_pool')and r['bank']not in(47,48)]
    for a,z in occupied:
        next_free=[]
        for lo,hi in free:
            if z<=lo or hi<=a:next_free.append([lo,hi]);continue
            if lo<a:next_free.append([lo,a])
            if z<hi:next_free.append([z,hi])
        free=next_free
    archive=archived_pit_audio()
    bindings={str(p.resolve()):H(p.read_bytes())for p in(Path(__file__),path,encoding_path,
        ROOT/'tools/reference/build_playlist_audio.py',Path(Classes.__file__),Path(Area.__file__))}
    q=dict(passed=True,assessment_only=True,source_only=True,ROM_files=0,Mesen=False,git_or_publication=False,
        base_SHA256=PIN,bindings=bindings,identities=['PIT','GB PIT'],runtime_family=6,
        selector_tables=tables,current_scores=active,
        existing_distinct_looping_Pit_area_themes=1,current_Pit_encoded_intro_plus_loop_bytes=1146,
        current_Pit_capture=pit,prototype_limitations=encoding['limitations'],project_music_containers=containers,
        recovery_index=archive,
        verdict='Not viable as a selector-only five-theme original-Pit update using the existing verified score assets. All seven area slots resolve the same intro0/loop38; death/victory48/49 are shared fallback jingles, not four additional area themes.',
        future_conditional_stream_layout=dict(new_area_themes_required=4,new_streams_if_distinct_intro_plus_loop=8,
            new_streams_if_all_loop_from_start=4,reusable_retired_descriptor_ids=list(range(30,38)),
            descriptor_metadata_bytes=[12,24],area_selector_bytes=8,metadata_bytes_total=[20,32],
            deduplicate_identical_intro_loop_streams_only_after_source_loop_proof=True,
            new_driver_or_RAM_required_for_existing_codec=False,
            proposed_pairs={'water':[30,31],'underground':[32,33],'castle':[34,35],'bonus':[36,37]},
            preserve_current_normal_intro_star_and_events=True,
            caveat='Conditional descriptor reuse and new score data need a source/consumer proof; no physical grant is made.'),
        current_conservative_free_pool=dict(bytes=sum(hi-lo for lo,hi in free),fragments=free,
            largest_fragment=max(hi-lo for lo,hi in free),FF_whole_banks_reserved=[47,48],
            pending_Ryu_Tmnt_not_in470=True,new_four_score_sizes_unknown=True),
        sharing_effects='Family6 table edits also affect remaining Parodius area fallbacks. Pit/GB-only routing would require a separate selector gate/table. Shared records0/38 and48/49 must remain for their other consumers.',
        future_import_missing=['Four additional distinct Kid Icarus score assets or source-authorized conversion input.',
            'Authored five-area mapping and whether GB Pit intentionally shares NES themes or needs a separate Game Boy soundtrack.',
            'Complete intro/loop boundaries, DMC/voice provenance if applicable, and packed byte counts.',
            'Actual decoder/caller/transition/source and native checks for the final component.'],
        writer_stopped=True)
    for name,digest in bindings.items():assert H(Path(name).read_bytes())==digest
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PIT_AREA_ASSESSMENT '+json.dumps(dict(SHA256=H(OUT.read_bytes()),themes=1,free=q['current_conservative_free_pool'],archive_objects=len(archive['unique_capture_or_music_container_objects'])),separators=(',',':')),flush=True)


if __name__=='__main__':main()
