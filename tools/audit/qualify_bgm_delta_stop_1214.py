"""Real playing-to-new-hero stop NMIs at reached publication instructions."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import qualify_bgm_delta_active_1214 as Active

Q,UI,Delta,T,N=Active.Q,Active.UI,Active.Delta,Active.T,Active.N


def probe(c,built,stopped_reference=False):
    m=Q.Picture.ISR.clone(c.memory);m.delta_stop_watch=False
    if stopped_reference:N.put(m,SoundTestCommand=0)
    cpu=UI.Names.Fixture.CurrentAuditCPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
    regs=T.regs(cpu);live=bytes(m[0x101+cpu.sp:0x200]);smc=bytes(m[0x15a:0x17b])
    before=(bytes(m[3:11]),bytes(m[0x200:0x300]),bytes(m[0x4ae:0x503]),bytes(m[0x6f3d:0x7307]),tuple(map(bytes,m.ram[1:8])),tuple(m.chr_latches))
    assert N.get(m,'SoundTestCommand')==(0 if stopped_reference else 2)and not N.get(m,'SoundTestPlaying')
    m.writes.clear();m.joint_io_writes.clear();cpu.nmi();minimum=cpu.sp
    for _ in range(200000):
        if(cpu.pc,cpu.sp)==(regs[5],regs[4]):break
        minimum=min(minimum,cpu.sp);assert m[cpu.pc],('Stop NMI BRK',T.point(cpu));cpu.step()
    else:raise AssertionError(('Stop NMI bound',T.point(cpu)))
    assert T.regs(cpu)==regs and bytes(m[0x101+cpu.sp:0x200])==live and bytes(m[0x15a:0x17b])==smc
    after=(bytes(m[3:11]),bytes(m[0x200:0x300]),bytes(m[0x4ae:0x503]),bytes(m[0x6f3d:0x7307]),tuple(map(bytes,m.ram[1:8])),tuple(m.chr_latches))
    assert before==after,('Stop NMI preserves graphic loans and all audio state',T.point(c))
    assert N.get(m,'SoundTestCommand')==0
    apu=[(a,v)for a,v in m.writes if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015]
    # Native NMI owns an earlier4015/4011/5015 preamble.  Compare the whole
    # ordered trace to actual initialized Command0/Playing0, rather than
    # incorrectly omitting that literal native prefix.
    assert apu[-3:]==[(0x4015,0),(0x5015,0),(0x4011,0)]
    assert not any(a in(0x2006,0x2007,0x4014)for a,v in m.joint_io_writes)
    expected=list(c.memory.rawtags)
    if c.pc in{built['symbols'][x]for x in('RemoteDataMap','RemoteDataRestore')}:expected[2]=c.memory[0x7da1]
    assert tuple(m.rawtags)[:3]==tuple(expected)[:3],('Stop NMI A/C/8000 map',T.point(c),tuple(c.memory.rawtags),tuple(m.rawtags),expected)
    if stopped_reference:return dict(apu=apu,minimum_SP=minimum,maps=tuple(m.rawtags))
    reference=probe(c,built,True)
    assert apu==reference['apu'],('Full authored stopped NMI requests',T.point(c),apu,reference)
    assert tuple(m.rawtags)==reference['maps'],('Authored stopped E release',T.point(c),tuple(m.rawtags),reference)
    return min(minimum,reference['minimum_SP'])


def change(m,built):
    assert N.get(m,'SoundTestHero')==41 and N.get(m,'SoundTestPlaying')==1 and N.get(m,'SoundTestIndex')==1
    reached=set();minimum=255
    start,end=built['symbols']['GroupHero'],built['symbols']['PackedProfile']+18
    def watch(c):
        nonlocal minimum
        memory=c.memory
        if not getattr(memory,'delta_stop_watch',False)or memory.rawtags[1]!=0xe3:return
        if not(start<=c.pc<end or 0xa3a7<=c.pc<0xa3e3 or 0xa444<=c.pc<0xa46f):return
        if c.pc in reached:return
        assert N.get(memory,'NmiDisable')==255 and N.get(memory,'SoundTestCommand')==2
        reached.add(c.pc);minimum=min(minimum,probe(c,built))
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):watch(self);return super().step()
    N.put(m,NmiDisable=255,FamilyMainCommit=1);m.delta_stop_watch=True
    with patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):T.Q.P.O.UI.key(m,8)
    m.delta_stop_watch=False
    assert len(reached)>=160 and not N.get(m,'SoundTestPlaying')and N.get(m,'SoundTestIndex')==0
    assert m[Delta.PENDING]&128 and m[0x4ae]<=31
    return dict(passed=True,real_previous_Hero=41,real_nonzero_playing_cue=1,new_Hero=N.get(m,'SoundTestHero'),
        actual_reached_busy_stop_NMIs=len(reached),minimum_SP=minimum,
        native_audio_and_all7_private_banks_unchanged=True,full_APU_requests_equal_authored_stopped_Command0=True,
        command2_consumed_as_authored=True,raw_registers_live_stack_SMC_graphics_loans_CHR_exact=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();_,_,built,_,image=Q.models(raw)
    # The same checked public input recipe performs actualRight, A and30
    # imported music NMIs.  Its callback now changes hero while still playing.
    original=Active.active
    with patch.object(Active,'active',change):result=Active.run(raw,image,built)
    q=dict(result,parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(Delta.__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_delta_stop_NMI_1214']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('DELTA_STOP '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
