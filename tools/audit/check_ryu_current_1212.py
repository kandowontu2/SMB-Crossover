"""Independent gates, return-frame and current NG/shared NMI checks."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import json
import traceback

import compose_ryu_current_1212 as C
import component_tmnt_host_1212 as Fixture
import check_pit_ingress_menu_1212 as Menu

ROOT,H,OUT,T,N=C.ROOT,C.H,C.OUT,C.T,C.N


def gate(raw,image):
    count=Counter()
    for who in range(256):
        for flags in range(256):
            pair=[]
            for data in(raw,image):
                m=Fixture.Bus(data);m.tags=[0xfe,0xd7,0xa6,0xff];m[0x6002]=who;m[0x145]=0xd7
                for at in range(0x15a,0x17b):m[at]=(at*37+flags)&255
                c=C.Host.Native.Ry.Base.B.NesMPU(memory=m,pc=0xdfe8);c.a,c.x,c.y,c.p,c.sp=0xa5,37,91,flags,224;c.stPushWord(0x7eff)
                saved=bytes(m[0x15a:0x17b]);live=bytes(m[0x1df:0x200])
                for _ in range(80):
                    if c.pc in(0xbe60,0xc854,0xb800):break
                    c.step()
                else:raise AssertionError(('Gate bound',who,flags,c.pc))
                assert bytes(m[0x15a:0x17b])==saved and bytes(m[0x1df:0x200])==live and m[0x145]==0xd7
                pair.append((c,m))
            (a,ma),(z,mz)=pair
            assert(a.x,a.y,a.sp)==(z.x,z.y,z.sp)
            if who==10:assert(a.pc,z.pc,mz.tags[1],z.a)==(0xc854,0xbe60,0xe6,0xe6);count['new_raw10']+=1
            else:
                assert(a.pc,a.a,a.p,ma.tags,ma.io)==(z.pc,z.a,z.p,mz.tags,mz.io),(who,flags)
                count['other_raw_exact']+=1
            count['cycle_delta_'+str(z.processorCycles-a.processorCycles)]+=1
    return dict(passed=True,cases=65536,counts=dict(count),all256P=True,SMC33_live_stack_logical_A_exact=True)


def status(image):
    s=C.program()['symbols'];count=0
    for ret,marker,grand,expected in((0xecf5,0,0xb5,0x87),(0xecf5,1,0xb5,0x9d),(0xecf5,0,0xb4,0x9d),(0xa573,0,0xb5,0x9d)):
        for logical in(0x87,0x9d,0xe6,0xfa):
            for value in(0,15,16,31,95,255):
                for flags in range(256):
                    m=Fixture.Bus(image);m.tags=[0xfe,0xe6,0xa6,0xee]
                    c=C.B.NesMPU(memory=m,pc=s['JStatusExit']);c.a,c.x,c.y,c.p,c.sp=value,37,91,flags,224
                    m[0x1e1],m[0x1e2]=logical,0xa5;m[0x1e3],m[0x1e4]=ret&255,ret>>8
                    m[0x1e7],m[0x1e8]=marker,grand
                    live=bytes(m[0x1e5:0x200])
                    for _ in range(100):
                        if(c.pc,c.sp)==((ret+1)&65535,228):break
                        c.step()
                    else:raise AssertionError(('Status frame bound',ret,c.pc,c.sp))
                    p=(flags&0x4d)|(value&128)|(2 if value==0 else 0)
                    assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,37,91,p,228)
                    assert m.tags==[0xfe,expected,0xa6,0xee]and m[0x145]==logical
                    assert bytes(m[0x1e5:0x200])==live
                    assert m.io==[(0x5115,expected)]
                    count+=1
    return dict(passed=True,cases=count,all256P=True,Remaining_A87_and_normal_A9d_contexts=True,
        exact_return_A_X_Y_physical_flags_SP_live_frame_and_logical_A=True)


def extra_music(image,name):
    r=C.Recorder(C.program());C.CPU.recorder=r;m=T.Q.P.start(image,name)
    def tick():T.clear(m);T.normal_nmi(m);assert r.pending is None
    events=[]
    for bit,track in zip(range(7),(25,25,27,21,25,27,9)):
        before=len(r.inits);N.put(m,AreaMusicQueue=0,EventMusicQueue=1<<bit);tick()
        assert len(r.inits)==before+1 and r.inits[-1]==track
        for _ in range(3):tick()
        events.append([1<<bit,track])
    return dict(passed=True,name=name,event_roles=events,source=r.result())


def menu(image):
    C.CPU.recorder=None;m=T.Q.P.start(image,'MARIO');r=C.Recorder(C.program());C.CPU.recorder=r
    Menu.enter(m);rows=[]
    requests=(14,12,8,18,10,5,None,25,25,27,21,25,27,9)
    for index,expected in enumerate(requests):
        N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,SoundTestHero=19,SoundTestKind=0,
            SoundTestIndex=index,SoundTestPlaying=0)
        before=len(r.inits);Menu.press(m,128);assert N.get(m,'SoundTestReserved')==10
        for _ in range(4):T.clear(m);T.normal_nmi(m)
        assert(N.get(m,'OperMode'),N.get(m,'SelectedCharacter'))==(0,0)
        if expected is None:
            assert len(r.inits)==before and not N.get(m,'GuestNativeEnable')and not N.get(m,'GuestCombinedEnable')
        else:assert r.inits[before:]==([14,expected]if index>=7 else[expected]),('MusicTest mapping',index,expected,r.inits[before:],
            {k:N.get(m,k)for k in('SoundTestIndex','AreaMusicQueue','EventMusicQueue','RgAudioRequest','RgAudioSong','XgAudioCharacter','RgAudioCharacter')})
        rows.append([index,expected,list(r.inits[before:])]);Menu.press(m,16);T.normal_nmi(m)
    sfx=Menu.C.program()['tables']['SoundTestSfxCounts'][19]
    for index in range(sfx):
        N.put(m,SoundTestHero=19,SoundTestKind=1,SoundTestIndex=index,SoundTestPlaying=0)
        before=(len(r.inits),r.plays);Menu.press(m,128)
        assert N.get(m,'SoundTestReserved')==10
        for _ in range(4):T.clear(m);T.normal_nmi(m)
        assert(len(r.inits),r.plays)==before
        assert(N.get(m,'OperMode'),N.get(m,'SelectedCharacter'))==(0,0)
        Menu.press(m,16);T.normal_nmi(m)
    return dict(passed=True,Music14=rows,SFX_indices=sfx,SFX_NMIs=4*sfx,no_original_music_Init_Play_in_SFX=True,
        event_prime_Ground_then_event_matches_literal_SoundTestAudioTick_PrimeEvent=True,
        actual_SoundTestInput=True,temporary_context_restored=True,source=r.result())


def controls(raw,image):
    C.CPU.recorder=None;parent=C.Transport.compose(raw);rows=[]
    for name in('FF FIGHTER','SMB3 MARIO','KIRBY','LEONARDO','OCTOPUS','DARKWING DUCK','PIT'):
        pair=[T.Q.P.start(data,name)for data in(parent,image)]
        T.equal(*pair,(name,'independent cold'),[m.joint_last_Main for m in pair])
        for fields in(dict(AreaMusicQueue=1,EventMusicQueue=0),dict(Square1SoundQueue=1),dict(NoiseSoundQueue=1),dict(GamePauseStatus=1),dict(GamePauseStatus=0)):
            for m in pair:N.put(m,**fields);T.clear(m);T.normal_nmi(m)
            T.equal(*pair,(name,fields),[m.empty_nmi['end']for m in pair])
        rows.append(dict(name=name,passed=True,paired_NMIs=5))
    return dict(passed=True,rows=rows,full_state_and_ordered_IO_exact=True)


def main():
    q=json.loads(OUT.read_bytes());assert q.get('inverse_exact')and all(r['passed']for r in q['rows'])
    if q.get('failure'):q.setdefault('independent_failures',[]).append(q.pop('failure'))
    prior=H(OUT.read_bytes());q['passed']=False
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        raw=C.parent();image=C.compose(raw);assert H(image)==q['candidate_SHA256']and C.inverse(image)==raw
        if not q.get('gate',{}).get('passed'):q['gate']=gate(raw,image);save()
        if not q.get('return_frames',{}).get('passed'):q['return_frames']=status(image);save()
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',C.CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',C.CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            q['event_roles']=[extra_music(image,n)for n in('RYU HAYABUSA','THOMAS')];save()
            q['AudioTest']=menu(image);save();q['shared_controls']=controls(raw,image)
        q['independent_checker_binding']=dict(path=Path(__file__).relative_to(ROOT).as_posix(),SHA256=H(Path(__file__).read_bytes()),prior_receipt=prior)
        q['passed']=True
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:C.CPU.recorder=None;q['writer_stopped']=True;save();print('RYU_CURRENT_CHECK '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
