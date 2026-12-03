"""Phase-aligned foreign Main supplement to the immutable 6aa ISR core.

Unchanged SFC instructions pair with the same genuine mapped-PC/SP/occurrence
in the original callback. Changed D9 guards retain the original core's entry
reference. No additional mapper, CHR, RAM, register or hardware exception.
"""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import ctypes
import json

import check_shared_wwf_side_isr_1203 as Core
import collect_shared_wwf_side_isr_1203 as Collector

H=lambda data:sha256(data).hexdigest()
CORE_SHA='6aa2fb2fb7a0ef18deb6c1fedb46e033386f08ef8fe9fc0acae28a9bd1622571'
NAMES=('EXCITEBIKE','SONIC','SHINOBI')
OUT=Collector.ROOT/'build/shared-wwf-side-return-1203/receipt.json'


def pending(c):
    point=Core.T.point(c)
    return c.pc in(0x161,0x163,0x166,0x169,0x16B,0x172,0x175)or point[0]in Core.R.FIXED and 0xFE2C<=c.pc<0xFE34


def changed(c):
    return Core.T.point(c)[0]==0xD9 and any(lo<=c.pc<hi for lo,hi in(
        (0xA504,0xA51F),(0xA976,0xA985),(0xA9CB,0xA9D6),(0xAAE7,0xAAF6)))


