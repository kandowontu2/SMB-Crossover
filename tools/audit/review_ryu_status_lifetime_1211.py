"""Actual Ryu status callers, sample ownership, world SFX and powered Star."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import review_ryu_host_lifetime_1211 as R

C,T,CPU,B=R.C,R.T,R.CPU,R.B
SELF=Path(__file__).resolve();SHA=C.H(SELF.read_bytes())
POWERED=C.ROOT/'build/ryu-powered-star-1211/receipt.json'
POWERED_SHA='e04c955c3f2e7f2dadc3e63f7a828cdf3125219c4b9c748e29c8fab5d61b6c94'


def actual_status(raw,image):
    p=C.program();s=p['symbols'];CPU.watch=CPU.recorder=None;m=T.Q.P.start(image,'RYU HAYABUSA')
    bundle=m.bundle;status=T.W.address(bundle,'GuestNativeStatusSTA');finish=T.W.address(bundle,'GuestAudioFinish')
    original=type(m).__getitem__;counts=Counter();ancestries=Counter();reads=Counter()
    def get(bus,at):
        if isinstance(at,int)and at==0x4015:
            value=bus.ry_physical_status;bus.joint_reads.append((at,value));return value
        return original(bus,at)
    def watch(c):
        tag,pc=T.point(c)
        if tag in(0xed,0xee)and pc==0xed0a:
            ret=c.memory[0x101+c.sp]|c.memory[0x102+c.sp]<<8;ancestries[ret]+=1
        if tag==0xb7 and pc in(p['ry']['APIs']['Init'],p['ry']['APIs']['Play']):raise AssertionError('Status-only fixture unexpectedly invoked source music')
    with patch.object(type(m),'__getitem__',get),patch.object(B.Previous,'CPU',CPU):
        for kind in('StatusSTA','Finish'):
            masks=(0,8,15,255)if kind=='StatusSTA'else(0,)
            for physical in(0,16):
                m.ry_physical_status=physical
                for flags in range(256):
                    for native in(0,15,16,31):
                        for mask in masks:
                            T.N.put(m,OperMode=1,SelectedCharacter=10,RgAudioCharacter=10,XgAudioCharacter=0xf6,
                                XgAudioStatus=0,GamePauseStatus=0,CrossoverMenuState=0,GuestNativeEnable=native,
                                GuestCombinedEnable=0x5a,GuestMixMask=mask,GuestMixPreviousMask=0,
                                Square1SoundBuffer=0,Square2SoundBuffer=0,NoiseSoundBuffer=0,PauseSoundBuffer=0,
                                Square1SoundQueue=0,Square2SoundQueue=0,NoiseSoundQueue=0)
                            at=T.W.address(bundle,'GuestWorldQueues');m[at:at+3]=bytes(3)
                            m.raw_page(0,0xfe);m.raw_page(1,0x9d);m.raw_page(3,0xee)
                            T.N.put(m,CurrentBank=0x9d);T.clear(m);CPU.watch=watch
                            c=B.Previous.call(m,status if kind=='StatusSTA'else finish,a=native,x=37,y=91,p=flags)
                            CPU.watch=None
                            expected=(native|(mask&8))&15 if kind=='StatusSTA'else native&15
                            if physical and native&16:expected|=16
                            assert T.N.get(m,'GuestNativeEnable')==(native if physical or not native&16 else native&15)
                            assert T.N.get(m,'GuestCombinedEnable')==expected
                            writes=[value for at,value in m.joint_io_writes if at==0x4015]
                            assert all(value==expected for value in writes),(kind,physical,flags,native,mask,writes,expected)
                            assert not any(at==0x5117 for at,value in m.joint_io_writes)
                            assert not any(at==0x4011 for at,value in m.joint_io_writes)
                            assert m.rawtags[3]==0xee and m.rawtags[0]==0xfe
                            if kind=='StatusSTA':assert(c.a,c.x,c.y,c.p&0xcf)==(native,37,91,flags&0xcf)
                            reads[(kind,physical,bool(native&16))]+=sum(at==0x4015 for at,value in m.joint_reads)
                            counts[kind]+=1
    assert set(ancestries)=={0xecf5,0xa574}
    return dict(passed=True,cases=dict(counts),actual_ED0A_return_ancestries={f'{key:04X}':value for key,value in ancestries.items()},
        physical_status_inputs=[0,16],native_enable_inputs=[0,15,16,31],all256P=True,
        StatusSTA_masks=[0,8,15,255],StatusSTA_AXYP_exact=True,
        stale_native_bit4_cleared_on_physical_completion=True,no_status_retrigger_after_completion=True,
        no_E_publication_and_E110_retained=True,no_DAC_reset_on_native_completion=True,source_Init_Play_not_called=True,
        read_counts=[dict(caller=kind,physical=physical,requested_DMC=requested,count=count)for(kind,physical,requested),count in sorted(reads.items())],
        scope='Actual StatusSTA and complete GuestAudioFinish call paths with valid F6 ownership and explicit physical4015 inputs; source-command DMC starts are separately authorized by original source intents.')


def world(raw,image):
    CPU.watch=CPU.recorder=None;pair=[T.Q.P.start(code,'RYU HAYABUSA')for code in(raw,image)]
    rows=[]
    for request in(8,9,10,11,12,23,24):
        for m in pair:T.N.put(m,AvAudioRequest=request)
        digest=sha256();frames=0
        for tick in range(256):
            for m in pair:T.clear(m);T.normal_nmi(m)
            a,b=pair
            names=('AvAudioChar','AvAudioId','AvAudioRequest','AvAudioMask','AvAudioOldMask')
            assert R.fields(a,names)==R.fields(b,names),('World AvFX state',request,tick)
            for name,size in(('AvAudioPtr',2),('AvAudioSfx',16),('GuestFxApu',24),('GuestFxDirty',16),('GuestExpansionApu',8)):
                assert R.block(a,name,size)==R.block(b,name,size),('World source effect image',request,tick,name)
            mask=T.N.get(b,'AvAudioMask');effect=R.block(b,'AvAudioSfx',16)
            for channel in range(4):
                if mask&(1<<channel):
                    for m in pair:assert R.block(m,'GuestNativeApu',16)[channel*4:channel*4+4]==effect[channel*4:channel*4+4]
            digest.update(bytes([mask])+effect);frames+=1
            if tick>=1 and not T.N.get(b,'AvAudioId')and not T.N.get(b,'AvAudioOldMask'):break
        else:raise AssertionError(('World AvFX release bound',request))
        rows.append(dict(request=request,frames=frames,source_effect_SHA256=digest.hexdigest()))
    return dict(passed=True,all7_actual_Ryu_typed_requests=rows,AvAudio_source_progression_and_active_voice_images_exact=True,
        shared_world_Fx_and_expansion_images_exact=True,
        scope='Current raw10 typed world effects compared through release against c3ba; native music backgrounds intentionally differ.')


def retire(raw,image):
    CPU.watch=CPU.recorder=None;seed=T.Q.P.start(image,'RYU HAYABUSA');s=C.program()['symbols'];rows=[]
    for case in('title','foreign_Pit','MenuSFX_Ryu','MenuMusic_FF','pause','Silence'):
        m=T.N.fork(seed);T.N.put(m,GuestNativeEnable=31,GuestCombinedEnable=31)
        m.raw_page(3,0xee);list.__setitem__(m,0x4015,31)
        events=[]
        def watch(c):
            bus=c.memory;op,mode=c.disassemble[bus[c.pc]]
            if mode!='abs' or op not in('STA','STX','STY'):return
            at=bus[c.pc+1]|bus[c.pc+2]<<8
            if at not in(0x4015,0x5117):return
            value={'STA':c.a,'STX':c.x,'STY':c.y}[op];events.append([at,value,*T.point(c)])
        CPU.watch=watch
        try:
            if case=='title':T.N.put(m,OperMode=0,CrossoverMenuState=0);T.normal_nmi(m)
            elif case=='foreign_Pit':T.N.put(m,SelectedCharacter=6);T.normal_nmi(m)
            elif case.startswith('Menu'):
                T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,SoundTestHero=19 if case=='MenuSFX_Ryu'else 37,
                    SoundTestKind=1 if case=='MenuSFX_Ryu'else 0,SoundTestIndex=0,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
                T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
            elif case=='pause':T.N.put(m,GamePauseStatus=1);T.normal_nmi(m)
            elif case=='Silence':T.N.put(m,EventMusicQueue=128);T.normal_nmi(m)
        finally:CPU.watch=None
        stopped=False;publications=[]
        for at,value,tag,pc in events:
            if at==0x4015:stopped=not(value&16)
            elif value!=0xee:
                assert stopped,('Foreign E publication before DMC stop',case,events)
                publications.append(dict(bank=value&127,PC=pc))
        assert any(at==0x4015 and not(value&16)for at,value,tag,pc in events)
        if case in('pause','Silence'):assert m.rawtags[3]==0xee
        rows.append(dict(case=case,events=events,foreign_E_publications=publications,DMC_stopped_before_foreign_E=True))
    return dict(passed=True,cases=rows,
        scope='Valid initialized F6 context with an owned active DMC hardware/native-enable phase; real title/foreign/UI/pause/Silence actions. No hardware DMA timing or nested-NMI claim.')


def star(raw,image):
    data=POWERED.read_bytes();assert C.H(data)==POWERED_SHA;baseline=json.loads(data);assert baseline['passed']
    CPU.watch=CPU.recorder=None;rows=[];p=C.program();calls=Counter()
    def watch(c):
        if T.point(c)[0]==0xb7 and c.pc in(p['ry']['APIs']['Init'],p['ry']['APIs']['Play']):calls[c.pc]+=1
    for hero in('RYU HAYABUSA','THOMAS'):
        pair_seed=[T.Q.P.start(code,hero)for code in(raw,image)]
        for fm in(0,255):
            pair=[T.N.fork(m)for m in pair_seed];snapshots=[[],[]];traces=[[],[]]
            for m in pair:
                T.N.put(m,FmAlts=fm,AreaMusicQueue=0,EventMusicQueue=0,GamePauseStatus=0,ObjectOffset=5)
                for name,value in dict(Enemy_Flag=1,Enemy_ID=46,Enemy_State=128,PowerUpType=2,
                    Enemy_X_Position=T.N.get(m,'Player_X_Position'),Enemy_PageLoc=T.N.get(m,'Player_PageLoc'),
                    Enemy_Y_Position=T.N.get(m,'Player_Y_Position'),Enemy_Y_HighPos=1).items():m[T.W.address(m.bundle,name)+5]=value
                T.N.invoke(m,'NrPrepare',a=2,x=5,y=0,p=0x31);T.N.invoke(m,'HandlePowerUpCollision',a=2,x=5,y=0,p=0x31)
                got=R.Star.fields(m);assert(got['StarInvincibleTimer'],got['AreaMusicQueue'],got['Square2SoundQueue'],got['Star_actor_flag_slot5'],got['GuestPowerupActive'])==(35,64,32,0,0)
            before=sum(calls.values())
            for tick in range(8):
                for side,m in enumerate(pair):
                    T.clear(m);CPU.watch=watch if side else None;T.normal_nmi(m);CPU.watch=None
                    apu=[(at,value)for at,value in m.joint_io_writes if 0x4000<=at<=0x4017 or 0x5010<=at<=0x5015]
                    traces[side].extend(apu);snapshots[side].append(R.Star.fields(m))
                for name in('GuestNativeEnable','GuestCombinedEnable','GuestMixMask','StarInvincibleTimer','GuestPowerupActive'):
                    assert snapshots[0][-1][name]==snapshots[1][-1][name],('Powered Star behavior',hero,fm,tick,name)
                assert not T.N.get(pair[1],'GuestNativeEnable')and not T.N.get(pair[1],'GuestCombinedEnable')
            assert sum(calls.values())==before,'Null source slot must never call original NSF Init/Play'
            digest=lambda events:C.H(bytes(v for at,value in events for v in(at&255,value)))
            ref=next(row for row in baseline['rows']if row['hero']==hero and row['FmAlts']==fm)
            assert digest(traces[0])==ref['ordered_APU_SHA256']
            rows.append(dict(hero=hero,FmAlts=fm,snapshots=snapshots,APU_SHA256=[digest(x)for x in traces],
                APU_counts=[len(x)for x in traces],APU_counts_by_port=[dict(Counter(f'{at:04X}'for at,value in x))for x in traces],
                extra_or_changed_APU=[row for row in traces[1]if row not in traces[0]],F6_Init_Play_calls=0,
                silence_enable_mixer_and_powered_callback_exact=True))
    return dict(passed=True,baseline_receipt=POWERED.relative_to(C.ROOT).as_posix(),baseline_SHA256=POWERED_SHA,rows=rows,
        real_NrPrepare_HandlePowerUpCollision=True,natural_controller_pickup_claim=False,
        conclusion='Matches the actual powered c3ba stop/disable behavior, not an assumed interpretation of AS null or a soundtrack label. Extra disabled-register writes are reported explicitly.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('status','world','retire','star'),required=True);args=ap.parse_args()
    assert C.H(Path(C.__file__).read_bytes())==R.SOURCE;raw=C.parent();image=C.compose(raw);assert C.H(image)==R.PIN
    old=R.OUT.read_bytes();q=json.loads(old)
    for name,h in q['bindings'].items():
        if name==SELF.relative_to(C.ROOT).as_posix()and h!=SHA:
            assert any(row['source_SHA256']==h and C.H(row['source_text'].encode())==h for row in q.get('fixture_versions',[]))
        else:assert C.H((C.ROOT/name).read_bytes())==h
    q['bindings'][SELF.relative_to(C.ROOT).as_posix()]=SHA
    q.update(passed=False,writer_stopped=False);q.pop('failure',None)
    def save():R.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['stages'][args.stage]=dict(status=actual_status,world=world,retire=retire,star=star)[args.stage](raw,image)
        assert all(C.H((C.ROOT/name).read_bytes())==h for name,h in q['bindings'].items())
        q.update(passed=all(row['passed']for row in q['stages'].values()),writer_stopped=True,bindings_unchanged_at_end=True,
            source_review_complete={'MenuSFX','status','world','retire','star'}<=set(q['stages']))
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.watch=CPU.recorder=None
    save();print('RYU_STATUS_LIFETIME '+json.dumps(dict(stage=args.stage,passed=q['passed'],complete=q['source_review_complete'],SHA256=C.H(R.OUT.read_bytes()),bindings=len(q['bindings']),writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
