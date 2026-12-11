"""Seal native SMB music admissions on the current Chip/Dale lineage."""
import json
from pathlib import Path

import compose_mario_music_current_1211 as C

ROOT=C.ROOT
OUT=ROOT/'build/mario-music-qualified-1211/receipt.json'
INPUTS={
 'mario-native-music-source-1211':'1b52315b4077765a5c80f004e8108748186e5cf1e27833794a98e9809b4e29b4',
 'mario-music-private-native-1211':'3427d381076e601d164dfcc4c32db095e499da3d437685878af8e2fab833662e',
 'mario-music-irq-source-1211':'b01fa3976b96ebe7003c7fd58152385e5ef315125ba58f95b1f3ff3a20a61e8a',
 'chip-music-qualified-1211':'f27420d3cc53339afd5ae2039a592faa575b6415e762500d782263f5b6f6ab0b',
}


def qualify(raw):
    evidence={};bindings={}
    for name,digest in INPUTS.items():
        path=ROOT/('docs/qa/'+name+'.json')
        assert C.H(path.read_bytes())==digest,('Frozen music evidence',name)
        q=json.loads(path.read_bytes());assert q['passed'],name
        evidence[name]=q;bindings[path.relative_to(ROOT).as_posix()]=digest
        for n,h in q.get('bindings',{}).items():
            p=Path(n);p=p if p.is_absolute()else ROOT/p
            assert C.H(p.read_bytes())==h,('Changed music dependency',n)
            bindings[str(p.resolve())]=h
    source=evidence['mario-native-music-source-1211']
    assert source['sealed'] and source['candidate_SHA256']==C.Mini.CANDIDATE
    assert source['primitive']['fallback_pairs']==12288
    assert source['primitive']['context_pairs']==32768
    assert source['cues']['total_pairs']==584 and len(source['foreign']['rows'])==5
    assert sum(r['complete_NMI_pairs']for r in source['foreign']['rows'])==60
    assert source['rejected_V_flag_stage']['rejected']
    irq=evidence['mario-music-irq-source-1211']
    assert irq['candidate_SHA256']==C.CANDIDATE and len(irq['rows'])==8
    vectors=sum(len(r['vectors'])for r in irq['rows'])
    assert vectors==624 and all(not v['result']['masked']for r in irq['rows']for v in r['vectors'])
    native=evidence['mario-music-private-native-1211']
    assert native['candidate_SHA256']==C.CANDIDATE and native['mode']=='candidate'
    assert [r['name']for r in native['cases']]==['MINI MARIO','SMB1 BOWSER','SMB3 BOWSER','ROGUE DAWN']
    for row in native['cases']:
        assert row['result']['passed'] and row['validation']['passed']
        assert row['result']['ROM_SHA256']==C.CANDIDATE
        assert row['result']['receipt']['script_RAM_writes']==0
    image,bridge=C.construction(raw)
    assert C.inverse(image)==raw and bridge['component_candidate']==source['candidate_SHA256']
    for path in (Path(__file__),Path(C.__file__),Path(C.Mini.__file__),Path(C.Chip.__file__)):
        bindings[path.relative_to(ROOT).as_posix()]=C.H(path.read_bytes())
    return dict(passed=True,source_qualified=True,qualification_complete=True,
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,bridge=bridge,bindings=bindings,
        evidence={n:dict(path='docs/qa/'+n+'.json',SHA256=h)for n,h in INPUTS.items()},
        new_original_music=['MINI MARIO','SMB1 BOWSER'],unchanged_music_controls=['SMB3 BOWSER','ROGUE DAWN'],
        counts=dict(fallback_pairs=12288,context_pairs=32768,full_NMI_pairs=644,
                    IRQ_vectors=624,native_openings=4),
        ROM_files=0,CPU_cases_replayed=0,new_RAM=0,
        scope='Native SMB soundtrack and existing SFX queue semantics for two new native fallback admissions, no SelectedCharacter rewrite. Source-funded407B A63 scheduler/context reassembly; exact current Chip composition, native opening paths and full-NMI/IRQ controls. No complete campaign, earned Fire Flower or full-tune waveform claim.',
        remaining=['Actual Downloads four-controller replay must match private before delivery.'])


if __name__=='__main__':
    q=qualify(C.Mini.ROM.read_bytes())
    OUT.parent.mkdir(parents=True,exist_ok=True);assert not OUT.exists()
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MARIO_MUSIC_QUALIFIED '+json.dumps(dict(passed=True,SHA256=C.H(OUT.read_bytes()),bindings=len(q['bindings']))),flush=True)
