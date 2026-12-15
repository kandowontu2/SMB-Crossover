"""Actual IRQ/busy NMI across both initialized browser publication phases."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import qualify_bgm_delta_queue_1214 as Q
import qualify_bgm_browser_isr_1214 as Previous

UI,Delta,T,N=Q.UI,Q.Delta,Q.T,Q.N


def one(raw,image,built,index):
    name=Q.Picture.Audit.ALIAS.get(Q.Picture.Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']),Q.Picture.Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']))
    identity=Q.Picture.Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    reached=set();counts=Counter();minimum=255;deep=None;seen_data=set();phases=set()
    addresses=built['metadata']['picture_context_addresses'];start=built['symbols']['GroupHero'];end=built['symbols']['PackedProfile']+18
    c_stores={built['symbols'][x]for x in('RemoteDataMap','RemoteDataRestore')}
    def watch(c):
        nonlocal minimum,deep
        m=c.memory
        if not getattr(m,'delta_ISR_watch',False)or getattr(m,'bgm_ISR_arena',False):return
        if deep is None or c.sp<deep[0]:deep=(c.sp,Q.Picture.ISR.clone(m),T.regs(c))
        tag,pc=T.point(c)
        if pc==0xa444 and tag==0xe3 and m[5]==16 and m[6]==0x20 and m[7]==0xc8:seen_data.add(m.rawtags[2]&127)
        owned=tag==0xe3 and(start<=pc<end or 0xa1f2<=pc<0xa21e or 0xa299<=pc<0xa2a9 or 0xa3a7<=pc<0xa3e3 or 0xa444<=pc<0xa46f)or tag==-1 and 0x15a<=pc<0x17b
        key=tag,pc,m.delta_phase
        if not owned or key in reached:return
        reached.add(key);phases.add(m.delta_phase)
        for kind in('IRQ','NMI'):
            r=Previous.probe(c,kind,addresses,c_stores);counts[kind+'_masked'if r['masked']else kind]+=1;minimum=min(minimum,r['minimum_SP'])
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):watch(self);return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m=Q.Picture.initialized_menu(image,identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        UI.Names.Fixture.P.normal_nmi(m)
        N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
        m[0x2ff]=255;m.delta_phase='hero';m.delta_ISR_watch=True;N.invoke(m,'SoundTestQueue');m.delta_ISR_watch=False
        assert m[Delta.PENDING]==255
        UI.Names.Fixture.P.normal_nmi(m)
        N.put(m,NmiDisable=255,FamilyMainCommit=1)
        m.delta_phase='idle_details';m.delta_ISR_watch=True;T.Q.P.O.UI.key(m,0);m.delta_ISR_watch=False
        assert not m[Delta.PENDING]&128 and set(Q.commands(m))=={0x2287,0x222c}
        assert phases=={'hero','idle_details'}
        sp,arena,regs=deep;arena.delta_ISR_watch=False;c=UI.Names.Fixture.CurrentAuditCPU(memory=arena,pc=regs[5]);c.a,c.x,c.y,c.p,c.sp=regs[:5]
        for kind in('IRQ','NMI'):
            r=Previous.probe(c,kind,addresses,c_stores);counts['deep_'+kind+'_masked'if r['masked']else'deep_'+kind]+=1;minimum=min(minimum,r['minimum_SP'])
    return dict(passed=True,name=name,row=index,reached_heads=len(reached),ISR_counts=dict(counts),minimum_SP=minimum,deepest_foreground_SP=sp,
        phases=sorted(phases),data_window_banks=sorted(seen_data),
        scope='Actual initialized title palette and both stoppedMode8 publication phases. Each reached owned/public transport instruction and actual deepest callback. RawAXYP/liveframe/all33SMC/ZP03..0A/hiddenOAMloans/pending/preferences/text/8WRAM/maps retained. BusyNMI consumes no partial OAM/CHR/text. Native physical timing remains separate.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--emit-only',action='store_true');ap.add_argument('rows',nargs='*',type=int);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();_,_,built,_,image=Q.models(raw)
    q=dict(parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(Delta.__file__).read_bytes()),
        palette_budget_source_SHA256=UI.H(Path(Q.Budget.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,source_qualified=False,rows={})
    outer=None;path=None
    if not a.emit_only:
        assert a.output is not None;path=a.output/'receipt.json';outer=json.loads(path.read_bytes());previous=outer.get('BGM_UI_delta_ISR_1214',{})
        if previous.get('candidate_SHA256')==q['candidate_SHA256']:q['rows']=previous.get('rows',{})
        outer['BGM_UI_delta_ISR_1214']=q
    for i in a.rows or(1,10,41,44,45,51,56,61,65,68,70,72):
        if str(i)in q['rows']:continue
        row=one(raw,image,built,i);q['rows'][str(i)]=row
        if path:path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('DELTA_ISR_ROW '+json.dumps(row,separators=(',',':')),flush=True)
    if a.emit_only:print('DELTA_ISR '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