def qualify(raw,names=NAMES,limit=None):
    assert set(names)<=set(NAMES)and H(raw)==Core.PARENT
    assert H(Path(Core.__file__).read_bytes())==CORE_SHA
    protocol=H(Path(__file__).read_bytes())
    image=Core.C.transform(raw);assert H(image)==Core.CANDIDATE
    T=Core.T;rows=[]
    with T.context(),patch.object(T.N,'NesMPU',Core.CPU),patch.object(T.W,'ControllerBus',Core.Bus):
        for name in names:
            completed,trace,summary=Core.R.capture(raw,name)
            seed=trace.seeds[0];stop=Core.R.callback_stop(seed);main_stop=trace.stop
            assert seed.memory[0x6002]!=29
            old=Core.Clone.clone(seed,raw);old_phases=defaultdict(list)
            for _ in range(10000):
                if(old.pc,old.sp)==stop:Core.observe(old);break
                if pending(old):
                    key=Core.T.point(old)+(old.sp,)
                    old_phases[key].append(Core.Clone.clone(old))
                old.step()
            else:raise AssertionError('Original foreign callback trace bound')
            trial=Core.Clone.clone(seed,image);cuts=[];occurrence=Counter()
            for _ in range(10000):
                if(trial.pc,trial.sp)==stop:Core.observe(trial);break
                point=T.point(trial)
                if pending(trial):
                    key=point+(trial.sp,);ordinal=occurrence[key];occurrence[key]+=1
                    assert key in old_phases and ordinal<len(old_phases[key]),('Unmatched actual foreign phase',name,key,ordinal)
                    reference=old_phases[key][ordinal]
                    Core.R.exact_state(reference.memory,trial.memory,(name,'Matched complete source phase',key,ordinal),[T.regs(reference),T.regs(trial)])
                    Core.hardware(reference,trial,(name,'Matched literal prefix hardware',key,ordinal))
                    cuts.append((reference,Core.Clone.clone(trial),'Exact source phase',key,ordinal))
                elif changed(trial):
                    cuts.append((seed,Core.Clone.clone(trial),'Frozen-core original-entry reference',point+(trial.sp,),None))
                trial.step()
            else:raise AssertionError('Candidate foreign callback trace bound')
            assert all(occurrence[key]==len(value)for key,value in old_phases.items()),('Complete unchanged pending phase bijection',name)
            Core.equal(old,trial,(name,'Uninterrupted complete callback'),None)
            Core.hardware(old,trial,(name,'Uninterrupted complete callback'))
            selected=cuts if limit is None else cuts[:limit]
            counts=Counter();dead_all=set();unread=set();key_writes=Counter();witness=[]
            for reference,cut,rule,key,ordinal in selected:
                witness.append(dict(point=key,ordinal=ordinal,rule=rule,
                    original_point=T.point(reference),original_AXYP_SP_PC=T.regs(reference),
                    candidate_AXYP_SP_PC=T.regs(cut)))
                for kind in('irq','nmi'):
                    if kind=='irq'and cut.p&4:counts['masked_irq']+=1;continue
                    pair=[Core.Clone.clone(reference,raw),Core.Clone.clone(cut,image)]
                    for c in pair:T.clear(c.memory);Core.interrupt(c,kind);Core.run(c,stop)
                    key_writes.update(str((at,value))for c in pair for pc,at,value in c.memory.side_key_writes)
                    residues=Core.equal(*pair,(name,kind,T.point(cut),'Callback'),None)
                    Core.hardware(*pair,(name,kind,T.point(cut),'Callback'))
                    dead,pending_dead=Core.lifetime(pair,main_stop,(name,kind,T.point(cut)),None,residues)
                    dead_all.update(dead);unread.update(pending_dead);counts[kind]+=1
            rows.append(dict(name=name,cuts=len(cuts),tested_cuts=len(selected),vectors=dict(counts),named_publications={},
                dead_CPU=sorted(dead_all),remaining_unread_dead_CPU=sorted(unread),actual_owner_role_ISR_writes=dict(key_writes),
                net_owner_full_FmGroups_and_live_marker_preserved=True,
                context='Actual controller-created Main E497 caller; actual NmiDisable retained',
                actual_NmiDisable=list.__getitem__(seed.memory,0x139),phase_witnesses=witness,
                phase_rule='Unchanged SFC: mappedPC/SP/occurrence with exact complete prestate and literal hardware; changed D9 guards: immutable core original-entry reference'))
    assert H(Path(__file__).read_bytes())==protocol
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=rows,
        source_SHA256=CORE_SHA,executed_core_SHA256=CORE_SHA,foreign_protocol_SHA256=protocol,
        source_CPU_only=True,Mesen=False,limited_smoke=limit is not None,qualified=False,
        following_Main_lifetime_implemented=True,named_current_callback_publications='None: all private bytes remain literal in every foreign context.',
        additional_hardware_exceptions=[],additional_state_masks=[],
        individual_ISR_model_B_scope='Frozen core normalizes only py65 synthesized B for individual RTI return; complete old/new callback and Main rawP are exact.')


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Core.T.ROM.read_bytes();Collector.OUT=OUT;data=Collector.load(raw)
    assert not data['cohorts']or set(data['cohorts'])<=set(NAMES)
    data.setdefault('superseded_protocol_failures',[])
    failure=dict(name='EXCITEBIKE',vector='nmi',candidate_cut=[-1,0x161],
        executed_core_SHA256=CORE_SHA,completed_cohorts=0,
        failed_comparison='Exact vector I/O',source_event=[0xFF,0xE407,0x5116],old_value=13,candidate_value=2,
        cause='Original E497 entry vs later candidate SFC phase crossed genuine C-bank progress; callback complete state was equal. This strict failure is retained, not relabeled as a pass.',
        resolution='Pair unchanged SFC cuts with exact original source phase and require literal complete prestate/hardware equality; no own-C normalizer or CHR waiver.')
    if failure not in data['superseded_protocol_failures']:data['superseded_protocol_failures'].append(failure)
    data['stage_correspondence']='Foreign pending SFC cuts use exact original mappedPC/SP/occurrence and complete prestate/hardware identity. Changed D9 guard cuts retain immutable core original-entry reference.'
    data['foreign_protocol_SHA256']=H(Path(__file__).read_bytes())
    data.setdefault('executed_sources',{})[Path(__file__).resolve().relative_to(Collector.ROOT).as_posix()]=dict(SHA256=H(Path(__file__).read_bytes()),text=Path(__file__).read_text())
    Collector.save(data)
    for name in NAMES:
        if name in data['cohorts']:continue
        value=qualify(raw,names=(name,));value['bindings']=Collector.bindings()
        data['cohorts'][name]=value
        data.update(passed=set(data['cohorts'])==set(NAMES),qualification_complete=False,
            owned_foreign_cohorts_complete=set(data['cohorts'])==set(NAMES))
        Collector.save(data)


if __name__=='__main__':main()
