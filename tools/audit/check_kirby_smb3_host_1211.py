"""Mapped source-only joint host checks; one aggregate, no ROM or Mesen."""
import argparse
from collections import Counter,deque
import json
import traceback
from unittest.mock import patch

import compose_kirby_smb3_host_1211 as C
import check_shared_chip_host_1211 as ChipHost
import run_kirby_smb3_music_native_1211 as Native

T=C.Old.T
OUT=C.OUT
original_replay=Native.source_replay


class CoreBus(list):
    def __init__(self,raw,p):
        super().__init__([0]*65536);self.payload=raw[128:];self.bank=0
        for name,code in p['c']['images'].items():
            at=next(r['pc']for r in p['c']['instructions']if r['segment']==name)
            list.__setitem__(self,slice(at,at+len(code)),code)
        list.__setitem__(self,slice(0x7400,0x7408),[0,1,2,3,8,8,8,8])
        self.fields=p['symbols']
    def __getitem__(self,key):
        if isinstance(key,int):
            if 0xa000<=key<0xc000:return self.payload[self.bank*8192+(key&8191)]
            if key==0x4015:return 0
        return list.__getitem__(self,key)
    def __setitem__(self,key,value):
        if key==0x5115:
            self.bank=(value&127)-104;assert 0<=self.bank<4;return
        if key==0x5117:return
        assert isinstance(key,int)and key<0x8000,('Unowned core write',hex(key))
        return list.__setitem__(self,key,value&255)


