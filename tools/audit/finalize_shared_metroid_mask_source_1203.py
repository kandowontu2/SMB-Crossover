"""Seal the currentV2 selector source stages without rerunning CPU matrices."""
from hashlib import sha256
from pathlib import Path
import ctypes
import json
import os

import check_shared_metroid_mask_isr_1203 as ISR
import check_shared_metroid_mask_stack_1203 as Stack

C,Inputs,Readers=ISR.C,ISR.Inputs,ISR.Readers
ROOT=C.ROOT
H=lambda b:sha256(b).hexdigest()
REQUIRED=('actual_inputs','finite_V2','Main_V2_ROGUE DAWN','Main_V2_SAMUS ARAN',
    'Main_V2_MARIO','Main_V2_MINI MARIO','IRQ_zero','IRQ_positive')


def finalize(raw,output=Inputs.OUT):
    raw=bytes(raw);assert H(raw)==C.PARENT;image=C.compose(raw)
    original=output.read_bytes();data=json.loads(original)
    assert not data['passed']and all(data['stages'][k]['passed']for k in REQUIRED)
    assert data['stages']['finite_V2']['cases']==68096
    assert data['stages']['rejected_V1']['rejected']and not data['stages']['rejected_V1']['passed']
    assert data['construction_V2']['candidate_SHA256']==C.CANDIDATE
    assert data['construction']['candidate_SHA256']=='2f64071b2fe05e7b375b35cfbb66cde09a0428c669b506cd8d2c55e6e9d64878'
    main=[data['stages']['Main_V2_'+name]for name in('ROGUE DAWN','SAMUS ARAN','MARIO','MINI MARIO')]
    assert sum(q['updates']for q in main)==80
    assert all(q['Main_saving']==0 for stage in main for q in stage['rows'])
    assert all(q['NMI_saving']==0 for stage in main[1:]for q in stage['rows'])
    rogue=main[0]
    assert {0,2,16}<={int(v)for v in rogue['masks']}
    assert all(any(q['phase']==phase for q in rogue['rows'])for phase in('A','B'))
    assert max(q['NMI_saving']for q in rogue['rows'])==1520
    irqs=[data['stages'][k]for k in('IRQ_zero','IRQ_positive')]
    assert [q['tested_cuts']for q in irqs]==[22,30]and [q['vectors']for q in irqs]==[44,60]
    assert not any(q['pilot']for q in irqs)
    cells=sorted({v for q in irqs for v in q['retired_cells']})
    assert cells==list(range(0x1c4,0x1cb))
    assert all(q['state_and_IO_normalizations']==0 for q in irqs)
    assert all(not row['remaining_unread']for q in irqs for row in q['rows'])
    readers=Readers.qualify(raw,image)
    stack=Stack.qualify(raw,image,cells)
    assert readers['passed']and stack['passed']and stack['covered_retired_cells']==cells
    covered={v for q in irqs for v in q['cut_heads']}
    assert covered=={q[0]for q in stack['new_official_selector_heads']},('Unreached candidate head',covered^{q[0]for q in stack['new_official_selector_heads']})
    flat={}
    def add(values):
        for key,digest in values.items():
            path=Path(key);path=path if path.is_absolute()else ROOT/path
            path=path.resolve();name=path.as_posix()
            assert path.is_file()and H(path.read_bytes())==digest,('Current flat source binding',name,digest)
            assert name not in flat or flat[name]==digest,('Conflicting source binding',name)
            flat[name]=digest
    add(data['bindings']);add(readers['bindings']);add(stack['bindings']);add(Inputs.bindings())
    path=Path(__file__).resolve();add({path.as_posix():H(path.read_bytes())})
    data['stages']['source_readers']=readers
    data['stages']['stack_final']=stack
    data['construction_V1_rejected']=data['construction']
    data['construction']=C.describe(raw)
    data.update(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_CPU_only=True,Mesen=False,ROM_files=0,output_files=1,bindings=flat,
        accepted_CPU_stages=list(REQUIRED),accepted_static_stages=['source_readers','stack_final'],
        full_NMI_Main_updates=80,changed_cut_IRQ_vectors=104,
        observed_retired_cells=cells,remaining_unread=[],
        source_cycle_results=dict(Rogue_quiet_NMI_saving=1520,Rogue_sampled_active_NMI_saving=[1248,1266,1400,1418],
            paused_tick_saving=0,all_foreground_Main_saving=0,Samus_Mario_Mini_saving=0),
        old_failed_candidate_not_relabelled=True,
        preserved_effects='Complete finalnativeRAM/privateWRAM/entirepage1 for uninterruptedpairs, allAXYP/PC/SP/liveframes, orderedhardware/mapper/APU/PPU/OAM and allnon-maskreads/writes. IRQs preserveeachvariantownliveABI; exactretiredhistory is monitored and freshlysource-queried.',
        changed_effect='Only per-call1..8 temporaryASL stores and same-maskrestore into privateRdaCurrentSFXFlags6F8A are removed. Initialmask/descriptor/channel/pointerstores and nativeD4EEdefaultRTSremain.',
        exclusions=['Existing initializedRogue audio/publicconsumer-exclusive and nonnestedAudioUpdate contract; no arbitraryoverrun/nestedNMI claim.',
            'Only10 genuine immutableSFXdescriptorrows are admitted; arbitrarycorrupt pointer/privateinteriorcall/syntheticC97borrower isexcluded.',
            'Pending0 IRQcases are conservative direct-IRQABI tests, not a claimofspurioushardwareIRQ. Pending128coversassertedMMC5IRQ.',
            'No nativeMesen/cadence/FPS claim; sourceNMI deltas are distinct from futureactualDownloads measurements.',
            'OnlyRogue executablephysical97 changes; five nativeSamus copies and originalauthoredRDA data views are untouched.'],
        finalizer_SHA256=H(path.read_bytes()))
    assert output.read_bytes()==original,'Sole receipt changed during finalization'
    output.write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')
    return dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_SHA256=H(output.read_bytes()),bindings=len(flat),receipt_bytes=output.stat().st_size,
        full_NMI_Main_updates=80,changed_cut_IRQ_vectors=104,observed_retired_cells=cells)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    print(json.dumps(finalize(C.Old.Parent.Begin.ROM.read_bytes()),separators=(',',':')),flush=True)
