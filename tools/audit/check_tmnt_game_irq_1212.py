"""Actual joint-TMNT normal-NMI lifecycle and reached $8000 IRQ cuts.

Only one aggregate; cold/menu/controller fixtures remain in memory. No
manufactured I-clear driver entry, emulator, ROM or installed-file writer.
"""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import json
import traceback

import compose_tmnt_joint_1212 as C
import check_mario_native_music_1211 as Flat
import check_kirby_joint_irq_1211 as IRQ
import check_pit_ingress_menu_1212 as Menu

ROOT,H,T,N=C.ROOT,C.H,Flat.T,Flat.N
OUT=ROOT/'build/tmnt-game-irq-1212/receipt.json'
NAMES=('LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO')
BASE_TRACE=T.Trace


class Capture(BASE_TRACE):
    last=None
    def run(self,cpu,stop):
        type(self).last=cpu
        return super().run(cpu,stop)


class CPU(Flat.CurrentCPU):
    watch=None
    def step(self):
        if isinstance(self.memory,T.AuditBus)and type(self).watch:type(self).watch(self)
        return super().step()


def bindings():
    paths=(__file__,C.__file__,C.Host.__file__,C.Fast.__file__,C.Packed.__file__,
           Flat.__file__,T.__file__,IRQ.__file__,Menu.__file__)
    return {Path(p).relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in paths}


class Probe:
    def __init__(self,p,variant,exhaustive):
        self.p=p;self.s=p['symbols'];self.variant=variant;self.exhaustive=exhaustive
        self.heads={0xe6:{r['pc']for r in p['a']['instructions']},
            0xb2:{r['pc']for r in(*p['player']['instructions'],*p['helper']['instructions'])},
            0xee:{r['pc']for r in p['bridge']['instructions']},
            0xa6:{r['pc']for r in p['gate']['instructions']}}
        self.seen=set();self.reached={tag:set()for tag in self.heads};self.counts=Counter()
        self.costs=Counter();self.lower=Counter();self.api=Counter();self.requests=[]
        self.pending=None;self.loans=0;self.minimum=255;self.phase='cold';self.phase_views=set()
        self.reference=None;self.frames=0;self.irq_points=[];self.contexts=Counter()
    def native(self,m):
        assert(N.get(m,'SelectedCharacter'),N.get(m,'TnVariant'),N.get(m,'XgAudioCharacter'),N.get(m,'RgAudioCharacter'),m.rawtags[3])==(19,self.variant,0xf8,19,0xee)
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.pending and(pc,c.sp)==self.pending['stop']:
            q=self.pending
            assert T.peek(m,0xde,0xec)==q['loan']and(m[3],m[4])==q['small']
            assert(m.rawtags[0],m.rawtags[1],m.rawtags[2],m.rawtags[3])==(0xfe,0xe6,q['C'],0xee)
            assert N.get(m,'CurrentBankC')==q['logical_C']and m[0x145]==q['logical_A']
            assert T.peek(m,0x15a,0x17b)==q['SMC']and T.peek(m,0x101+c.sp,0x200)==q['live']
            self.pending=None;self.loans+=1
        if(tag,pc)==(0xee,self.s['JTnBridge']):
            assert self.pending is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.pending=dict(stop=((ret+1)&65535,c.sp+2),loan=T.peek(m,0xde,0xec),small=(m[3],m[4]),
                C=m.rawtags[2],logical_C=N.get(m,'CurrentBankC'),logical_A=m[0x145],
                SMC=T.peek(m,0x15a,0x17b),live=T.peek(m,0x103+c.sp,0x200))
        if tag==0xb2:
            for kind in('Init','Play','Poll'):
                if pc==self.s['TnNative'+kind]:
                    self.api[kind]+=1
                    assert m.rawtags[3]==0xee and N.get(m,'TnVariant')==self.variant
                    if kind=='Init':
                        assert T.peek(m,0x7400,0x74bc)==bytes(188)
                        self.requests.append(c.a+1)
        if pc not in self.heads.get(tag,()):return
        self.reached[tag].add(pc);self.minimum=min(self.minimum,c.sp)
        view=m.rawtags[0];assert view in(0xfe,0xe8)
        self.contexts[(view,m.rawtags[1],m.rawtags[2],m.rawtags[3],N.get(m,'CurrentBankC'))]+=1
        key=(tag,pc,c.sp,bool(c.p&4),view)
        if c.p&4:
            if key not in self.seen:
                before=T.regs(c);clock=c.processorCycles;c.irq()
                assert T.regs(c)==before and c.processorCycles==clock
                self.counts['masked_states']+=1;self.seen.add(key)
            return
        if self.reference is None:return
        if self.exhaustive:
            if key in self.seen:return
        elif view in self.phase_views:return
        self.seen.add(key);self.phase_views.add(view)
        old=CPU.watch;CPU.watch=None
        try:
            for pending in(0,128):
                cycles,_=IRQ.vector(c,pending,self.reference)
                assert cycles==120
                self.costs[cycles]+=1;self.counts['IRQ_'+str(pending)]+=1;self.lower[view]+=1
        finally:CPU.watch=old
        if len(self.irq_points)<24:self.irq_points.append([tag,pc,c.sp,c.p,view])
    def frame(self,m,fields=None,phase=None):
        if fields:N.put(m,**fields)
        if phase is not None:self.phase=phase;self.phase_views=set()
        seed=N.fork(m);T.clear(m);CPU.watch=None
        T.normal_nmi(m);self.reference=Capture.last
        assert self.reference is not None
        before=self.api.copy();self.pending=None;T.clear(seed);CPU.watch=self.watch
        try:T.normal_nmi(seed)
        finally:CPU.watch=None
        replay=Capture.last
        assert self.pending is None
        T.equal(seed,m,(NAMES[self.variant],self.phase),[T.regs(replay),T.regs(self.reference)])
        self.frames+=1
        return self.api['Init']-before['Init'],self.api['Play']-before['Play']
    def result(self):
        return dict(normal_NMI_pairs=self.frames,API_calls=dict(self.api),requests=list(self.requests),
            bridge_returns=self.loans,minimum_SP=self.minimum,head_SP_I_lower_states=len(self.seen),
            reached_heads={str(t):len(v)for t,v in self.reached.items()},counts=dict(self.counts),
            IRQ_cycles=dict(self.costs),IRQ_lower_views=dict(self.lower),selected_cuts=self.irq_points,
            contexts=[[*k,n]for k,n in sorted(self.contexts.items())],
            full_resumed_RAM_ZP_private_maps_SMC_CPU_ordered_IO_PPU_OAM_exact=True,
            bridge_DE_EB_03_04_live_stack_and_raw_logical_maps_exact=True,
            actual_I_preserved_never_forced_clear=True)


