"""Consolidate the exact joint host's scoped source and native evidence."""
import json
from pathlib import Path

import compose_kirby_smb3_host_1211 as C
import run_kirby_smb3_music_native_1211 as Native
import run_kirby_water_music_native_1211 as Water

ROOT=C.ROOT
PIN='709e8aa39958852f7a8d52735baea0e33d2b43c77bb8a4e53ff056462774d0eb'
OUT=ROOT/'build/kirby-smb3-qualified-1211/receipt.json'
INPUTS={
 'mario-music-qualified-1211':'80b0259a2567f591095a2ffcb1cb750e28b8440a8733a9aaf6dbfde4ebbe0bee',
 'kirby-smb3-host-source-1211':'a89cfd2eab13176d38d29c735325fafa93e751271c6e369030ebc005bc645b6e',
 'kirby-smb3-irq-source-1211':'af3ecda5e9e6e71c9fcc900aa5f870395752dd7b6068bd9433426bcbaf7ca7cb',
 'kirby-voice-writer-source-1211':'d5b18adfb6b51ab143d7895b392192bfb2cc77ec8a54e207956cab59639c1b36',
 'kirby-smb3-final-host-native-1211':'99718632db41f70a5f551bc098c21d39ee438e553c08f2a41d1af8de11229281',
 'kirby-smb3-menu-native-1211':'d818238b6d3be012f66d0a63231876b27fb3572bc396dd51f0f4eaab26277c2a',
 'kirby-water-final-native-1211':'e351e012742b80b8209e4e6ab0bf65a810e187bd67949b916b5289a1c6b489e1',
 'kirby-smb3-cold-inverse-1211':'174bef888c8fbd7d903ca0a34c97ec43594d2bce2cc6abba47c5d079c5a28c8b',
 'kirby-smb3-legacy-native-reuse-1211':'139a60a96ecbc848139fc8290916814e06ac2a198f5b1a5c7652984021838db1',
}


