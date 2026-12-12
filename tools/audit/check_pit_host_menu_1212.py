"""Cold, cue, proxy-SFX and Audio Test checks of the composed Pit host.

All fixtures and original-source lockstep models remain in memory. Later cue
and variant changes are explicit audio APIs; they are not earned room/Star,
controller UI, native IRQ/DMA, timing, full-song or stage-clear evidence.
"""
from collections import Counter,deque
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_pit_fast_1212 as C
import check_pit_ingress_menu_1212 as Menu
import check_pit_core_1212 as CoreCheck
import check_mario_native_music_1211 as Flat
import check_parodius_retire_1212 as Ownership

ROOT,H,T,Core=C.ROOT,C.H,Flat.T,C.Core
OUT=ROOT/'build/pit-host-menu-1212/receipt.json'
FINAL='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'


def state(m):
    return {n:T.N.get(m,n)for n in('SelectedCharacter','PitVariant','XgAudioCharacter','RgAudioCharacter',
        'XgAudioSelection','XgAudioStatus','XgAudioEvent','OperMode','CrossoverMenuState','SoundTestKind')}|{'E':m.rawtags[3]}


class Recorder:
    def __init__(self):
        self.s=Core.program()['symbols'];self.host=C.program()['symbols'];self.calls=Counter();self.tracks=[]
        self.heads={pc:k for k,r in Core.program()['rows'].items()for pc in(r['header'],)}
        self.pending=None;self.original=None;self.reference=None;self.writes=0;self.digest=sha256();self.recent=deque(maxlen=24)
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c);self.recent.append((tag,pc,c.sp))
        if self.pending and(pc,c.sp)==self.pending['stop']:
            row=self.pending
            if row['kind']=='PiTick':
                assert row['actual']==row['expected'],('Original ordered music intents',self.tracks[-1],self.calls['PiTick'],row['actual'],row['expected'])
                assert CoreCheck.project(self.original,0x300)==CoreCheck.project(m,0x7400),('Original live channel state',self.tracks[-1],self.calls['PiTick'])
                assert bool(self.original[0x34f])==bool(m[0x744f]),'Original loop restart phase'
                assert T.peek(m,0xe6,0xe8)==row['ZP'],'Two borrowed ZP restored'
                for at,value in row['actual']:self.digest.update(bytes((at&255,value)))
                self.writes+=len(row['actual'])
            self.calls[row['kind']]+=1;self.pending=None
        if tag==0xae and pc in(self.s['PiCold'],self.s['PiTick']):
            assert self.pending is None
            kind='PiCold'if pc==self.s['PiCold']else'PiTick'
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            row=dict(kind=kind,stop=((ret+1)&65535,c.sp+2),actual=[],expected=[])
            if kind=='PiCold':
                header=m[self.s['JParam']];assert header in self.heads
                track=self.heads[header];self.tracks.append(track)
                self.original=Core.source();self.reference=Core.S.MPU(memory=self.original)
                Core.S.invoke(self.reference,0xa000);self.original[0x385]=track
            else:
                assert self.reference is not None
                Core.S.invoke(self.reference,0xa003);row['expected']=list(self.original.writes);row['ZP']=T.peek(m,0xe6,0xe8)
            self.pending=row
        if self.pending and self.pending['kind']=='PiTick':
            if tag==0xae and pc==self.s['PiWrite']:
                self.pending['actual'].append((0x4000+c.x,c.a))
            elif tag==0xae and pc==self.s['PiTick']+2:
                assert m[pc]==0x8d and m[pc+1]==0x17 and m[pc+2]==0x40
                self.pending['actual'].append((0x4017,c.a))
            elif tag==0xab and pc==0xf641:
                assert c.x==17 and m.rawtags[2]==0xae
                self.pending['actual'].append((0x4000+c.x,c.a))
    def result(self):
        assert self.pending is None
        return dict(calls=dict(self.calls),original_requests=list(self.tracks),original_logical_APU_intents=self.writes,
            original_logical_APU_SHA256=self.digest.hexdigest(),live_original_channel_state_and_loop_phase_each_tick_exact=True,
            borrowed_E6_E7_each_tick_restored=True)