def lifecycle(image,p,name,variant,save,q):
    r=Probe(p,variant,variant==0);m=T.Q.P.start(image,name);r.native(m)
    phases=[]
    for role,(area,event)in enumerate([(1<<n,0)for n in range(7)]+[(0,1),(0,2),(0,4),(0,8),(0,64)]):
        start=len(r.requests);a,b=r.frame(m,dict(AreaMusicQueue=area,EventMusicQueue=event),f'role{role}')
        assert(a,b)==(1,0)and r.requests[start:]==[C.Host.TRACKS[role]]
        for _ in range(2):assert r.frame(m)==(0,1)
        r.native(m);phases.append([area,event,C.Host.TRACKS[role]])
        q['progress']=dict(name=name,phase=role,frames=r.frames,IRQ_vectors=sum(r.lower.values()));save()
    effects=[]
    for field,value in(('Square1SoundQueue',1),('Square2SoundQueue',128),('NoiseSoundQueue',1)):
        r.frame(m,dict(AreaMusicQueue=1,EventMusicQueue=0),field)
        for tick in range(4):r.frame(m,{field:value}if not tick else None)
        writes=[(a,v)for a,v in m.joint_io_writes if 0x4000<=a<=0x4017]
        assert writes;effects.append([field,value,len(writes)])
    r.frame(m,dict(AreaMusicQueue=1,EventMusicQueue=0),'sustained')
    for _ in range(12):assert r.frame(m)==(0,1)
    # Pause/resume is earned through the actual Start input and native
    # debounce, rather than setting the paused flag as the tested behavior.
    T.B.main_step(m,16);assert N.get(m,'GamePauseStatus')&1
    held=T.peek(m,0x7400,0x74bc);before=r.api['Play']
    for _ in range(5):assert r.frame(m,phase='pause')==(0,0)
    assert T.peek(m,0x7400,0x74bc)==held and r.api['Play']==before
    for _ in range(45):T.B.main_step(m,0)
    T.B.main_step(m,16);T.B.main_step(m,0)
    assert not N.get(m,'GamePauseStatus')&1
    assert r.frame(m,phase='resume')==(0,1);r.native(m)
    # Explicit owner switch API, including the original Gradius fallback.
    r.frame(m,dict(SelectedCharacter=18,VvVariant=0,AreaMusicQueue=1,EventMusicQueue=0),'Vic')
    assert N.get(m,'XgAudioCharacter')!=0xf8 and m.rawtags[3]==0xff
    ports=m.joint_io_writes
    ep=next(i for i,(a,v)in enumerate(ports)if a==0x5117 and v==0xff)
    assert any(a==0x4015 and not v&16 for a,v in ports[:ep])
    for _ in range(2):assert r.frame(m)==(0,0)
    assert r.frame(m,dict(SelectedCharacter=19,TnVariant=variant,AreaMusicQueue=2,EventMusicQueue=0),'reacquire')==(1,0)
    r.native(m)
    for _ in range(3):assert r.frame(m)==(0,1)
    return m,r,dict(name=name,variant=variant,passed=True,genuine_cold_menu_Start=True,
        roles=phases,actual_SFX_queue_phases=effects,controller_Start_pause_and_resume=True,
        Vic_legacy_handoff_and_native_reacquisition=True,DMC_stop_before_E_release=True)