def qualify(raw):
    evidence={};bindings={}
    for name,digest in INPUTS.items():
        path=ROOT/('docs/qa/'+name+'.json')
        assert C.H(path.read_bytes())==digest,('Frozen evidence',name)
        q=json.loads(path.read_bytes());assert q['passed'],name
        evidence[name]=q;bindings[str(path.resolve())]=digest
        for n,h in q.get('bindings',{}).items():
            p=Path(n);p=p if p.is_absolute()else ROOT/p
            assert C.H(p.read_bytes())==h,('Changed dependency',name,n)
            bindings[str(p.resolve())]=h
    source=evidence['kirby-smb3-host-source-1211']
    assert source['source_host_qualified'] and source['writer_stopped'] and source['candidate_SHA256']==PIN
    stages=source['stages'];core=stages['actual_core_cycles']
    assert core['passed'] and len(core['tracks'])==12
    assert sum(row['calls'] for row in core['tracks'])==35982
    assert sum(row['ordered_intents'] for row in core['tracks'])==118991
    assert stages['legacy_repack']['all54_observed']
    assert set(stages['host_lifecycle'])=={'KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER'}
    assert all(v['passed'] for v in stages['host_lifecycle'].values())
    budget=stages['source_seal']['nonrepeat_VRAM_stress_budget']
    assert budget['total']==29530 and budget['margin']==250 and budget['total']<budget['NTSC_bound']
    irq=evidence['kirby-smb3-irq-source-1211']
    assert irq['candidate_SHA256']==PIN and irq['complete'] and irq['writer_stopped']
    seeds=[v for n,v in irq['stages'].items() if n.endswith(('_normal','_paused'))]
    assert len(seeds)==8
    vectors=sum(sum(v['counts'].values()) for v in seeds)
    assert vectors==10494
    assert all(v['exact_native_audio_SMC_borrowed14ZP_live_stack_private_maps_and_resumed_IO'] for v in seeds)
    voices=evidence['kirby-voice-writer-source-1211']
    assert voices['candidate_SHA256']==PIN
    native=evidence['kirby-smb3-final-host-native-1211']
    menu=evidence['kirby-smb3-menu-native-1211']
    for q in (native,menu):
        assert q['candidate_SHA256']==PIN and q['mode']=='candidate'
        assert q['adapter_SHA256']==C.H(Path(Native.__file__).read_bytes())
    assert [v['name'] for v in native['cases']]==list(Native.NAMES)
    lag={}
    for row in native['cases']:
        v=row['result'];r=v['receipt']
        assert v['passed'] and v['ROM_SHA256']==PIN and r['script_RAM_writes']==0
        assert row['original_source']['passed']
        assert set(r['joint']['irq_lines'])=={'31'} and r['joint']['irq_calls']>0
        lag[row['name']]=r['native_lag_NMI']
    assert len(menu['cases'])==1 and menu['cases'][0]['result']['receipt']['characters']==37
    assert menu['cases'][0]['original_source']['original_calls']==1252
    water=evidence['kirby-water-final-native-1211']
    assert water['candidate_SHA256']==PIN and water['source_SHA256']==C.H(Path(Water.__file__).read_bytes())
    w=water['result']['receipt'];r=w['results'][0]
    assert w['water']['init_tracks']==[44] and w['water']['play_calls']>=5500
    assert w['water']['DMC_reads']==79030 and w['water']['DMC_starts']==342
    assert r['max_NMI_cycles']==26786 and r['IRQ_calls']==r['visible_scroll_writes']==0
    assert r['ticks']==r['nmis'] and w['water']['peak_play_call']==2049
    inverse=evidence['kirby-smb3-cold-inverse-1211']
    assert inverse['candidate_SHA256']==PIN and inverse['cold_before_import'] and inverse['exact_roundtrip']
    legacy=evidence['kirby-smb3-legacy-native-reuse-1211']
    assert legacy['candidate_SHA256']==PIN and len(legacy['rows'])==21
    assert legacy['changed_banks']==[108,109,110] and legacy['actual_foreign_fixture_bytes_reconstructed']
    image=C.compose(raw);assert C.H(image)==PIN and C.inverse(image)==raw
    for p in (Path(__file__),Path(C.__file__),Path(Native.__file__),Path(Water.__file__),
              Path(C.Relax.__file__),Path(C.Relax.V1.__file__),Path(C.Voices.__file__)):
        bindings[str(p.resolve())]=C.H(p.read_bytes())
    return dict(passed=True,source_qualified=True,qualification_complete=True,
        parent_SHA256=C.PARENT,candidate_SHA256=PIN,bindings=bindings,
        evidence={n:dict(path='docs/qa/'+n+'.json',SHA256=h) for n,h in INPUTS.items()},
        retirement_grant=dict(source_owned_Kirby_Meta_records=12,old_bytes=114032,
            physical_banks=list(range(104,112)),A102_host=[0xb800,0xc000],
            no_header_CHR_mapper_or_RAM_expansion=True,qualified_scope='Exact registered new music host and exclusive owned audio state only.'),
        counts=dict(original_calls=35982,ordered_intents=118991,retained_records=54,
                    IRQ_vectors=vectors,native_target_openings=7,menu_heroes=37,foreign_native_controls_retained=21),
        measured_lag_per64Main=lag,ROM_files=0,Mesen_rerun=False,
        scope='Original Kirby/Meta executable driver plus original SMB3 ordered music for all five SMB3 identities. Source-funded MMC5 layout, complete declared source cycles/cues, shared effects and owner lifecycle, typed IRQ state preservation, real opening/menu/sample timing and literal foreign-control reuse. Timing bound covers stated nonrepeat84/34-byte/palette/browser packets; no arbitrary repeat packet, complete campaign or all-powerup claim.',
        remaining=['Actual Downloads launch: all7 opening controller/result hashes and37-hero menu must match private.'])


if __name__=='__main__':
    q=qualify(C.parent());OUT.parent.mkdir(parents=True,exist_ok=True);assert not OUT.exists()
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JOINT_MUSIC_QUALIFIED '+json.dumps(dict(passed=True,SHA256=C.H(OUT.read_bytes()),bindings=len(q['bindings']))),flush=True)