class CPU(Flat.CurrentCPU):
    recorder=None
    def step(self):
        if isinstance(self.memory,T.AuditBus)and type(self).recorder:type(self).recorder.watch(self)
        return super().step()


def tick(m,r,fields=None):
    if fields:T.N.put(m,**fields)
    before=r.calls['PiTick'];T.clear(m);T.normal_nmi(m)
    delta=r.calls['PiTick']-before
    assert delta in(0,1),('At most one source frame per NMI',delta)
    assert r.pending is None
    return delta


def native(m,r,variant):
    q=state(m)
    assert(q['XgAudioCharacter'],q['RgAudioCharacter'],q['PitVariant'],q['XgAudioSelection'],q['E'])==(0xf6,6,variant,variant,0xab),q


def acquire(m,r,variant,bit,request):
    before=r.calls['PiCold'];delta=tick(m,r,dict(PitVariant=variant,AreaMusicQueue=bit,EventMusicQueue=0))
    assert r.calls['PiCold']==before+1 and r.tracks[-1]==request,(variant,bit,request,r.result())
    assert delta==0,'Initializing NMI is not an original advancing frame'
    native(m,r,variant)
    for _ in range(3):assert tick(m,r)==1


def lifecycle(image,name):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,name);variant=C.NAMES.index(name);cold=state(m)
    native(m,r,variant);assert r.tracks and r.tracks[0]==C.TRACKS[variant][0]and r.calls['PiTick']>0
    for _ in range(4):assert tick(m,r)==1
    areas=[]
    for bit,request in zip((1,2,4,8,16),C.TRACKS[variant]):
        acquire(m,r,variant,bit,request);areas.append(dict(area_bit=bit,source_request=request,state=state(m)))
    legacy=[]
    cases=[('AreaMusicQueue',32),('AreaMusicQueue',64),('AreaMusicQueue',128)]+[('EventMusicQueue',1<<i)for i in range(8)]
    for field,bit in cases:
        before=r.calls['PiTick'];tick(m,r,dict(AreaMusicQueue=0,EventMusicQueue=0)|{field:bit})
        assert T.N.get(m,'XgAudioCharacter')==6 and m.rawtags[3]==0xff,('Legacy fallback',field,bit,state(m))
        for _ in range(3):assert tick(m,r)==0
        assert r.calls['PiTick']==before
        legacy.append(dict(field=0 if field=='AreaMusicQueue'else 1,bit=bit,owner=6,E=0xff))
        acquire(m,r,variant,1,C.TRACKS[variant][0])
    # Variant identity changes through an explicit cue and through an empty
    # queue. Empty queues retain a legacy decision until a new admitted cue.
    other=variant^1
    acquire(m,r,other,2,C.TRACKS[other][1])
    assert tick(m,r,dict(PitVariant=255,AreaMusicQueue=0,EventMusicQueue=0))==0
    assert T.N.get(m,'XgAudioCharacter')==6
    tick(m,r,dict(PitVariant=variant,AreaMusicQueue=0,EventMusicQueue=0));assert T.N.get(m,'XgAudioCharacter')==6
    acquire(m,r,variant,1,C.TRACKS[variant][0])
    return m,r,dict(passed=True,name=name,genuine_cold_menu_Start=True,cold=cold,areas=areas,
        legacy_cues=legacy,variant_with_cue_switch=True,invalid_variant_release_and_explicit_reacquire=True,source=r.result())


