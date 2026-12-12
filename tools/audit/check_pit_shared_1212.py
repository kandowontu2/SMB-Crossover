"""Paired actual shared-family openings and NMI transitions; one receipt.

The Pit candidate and its exact ae2 parent remain in memory. No source game,
emulator, ROM file, capture, Git or installation writer is used.
"""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_pit_fast_1212 as C
import check_mario_native_music_1211 as Flat
import check_kirby_joint_irq_1211 as IRQ

ROOT,H,T,N=C.ROOT,C.H,Flat.T,Flat.N
BASE=C.Base
CPU=Flat.CurrentCPU
OUT=ROOT/'build/pit-shared-1212/receipt.json'
PIN='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
STOP=(0x5b00,224)
NAMES=('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
       'OCTOPUS','TWINBEE','PENTAROU','DARKWING DUCK',
       'SMB2 MARIO','SMB3 MARIO','KIRBY')
PHASES=tuple((f'area{bit}',dict(AreaMusicQueue=1<<bit,EventMusicQueue=0),2)
             for bit in range(7))+tuple((f'event{bit}',dict(AreaMusicQueue=0,EventMusicQueue=1<<bit),2)
             for bit in range(7))+(
    ('reacquire',dict(AreaMusicQueue=1,EventMusicQueue=0),2),
    ('fx1',dict(Square1SoundQueue=1),2),('fx2',dict(Square2SoundQueue=128),2),
    ('noise',dict(NoiseSoundQueue=1),2),
    ('pause',dict(GamePauseStatus=1,PauseSoundQueue=1),2),
    ('resume',dict(GamePauseStatus=0,PauseSoundQueue=2),2))


def clone(m,image):return Flat.clone(m,image)


def full(m,watch=None):
    T.clear(m);N.put(m,NmiDisable=0)
    c=CPU(memory=m,pc=STOP[0]);c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,STOP[1]
    before=T.regs(c);smc=T.peek(m,0x15a,0x17b);minimum=255
    pa=C.Area.program()['pa']['symbols'];loan=None;loans=0;masked_lower=0
    borrowed=(3,4,0x45,*range(0xe0,0xf0))
    lower_unmasked=0;c.nmi()
    for _ in range(600000):
        if(c.pc,c.sp)==STOP:break
        minimum=min(minimum,c.sp)
        # Darkwing has the identical hardware IRQ at lower49:8000..8044.
        # Authenticate that clone in main rather than assuming I is masked.
        if m.rawtags[0]!=0xfe:
            assert m.rawtags[0]==0xb1,('Unexpected changed lower bank',T.point(c),c.p)
            masked_lower+=1
            lower_unmasked+=not bool(c.p&4)
        point=T.point(c)
        if point==(0xab,pa['JPaCallBridge']):
            assert loan is None
            loan=dict(zp=bytes(list.__getitem__(m,a)for a in borrowed),smc=T.peek(m,0x15a,0x17b),
                live=T.peek(m,0x101+c.sp,0x200),sp=c.sp)
        if point==(0xab,pa['JPaCoreReturn']):
            assert loan is not None
            assert bytes(list.__getitem__(m,a)for a in borrowed)==loan['zp'],'All19 Parodius loan bytes'
            assert T.peek(m,0x15a,0x17b)==loan['smc']
            assert c.sp==loan['sp']-1 and T.peek(m,0x101+loan['sp'],0x200)==loan['live']
            loans+=1;loan=None
        if watch:watch(c)
        assert m[c.pc],('NMI BRK',point)
        c.step()
    else:raise AssertionError(('Actual shared NMI bound',T.point(c)))
    assert T.regs(c)==before and T.peek(m,0x15a,0x17b)==smc,'NMI register/33SMC return'
    assert loan is None and m.rawtags[0]==0xfe and not m.blocked
    c.shared_summary=dict(cycles=c.processorCycles,minimum_SP=minimum,
        Parodius_exact19_loans=loans,Darkwing_lower_instructions=masked_lower,
        Darkwing_I_clear_lower_instructions=lower_unmasked)
    return c


