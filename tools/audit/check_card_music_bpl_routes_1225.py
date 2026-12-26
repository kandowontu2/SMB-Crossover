"""Limited initialized real-Main comparison of the frozen Task11 BPL plan.

Stop at the first unexplained state/public-return difference. Nothing here
installs an image, changes the plan, injects a tick or repairs game state.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import profile_lives_exit_calls_1225 as Exit
import study_card_music_bpl_1225 as Plan

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_BPL_route_comparison_1225'
PLAN_SHA='59372751ffa4f1d546c97ba2789ffb0af0d183ecf80460c335c6c59d95d3b2b0'
CANDIDATE='451bc7a99942bae11edcb903d0cf7406025c7ede8665f0dee861efbafdcf7705'
H=lambda b:sha256(b).hexdigest()
T=Exit.T


def capture(raw,name):
    """Use the established real menu confirmation and initialized lives route."""
    ordinary=T.B.main_step;count=0;phases=[]
    class Reached(Exception):pass
    def step(m,pad,trace=None):
        nonlocal count
        count+=1;s=Exit.state(m)
        if not phases or phases[-1][1:]!=[s['OperMode'],s['OperMode_Task'],s['ScreenRoutineTask']]:
            phases.append([count,s['OperMode'],s['OperMode_Task'],s['ScreenRoutineTask']])
        if s['OperMode']==1 and s['OperMode_Task']==1 and s['ScreenRoutineTask']==10:raise Reached(m)
        return ordinary(m,pad,trace)
    with T.context(),patch.object(T.B,'main_step',step):
        try:T.Q.P.start(raw,name)
        except Reached as r:return r.args[0],count,phases
    raise AssertionError(('Task10 not reached',name))


def snapshot(m):
    return dict(native=T.peek(m,0,0x8000),ram=tuple(map(bytes,m.ram)),vram=bytes(m.vram),
        maps=tuple(m.rawtags),banks=tuple(m.banks),chr=tuple(m.chr_latches),
        PPU=(m.ppuctrl,m.ppu_addr,m.toggle,m.buffer,m.ppu_reads,m.upper,m.lastset),
        protection=tuple(m.protection),pad=getattr(m,'controller_pad',None),serial=tuple(getattr(m,'serial_index',[])))


def digest(s):
    return dict(native_SHA256=H(s['native']),WRAM_SHA256s=[H(b)for b in s['ram']],
        WRAM_banks=len(s['ram']),VRAM_SHA256=H(s['vram']),maps=s['maps'],banks=s['banks'],
        CHR=s['chr'],PPU=s['PPU'],protection=s['protection'],pad=s['pad'],serial=s['serial'])


def differences(a,b):
    native=[(i,x,y)for i,(x,y)in enumerate(zip(a['native'],b['native']))if x!=y]
    ram=[(bank,i,x,y)for bank,(old,new)in enumerate(zip(a['ram'],b['ram']))
        for i,(x,y)in enumerate(zip(old,new))if x!=y]
    vram=[(i,x,y)for i,(x,y)in enumerate(zip(a['vram'],b['vram']))if x!=y]
    return dict(native=[dict(address=f'{i:04X}',before=x,after=y)for i,x,y in native],
        WRAM=[dict(bank=k,offset=f'{i:04X}',before=x,after=y)for k,i,x,y in ram],
        VRAM=[dict(address=f'{i:04X}',before=x,after=y)for i,x,y in vram],
        other={k:[a[k],b[k]]for k in('maps','banks','chr','PPU','protection','pad','serial')if a[k]!=b[k]})


def run_main(m):
    trace=Exit.Trace.Calls()
    with T.context():main,nmi=T.B.main_step(m,0,trace)
    io=list(m.joint_io_writes)
    return dict(Main_cycles=main,NMI_cycles=nmi,public_return=trace.end,
        GetAreaMusic_calls=trace.closed.get((254,0x8d8b),{}).get('calls',0),
        WriteTopScore_calls=trace.closed.get((131,0xb645),{}).get('calls',0),
        IO_writes=io,APU_writes=[(a,v)for a,v in io if(0x4000<=a<=0x4017 and a!=0x4014)or 0x5000<=a<=0x5015],
        PPU_log=list(m.ppu_log),OAM_DMA=list(m.joint_oam_dma),ordered_IO_reads=list(m.joint_reads),
        blocked=list(m.blocked))


def compare(raw,candidate,name):
    a,route,phases=capture(raw,name);b,newroute,newphases=capture(candidate,name)
    sa,sb=snapshot(a),snapshot(b);d=differences(sa,sb)
    assert route==newroute and phases==newphases and not any(d.values()),('Before changed Task11',name,d)
    result=dict(name=name,passed=False,initialized_Menu_and_lives_seed_exact=True,
        initial_route_Main=route,phase_history=phases,initial_state=digest(sa),rows=[],
        title_and_shared_entry_scope='Established menu seed/confirm route remains exact beforeTask10. This route has no mode0 Task11 or WriteTopScore entry; those callers remain unsupported coverage gaps, not fabricated caller fixtures.')
    stage=0
    for index in range(10):
        before=Exit.state(a);assert before==Exit.state(b),('Native phase mismatch',name,index,before,Exit.state(b))
        left=run_main(a);right=run_main(b);sa,sb=snapshot(a),snapshot(b);d=differences(sa,sb)
        row=dict(route_Main=route+index,before=before,after=[Exit.state(a),Exit.state(b)],
            baseline={k:v for k,v in left.items()if k not in('OAM_DMA','PPU_log','ordered_IO_reads','IO_writes')},
            candidate={k:v for k,v in right.items()if k not in('OAM_DMA','PPU_log','ordered_IO_reads','IO_writes')},
            complete_state_hashes=[digest(sa),digest(sb)],state_differences=d,
            ordered_PPU_exact=left['PPU_log']==right['PPU_log'],complete_OAM_DMA_exact=left['OAM_DMA']==right['OAM_DMA'],
            ordered_IO_reads_exact=left['ordered_IO_reads']==right['ordered_IO_reads'],
            ordered_APU_exact=left['APU_writes']==right['APU_writes'])
        result['rows'].append(row)
        print('BPL_REAL_MAIN',name,route+index,before['OperMode_Task'],before['ScreenRoutineTask'],
            left['public_return'],right['public_return'],'native_differences',len(d['native']),flush=True)
        assert not left['blocked']and not right['blocked']
        # No A/X/Y/P-dead assumption is imported from the unqualified oldtrial.
        # A public return mismatch is a precise modeled ABI counterexample;
        # whether its changed register is live in a later native successor is
        # explicitly not established by resetting another fixture CPU.
        if left['public_return']!=right['public_return']:
            result['first_counterexample']=dict(kind='Actual Main public-return tuple differs',
                route_Main=route+index,baseline=left['public_return'],candidate=right['public_return'],
                scope='Fails exact public-return equality at the real Main boundary in this source fixture. Hardware reachability or gameplay impact of a later live register consumer is not claimed; successor-liveness proof is absent. Stop before treating the difference as dead.')
            return result
        if before['ScreenRoutineTask']==10 and any(d.values()):
            result['first_counterexample']=dict(kind='State differs before changedTask11',route_Main=route+index);return result
        if before['OperMode_Task']==3:
            stage+=1
            if stage==2:break
    result['passed']=True
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert H(Path(Plan.__file__).read_bytes())==PLAN_SHA
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Plan.PIN
    records=Plan.local_records(raw);candidate=Plan.apply(raw,records);assert H(candidate)==CANDIDATE
    q=dict(passed=False,source_only=True,source_SHA256=H(Path(__file__).read_bytes()),
        input_SHA256=Plan.PIN,plan_source_SHA256=PLAN_SHA,candidate_SHA256=CANDIDATE,
        ROM_files=0,ROM_modified=False,Mesen=False,new_allocation=False,extra_audio_ticks=0,
        authorized_scope='Initialized actualMain/lives routes, failfast before native; frozen451bc7 plan unchanged.',rows={})
    with patch.object(Plan,'KEY',KEY):
        for name in('MARIO','SCROOGE MCDUCK','KIRBY','OCTOPUS','FF FIGHTER','HULK HOGAN'):
            result=compare(raw,candidate,name);q['rows'][name]=result;Plan.save(a.output/'receipt.json',q)
            if 'first_counterexample'in result:
                q['stopped_on_first_counterexample']=True;q['remaining_not_run']=[n for n in('MARIO','SCROOGE MCDUCK','KIRBY','OCTOPUS','FF FIGHTER','HULK HOGAN')if n not in q['rows']]
                break
        else:q['passed']=True
        assert H(rom.read_bytes())==Plan.PIN and H(Path(Plan.__file__).read_bytes())==PLAN_SHA
        Plan.save(a.output/'receipt.json',q)
    print('BPL_REAL_MAIN_COMPLETE',q['passed'],q.get('stopped_on_first_counterexample',False),flush=True)


if __name__=='__main__':main()