def core_cycles(tracks,progress=None):
    import check_kirby_v4_complete_cycles_1211 as Complete
    V=C.Kirby;raw,_=V.V1.source();p=C.program();s=p['symbols'];rows=[]
    heads={r['pc']for r in p['c']['instructions']}
    writers={s[label]:(at,indexed)for label,at,indexed in (
        ('JWrite0X',0x4000,True),('JWrite4X',0x4004,True),('JWrite8X',0x4008,True),
        ('JWriteCX',0x400c,True),('JWrite10',0x4010,False),('JWrite12',0x4012,False),
        ('JWrite13',0x4013,False),('JWrite15',0x4015,False),('JWrite17',0x4017,False))}
    for track in tracks:
        old=V.V2.SourceStatus(raw,0);new=CoreBus(raw,p)
        list.__setitem__(new,s['SelectedCharacter'],13)
        a=V.NesMPU(memory=old);b=V.NesMPU(memory=new)
        first,period=Complete.WITNESSES[track];costs=[];writes=0;boundary=None;peak=0;peak_tick=None;peak_state=None
        for tick in range(first+period+1):
            V.invoke(a,0xffef if not tick else 0xff28,track-1 if not tick else 0,V.program(),
                     dict(indices=set(),publishers=0,consumers=0))
            before=dict(zp=bytes(new[at]for at in V.V1.ZP.values()).hex(),ram=bytes(new[0x7600:0x7800]).hex(),
                        maps=bytes(new[0x7400:0x7408]).hex())
            b.pc=s['KCallInit'if not tick else'KCallPlay'];b.a=track-1 if not tick else 0
            b.x=b.y=0;b.p=0x24;b.sp=0xff;b.stPushWord(0x7eff);events=[];start=b.processorCycles
            for _ in range(200000):
                if b.pc==0x7f00:break
                assert b.pc in heads,('Actual joint core instruction head',hex(b.pc))
                if b.pc in writers:
                    at,indexed=writers[b.pc];events.append((at+(b.x if indexed else 0),b.a))
                b.step()
            else:raise AssertionError('Actual joint core bound')
            assert old.events==events,('Actual relaxed/inlined original intents',track,tick)
            assert (a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('Actual core AXYP/SP',track,tick,(a.a,a.x,a.y,a.p,a.sp),(b.a,b.x,b.y,b.p,b.sp))
            for at,alias in V.V1.ZP.items():
                value=list.__getitem__(old,at);expected=0x76 if at==0x25 and value==6 else value
                assert list.__getitem__(new,alias)==expected,('Actual core ZP',track,tick,at)
            assert list.__getitem__(old,slice(0x600,0x800))==new[0x7600:0x7800],('Actual core512B',track,tick)
            assert list(old.maps)==new[0x7400:0x7408]
            if tick:
                cost=b.processorCycles-start;costs.append(cost)
                if cost>peak:peak=cost;peak_tick=tick;peak_state=before
            writes+=len(events)
            key=bytes(new[0x7600:0x7800])+bytes(new[at]for at in V.V1.ZP.values())+bytes(new[0x7400:0x7408])
            if tick==first:boundary=key
            if tick==first+period:assert key==boundary
        row=dict(passed=True,track=track,calls=len(costs)+1,ordered_intents=writes,
                 source_recurrence_exact=True,mean_actual_core_callbacks=sum(costs)/len(costs),
                 peak_actual_core_callbacks=max(costs),peak_play_index=peak_tick,peak_prestate=peak_state,physical_status_input=0)
        rows.append(row);print('JOINT_CORE_CYCLE '+json.dumps(row,separators=(',',':')),flush=True)
        if progress:progress(dict(passed=False,tracks=rows,complete_original_core_state_and_ordered_intents=True))
    return dict(passed=True,tracks=rows,transform=p['c']['branch_relaxation'],
                complete_original_core_state_and_ordered_intents=True)


def worst_kirby_state(track=44):
    """Reach the sealed V4 peak from fresh original init; retain one prestate."""
    V=C.Kirby;raw,_=V.V1.source();p=V.program()
    m=V.V2.ComponentStatus(raw,p,0);c=V.NesMPU(memory=m)
    observation=dict(indices=set(),publishers=0,consumers=0)
    V.invoke(c,p['entry_Init'],track-1,p,observation)
    maximum=0;worst=None
    for tick in range(1,5378):
        state=dict(zp=bytes(list.__getitem__(m,at)for at in V.V1.ZP.values()),
            ram=bytes(list.__getitem__(m,slice(0x7600,0x7800))),
            maps=bytes(list.__getitem__(m,slice(0x7400,0x7408))),
            apu=bytes(list.__getitem__(m,slice(0x4000,0x4018))))
        cost=V.invoke(c,p['entry_Play'],0,p,observation)
        if cost>maximum:
            maximum=cost;worst=dict(state,tick=tick,core_cycles=cost,track=track)
        if maximum==25375:break
    assert maximum==25375,maximum
    return worst


def worst_nmi(image):
    fixture=worst_kirby_state();CPU.recorder=None
    m=T.Q.P.start(image,'KIRBY');s=C.program()['symbols']
    for at,value in zip(range(s['JZpImage'],s['JZpImage']+14),fixture['zp']):m[at]=value
    for base,key in ((0x7600,'ram'),(0x7400,'maps'),(s['GuestNativeApu'],'apu')):
        for index,value in enumerate(fixture[key][:16] if key=='apu' else fixture[key]):m[base+index]=value
    T.N.put(m,AreaMusicQueue=0,EventMusicQueue=0,RgAudioRequest=0,RgAudioSong=2,
            RgAudioSilenced=0,XgAudioEvent=0,XgAudioStatus=0,GamePauseStatus=0)
    costs=[]
    for lag in (False,True):
        # Restore exactly the same proven score prestate for both admission paths.
        for index,value in enumerate(fixture['zp']):m[s['JZpImage']+index]=value
        for index,value in enumerate(fixture['ram']):m[0x7600+index]=value
        for index,value in enumerate(fixture['maps']):m[0x7400+index]=value
        T.N.put(m,NmiDisable=255 if lag else 0)
        c=CPU(memory=m,pc=0x5b00);c.a,c.x,c.y,c.sp,c.p=173,23,61,224,0x31
        smc=T.peek(m,0x15a,0x17b);c.nmi();T.execute(c,(0x5b00,224))
        assert (c.a,c.x,c.y,c.sp,c.p)==(173,23,61,224,0x31)
        assert T.peek(m,0x15a,0x17b)==smc
        costs.append(c.processorCycles)
    return dict(passed=True,track=44,play_index=fixture['tick'],isolated_core_cycles=fixture['core_cycles'],
                full_normal_NMI=costs[0],full_lag_NMI=costs[1],nominal_NTSC_cycles=29780,
                excludes_DMC_DMA_and_IRQ=True,exact_registers_SMC_return=True)


def vram_bound(image):
    fixture=worst_kirby_state();CPU.recorder=None;template=T.Q.P.start(image,'KIRBY');s=C.program()['symbols']
    packet2=bytes([0x20,0,30]+[0x24]*30+[0])
    literal84=bytes([0x20,0,63]+[0x24]*63+[0x20,0x80,14]+[0x24]*14+[0])
    single84=bytes(sum(([0x20,index,1,0x24]for index in range(20)),[])+[0])
    browser=bytes(sum(([hi,lo,n]+[0x24]*n for hi,lo,n in
                       ((0x21,0x45,22),(0x21,0xa5,12),(0x22,0x24,24),(0x22,0x6e,8))),[])+[0])
    rows=[]
    cases=(('empty',0,b'\0',False),('native_palette32',1,b'\0',False),
           ('buffer2_capacity34_literal30',6,packet2,True),
           ('buffer1_capacity84_literal77',0,literal84,True),
           ('buffer1_capacity84_twenty_singletons',0,single84,True),
           ('actual_browser_queue_shape',0,browser,True))
    for name,control,packet,synthetic in cases:
        m=T.N.fork(template)
        for index,value in enumerate(fixture['zp']):m[s['JZpImage']+index]=value
        for index,value in enumerate(fixture['ram']):m[0x7600+index]=value
        for index,value in enumerate(fixture['maps']):m[0x7400+index]=value
        T.N.put(m,AreaMusicQueue=0,EventMusicQueue=0,RgAudioRequest=0,RgAudioSong=2,
                RgAudioSilenced=0,XgAudioEvent=0,XgAudioStatus=0,GamePauseStatus=0,
                VRAM_Buffer_AddrCtrl=control,VRAM_Buffer1_Offset=0,VRAM_Buffer2_Offset=0)
        base=T.W.address(m.bundle,'VRAM_Buffer2'if control==6 else'VRAM_Buffer1')
        for index,value in enumerate(packet):m[base+index]=value
        m.joint_DEC_abs=0;T.clear(m);cycles=T.normal_nmi(m)+3*m.joint_DEC_abs
        rows.append(dict(name=name,CPU_cycles=cycles,DEC_abs_correction=3*m.joint_DEC_abs,
                         queue_bytes=len(packet),synthetic_capacity_or_shape_stress=synthetic,
                         with_max_OAM_DMA=cycles+514,excludes_DMC_DMA_and_IRQ=True,
                         actual_PPUDATA_writes=sum(at==0x2007 for at,value in m.writes),
                         packet_CPU_address=base,actual_final_NmiR0=m[0]|m[1]<<8))
    sfx=[]
    for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in range(8):
            m=T.N.fork(template)
            for index,value in enumerate(fixture['zp']):m[s['JZpImage']+index]=value
            for index,value in enumerate(fixture['ram']):m[0x7600+index]=value
            for index,value in enumerate(fixture['maps']):m[0x7400+index]=value
            T.N.put(m,AreaMusicQueue=0,EventMusicQueue=0,RgAudioRequest=0,RgAudioSong=2,
                    RgAudioSilenced=0,XgAudioEvent=0,XgAudioStatus=0,GamePauseStatus=0,
                    VRAM_Buffer_AddrCtrl=6,VRAM_Buffer1_Offset=0,VRAM_Buffer2_Offset=0,**{field:1<<bit})
            base=T.W.address(m.bundle,'VRAM_Buffer2')
            for index,value in enumerate(packet2):m[base+index]=value
            m.joint_DEC_abs=0;T.clear(m);cycles=T.normal_nmi(m)+3*m.joint_DEC_abs
            sfx.append(dict(field=field,value=1<<bit,CPU_cycles=cycles,with_max_OAM_DMA=cycles+514))
    return dict(passed=True,track=44,play_index=2049,rows=rows,
                source_buffer_capacities=[84,34],capacity_stress_is_not_a_genuine_reached_Main_state=True,
                MusicTest_all_queue_writes_restart_or_stop_playback=True,
                each_packet_uses_identical_fresh_graphics_and_FX_state=True,
                buffer2_capacity_plus_all24SFX=sfx)


def profile_worst_reads():
    fixture=worst_kirby_state();V=C.Kirby;raw,_=V.V1.source();p=C.program();s=p['symbols']
    m=CoreBus(raw,p);c=V.NesMPU(memory=m)
    for index,value in enumerate(fixture['zp']):m[0xde+index]=value
    for index,value in enumerate(fixture['ram']):m[0x7600+index]=value
    for index,value in enumerate(fixture['maps']):m[0x7400+index]=value
    m[s['SelectedCharacter']]=13
    reverse={v:k for k,v in s.items()if len(k)==5 and k[0]=='K'}
    helpers={s[name]:name for name in ('KRead18','KRead22','KRead1C')}
    c.pc=s['KCallPlay'];c.a=c.x=c.y=0;c.p=0x20;c.sp=0xff;c.stPushWord(0x7eff);counts=Counter()
    for _ in range(200000):
        if c.pc==0x7f00:break
        if c.pc in helpers:
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            counts[helpers[c.pc]+'/'+reverse.get(ret-2,hex(ret-2))]+=1
        c.step()
    else:raise AssertionError('Worst read profile bound')
    return dict(track=44,play_index=2049,helper_callers=dict(counts),actual_cycles=c.processorCycles)


class Recorder:
    def __init__(self):
        self.s=C.program()['symbols'];self.calls=[];self.pending=None
        self.recent=deque(maxlen=24);self.minimum=255;self.borrow=None
        self.borrowed_calls=0
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c);s=self.s
        self.recent.append((tag,pc,c.sp,c.a,c.x,c.y,c.p))
        self.minimum=min(self.minimum,c.sp)
        if tag==0xec:
            entries={'KCallInit':'kirby_init','KCallPlay':'kirby_play',
                     'B323Start':'smb3_start','B323Tick':'smb3_tick'}
            for name,kind in entries.items():
                if pc==s[name]:
                    assert self.pending is None
                    self.pending=dict(kind=kind,regs=[c.a,c.x,c.y,c.p],events=[],status_reads=[],
                        owner=m[s['XgAudioCharacter']],family=m[s['RgAudioCharacter']])
                    self.calls.append(self.pending)
            row=self.pending
            if row and row['kind'].startswith('kirby'):
                for name,at,indexed in (('JWrite0X',0x4000,True),('JWrite4X',0x4004,True),
                    ('JWrite8X',0x4008,True),('JWriteCX',0x400c,True),('JWrite10',0x4010,False),
                    ('JWrite12',0x4012,False),('JWrite13',0x4013,False),('JWrite15',0x4015,False),
                    ('JWrite17',0x4017,False)):
                    if pc==s[name]:row['events'].append([at+(c.x if indexed else 0),c.a])
                if pc==s['K823C']:row['status_reads'].append(m[0x4015])
            if row and row['kind'].startswith('smb3'):
                if pc==s['B323WriteApu']:row['events'].append([0x4000+c.x,c.a])
                if pc==s['JSelectSample']:row['events'].append([0x401b,c.a])
        if tag in (0xed,0xee):
            if pc==s['JCallBridge']:
                self.borrow=T.peek(m,0xde,0xec)
            if pc==s['JCoreReturn']:
                assert self.pending is not None
                if self.pending['kind'].startswith('kirby'):
                    self.pending.update(zp=[m[at] for at in C.Kirby.V1.ZP.values()],
                        ram=list(T.peek(m,0x7600,0x7800)),maps=list(T.peek(m,0x7400,0x7408)))
                self.pending=None
            if pc==s['JFinish'] and self.borrow is not None:
                assert T.peek(m,0xde,0xec)==self.borrow,'All14 borrowed ZP restored'
                self.borrow=None;self.borrowed_calls+=1
    def result(self):
        assert self.pending is None
        return dict(original=original_replay(self.calls),minimum_SP=self.minimum,
                    borrowed14_restored=self.borrowed_calls)


