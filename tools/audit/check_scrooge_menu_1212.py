"""Actual Scrooge cold, area/event/pause and Audio Test source lockstep.

One numeric aggregate only; no game payload, emulator, ROM or installation
writer. Later cues/variant changes are explicit audio APIs, not earned rooms.
"""
from collections import Counter,deque
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_scrooge_area_1212 as C
import check_scrooge_core_1212 as CoreCheck
import check_pit_ingress_menu_1212 as Menu
import check_mario_native_music_1211 as Flat

ROOT,H,T,Core=C.ROOT,C.H,Flat.T,C.Core
Source=Core.Frozen.N
OUT=ROOT/'build/scrooge-menu-1212/receipt.json'


def state(m):
    return {n:T.N.get(m,n)for n in('SelectedCharacter','DarkwingVariant','XgAudioCharacter',
        'RgAudioCharacter','XgAudioStatus','XgAudioEvent','OperMode','CrossoverMenuState')}|{'E':m.rawtags[3]}


class Recorder:
    def __init__(self):
        self.s=Core.program()['symbols'];self.calls=Counter();self.requests=[]
        self.pending=None;self.original=None;self.reference=None;self.intents=0;self.digest=sha256();self.recent=deque(maxlen=20)
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c);self.recent.append((tag,pc,c.sp))
        if self.pending and(pc,c.sp)==self.pending['stop']:
            q=self.pending
            assert q['actual']==q['expected'],('Original ordered source intents',q['kind'],self.requests,q['actual'],q['expected'])
            assert CoreCheck.normalized(m)==Source.state(self.original)[:-24],('Complete original engine RAM',q['kind'])
            assert T.peek(m,0,256)==q['ZP']and T.peek(m,0x15a,0x17b)==q['SMC'],'All256 ZP and33 SMC restored'
            assert T.peek(m,0x101+q['SP'],0x200)==q['live'],'Live caller stack restored'
            assert(c.a,c.x,c.y,c.p&0xcf)==q['regs'],'Native API AXYP returned'
            assert m.rawtags[1:]==q['maps']and T.N.get(m,'CurrentBankC')==q['logicalC'],'Native A/C/E and logical C restored'
            for at,v in q['actual']:self.digest.update(bytes((at&255,v)))
            self.intents+=len(q['actual']);self.calls[q['kind']]+=1;self.pending=None
        if tag==0xb1 and pc in(self.s['ScNativeInitTrack'],self.s['ScNativePlay']):
            assert self.pending is None
            kind='InitTrack'if pc==self.s['ScNativeInitTrack']else'Play'
            if kind=='InitTrack':
                assert c.a in range(5);self.requests.append(c.a)
                self.original=Source.Bus(Core.Frozen.original());self.reference=Source.NesMPU(memory=self.original)
                expected,_=Source.invoke(self.reference,0x8003,c.a)
            else:
                assert self.reference is not None
                if list.__getitem__(m,self.s['ScPaused']):expected=()
                else:expected,_=Source.invoke(self.reference,0x8000)
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.pending=dict(kind=kind,stop=((ret+1)&65535,c.sp+2),expected=list(expected),actual=[],
                ZP=T.peek(m,0,256),SMC=T.peek(m,0x15a,0x17b),SP=c.sp,
                live=T.peek(m,0x101+c.sp,0x200),regs=(c.a,c.x,c.y,c.p&0xcf),
                maps=list(m.rawtags[1:]),logicalC=T.N.get(m,'CurrentBankC'))
        if self.pending and(tag,pc)==(0xab,0xf641):
            assert m.rawtags[2]==0xb1;self.pending['actual'].append((0x4000+c.x,c.a))
    def result(self):
        assert self.pending is None
        return dict(calls=dict(self.calls),original_requests=list(self.requests),original_logical_APU_intents=self.intents,
            ordered_source_SHA256=self.digest.hexdigest(),all_original_engine_RAM_each_call_exact=True,
            all256_ZP_33SMC_live_stack_AXYP_actual_A_C_E_and_logical_C_restored=True)


