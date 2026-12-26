"""Read-only qualification of retained native observations and joined spans.

No emulator or candidate/source modification. Raw failed260-Main assertion
and initialization events stay literal; a separate compact qualified scope is
written only to the owned split aggregate.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json,os
import probe_celeste_dmc_candidate_1225 as BGM
import probe_celeste_gameplay_phase_1225 as GP
import compose_menu_audio_repairs_1225 as Joined
import plan_celeste_dmc_entry_1225 as Component
import study_card_music_bpl_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
KEY='EB8C_Celeste_observed_native_phase_1225'
H=lambda b:sha256(b).hexdigest()
compact=lambda q:json.dumps(q,separators=(',',':')).encode()


def apply(raw,rows,reverse=False):
    image=bytearray(raw);previous=0
    for r in sorted(rows,key=lambda r:r['offset']):
        at=r['offset'];a,b=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        assert previous<=at and len(a)==len(b)and image[at:at+len(a)]==a
        image[at:at+len(a)]=b;previous=at+len(a)
    return bytes(image)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Component.PIN
    records,_=Component.local_records(raw);image=Component.apply(raw,records)
    path=ROOT/'build/celeste-dmc-candidate-native-1225/receipt.json';blob=path.read_bytes();native=json.loads(blob)
    assert native['parent_SHA256']==Component.PIN and native['candidate_SHA256']==H(image)and native['passed']and native['receipt']['passed']
    assert native['source_SHA256']==H(Path(BGM.__file__).read_bytes())
    assert native['component_source_SHA256']==H(Path(Component.__file__).read_bytes())
    assert H(BGM.controller(image).replace('\n',os.linesep).encode())==native['script_SHA256']
    d=native['receipt']['diagnostic'];events=d['registers'];hosts=d['host_calls'];first=hosts[0]['cycle']
    assert len(hosts)==515 and d['NMI_entries']==d['NMI_returns']==516 and d['max_NMI_depth']==1
    assert d['end_frame']-d['settled_frame']>=512
    DAC=[e for e in events if e['kind']=='write'and e['address']==0x4011]
    assert len(DAC)==2 and all(e['physical_type']==47 for e in DAC)
    owners=[]
    for e,bank,pc,role in zip(DAC,(5,99),(0xb86c,0xa4e2),('Stoppedbrowser','SoundTestResetcoldinitialization')):
        assert e['physical_address']//8192==bank and e['PC']==pc+3 and e['value']==0 and e['cycle']<first
        assert image[Component.off(bank,pc):Component.off(bank,pc)+3]==bytes.fromhex('8d1140')
        owners.append(dict(role=role,instruction_PC=pc,callback_PC=e['PC'],physical_PRG=bank,event=e))
    # Physicaltype47 is mandatory: a numericalbank5alone couldbeWRAM5.
    native_after=[e for e in DAC if e['frame']>d['settled_frame']and e['physical_type']==47 and e['physical_address']//8192==5]
    assert not native_after and not any(e['cycle']>=first for e in DAC)
    clocks=Counter(e['NMI']for e in events if e['kind']=='write'and e['address']==0x4017)
    assert all(clocks[h['NMI']]==1 for h in hosts)
    settled={h['NMI']for h in hosts if h['frame']>d['settled_frame']};assert len(settled)==512
    reads=[e for e in events if e['kind']=='read'and e['address']==0x4015]
    enables=[e for e in events if e['kind']=='write'and e['address']==0x4015 and e['PC']==0xdb29]
    byNMI={h['NMI']:h for h in hosts}
    assert len(reads)==len(enables)==515
    assert [e['value']for e in reads]==[0]+[15]*514
    assert all(e['physical_type']==49 and e['physical_address']==6*8192+0x1b20 and e['cycle']-byNMI[e['NMI']]['cycle']==25 for e in reads)
    enabled={e['NMI']:e for e in enables}
    assert all(e['value']==15 and e['physical_type']==49 and e['physical_address']==6*8192+0x1b29 for e in enables)
    assert all(enabled[e['NMI']]['cycle']-e['cycle']==10 for e in reads)
    starts=[e for e in events if e['kind']=='write'and e['address']==0x4015 and e['value']&16]
    assert len(starts)==1 and starts[0]['physical_type']==49 and starts[0]['physical_address']==6*8192+0x234
    gameplay=native['gameplay_phase'];r=gameplay['receipt'];phase=r['qm']['audio_phase']
    assert not gameplay['passed']and r['passed']and r['reason']=='Natural roster empty64-Main profile'
    assert gameplay['source_SHA256']==H(Path(GP.__file__).read_bytes())and gameplay['candidate_SHA256']==H(image)
    row=GP.C.T.Q.R.PREV.roster(raw)['CELESTE MARIO']
    assert H(GP.controller(image,row).replace('\n',os.linesep).encode())==gameplay['script_SHA256']
    assert len(r['qm']['stage_Main_costs'])==70 and r['counted_completions']==r['measured_Main']==64
    assert phase['stage_NMI_entries']==phase['stage_NMI_returns']==phase['stage_host_calls']==69
    assert phase['max_stage_NMI_depth']==1 and phase['host_I0']==69 and phase['host_I1']==0
    assert phase['max_stage_NMI_cycles']==4980 and phase['min_stage_return_to_next_NMI_cycles']==24801
    corrected_max=phase['max_stage_NMI_cycles']+6;corrected_gap=phase['min_stage_return_to_next_NMI_cycles']-6
    assert corrected_max<29780 and corrected_gap>0 and r['script_RAM_writes']is False
    # Independentjournalreader appliesliteralspans andcompareswiththepublic
    # composition API. No fullhostcomposerorrecoveredtreeisreplayed.
    layout_path=ROOT/'docs/qa/menu-audio-repairs-layout-1225.json';layout_blob=layout_path.read_bytes();layout=json.loads(layout_blob)
    assert layout['source_SHA256']==H(Path(Joined.__file__).read_bytes())and layout['parent_SHA256']==H(raw)
    for source,digest in layout['sources'].items():assert H((ROOT/source).read_bytes())==digest
    assert layout['sources']==Joined.SOURCES
    journal=[dict(offset=v['offset'],before=bytes.fromhex(v['before_hex']),after=bytes.fromhex(v['after_hex']),owner=v['owner'])for v in layout['records']]
    joined=apply(raw,journal);assert H(joined)==layout['candidate_SHA256']=='4d9a296b983a9c87cd25ead15cad8a97029dd835c6139d1694c125423d4c7967'
    assert apply(joined,journal,True)==raw and Joined.compose(raw)==joined and Joined.inverse(joined)==raw
    groups={owner:[r for r in journal if r['owner']==owner]for owner in dict.fromkeys(r['owner']for r in journal)}
    assert len(groups)==3 and len(journal)==19
    cursor=raw
    for rows in reversed(list(groups.values())):cursor=apply(cursor,rows)
    assert cursor==joined
    assert joined[:16]==raw[:16]and joined[1048592+740*1024:1048592+756*1024]==raw[1048592+740*1024:1048592+756*1024]
    assert path.read_bytes()==blob and layout_path.read_bytes()==layout_blob,'Retainednative/layoutchangedwhileanalyzing'
    q=dict(source_only_analyzer=True,passed=True,Mesen=False,ROM_files=0,new_allocation=False,source_SHA256=H(Path(__file__).read_bytes()),
        parent_SHA256=Component.PIN,Celeste_candidate_SHA256=H(image),raw_native_path=path.relative_to(ROOT).as_posix(),raw_native_SHA256=H(blob),
        raw_failed_gameplay_q_SHA256=H(compact(gameplay)),raw_failed_gameplay_q_unchanged=True,
        observer_sources={str(Path(m.__file__).relative_to(ROOT)).replace('\\','/'):H(Path(m.__file__).read_bytes())for m in(BGM,GP,Component)},
        scripts_reconstructed_exact=True,emulator_SHA256=native['emulator_SHA256'],BGM512=dict(
            hosts=515,settled_host_NMIs=512,NMI_entries=516,NMI_returns=516,observed_max_depth=1,DMC_start=starts[0],
            initialization_DAC_owners=owners,DAC_after_first_host=0,single4017_per_host=True,
            conditional4015_read_values=dict(Counter(e['value']for e in reads)),read_after_DB00_cycles=25,constant0F_write_after_read_cycles=10,
            native_inflight_status1_branch_covered=False,scope='Observedcoldstartplus512settledphysicalframesforthiscueonly; bothinitializationDACwritesretained'),
        gameplay69=dict(observed_Main_boundaries=70,legacy_measured_empty_Main=64,observed_normal_NMIs=69,host_I0=69,observed_max_depth=1,
            entry_to_RTI_instruction_start_max=4980,entry_to_RTI_completion_max=corrected_max,
            RTI_instruction_start_to_next_entry_min=24801,RTI_completion_to_next_entry_min=corrected_gap,
            hardware_interrupt_entry_7_cycles_included=False,
            scope='ObservedinitializedCelesteopeningidlegameplayonly. Raw260-Mainrequirementfailedandremainsfalse; thisseparatequalificationcovers69actualNMIs. Noallstage/longfuturequeue/nestedNMIguarantee.'),
        joined_review=dict(candidate_SHA256=H(joined),layout_path=layout_path.relative_to(ROOT).as_posix(),layout_SHA256=H(layout_blob),
            composer_SHA256=H(Path(Joined.__file__).read_bytes()),source_pins_exact=True,records=19,
            group_counts={k:len(v)for k,v in groups.items()},records_disjoint=True,journal_inverse_exact=True,reverse_group_order_exact=True,
            header_literal=True,Celeste740_742_and_joint743_755_literal=True,native_qualification_of_combination_claimed=False),
        remaining='Source14caseconditionalproofcoversinflight1/finish/IRQbranch. PhysicalNES/N8Prolistening,andunobservedSFX/pause/largequeueNMIphasecontextsarenotqualifiedhere.')
    with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('CELESTE_NATIVE_PHASE_QUALIFIED',H(compact(q)),H(joined),corrected_max,corrected_gap,flush=True)


if __name__=='__main__':main()