class CPU(ChipHost.CPU):
    recorder=None
    def step(self):
        if self.memory[self.pc]==0xce:
            self.memory.joint_DEC_abs=getattr(self.memory,'joint_DEC_abs',0)+1
        # The exact assembled official instruction heads are admitted by the
        # mapped source bus. Existing Chip/Parodius guards remain inherited.
        return super().step()


def smoke(image,name,ticks=40):
    r=Recorder();CPU.recorder=r
    m=T.Q.P.start(image,name)
    costs=[]
    for _ in range(ticks):
        T.B.main_step(m,0)
        costs.append(m.empty_nmi['cycles'])
    Native.validate_identity(r.calls,name)
    return dict(passed=True,name=name,source=r.result(),NMI_peak=max(costs),NMI_mean=sum(costs)/len(costs),
                owner=T.N.get(m,'XgAudioCharacter'),secondary=T.N.get(m,'RgAudioCharacter'))


def lifecycle(image,name):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,name);s=C.program()['symbols']
    raw=13 if name in ('KIRBY','META KNIGHT')else 27 if name=='SMB3 BOWSER'else 17
    owner=0xf2 if raw==13 else 0xf3;phases=[];roles=[]
    def tick(**fields):
        if fields:T.N.put(m,**fields)
        T.clear(m);return T.normal_nmi(m)
    def work():return T.peek(m,0x7400,0x7409)+T.peek(m,0x7600,0x7800)+T.peek(m,s['JZpImage'],s['JZpImage']+14)
    for field,expected in (('AreaMusicQueue',list(range(1,8))),('EventMusicQueue',[8,9,10,11,9,10,12])):
        for index,role in enumerate(expected):
            before=len(r.calls);fields=dict(AreaMusicQueue=0,EventMusicQueue=0);fields[field]=1<<index
            tick(**fields);assert T.N.get(m,'RgAudioSong')==role,(name,field,index,role)
            assert len(r.calls)==before+1 and r.calls[-1]['kind'].endswith(('init','start'))
            tick();assert r.calls[-1]['kind'].endswith(('play','tick'))
            roles.append(role)
    assert set(roles)==set(range(1,13))
    phases.append(dict(name='all12_original_roles',registered_area_event_admissions=14,roles=roles))
    tested=[]
    for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in range(8):
            tick(**{field:1<<bit});tick()
            at=T.W.address(m.bundle,'GuestWorldQueues')
            assert T.peek(m,at,at+3)==bytes(3)
            tested.append([field,1<<bit])
    phases.append(dict(name='all24_world_SFX_bits',cases=tested,source_driver_keeps_advancing=True))
    T.B.main_step(m,16);assert T.N.get(m,'GamePauseStatus')&1
    before=len(r.calls);held=work()
    for _ in range(45):
        T.B.main_step(m,0)
        assert work()==held and len(r.calls)==before
    tick(AreaMusicQueue=4,EventMusicQueue=1)
    assert T.N.get(m,'RgAudioRequest')==8 and len(r.calls)==before
    assert not any(at==0x4011 for at,value in m.writes),'Pause preserves actual DAC'
    T.B.main_step(m,16);T.B.main_step(m,0)
    assert not(T.N.get(m,'GamePauseStatus')&1)and T.N.get(m,'RgAudioSong')==8
    assert len(r.calls)>before
    phases.append(dict(name='genuine_Start_pause45_resume',paused_cues_preserved=True,event_wins_area=True,DAC_preserved=True))
    tick(EventMusicQueue=128);before=len(r.calls)
    for _ in range(3):tick()
    assert len(r.calls)==before and T.N.get(m,'RgAudioSilenced')==1
    tick(AreaMusicQueue=1)
    assert len(r.calls)==before+1 and T.N.get(m,'RgAudioSilenced')==0
    phases.append(dict(name='Silence_holds_and_area_restarts',passed=True))
    for fields in (dict(RgAudioCharacter=3),dict(XgAudioCharacter=0xfc)):
        before=len(r.calls);tick(**fields)
        assert len(r.calls)==before+1 and r.calls[-1]['kind'].endswith(('init','start'))
        assert(T.N.get(m,'XgAudioCharacter'),T.N.get(m,'RgAudioCharacter'))==(owner,raw)
    phases.append(dict(name='both_owner_mismatches_reinitialize',passed=True))
    before=len(r.calls);tick(OperMode=0,CrossoverMenuState=0)
    assert len(r.calls)==before and T.N.get(m,'XgAudioCharacter')not in(0xf2,0xf3)
    tick(OperMode=1);assert len(r.calls)==before+1
    phases.append(dict(name='title_releases_then_gameplay_reacquires',passed=True))
    before=len(r.calls);tick(SelectedCharacter=6)
    assert len(r.calls)==before and T.N.get(m,'XgAudioCharacter')not in(0xf2,0xf3)
    assert not(T.N.get(m,'GuestCombinedEnable')&16)
    tick(SelectedCharacter=raw)
    assert len(r.calls)==before+1 and r.calls[-1]['kind'].endswith(('init','start'))
    phases.append(dict(name='PIT_foreign_release_and_fresh_return',passed=True))
    if raw==13:
        initial=T.N.get(m,'KbVariant');tick(AreaMusicQueue=1,KbVariant=0)
        assert r.calls[-1]['regs'][0]==1
        tick(KbVariant=1);assert r.calls[-1]['regs'][0]==12
        tick(KbVariant=0);assert r.calls[-1]['regs'][0]==1
        tick(KbVariant=initial)
        phases.append(dict(name='live_Kirby_Meta_normal_role_change',tracks=[2,13,2],fresh_source_initialization=True))
    if raw==27:
        initial=T.N.get(m,'FmAlts');before=len(r.calls)
        tick(FmAlts=initial|8)
        assert len(r.calls)==before and T.N.get(m,'XgAudioCharacter')!=0xf3
        tick(FmAlts=initial&~8)
        assert len(r.calls)==before+1 and r.calls[-1]['kind']=='smb3_start'
        phases.append(dict(name='SMB1_Bowser_bit8_foreign_then_SMB3_return',passed=True))
    return dict(passed=True,name=name,source=r.result(),phases=phases,
                normal_lag_interrupt_and_physical_DMC_timing_separately_qualified=True)


