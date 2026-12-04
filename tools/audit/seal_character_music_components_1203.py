"""Seal the completed current-route audit and isolated soundtrack components.

Does not grant host integration, ROM space, DMC maps or playback qualification.
Existing unsuccessful generic trials remain explicit; no completed data lost.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_ff_frame_cache_1203 as Cache
import port_parodius_ordered_music_1203 as P
import port_smb3_ordered_music_1203 as S

ROOT=P.ROOT;OUT=P.OUT;H=P.H


def route_status(name,row):
    source=row['source_path_classification']
    if source=='Kid Icarus':
        if name=='PIT':return 'source-game match'
        if name=='GB PIT':return 'franchise/cross-system sharing: intent review'
        return 'confirmed cross-game placeholder'
    if source=='Rygar':return 'source-game match'if name=='RYGAR'else'confirmed cross-game placeholder'
    if source=='DuckTales':return 'source-game match'if name=='SCROOGE MCDUCK'else'confirmed cross-game placeholder'
    if source=='Ninja Gaiden':return 'source-game match'if name=='RYU HAYABUSA'else'confirmed cross-game placeholder'
    if source=='StarTropics':return 'source-game match'if name=='MIKE JONES'else'confirmed cross-game placeholder'
    if source=='Mega Man10':return 'source-game match'if name=='BASS'else'franchise sharing: intent review'
    if source=='Contra/Zelda1/Castlevania1 native family':
        if name in('ZELDA II LINK','GRANT','SYPHA','ALUCARD'):return 'confirmed cross-game placeholder'
        return 'source-game native family'
    if source=='unclassified typed/native route':
        if name in('MARIO','LUIGI','TOAD','PEACH','SUPERMAAA MARIO','KAMIKAZE MARIO','CELESTE MARIO','MARIO THE TANK','MEGA GIANT MARIO'):
            return 'intentional native Mario-family sharing'
        if name=='SUNNY':return 'intentional native-SMB adaptation (source contract)'
        return 'typed/native path: authenticity not classified by this audit'
    return 'source-game family/shared same-game alternates'


def packed_sources(raw):
    from check_shared_ff_lease_ram_1203 import Readers
    w=Readers.C.Study.T.W;b=w.Symbols.bundle()
    report_path=ROOT/'reference/new-roster-audio/encoding-report.json';report=json.loads(report_path.read_bytes())
    assert report['roles']==['kirby','meta']and report['banks']==16 and report['bytes']==123285
    rows=[]
    for i in range(16):
        path=ROOT/f'audio/full-roster/full-{i:02x}.bin';data=path.read_bytes()
        at=w.location(b,f'X5MusicBank{i:02X}')
        assert raw[at:at+len(data)]==data
        rows.append(dict(path=path.relative_to(ROOT).as_posix(),SHA256=H(data),bytes=len(data),current_offset=at))
    assert sum(r['bytes']for r in rows)==report['bytes']
    macros=(ROOT/'src/full_roster_music.inc').read_text()
    assert macros.split('.macro FullXgAreaBanks\n',1)[1].split('.endmacro',1)[0].count('.bank(')==14
    return dict(passed=True,actual_native_all16_sources_equal=True,roles=report['roles'],rows=rows,
      report_SHA256=H(report_path.read_bytes()),macro_SHA256=H((ROOT/'src/full_roster_music.inc').read_bytes()),
      original_FF_SMB3_Parodius_Chip_TMNT_Darkwing_Zelda2_music_not_in_this_declared_payload=True,
      scope='Declared full-roster frame payload only; not a universal search through every ROM/private asset. Packed Xg families already serving their original games remain intact.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);args=p.parse_args()
    q=json.loads(args.output.read_bytes());audit=q['current_routing_audit']
    assert audit['passed']and len(audit['rows'])==len(audit['actual_101_native_menu_rows'])==101
    assert q['components']['Parodius']['passed']and q['components']['SMB3']['passed']
    # These tests bound original calls/data, not a linked host namespace.
    for c in q['components'].values():
        for p,h in c.get('bindings',{}).items():assert H((ROOT/p).read_bytes())==h,p
    lines=['Name | Post-Start owner | Actual current source path | Assessment',
           '--- | --- | --- | ---']
    placeholders=[];review=[];typed=[]
    for name,row in audit['rows'].items():
        status=route_status(name,row);row['assessment']=status
        lines.append(f"{name} | {row['postStart_raw']} | {row['source_path_classification']} | {status}")
        if status=='confirmed cross-game placeholder':placeholders.append(name)
        if 'review'in status:review.append(name)
        if status.startswith('typed/native'):typed.append(name)
    audit.update(human_readable_table='\n'.join(lines),confirmed_cross_game_placeholders=placeholders,
      franchise_or_cross_system_intent_review=review,remaining_typed_paths_to_classify=typed,
      same_game_alternate_sharing_not_counted_as_placeholder=True,
      caveat='Two actual NMI dispatch calls after genuine cold/Start prove reached source routes. They do not certify an entire soundtrack, event playlist, waveform, arbitrary mode or all future control flow.')
    raw=Cache.Begin.ROM.read_bytes()
    if H(raw)==Cache.CANDIDATE:raw=Cache.inverse(raw)
    assert H(raw)==Cache.PARENT
    q['packed_full_roster_provenance']=packed_sources(raw)
    # Independent exact packet integrity/codec replay, without repeating CPUs.
    chunks=set();packed_bytes=0
    for component in('Parodius','SMB3'):
        c=q['components'][component]
        rows=c['themes']if component=='Parodius'else c['roles'].values()
        for row in rows:
            for stream in row['compiled_streams']:
                data=bytes.fromhex(stream['data']);assert H(data)==stream['SHA256']
                old=P.unlz(data,stream['raw_bytes'])
                if component=='Parodius':P.decode(old)
                else:S.decode(old)
                packed_bytes+=len(data);chunks.add(data)
    q['space_prerequisite']=dict(no_ROM_space_granted=True,nominal_music_stream_bytes=packed_bytes,
      unique_music_stream_bytes=sum(map(len,chunks)),
      Parodius_source_sample_union_bytes=sum(x['end']-x['start']for x in q['components']['Parodius']['sample_data']),
      SMB3_source_sample_unique_bytes=len({p for r in q['components']['SMB3']['samples']for lo,hi in r['source_physical_half_open_spans']for p in range(lo,hi)}),
      persistent_DMC_E_map_or_mirror_bytes_not_included=True,
      code_and_descriptor_bytes_not_linked_or_budgeted=True,
      rule='Root must establish actual owned PRG/data/sample placement and E-window fixed-code/vector equivalence before mounting. Historical gap proposals are not current leases.')
    q['held_generic_trials']=[dict(family='Chip',passed=False,reason='No complete nonstack-sourceRAM/APU/map repeat within18k normal calls; no approximate loop accepted. Reuse retained original driver.'),
      dict(family='TMNT',passed=False,reason='A candidate nonstack-state repeat did not reproduce the next ordered source period. Stack/complete-state input classification needs repair; no TMNT stream qualified or mounted.')]
    q.update(passed=True,completed_component_packet_sealed=True,host_integration_qualified=False,
      installed=False,Mesen=False,ROM_files=0,source_only=True,writer_stopped_after_this_receipt=True,
      accepted_scope='Current101dispatch audit plus isolated Parodius3themes and original labelled SMB3all12roles. No runtime hookup, new RAM, source sample mirror or native waveform acceptance.',
      outstanding=['Port remaining games from their source drivers/data; all confirmed placeholders are listed.',
        'Parodius proper scene-bound area/event variants remain unfinished.',
        'Compile and qualify the prospective6502 decoder/hostcallbacks, ownership/pause/release/IRQ, sample maps and source-owned storage.',
        'Root integrates only after lag delivery, then performs its soleMesen/audio validation.'],
      finalizer_SHA256=H(Path(__file__).read_bytes()))
    args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_COMPONENT_SEALED '+json.dumps(dict(passed=True,receipt_SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,placeholders=len(placeholders),franchise_review=review,typed_unclassified=len(typed),space=q['space_prerequisite']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