def menu_routes(m,r):
    Menu.enter(m);rows=[];proxies=[]
    for row,variant in((13,0),(41,1)):
        for index in range(14):
            Menu.play(m,row,0,index,0xa5)
            before=r.calls['PiTick'];start=len(r.tracks)
            for _ in range(5):tick(m,r)
            if index<5:
                native(m,r,variant)
                assert r.tracks[start:]==[C.TRACKS[variant][index]],('Registered native track',row,index,r.tracks[start:])
                assert r.calls['PiTick']==before+4
                expected_owner=0xf6
            else:
                assert T.N.get(m,'XgAudioCharacter')==6 and m.rawtags[3]==0xff
                assert r.calls['PiTick']==before,('Legacy MusicTest cue must not clock native',row,index)
                expected_owner=6
            rows.append(dict(row=row,index=index,variant=variant,owner=expected_owner,native_frames=r.calls['PiTick']-before))
            before=r.calls['PiTick'];Menu.press(m,16)
            for _ in range(3):assert tick(m,r)==0
            assert T.N.get(m,'PitVariant')==0xa5 and r.calls['PiTick']==before
        Menu.play(m,row,1,0,0xa5);before=r.calls['PiTick']
        for _ in range(3):assert tick(m,r)==0
        assert T.N.get(m,'XgAudioCharacter')==6 and T.N.get(m,'XgAudioEvent')==3
        proxies.append(dict(row=row,kind=1,variant=variant,owner=6,event=3,native_ticks=0))
        Menu.press(m,16);tick(m,r);assert T.N.get(m,'PitVariant')==0xa5
    # FF common-only SFX is an actual foreign hero whose browser surrogate is
    # raw6. Its variant does not make it a Pit music owner.
    T.N.put(m,SoundTestHero=37,SoundTestKind=1,SoundTestIndex=0,SoundTestPlaying=0,CrossoverMenuState=8,
        OperMode=0,SelectedCharacter=0,PitVariant=0)
    Menu.press(m,128);assert T.N.get(m,'SoundTestReserved')==6;before=r.calls['PiTick']
    for _ in range(4):assert tick(m,r)==0
    assert T.N.get(m,'XgAudioCharacter')==6 and T.N.get(m,'XgAudioEvent')==3 and r.calls['PiTick']==before
    proxies.append(dict(row=37,kind=1,variant=0,owner=6,event=3,native_ticks=0))
    Menu.press(m,16);tick(m,r)
    return dict(passed=True,music14_both_registered_rows=rows,common_SFX_proxy_cases=proxies,
        music_stop_and_outer_context_restoration=True,source=r.result())


def main():
    before=Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,bindings=before,stages={})
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_fixture_failures']=old.get('prior_fixture_failures',[])
        if old.get('failure'):q['prior_fixture_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=old['failure']))
        q['prior_receipt_corrections']=old.get('prior_receipt_corrections',[])
        q['prior_image_passes']=old.get('prior_image_passes',[])
        if old.get('passed')and old.get('candidate_SHA256')!=FINAL:
            q['prior_image_passes'].append(dict(receipt_SHA256=H(OUT.read_bytes()),
                candidate_SHA256=old['candidate_SHA256'],passed=True,
                source_stages_SHA256=H(json.dumps(old['stages'],sort_keys=True,separators=(',',':')).encode()),
                original_cold_variants=2,registered_music_cues=28,proxy_cases=3,
                actual_menu_exit_cases=old['stages']['variant_restoration']['actual_Play_exit_cases'],
                finite_variant_restore_cases=old['stages']['variant_restoration']['all256_saved_variant_finite_restore_cases']))
        source=old.get('stages',{}).get('GB PIT',{}).get('source',{})
        if source and len(source['original_requests'])!=source['calls']['PiCold']:
            q['prior_receipt_corrections'].append(dict(receipt_SHA256=H(OUT.read_bytes()),
                correction='Copy per-stage request lists before later menu activity; all execution checks had passed. No candidate change.'))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw and H(image)==FINAL
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image));save()
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            last=None
            for name in C.NAMES:
                q['running']='cold_lifecycle_'+name;save()
                m,r,row=lifecycle(image,name);q['stages'][name]=row;last=(m,r);save();print('PIT_HOST_MENU cold '+name+' PASS',flush=True)
            m,r=last;CPU.recorder=r;q['running']='AudioTest';save()
            q['stages']['AudioTest']=menu_routes(m,r);save();print('PIT_HOST_MENU AudioTest PASS',flush=True)
            q['running']='variant_restoration';save();q['stages']['variant_restoration']=Menu.restoration(m);save()
            print('PIT_HOST_MENU variant_restoration PASS',flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(passed=True,bindings_unchanged_at_end=True);q.pop('running',None)
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc(),recent=list(CPU.recorder.recent)if CPU.recorder else[]);raise
    finally:CPU.recorder=None;q['writer_stopped']=True;save();print('PIT_HOST_MENU_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
