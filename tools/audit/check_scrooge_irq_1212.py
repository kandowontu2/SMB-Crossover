"""Actual final Scrooge C49/E43 IRQ boundaries, independent observer.

No manufactured I-clear state or raw driver-entry fixture. Every cut is from
a complete normal NMI after genuine cold/menu/Start. Fixtures stay in memory.
"""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_scrooge_fast_1212 as C
import check_kirby_joint_irq_1211 as IRQ
import check_mario_native_music_1211 as Flat
import check_parodius_retire_1212 as Ownership

ROOT,H,T,N=C.ROOT,C.H,Flat.T,Flat.N
CPU=Flat.CurrentCPU
OUT=ROOT/'build/scrooge-irq-1212/receipt.json'


def active(image,save,q):
    p=C.program();sc=p['sc'];s=p['symbols'];core=sc['symbols']
    heads={0xb1:{r['pc']for r in sc['instructions']},0xab:{r['pc']for r in p['sc_bridge']['instructions']}}
    expected={name:core[name]for name in('ScNativeInitTrack','ScNativePlay','ScBorrow','ScSave','ScHostReturn')}
    m=T.Q.P.start(image,C.NAME)
    assert(N.get(m,'SelectedCharacter'),N.get(m,'DarkwingVariant'),N.get(m,'XgAudioCharacter'),m.rawtags[3])==(12,0,0xf7,0xab)
    seen=set();counts=Counter();costs=Counter();reached={tag:set()for tag in heads};public=Counter();maps=Counter();minimum=255
    reference=None;loans=0;pending=None;frames=0
    def watch(c):
        nonlocal minimum,loans,pending
        tag,pc=T.point(c);memory=c.memory
        if pending and(pc,c.sp)==pending['stop']:
            assert T.peek(memory,0xdc,0xe2)==pending['loan']
            assert memory.rawtags[1]==0xe6 and memory.rawtags[2]==pending['C']
            assert N.get(memory,'CurrentBankC')==pending['logical_C']
            assert T.peek(memory,0x15a,0x17b)==pending['SMC']
            assert T.peek(memory,0x101+c.sp,0x200)==pending['live']
            pending=None;loans+=1
        if tag==0xab and pc==s['JScCall']:
            assert pending is None
            ret=memory[0x101+c.sp]|memory[0x102+c.sp]<<8
            pending=dict(stop=((ret+1)&65535,c.sp+2),loan=T.peek(memory,0xdc,0xe2),
                C=memory.rawtags[2],logical_C=N.get(memory,'CurrentBankC'),SMC=T.peek(memory,0x15a,0x17b),
                live=T.peek(memory,0x103+c.sp,0x200))
        if pc not in heads.get(tag,()):return
        reached[tag].add(pc);minimum=min(minimum,c.sp)
        for name,at in expected.items():
            if tag==0xb1 and pc==at:public[name]+=1
        key=(tag,pc,c.sp,bool(c.p&4))
        if key in seen:return
        seen.add(key);maps[(memory.rawtags[0],memory.rawtags[1],memory.rawtags[2],memory.rawtags[3],N.get(memory,'CurrentBankC'))]+=1
        if c.p&4:
            before=T.regs(c);clock=c.processorCycles;c.irq();assert T.regs(c)==before and c.processorCycles==clock
            counts['masked_heads']+=1;return
        for pending_IRQ in(0,128):
            cost,_=IRQ.vector(c,pending_IRQ,reference);costs[cost]+=1;counts['IRQ_'+str(pending_IRQ)]+=1
    def frame(fields=None):
        nonlocal reference,frames
        if fields:N.put(m,**fields)
        seed=N.fork(m);reference=IRQ.full(m);IRQ.full(seed,watch)
        assert pending is None
        assert T.J.state(seed)==T.J.state(m)
        frames+=1
    phases=[]
    for bit in(1,2,4,8,16,32,64):
        frame(dict(AreaMusicQueue=bit,EventMusicQueue=0))
        for _ in range(7):frame()
        phases.append(dict(area_bit=bit,owner=N.get(m,'XgAudioCharacter'),E=m.rawtags[3]))
        q['progress']=dict(frames=frames,head_SP_I_states=len(seen),IRQ_vectors=counts['IRQ_0']+counts['IRQ_128']);save()
    # Observe later attack/release/row paths without resetting the song every
    # tick. Actual world SFX requests exercise noise-masking writers as well.
    frame(dict(AreaMusicQueue=1,EventMusicQueue=0))
    for n in range(96):frame(dict(NoiseSoundQueue=1)if n in(2,24)else None)
    assert counts['IRQ_0']and counts['IRQ_128']and set(costs)=={120}
    assert all(public[name]for name in expected)and reached[0xb1]and reached[0xab]
    q.pop('progress',None)
    return dict(passed=True,genuine_cold_menu_Start=True,normal_NMI_fixtures=frames,phases=phases,
        observed_public_boundary_entries=dict(public),complete_six_byte_loan_bridge_returns=loans,
        reached_C49_heads=len(reached[0xb1]),reached_E43_bridge_heads=len(reached[0xab]),
        head_SP_I_states=len(seen),counts=dict(counts),IRQ_cycles=dict(costs),minimum_SP=minimum,
        observed_mapping_contexts=[dict(lower=a,A=b,C=c,E=d,logical_C=e,states=n)for(a,b,c,d,e),n in sorted(maps.items())],
        reached_C49_instruction_heads=sorted(reached[0xb1]),reached_E43_instruction_heads=sorted(reached[0xab]),
        direct_RTI_AXYP_SP_live_stack_all_ZP_private_WRAM_maps_and_SMC_exact=True,
        resumed_complete_NMI_matches_uninterrupted_all_RAM_ZP_private_WRAM_maps_IO_PPU_OAM=True,
        actual_I_preserved_never_forced_clear=True,
        scope='Reached final C49 core/writer/borrow/restore and E43 bridge boundaries on seven admitted cues and sustained ground. Unreached source guards, second-NMI reentry, DMA timing, native Mesen and full-stage gameplay are excluded.')


def main():
    before=Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,bindings=before)
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_failures']=old.get('prior_failures',[])
        if old.get('failure'):q['prior_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=old['failure']))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),fixed_IRQ=IRQ.fixed(raw,image));save()
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            stack.enter_context(patch.object(IRQ,'CPU',CPU))
            q['active_IRQ']=active(image,save,q)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(passed=True,bindings_unchanged_at_end=True)
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SCROOGE_IRQ_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
