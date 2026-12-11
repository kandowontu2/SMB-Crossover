"""Combine focused Chip host, actual IRQ cuts and native original playback."""
import argparse
import json
from pathlib import Path

import compose_chip_music_standalone_1211 as C

ROOT=C.ROOT
OUT=ROOT/'build/chip-music-qualified-1211/receipt.json'
SOURCE=ROOT/'docs/qa/chip-music-host-source-1211.json'
IRQ=ROOT/'docs/qa/chip-music-irq-source-1211.json'
NATIVE=ROOT/'docs/qa/chip-music-private-native-1211.json'
CONTROLS=ROOT/'docs/qa/chip-music-controls-native-1211.json'
PREFIX=ROOT/'docs/qa/chip-music-controls-prefix-native-1211.json'


def qualify(source_sha,controls_sha):
    pins={SOURCE:source_sha,IRQ:'6e35a533b23a9c309c521f6cb624e56b6a1ed753d21e00d4adcb7a4efc76c692',
          NATIVE:'e56cc0e9c23245a4a870f1ac7ae984c720d7fa62455794d5d6601f19c38747ee',CONTROLS:controls_sha,
          PREFIX:'4d5eff9911a39600dd23a3656bed84d94a2ef6afda579f4a145310ac558d119b'}
    evidence={};bindings={}
    for path,digest in pins.items():
        assert C.H(path.read_bytes())==digest,('Frozen Chip input',path)
        q=json.loads(path.read_bytes())
        if path!=PREFIX:assert q['passed'],path
        evidence[path.name]=q
        bindings[path.relative_to(ROOT).as_posix()]=digest
        # Sealed host receipt is required to merge its historical pin delta
        # and all actual stage dependencies into a fresh current dictionary.
        for name,h in q.get('bindings',{}).items():
            p=Path(name);p=p if p.is_absolute()else ROOT/p
            assert C.H(p.read_bytes())==h,('Current Chip dependency',name)
            bindings[str(p.resolve())]=h
    source=evidence[SOURCE.name]
    assert source['source_host_qualified']
    assert source['construction']['candidate_SHA256']==C.CANDIDATE
    irq=evidence[IRQ.name]
    assert irq['candidate_SHA256']==C.CANDIDATE
    vectors=sum(sum(r['counts'].get('IRQ_'+str(v),0)for v in(0,128))for r in irq['rows'])
    assert vectors==1848 and len(irq['rows'])==2
    native=evidence[NATIVE.name]
    assert native['candidate_SHA256']==C.CANDIDATE and native['mode']=='candidate'
    assert [r['name']for r in native['cases']]==['CHIP','DALE']
    for row in native['cases']:
        assert row['result']['passed'] and row['original_source']['passed']
        assert row['original_source']['original_calls']==70
        assert row['original_source']['ordered_APU_writes']==460
    controls=evidence[CONTROLS.name]
    assert controls['candidate_SHA256']==C.CANDIDATE
    prefix=evidence[PREFIX.name]
    assert not prefix['passed'] and prefix['cases'][-1]['name']=='PENTAROU'
    failed=prefix['cases'][-1]['results']
    assert len(failed)==1 and failed[0]['mode']=='parent' and not failed[0]['result']['passed']
    assert 'Enemy entered empty profile' in failed[0]['result']['receipt']['reason']
    accepted=prefix['cases'][:-1]+controls['cases']
    assert len(accepted)==15 and all(r['passed']for r in accepted)
    for row in accepted:
        assert [v['mode']for v in row['results']]==['parent','candidate']
        audio=[v['result']['receipt']['audio']['frames']for v in row['results']]
        assert audio[0]==audio[1],('Unchanged native audio frames',row['name'])
    raw=C.Old.parent();image=C.compose(raw)
    bridge=C.qualify(raw)
    assert C.inverse(image)==raw and bridge['passed']
    for path in (Path(__file__),Path(C.__file__)):
        bindings[path.relative_to(ROOT).as_posix()]=C.H(path.read_bytes())
    return dict(passed=True,source_qualified=True,qualification_complete=True,
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,bindings=bindings,
        evidence={p.relative_to(ROOT).as_posix():h for p,h in pins.items()},
        ROM_files=0,CPU_cases_replayed=0,
        runtime='Original Rescue Rangers driver/data, real fixed mixer callbacks, selected14 Chip/Dale, area/event priorities, pause and ownership/borrowed-codec state restored.',
        IRQ_vectors=vectors,native_original_calls=140,native_original_APU_writes=920,
        native_unchanged_controls=[r['name']for r in accepted],
        self_contained_composer=bridge,
        retained_control_fixture_failure='Earlier Pentarou parent64-update autoscroll met an enemy. Fourteen other completed comparisons retained; Pentarou rechecked with its established32-update opening, all original roster/cadence/APU assertions retained.',
        scope='Focused original-driver state/APU calls, genuine cold/menu/Start, hostcue/lifecycle/ownership and nonChip-entry controls; actual normalNMI IRQ cuts plus native opening audio. No full campaign, full-tune peak or recursive audio-NMI theorem.',
        remaining=['Actual Downloads replay of Chip/Dale must match private before delivery.'],
        no_new_RAM=True,no_releases=True,no_backup_ROMs=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source-sha',required=True);ap.add_argument('--controls-sha',required=True)
    args=ap.parse_args();q=qualify(args.source_sha,args.controls_sha)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    assert not OUT.exists()
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CHIP_QUALIFIED '+json.dumps(dict(passed=True,SHA256=C.H(OUT.read_bytes()),bindings=len(q['bindings']))),flush=True)