class CPU(Flat.CurrentCPU):
    recorder=None
    def step(self):
        if isinstance(self.memory,T.AuditBus)and type(self).recorder:type(self).recorder.watch(self)
        return super().step()


def tick(m,r,fields=None):
    if fields:T.N.put(m,**fields)
    before=r.calls['Play'];T.clear(m);T.normal_nmi(m)
    delta=r.calls['Play']-before
    assert delta in(0,1)and r.pending is None,('At most one original Play per NMI',delta)
    return delta


def native(m):
    q=state(m)
    assert(q['XgAudioCharacter'],q['RgAudioCharacter'],q['DarkwingVariant'],q['E'])==(0xf7,12,0,0xab),q


def acquire(m,r,bit,request):
    before=r.calls['InitTrack'];clock=r.calls['Play']
    tick(m,r,dict(DarkwingVariant=0,AreaMusicQueue=bit,EventMusicQueue=0))
    assert r.calls['InitTrack']==before+1 and r.requests[-1]==request
    assert r.calls['Play']==clock,'Initializing NMI does not also clock Play'
    native(m)
    for _ in range(3):assert tick(m,r)==1


def lifecycle(image):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,C.NAME);native(m)
    cold=state(m);assert r.requests and r.requests[0]==C.TRACKS[0]and r.calls['Play']>0
    areas=[]
    for bit,request in zip((1,2,4,8,16,32,64),C.TRACKS):
        acquire(m,r,bit,request);areas.append(dict(bit=bit,request=request))
    before=r.calls['Play'];private=CoreCheck.normalized(m)
    tick(m,r,dict(GamePauseStatus=1,PauseSoundQueue=1))
    for _ in range(8):assert tick(m,r)==0
    assert r.calls['Play']==before and CoreCheck.normalized(m)==private,'Pause holds complete native phase'
    tick(m,r,dict(GamePauseStatus=0,PauseSoundQueue=2));assert tick(m,r)==1;native(m)
    for field in('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in(1,128):tick(m,r,{field:bit});tick(m,r)
    legacy=[]
    for field,bit in [('EventMusicQueue',1<<i)for i in range(8)]+[('AreaMusicQueue',128)]:
        clock=r.calls['Play'];tick(m,r,dict(AreaMusicQueue=0,EventMusicQueue=0)|{field:bit})
        assert T.N.get(m,'XgAudioCharacter')==12 and m.rawtags[3]==0xff,('Legacy fallback',field,bit,state(m))
        for _ in range(3):assert tick(m,r)==0
        assert r.calls['Play']==clock;legacy.append(dict(field=field,bit=bit))
        acquire(m,r,1,C.TRACKS[0])
    # Explicit Darkwing identity handoff must leave the Scrooge API until a
    # subsequent original Scrooge area request resets its private engine.
    before=r.calls['Play'];tick(m,r,dict(DarkwingVariant=1,AreaMusicQueue=1,EventMusicQueue=0))
    assert T.N.get(m,'XgAudioCharacter')==0xf5 and r.calls['Play']==before
    for _ in range(3):assert tick(m,r)==0
    acquire(m,r,1,C.TRACKS[0])
    before=r.calls['Play'];tick(m,r,dict(SelectedCharacter=0,AreaMusicQueue=1,EventMusicQueue=0))
    assert r.calls['Play']==before and T.N.get(m,'XgAudioCharacter')!=0xf7
    for _ in range(3):assert tick(m,r)==0
    return m,r,dict(passed=True,natural_cold_menu_Start=True,cold=cold,areas=areas,
        pause8_holds_source_phase=True,SFX_cases=6,event_and_silence_fallbacks=legacy,
        Darkwing_handoff_reacquire_and_foreign_release=True,source=r.result())


def play(m,row,kind,index,prior=0xa5):
    T.N.put(m,SoundTestHero=row,SoundTestKind=kind,SoundTestIndex=index,SoundTestPlaying=0,
        CrossoverMenuState=8,OperMode=0,SelectedCharacter=0,DarkwingVariant=prior)
    Menu.press(m,128)
    # The literal common-effects browser uses raw6 for Scrooge SFX.
    assert T.N.get(m,'SoundTestReserved')==(12 if kind==0 else 6)and T.N.get(m,'DarkwingVariant')==0
    assert T.N.get(m,'SoundTestVariantActive')==1 and T.N.get(m,'SoundTestSavedVariantValue')==prior


def audio_test(m,r):
    tables=C.Host.Pit.Base.Menu.program()['tables']
    rows=[i for i in range(42)if tables['SoundTestHeroIds'][i]==12 and tables['SoundTestVariantValue'][i]==0]
    assert len(rows)==1;row=rows[0];Menu.enter(m);cases=[]
    for index in range(14):
        play(m,row,0,index);clock=r.calls['Play'];start=len(r.requests)
        for _ in range(5):tick(m,r)
        if index<7:
            native(m);assert r.requests[start:]==[C.TRACKS[index]]and r.calls['Play']==clock+4
        else:
            assert r.calls['Play']==clock and T.N.get(m,'XgAudioCharacter')==12 and m.rawtags[3]==0xff
        cases.append(dict(index=index,native=index<7,requests=list(r.requests[start:]),plays=r.calls['Play']-clock))
        Menu.press(m,16)
        for _ in range(3):assert tick(m,r)==0
        assert T.N.get(m,'DarkwingVariant')==0xa5
    play(m,row,1,0);before=r.calls['Play']
    for _ in range(4):assert tick(m,r)==0
    assert r.calls['Play']==before and T.N.get(m,'XgAudioCharacter')!=0xf7
    Menu.press(m,16);tick(m,r)
    restored=0
    for prior in(0,1,0xa5,255):
        for action in(16,4,32,64,1,2):
            play(m,row,0,0,prior);Menu.press(m,action)
            assert T.N.get(m,'DarkwingVariant')==prior and T.N.get(m,'SoundTestVariantActive')==0
            restored+=1
    return dict(passed=True,row=row,music14=cases,SFX_browser_no_native_play=True,
        actual_Play_exit_variant_restore_cases=restored,source=r.result())


def main():
    q=dict(passed=False,source_only=True,Mesen=False,Git=False,ROM_files=0,Downloads_writes=0,stages={})
    if OUT.exists():
        prior=json.loads(OUT.read_bytes());q['prior_observer_failures']=prior.get('prior_observer_failures',[])
        if prior.get('failure'):
            q['prior_observer_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=prior['failure'],
                lifecycle_passed=prior.get('stages',{}).get('lifecycle',{}).get('passed'),
                reason='Scrooge common SFX browser intentionally substitutes raw6. Correct only the expected UI proxy; no candidate change.'))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw
        a=C.off(99,0xa000);assert raw[a:a+8192]==image[a:a+8192]
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image))
        q['UI99_literal_and_prior_variant_restore_code_unchanged']=True
        paths=[Path(__file__),Path(C.__file__),Path(C.Host.__file__),Path(Core.__file__),
            Path(C.Dw.__file__),Path(CoreCheck.__file__),Path(Menu.__file__),Path(Source.__file__)]
        q['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths};save()
        print('SCROOGE_MENU_IMAGE',H(image),flush=True)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            m,r,row=lifecycle(image);q['stages']['lifecycle']=row;save();print('SCROOGE_MENU_LIFECYCLE_PASS',flush=True)
            q['stages']['AudioTest']=audio_test(m,r);save();print('SCROOGE_MENU_AUDIOTEST_PASS',flush=True)
        assert all(H((ROOT/p).read_bytes())==v for p,v in q['bindings'].items())
        q.update(passed=True,bindings_unchanged=True,
            scope='Natural cold/menu/Start plus declared area/event/SFX/pause/variant audio APIs and actual Audio Test Play/Stop; no native IRQ/DMC/DMA timing or full-stage claim.')
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc(),recent=list(CPU.recorder.recent)if CPU.recorder else[]);raise
    finally:
        CPU.recorder=None;q['writer_stopped']=True;save();print('SCROOGE_MENU_RECEIPT',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