def legacy_repack(raw,image,names,frames=16,progress=None,existing=None,natural=False):
    """Same current codec on both sides; validate moved cursor publications."""
    import check_shared_music_long_match_tick_1204 as Q
    review=C.authority();review=review[0] if isinstance(review,tuple)else review
    placements={r['id']:r for r in review['packing']['placements']}
    rows=list((existing or {}).get('rows',[]));visited=set((existing or {}).get('visited_records',[]))
    def rebind(seed,code,new):
        m=Q.rebind(seed,code,1);tracker=m.tick_tracker
        if new:
            tracker.records={identity:dict(row,new_root=placements[identity]['new_root'])
                for identity,row in tracker.records.items()if identity in placements}
            tracker.roots={tuple(row['new_root']):identity for identity,row in tracker.records.items()}
        return m
    def paired(models,label):
        result=[]
        for m in models:
            T.clear(m);m.tick_bytes=[];m.tick_byte_entries=[];m.tick_raw_return=None;m.tick_join_return=None
            m.tick_dec_abs=0;m.tick_normal_io=[];m.tick_raw_crossings=0
            cycles=T.normal_nmi(m);result.append(cycles+3*m.tick_dec_abs)
            assert m.tick_tracker.pending is None
            if m.tick_byte_entries:m.tick_tracker.pointer()
        assert models[0].tick_bytes==models[1].tick_bytes,(label,'Actual decoder bytes')
        assert Q.state(models[0])==Q.state(models[1]),(label,'All typed native/SMC/mapper/PPU state')
        assert models[0].tick_normal_io==models[1].tick_normal_io,(label,'Ordered typed hardware')
        assert models[0].joint_reads==models[1].joint_reads,(label,'Ordered IO reads')
        assert models[0].ram_writes==models[1].ram_writes,(label,'Private writes')
        assert models[0].joint_oam_dma==models[1].joint_oam_dma
        for m in models:visited.update(m.tick_tracker.visited)
        return result
    class LegacyCPU(Q.TickCPU):
        def step(self):
            if hasattr(self.memory,'tick_side'):return super().step()
            return T.AuditCPU.step(self)
    CPU.recorder=None;LegacyCPU.recorder=None
    with patch.object(T.N,'NesMPU',LegacyCPU):
        for name in names:
            if any(row['name']==name for row in rows):continue
            seed=T.Q.P.start(raw,name)
            covered=set();costs=[]
            for kind in ('area','event'):
                for role in range(7):
                    models=[rebind(seed,code,new)for new,code in enumerate((raw,image))]
                    for m in models:T.N.put(m,AreaMusicQueue=1<<role if kind=='area'else 2,EventMusicQueue=0)
                    if kind=='event':
                        paired(models,(name,'prime',role))
                        for m in models:T.N.put(m,AreaMusicQueue=0,EventMusicQueue=1<<role)
                    for frame in range(frames):costs.append(paired(models,(name,kind,role,frame)))
                    covered.update(models[0].tick_tracker.visited)
            row=dict(passed=True,name=name,normal_NMI_pairs=len(costs),records=sorted(covered),
                     max_alignment_regression=max(b-a for a,b in costs),
                     exact_decoded_bytes_state_SMC_maps_ordered_IO_OAM=True)
            rows.append(row);print('JOINT_LEGACY_REPACK '+json.dumps(row,separators=(',',':')),flush=True)
            if progress:progress(dict(passed=False,rows=rows,visited_records=sorted(visited)))
        natural_rows=list((existing or {}).get('natural_loops',[]))
        if natural:
            content=json.loads(Q.COMPONENT.read_bytes())
            for name,family,role,target in (('PIT',6,0,38),('RYGAR',7,0,39),('RYU HAYABUSA',10,5,46)):
                if any(row['name']==name for row in natural_rows):continue
                intro=next(row['id']for row in review['records']if any(
                    use['family']==family and use['role']==role and use['table']==0 for use in row['uses']))
                bound=content['stages']['streams'][str(intro)]['decoder_only_semantic_frames']+64
                seed=T.Q.P.start(raw,name);models=[rebind(seed,code,new)for new,code in enumerate((raw,image))]
                for m in models:T.N.put(m,AreaMusicQueue=1<<role,EventMusicQueue=0)
                first=None
                for frame in range(bound):
                    paired(models,(name,'natural loop',frame))
                    if target in models[0].tick_tracker.visited and first is None:first=frame
                    if first is not None and frame>=first+16:break
                else:raise AssertionError(('Natural legacy loop bound',name,intro,target,bound))
                natural_rows.append(dict(name=name,intro=intro,target=target,normal_NMI_pairs=frame+1,first_loop=first))
                if progress:progress(dict(passed=False,rows=rows,visited_records=sorted(visited),natural_loops=natural_rows))
    return dict(passed=True,rows=rows,visited_records=sorted(visited),
                frames_per_registered_cue=frames,all54_observed=len(visited)==54,
                current_codec_on_both_sides=True,natural_loops=natural_rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--names',nargs='+',default=['KIRBY','SMB3 MARIO'])
    ap.add_argument('--stage',choices=('smoke','worst','cycles','legacy','vram','reads','lifecycle'),default='smoke')
    ap.add_argument('--tracks',nargs='+',type=int,default=[2,3,6,8,12,13,19,29,34,35,40,44])
    ap.add_argument('--natural-loops',action='store_true')
    args=ap.parse_args()
    raw=C.parent();image=C.compose(raw);description=C.describe(raw)
    previous=json.loads(OUT.read_bytes())if OUT.exists()else{}
    q=previous if previous.get('candidate_SHA256')==C.H(image)else dict(description,
        superseded_unqualified_receipt_SHA256=C.H(OUT.read_bytes())if OUT.exists()else None)
    q.update(description);q['construction']=description;q.setdefault('stages',{});q['passed']=False
    def save():
        q['bindings']={str(__file__).replace('\\','/'):C.H(open(__file__,'rb').read()),
                       'tools/audit/compose_kirby_smb3_host_1211.py':C.H(open(C.__file__,'rb').read())}
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            if args.stage=='worst':
                q['stages']['worst_NMI']=worst_nmi(image);save()
                print('JOINT_WORST_NMI '+json.dumps(q['stages']['worst_NMI'],separators=(',',':')),flush=True)
            elif args.stage=='cycles':
                def progress(stage):q['stages']['actual_core_cycles']=stage;save()
                q['stages']['actual_core_cycles']=core_cycles(args.tracks,progress);save()
            elif args.stage=='legacy':
                existing=q['stages'].get('legacy_repack',{})
                def progress(stage):q['stages']['legacy_repack']=stage;save()
                q['stages']['legacy_repack']=legacy_repack(raw,image,args.names,progress=progress,existing=existing,natural=args.natural_loops);save()
            elif args.stage=='vram':
                q['stages']['VRAM_capacity_stress']=vram_bound(image);save()
                print('JOINT_VRAM_BOUND '+json.dumps(q['stages']['VRAM_capacity_stress'],separators=(',',':')),flush=True)
            elif args.stage=='reads':
                q['stages']['worst_read_profile']=profile_worst_reads();save()
                print('JOINT_READ_PROFILE '+json.dumps(q['stages']['worst_read_profile'],separators=(',',':')),flush=True)
            elif args.stage=='lifecycle':
                stage=q['stages'].setdefault('host_lifecycle',{})
                for name in args.names:
                    stage[name]=lifecycle(image,name);save()
                    print('JOINT_HOST_LIFECYCLE '+json.dumps(stage[name],separators=(',',':')),flush=True)
            else:
                for name in args.names:
                    q['stages'][name]=smoke(image,name);save()
                    print('JOINT_SOURCE '+json.dumps(q['stages'][name],separators=(',',':')),flush=True)
        q['passed']=True;q.pop('failure',None)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        if CPU.recorder:q['failure']['recent']=list(CPU.recorder.recent)
        save();raise
    save();print('JOINT_SOURCE_DONE '+C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
