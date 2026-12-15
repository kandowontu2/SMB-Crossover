"""Resident-fence IRQ/NMI cuts and exclusion from genuine imported music."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import qualify_bgm_queue_fence_1214 as Q
import qualify_bgm_browser_isr_1214 as Previous
import qualify_bgm_delta_active_1214 as Active

UI,Delta,Fence,T,N=Q.UI,Q.Delta,Q.Fence,Q.T,Q.N
DIRECT=N.invoke


def leaf_skip(image):
    from verify_native_relocation import NesMPU
    class Memory(list):
        def __getitem__(self,at):
            if isinstance(at,int):assert not Fence.START<=at<Fence.END,'Clean pending state fetched the E leaf'
            return super().__getitem__(at)
    m=Memory([0]*65536);start=UI.off(99,0xa000);m[0xa000:0xc000]=image[start:start+8192];cases=0
    assert bytes(m[0xa299:0xa2a2])==bytes.fromhex('adfb0210034cd7e460')
    for pending in range(128):
        for flags in range(256):
            m[Delta.PENDING]=pending;c=NesMPU(memory=m,pc=0xa299);c.a,c.x,c.y,c.p,c.sp=91,57,13,flags,224;c.stPushWord(0x7aff)
            for _ in range(4):
                if c.pc==0x7b00:break
                c.step()
            assert(c.pc,c.sp,c.x,c.y)==(0x7b00,224,57,13)
            assert c.p&0x7d==flags&0x7d
            cases+=1
    return dict(passed=True,cases=cases,all_clean_pending_values_and_flag_bytes=True,E_leaf_reads=0,
        implication='The branch skips the E target before any E access whenever bit7 is clear, independent of the currently mapped imported E image.')


def gate_vectors(raw,image,built,index):
    reached=set();counts={'IRQ':0,'NMI':0};minimum=255;mode='busy'
    def watch(c):
        nonlocal minimum
        m=c.memory
        if not getattr(m,'fence_ISR_watch',False)or getattr(m,'bgm_ISR_arena',False):return
        tag,pc=T.point(c)
        if not(tag==255 and Fence.START<=pc<Fence.END or tag==0xe3 and pc==Fence.CALLER):return
        assert m.rawtags[3]==255 and m[Delta.PENDING]&128
        key=mode,tag,pc
        if key in reached:return
        reached.add(key)
        for kind in('IRQ','NMI'):
            result=Previous.probe(c,kind,built['metadata']['picture_context_addresses'],set())
            assert not result['masked'];counts[kind]+=1;minimum=min(minimum,result['minimum_SP'])
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):watch(self);return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m,name=Q.arena(raw,image,index);N.put(m,SavedJoypad1Bits=0,SavedJoypad2Bits=0,CrossoverMenuButtons=0,CrossoverMenuPressed=0)
        m.fence_ISR_watch=True;N.invoke(m,'CrossoverMenuInput');m.fence_ISR_watch=False
        assert m[Delta.PENDING]&128
        UI.Names.Fixture.P.normal_nmi(m);N.put(m,NmiDisable=255,FamilyMainCommit=1)
        mode='admit';m.fence_ISR_watch=True;N.invoke(m,'CrossoverMenuInput');m.fence_ISR_watch=False
        assert not m[Delta.PENDING]&128 and m[0x4ae]==31
    assert len(reached)==8 and counts=={'IRQ':8,'NMI':8},(reached,counts)
    return dict(passed=True,row=index,name=name,IRQ=counts['IRQ'],NMI=counts['NMI'],minimum_SP=minimum,
        both_queue_branches_reached=True,raw_registers_liveframe_SMC_graphics_queue_pending_preferences_audio_maps_exact=True)


def imported(m,built):
    assert N.get(m,'SoundTestPlaying')==1 and m.rawtags[3]==238 and not m[Delta.PENDING]&128
    edges=idle_heads=0
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):
            nonlocal edges,idle_heads
            if self.memory.rawtags[1]==0xe3 and self.pc==Fence.CALLER:edges+=1
            if self.memory.rawtags[1]==0xe3 and self.pc==0xa299:idle_heads+=1
            return super().step()
    N.put(m,NmiDisable=255,FamilyMainCommit=1,SavedJoypad1Bits=0,SavedJoypad2Bits=0,CrossoverMenuButtons=0,CrossoverMenuPressed=0)
    original=tuple(m.rawtags),bytes(m[0x200:0x300]),bytes(m[0x6f3d:0x7307]),tuple(map(bytes,m.ram[1:8]))
    with patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        for _ in range(16):DIRECT(m,'CrossoverMenuInput')
    assert edges==0 and idle_heads==16 and(tuple(m.rawtags),bytes(m[0x200:0x300]),bytes(m[0x6f3d:0x7307]),tuple(map(bytes,m.ram[1:8])))==original
    return dict(passed=True,genuine_GBPit_nonzero_playing=True,physical_E=110,idle_updates_without_NMI=16,actual_owned_idle_heads=idle_heads,resident_gate_edges=0,
        OAM_native_audio_all7_private_banks_maps_exact=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--emit-only',action='store_true');a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();_,_,built,_,delta=Q.Q.models(raw);image=Fence.compose(delta)
    q=dict(parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(Fence.__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0,rows={},source_qualified=False)
    path=None;outer=None
    if not a.emit_only:
        assert a.output is not None;path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_queue_fence_ISR_1214']=q
    q['clean_branch_exclusion']=leaf_skip(image)
    for i in(1,10,41,44,45,51,56,61,65,68,70,72):
        q['rows'][str(i)]=gate_vectors(raw,image,built,i)
        if path:path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('FENCE_ISR',i,flush=True)
    with patch.object(Active,'active',imported):q['real_playback']=Active.run(raw,image,built)
    q['passed']=True
    if path:path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('FENCE_ISR_RESULT '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
