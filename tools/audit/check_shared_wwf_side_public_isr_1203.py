"""Normal-ready source-API supplement to immutable6aa2 ISR core.

The sole additional symbolic mapper event is the NMI-only CHR publisher's
own-A restoration at fixed FE:80A8. Its exact CurrentBank/PHA/mapBE/JSR/TAX/
PLA/STA5115/TXA ancestry is bound; no other hardware event is relaxed.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from collections import Counter,defaultdict

import check_shared_wwf_side_isr_1203 as Core

H=lambda data:sha256(data).hexdigest()
CORE_SHA='6aa2fb2fb7a0ef18deb6c1fedb46e033386f08ef8fe9fc0acae28a9bd1622571'
MM_SOURCE_SHA='83a46b7e0900f0bca284fbbb3a4436f583b004bb762f79f3a2358d72131cd8cb'
NAMES=('PORTRAIT:LEONARDO','PORTRAIT:RAPHAEL','PORTRAIT:MICHELANGELO',
       'PORTRAIT:DONATELLO','BOX:BASS')


def phased(raw,image,names,limit):
    """Match real source phases, including repeated RAM-SFC occurrences.

    The public funders only replace a straight emitter with a shared suffix;
    source PC/SP/occurrence is consequently an exact matching witness. No
    old-entry/new-later comparison may straddle a portrait CHR publication.
    Every admitted pre-interrupt phase is required to have identical complete
    state, registers, live frame and retained hardware effects before injection.
    """
    T=Core.T;rows=[]
    with T.context(),patch.object(T.N,'NesMPU',Core.CPU),patch.object(T.W,'ControllerBus',Core.Bus):
        for name in names:
            category,actor=name.split(':',1)
            service='TnPortraitDispatch'if category=='PORTRAIT'else'TnBoxDispatch'
            seed,stop=Core.public_seed(raw,actor,service)
            old=Core.Clone.clone(seed,raw);old_phases=defaultdict(list)
            def pending(c):
                point=T.point(c)
                return c.pc in(0x161,0x163,0x166,0x169,0x16B,0x172,0x175)or point[0]in Core.R.FIXED and 0xFE2C<=c.pc<0xFE34
            for _ in range(10000):
                if(old.pc,old.sp)==stop:Core.observe(old);break
                point=T.point(old)
                if pending(old)or point in((0xD9,0xA976),(0xD9,0xA978),(0xD9,0xAAE7),(0xD9,0xAAE9)):
                    old_phases[point+(old.sp,)].append(Core.Clone.clone(old))
                old.step()
            else:raise AssertionError('Original public trace bound')
            trial=Core.Clone.clone(seed,image);cuts=[];occurrence=Counter()
            for _ in range(10000):
                if(trial.pc,trial.sp)==stop:Core.observe(trial);break
                point=T.point(trial)
                changed=point[0]==0xD9 and any(lo<=trial.pc<hi for lo,hi in((0xA504,0xA51F),(0xA976,0xA985),(0xA9CB,0xA9D6),(0xAAE7,0xAAF6)))
                if changed or pending(trial):
                    key=point+(trial.sp,);ordinal=occurrence[key];occurrence[key]+=1
                    assert key in old_phases and ordinal<len(old_phases[key]),('Unmatched actual public phase',name,key,ordinal)
                    reference=old_phases[key][ordinal]
                    Core.R.exact_state(reference.memory,trial.memory,(name,'Exact matched source phase',key,ordinal),[T.regs(reference),T.regs(trial)])
                    Core.hardware(reference,trial,(name,'Matched prefix hardware',key,ordinal))
                    cuts.append((reference,Core.Clone.clone(trial),key,ordinal))
                trial.step()
            else:raise AssertionError('Candidate public trace bound')
            Core.equal(old,trial,(name,'Uninterrupted full public callback'),None)
            Core.hardware(old,trial,(name,'Uninterrupted full public callback'))
            selected=cuts if limit is None else cuts[:limit]
            counts=Counter();dead_all=set();unread=set();key_writes=Counter();witness=[]
            for reference,cut,key,ordinal in selected:
                witness.append(dict(point=key,ordinal=ordinal,AXYP_SP_PC=T.regs(cut)))
                for kind in('irq','nmi'):
                    if kind=='irq'and cut.p&4:counts['masked_irq']+=1;continue
                    pair=[Core.Clone.clone(reference,raw),Core.Clone.clone(cut,image)]
                    for c in pair:T.clear(c.memory);Core.interrupt(c,kind);Core.run(c,stop)
                    key_writes.update(str((at,value))for c in pair for pc,at,value in c.memory.side_key_writes)
                    residues=Core.equal(*pair,(name,kind,T.point(cut),'Callback'),None)
                    Core.hardware(*pair,(name,kind,T.point(cut),'Callback'))
                    dead,pending_dead=Core.lifetime(pair,None,(name,kind,T.point(cut)),None,residues)
                    dead_all.update(dead);unread.update(pending_dead);counts[kind]+=1
            rows.append(dict(name=name,cuts=len(cuts),tested_cuts=len(selected),vectors=dict(counts),named_publications={},
                dead_CPU=sorted(dead_all),remaining_unread_dead_CPU=sorted(unread),actual_owner_role_ISR_writes=dict(key_writes),
                net_owner_full_FmGroups_and_live_marker_preserved=True,
                context='Canonical source API on real post-Main world; no NmiDisable/Main-marker mutation',
                actual_NmiDisable=list.__getitem__(seed.memory,0x139),phase_witnesses=witness,
                phase_rule='Exact mapped PC/SP plus zero-based occurrence in genuine original trace; complete pre-injection state/AXYP/live frame and hardware match'))
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=rows,
        source_SHA256=CORE_SHA,source_CPU_only=True,Mesen=False,limited_smoke=limit is not None,
        qualified=False,following_Main_lifetime_implemented=True,named_current_callback_publications='None: every private byte remains literal in all five public contexts.')


def qualify(raw,names=NAMES,limit=None):
    assert set(names)<=set(NAMES)
    assert H(Path(Core.__file__).read_bytes())==CORE_SHA
    assert H(Path('src/mmc5.s').read_bytes())==MM_SOURCE_SHA
    image=Core.C.transform(raw)
    at=16+126*8192+(0x809A&8191)
    code=bytes.fromhex('ad450148a9be8d1551203da0aa688d15518a')
    assert raw[at:at+len(code)]==image[at:at+len(code)]==code
    source=Path('src/mmc5.s').read_text()
    bridge=source.split('StartPublication:\n',1)[1].split('::DwResidentGraphicsSelector:',1)[0]
    assert all(t in bridge for t in('lda CurrentBank','pha','sta MMC5_PRG_BANK_A',
               'jsr X5PublishChr','tax','pla','txa'))
    with patch.dict(Core.RESTORES,{(0xFE,0x80A8):'3da0aa688d1551'}):
        value=phased(raw,image,names,limit)
    value.update(public_protocol_SHA256=H(Path(__file__).read_bytes()),
        executed_core_SHA256=CORE_SHA,
        additional_restore=dict(tag=0xFE,PC=0x80A8,full_bridge_PC=0x809A,
            full_bridge_bytes=code.hex(),signature_PC_minus4='3da0aa688d1551',
            saved_value='CurrentBank0145 pushed before temporary BE CHR publication; PLA immediately before STA5115',
            source_path='src/mmc5.s',source_SHA256=MM_SOURCE_SHA),
        retained_counterexample=dict(stage='Frozen-core6aa2 normal-public protocol smoke',
            name='PORTRAIT:LEONARDO',cut=[-1,0x166],vector='nmi',
            mismatch='FE80A8 oldD9/newD7 own-A restore in the existing pending mapper gap; no other vector event or final state difference.'),
        retained_unmatched_phase_counterexample=dict(name='PORTRAIT:LEONARDO',cut=[-1,0x172],vector='nmi',
            mismatch='Old entry vs new later source phase crossed real portrait CHR setup: ReloadCHRBank0146=1/0 and CHR5120=108/96. No private/register difference. Replaced with exact pre-injection phase/state matching; neither field is masked.'),
        all_non_own_A_vector_and_foreground_hardware_effects_strict=True)
    return value