def equal(pair,label,endpoints):
    # Keep the established complete nonstack state and ordered I/O oracle.
    T.equal(pair[0],pair[1],label,endpoints)


def compare_openings(raw,image,name):
    models=[T.Q.P.start(code,name)for code in(raw,image)]
    equal(models,(name,'independent actual cold/menu/Start'),[m.joint_last_Main for m in models])
    return models


def family(raw,image,name):
    pair=compare_openings(raw,image,name);opening_owner=N.get(pair[1],'XgAudioCharacter')
    result=dict(passed=False,hero=name,independent_actual_cold_menu_Start=True,
        opening_owner=opening_owner,rows=[],IRQ={})
    retained_control=name=='SMB2 MARIO'
    digest=sha256();costs=[];minimum=255;loans=0;lower=0;unmasked_lower=0;IRQ_count=0
    heads={(0xe6,r['pc'])for r in C.program()['a']['instructions']}
    # The actual bridge/core paths are also eligible once they unmask I.
    for r in C.Area.program()['pa']['instructions']:heads.add((r['bank']|128,r['pc']))
    for r in C.Area.program()['dw']['instructions']:heads.add((0xb3,r['pc']))
    for phase,fields,ticks in PHASES:
        row=dict(phase=phase,ticks=ticks,APU_writes=0)
        for tick in range(ticks):
            for m in pair:N.put(m,**fields)if tick==0 else None
            cutseed=clone(pair[1],image)if phase in('area0','area2','event0','resume')and tick==0 else None
            cpus=[full(m)for m in pair]
            equal(pair,(name,phase,tick),[T.regs(c)for c in cpus])
            a,z=cpus;costs.append(z.processorCycles-a.processorCycles)
            minimum=min(minimum,z.shared_summary['minimum_SP'])
            loans+=z.shared_summary['Parodius_exact19_loans'];lower+=z.shared_summary['Darkwing_lower_instructions']
            unmasked_lower+=z.shared_summary['Darkwing_I_clear_lower_instructions']
            events=[(at,v)for at,v in pair[1].joint_io_writes if 0x4000<=at<=0x4017 or 0x5000<=at<=0x5015]
            row['APU_writes']+=len(events)
            for at,v in events:digest.update(bytes((at&255,at>>8,v)))
            if cutseed is not None:
                seen=set();masked=0;cut_points=[];shared_heads=0
                def watch(c):
                    nonlocal seen,masked,IRQ_count,shared_heads
                    point=T.point(c);shared=point in heads
                    shared_heads+=bool(shared)
                    # SMB2 uses its retained player and is a negative control
                    # for this shared host. Sample its genuinely reached ROM
                    # path with the actual I flag; never manufacture a cut.
                    if not shared and not(retained_control and c.pc>=0x8000):return
                    if c.p&4:
                        if retained_control and masked:
                            masked+=1;return
                        saved=T.regs(c);clock=c.processorCycles;c.irq()
                        assert T.regs(c)==saved and c.processorCycles==clock
                        masked+=1;return
                    view='lower49'if c.memory.rawtags[0]==0xb1 else 'fixed126'
                    if view in seen:return
                    assert c.sp>=0x7f
                    for pending in(0,128):
                        cost,writes=IRQ.vector(c,pending,z);assert cost==120
                        IRQ_count+=1
                    cut_points.append(dict(tag=point[0],PC=point[1],SP=c.sp,P=c.p,
                        lower=c.memory.rawtags[0],shared_host=shared))
                    seen.add(view)
                replay=full(cutseed,watch)
                assert T.regs(replay)==T.regs(z)and T.J.state(cutseed)==T.J.state(pair[1])
                result['IRQ'][phase]=dict(unmasked_views=sorted(seen),masked_heads=masked,
                    pending_vectors=2*len(seen),actual_cut_points=cut_points,shared_heads_reached=shared_heads,
                    retained_path_negative_control=retained_control)
        row['owner']=N.get(pair[1],'XgAudioCharacter');row['E']=pair[1].rawtags[3]
        result['rows'].append(row)
    assert IRQ_count>0 or retained_control,('No I-clear shared-host cut sampled',name,result['IRQ'])
    if retained_control:assert all(r['shared_heads_reached']==0 for r in result['IRQ'].values())
    result.update(passed=True,NMI_pairs=len(costs),all_hardware_and_nonstack_RAM_exact=True,
        complete_private_WRAM_and_ordered_writes_exact=True,all33_SMC_and_live_stack_exact=True,
        ordered_APU_SHA256=digest.hexdigest(),cycle_delta_histogram=dict(Counter(costs)),
        minimum_SP=minimum,Parodius_exact19_bridge_loans=loans,
        Darkwing_lower_instructions=lower,Darkwing_I_clear_lower_instructions=unmasked_lower,IRQ_vectors=IRQ_count)
    return result