def menu_context(m,r):
    Menu.enter(m);rows=[]
    for index in(0,13):
        N.put(m,SoundTestHero=33+r.variant,SoundTestKind=0,SoundTestIndex=index,SoundTestPlaying=0,
            CrossoverMenuState=8,OperMode=0,SelectedCharacter=0,TnVariant=0xa5)
        Menu.press(m,128)
        assert N.get(m,'SoundTestReserved')==19 and N.get(m,'TnVariant')==r.variant
        assert N.get(m,'SoundTestVariantActive')and N.get(m,'SoundTestSavedVariantValue')==0xa5
        for _ in range(3):r.frame(m,phase='menu'+str(index))
        assert(N.get(m,'SelectedCharacter'),N.get(m,'OperMode'),N.get(m,'TnVariant'))==(0,0,r.variant)
        assert N.get(m,'XgAudioCharacter')==0xf8 and m.rawtags[3]==0xee
        Menu.press(m,16);r.frame(m,phase='menu_stop')
        assert N.get(m,'TnVariant')==0xa5 and N.get(m,'SoundTestVariantActive')==0
        assert m.rawtags[3]==0xff
        rows.append(index)
    N.put(m,SoundTestHero=33+r.variant,SoundTestKind=1,SoundTestIndex=0,SoundTestPlaying=0,
        CrossoverMenuState=8,OperMode=0,SelectedCharacter=0,TnVariant=0xa5)
    Menu.press(m,128);before=r.api['Play']
    for _ in range(3):r.frame(m,phase='menu_SFX')
    assert r.api['Play']==before and N.get(m,'XgAudioCharacter')!=0xf8
    Menu.press(m,16);r.frame(m,phase='menu_SFX_stop')
    assert N.get(m,'TnVariant')==0xa5
    return dict(passed=True,actual_AudioTest_row=33+r.variant,indices=rows,
        common_SFX_proxy_no_native_tick=True,outer_Selected_OperMode_restored=True,
        saved_TnVariant_A5_restored=True)


def main():
    q=dict(passed=False,source_only=True,Mesen=0,Git=0,ROM_files=0,Downloads_writes=0,rows=[])
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_failures']=old.get('prior_failures',[])
        if old.get('failure'):q['prior_failures'].append(dict(candidate=old.get('candidate_SHA256'),failure=old['failure']))
        elif old.get('candidate_SHA256')and not old.get('passed'):
            q['prior_failures'].append(dict(candidate=old['candidate_SHA256'],
                failure='Interrupted owned run after root replaced the pending source candidate; no completed phase or qualified result retained.'))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        bound=bindings();raw=C.parent();image=C.compose(raw);p=C.program();assert C.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),bindings=bound,fixed_IRQ=IRQ.fixed(raw,image))
        a=image[C.off(104,0x8000):C.off(104,0x8044)]
        assert H(a)==IRQ.IRQ_SHA and a==image[C.off(126,0x8000):C.off(126,0x8044)]
        q['fixed_IRQ']['lower104_exact_clone']=H(a);save()
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            stack.enter_context(patch.object(T,'Trace',Capture));stack.enter_context(patch.object(IRQ,'CPU',CPU))
            for variant,name in enumerate(NAMES):
                q['running']=name;save();m,r,row=lifecycle(image,p,name,variant,save,q)
                row['menu']=menu_context(m,r);row['source']=r.result()
                assert r.lower[0xe8]and r.lower[0xfe]and set(r.costs)=={120}
                q['rows'].append(row);q.pop('progress',None);save()
                print(json.dumps(dict(variant=variant,frames=r.frames,IRQ=sum(r.lower.values()))),flush=True)
        assert bindings()==bound,'Source changed while qualifying the current candidate'
        q.pop('running',None);q.update(passed=True,bindings_unchanged=True,
            scope='Four genuine cold/menu/Start contexts, explicit 12-role/SFX/owner APIs, actual controller pause and AudioTest inputs. Primary turtle reached instruction/SP/I/lower-state IRQ cuts; other variants selected phase/lower cuts. Complete resumed normal-NMI state and IO exact. No forced-I, nested NMI, hardware DMA/waveform or full-stage traversal claim.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:CPU.watch=None;q['writer_stopped']=True;save();print('TMNT_GAME_IRQ '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
