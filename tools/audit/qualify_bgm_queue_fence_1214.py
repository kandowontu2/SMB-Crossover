"""Reproduce merged native packets, then exercise every deferred title row."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import component_bgm_queue_fence_1214 as Fence
import qualify_bgm_delta_queue_1214 as Q

UI,Delta,T,N=Q.UI,Q.Delta,Q.T,Q.N


def arena(raw,image,index):
    text=Q.Picture.Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']);name=Q.Picture.Audit.ALIAS.get(text,text)
    identity=Q.Picture.Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    m=Q.Picture.initialized_menu(raw,identity['slot'])
    for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
    UI.Names.Fixture.P.normal_nmi(m);m.bundle=dict(m.bundle,raw=image)
    for w,tag in enumerate(tuple(m.rawtags)):m.raw_page(w,tag)
    N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
    m[0x2ff]=255;N.invoke(m,'SoundTestQueue')
    return m,name


def stale_merge(raw,image):
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m,name=arena(raw,image,2);first=m[0x4ae]
        # The historical UI.key fixture clears BufferOffset on entry.  A
        # genuine second Main must preserve it until normal NMI consumes it.
        N.put(m,SavedJoypad1Bits=0,SavedJoypad2Bits=0,CrossoverMenuButtons=0,CrossoverMenuPressed=0)
        N.invoke(m,'CrossoverMenuInput')
        assert(first,m[0x4ae])==(31,62),(first,m[0x4ae])
        assert set(Q.commands(m))=={0x3f1d,0x3f11,0x20c8,0x2287,0x222c}
    return dict(passed=True,old_first_queue=first,old_before_any_NMI_second_idle_queue=62,target_Hero=2,
        conclusion='The deferred details were admitted on a second Main before NMI consumed the hero packet. Native failed records have the same concatenated packet structure.')


def delayed(raw,image,index):
    entries=0
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):
            nonlocal entries
            m=self.memory
            if getattr(m,'fence_watch',False)and m.rawtags[1]==0xe3 and self.pc==Fence.CALLER:
                assert m.rawtags[3]==255,('Every actual dirty-idle edge executes resident E127',index,m.rawtags)
                assert m[Delta.PENDING]&128 and N.get(m,'CrossoverMenuState')==8
                entries+=1
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m,name=arena(raw,image,index);first=m[0x4ae];packet=bytes(m[0x4af:0x4b0+first]);pending=m[Delta.PENDING]
        stable=lambda:(tuple((a,v)for a,v in Q.context(m)[0]if a!=0x7308),*Q.context(m)[1:])
        state=stable();oam=bytes(m[0x200:0x300]);chrmeta=bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef]);m.fence_watch=True
        # Saved input is a stable NMI sample.  CrossoverMenuInput has no
        # repeat generator: a held value already in Buttons has no fresh edge.
        for held in(0,4):
            N.put(m,SavedJoypad1Bits=held,SavedJoypad2Bits=0,CrossoverMenuButtons=held,CrossoverMenuPressed=0)
            for _ in range(16):
                N.invoke(m,'CrossoverMenuInput')
                assert not N.get(m,'CrossoverMenuPressed')
                assert m[0x4ae]==first and bytes(m[0x4af:0x4b0+first])==packet and m[Delta.PENDING]==pending
                assert stable()==state and bytes(m[0x200:0x300])==oam and bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef])==chrmeta
        before=entries;assert before==32
        UI.Names.Fixture.P.normal_nmi(m);assert m[0x4ae]==0 and m[0x4af]==0
        N.put(m,NmiDisable=255,FamilyMainCommit=1);N.invoke(m,'CrossoverMenuInput')
        assert entries==before+1 and m[0x4ae]==31 and not m[Delta.PENDING]&128
        assert set(Q.commands(m))=={0x2287,0x222c}
        assert bytes(m[0x200:Delta.PENDING])+bytes(m[Delta.PENDING+1:0x300])==oam[:Delta.PENDING-0x200]+oam[Delta.PENDING-0x200+1:]
        assert not m[0x146],'Details do not request another CHR publication'
        UI.Names.Fixture.P.normal_nmi(m);N.put(m,NmiDisable=255,FamilyMainCommit=1)
        for _ in range(16):N.invoke(m,'CrossoverMenuInput');assert not m[0x4ae]
        assert entries==33
    return dict(passed=True,row=index,name=name,hero_packet_bytes=first,pre_NMI_idle_updates_held_and_released=32,
        queue_and_pending_graphics_preferences_audio_banks_maps_unchanged_while_busy=True,
        after_NMI_exact_details_bytes=31,clean_idle_calls=16,E127_edges=entries,no_dropped_details=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('rows',nargs='*',type=int);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();_,_,_,old,delta=Q.models(raw);image=Fence.compose(delta,proposed=True)
    assert Fence.inverse(image,proposed=True)==delta and Fence.compose(image,proposed=True)==image
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.get('BGM_UI_queue_fence_1214',{})
    if q.get('candidate_SHA256')!=UI.H(image):q=dict(rows={})
    q.update(parent_SHA256=UI.H(raw),Delta_Budget_predecessor_SHA256=UI.H(delta),candidate_SHA256=UI.H(image),source_SHA256=UI.H(Path(__file__).read_bytes()),
        composer_source_SHA256=UI.H(Path(Fence.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,source_qualified=False,proposed_lease=[127,Fence.START,Fence.END])
    outer['BGM_UI_queue_fence_1214']=q
    q['native_merge_reproduced']=stale_merge(raw,delta);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    for i in a.rows or range(75):
        if str(i)in q['rows']:continue
        row=delayed(raw,image,i);row['coupled_final_endpoint']=Q.one(raw,old,image,i)
        q['rows'][str(i)]=row;path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('FENCE_ROW',i,row['hero_packet_bytes'],flush=True)
    q['all75_passed']=len(q['rows'])==75;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