def main():
    result=dict(passed=False,source_only=True,Mesen=False,Git=False,ROM_files=0,Downloads_writes=0,rows=[])
    if OUT.exists():
        previous=json.loads(OUT.read_bytes())
        if previous.get('candidate_SHA256')==PIN:
            own=Path(__file__).relative_to(ROOT).as_posix()
            assert all(p==own or H((ROOT/p).read_bytes())==v for p,v in previous['bindings'].items()),'Do not mix changed final candidate sources'
            result=previous;result['passed']=False
            if previous['bindings'][own]!=H(Path(__file__).read_bytes()):
                result.setdefault('observer_revisions',[]).append(dict(
                    receipt_SHA256=H(OUT.read_bytes()),checker_SHA256=previous['bindings'][own],
                    completed_rows_preserved=[r['hero']for r in previous['rows']],
                    failure=previous.get('failure'),
                    disposition='SMB2 negative control bypasses the shared owner. Add only its genuine retained-path IRQ observation; preserve all8 completed final shared-family rows unchanged.'))
            result.pop('failure',None)
        else:
            result['prior_trials']=[dict(receipt_SHA256=H(OUT.read_bytes()),evidence=previous,
                fixture_disposition='Seven f75f families passed. Darkwing baseline assertion incorrectly required masked lower49; its68B IRQ clone is exact. Final observer authenticates clone and injects lower49 IRQs.')]
    result['writer_stopped']=False
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    try:
        raw=C.parent();image=C.compose(raw)
        assert H(raw)==C.PARENT and H(image)==PIN and C.inverse(image)==raw
        result.update(parent_SHA256=H(raw),candidate_SHA256=H(image))
        paths=[Path(__file__),Path(C.__file__),Path(BASE.__file__),Path(C.Core.__file__),Path(BASE.Menu.__file__),
               Path(BASE.Gate.__file__),Path(C.Area.__file__),Path(Flat.__file__),Path(T.__file__),Path(IRQ.__file__)]
        result['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
        result['fixed_IRQ']=IRQ.fixed(raw,image);save()
        clones=[raw[C.off(b,0x8000):C.off(b,0x8044)]for b in(49,126)]
        assert clones[0]==clones[1]and H(clones[0])==IRQ.IRQ_SHA
        assert image[C.off(49,0x8000):C.off(49,0x8044)]==clones[0]
        result['fixed_IRQ']['Darkwing_lower49_exact_IRQ_clone']=H(clones[0]);save()
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            stack.enter_context(patch.object(IRQ,'CPU',CPU))
            for name in NAMES:
                if any(r['hero']==name and r['passed']for r in result['rows']):continue
                result['rows'].append(family(raw,image,name));save()
                print('PIT_SHARED_PASS',name,result['rows'][-1]['NMI_pairs'],result['rows'][-1]['IRQ_vectors'],flush=True)
        assert all(H((ROOT/p).read_bytes())==v for p,v in result['bindings'].items())
        result.update(passed=True,bindings_unchanged=True,
            scope='Independent actual cold/menu/Start plus explicit later audio queue/SFX/pause APIs; selected actual IRQ cuts, no gameplay traversal or exhaustive new-player IRQ claim.')
    except BaseException as error:
        result['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        result['writer_stopped']=True;save();print('PIT_SHARED_RECEIPT',result['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
