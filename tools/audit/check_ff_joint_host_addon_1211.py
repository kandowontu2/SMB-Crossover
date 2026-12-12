"""Real mapped FF addon source checks; one aggregate, no ROM/Mesen."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_ff_joint_host_addon_1211 as C
import check_kirby_smb3_host_1211 as Existing

T=Existing.T;Core=C.Compact.Core


class Recorder:
    def __init__(self):
        self.p=C.program();self.s=self.p['symbols'];self.ff=self.p['core']['symbols']
        _,self.bank=Core.original();self.original=None;self.pending=None;self.bridge=None;self.callback=None
        self.inits=[];self.plays=0;self.stores=0;self.digest=sha256();self.bridge_returns=0;self.status_callbacks=0
        self.writer={self.ff[f'FfWrite{a:04X}']:a for a in Core.program(self.bank)['APU_store_targets']}
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.callback and(pc,c.sp)==self.callback['stop']:
            assert(c.a,c.x,c.y,c.p&0xcf)==self.callback['AXYP']
            assert m.rawtags[1]==C.SCORE_TAG,'FF source status preserves A48'
            self.callback=None;self.status_callbacks+=1
        if self.bridge and(pc,c.sp)==self.bridge['stop']:
            row=self.bridge
            assert T.peek(m,0xde,0xec)==row['ZP']
            assert m.rawtags[2]==row['C']and T.N.get(m,'CurrentBankC')==row['C']
            assert m.rawtags[1]==0xe6,'Common bridge returns physical A102'
            self.bridge=None;self.bridge_returns+=1
        if tag in(0xed,0xee)and pc==self.s['JCallBridge']and m[self.s['JMode']]in(4,5):
            assert self.bridge is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.bridge=dict(stop=((ret+1)&65535,c.sp+2),ZP=T.peek(m,0xde,0xec),C=m.rawtags[2])
        if tag in(0xed,0xee)and pc==self.s['JCoreReturn']and self.pending:
            row=self.pending
            assert row['actual']==row['events'],('Original ordered FF APU',row)
            assert T.peek(m,0x7400,0x7464)==Core.projected(self.original,False),('All100 FF source bytes',row['kind'])
            if row['kind']=='play':
                a=row['cpu'];assert(c.a,c.x,c.y,c.p&0xcf)==(a.a,a.x,a.y,a.p&0xcf),('FF original physical AXYP',row['kind'],(c.a,c.x,c.y,c.p),(a.a,a.x,a.y,a.p),row['input'])
            self.stores+=len(row['actual'])
            for address,value in row['actual']:self.digest.update(bytes((address-0x4000,value)))
            self.pending=None
        if tag!=C.CORE_TAG:return
        assert m.rawtags[1]==C.SCORE_TAG,('FF core lost its score A view',hex(pc),m.rawtags)
        if pc==self.ff['FfNativeInit']:
            assert self.pending is None
            self.original=Core.Memory(self.bank);self.original[0x4b]=c.a;self.inits.append(c.a)
            self.pending=dict(kind='init',events=[],actual=[])
        elif pc==self.ff['FfPB000']:
            assert self.pending is None and self.original is not None
            assert(c.x,c.y)==(0,0)and not(c.p&0xcb),('Actual FF core canonical input',c.a,c.x,c.y,c.p)
            a,_,_=Core.call(self.original,Core.START,p=c.p)
            self.pending=dict(kind='play',cpu=a,events=list(self.original.events),actual=[],input=(c.a,c.x,c.y,c.p));self.plays+=1
        if pc in self.writer:
            assert self.pending is not None;self.pending['actual'].append((self.writer[pc],c.a))
        if pc==self.ff['FfHostStatus']:
            assert self.callback is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.callback=dict(stop=((ret+1)&65535,c.sp+2),AXYP=(c.a,c.x,c.y,c.p&0xcf))
    def result(self):
        assert self.pending is self.bridge is self.callback is None
        return dict(original_requests=self.inits,original_play_calls=self.plays,ordered_APU_intents=self.stores,
            trace_SHA256=self.digest.hexdigest(),all100_source_state_and_play_AXYP_exact=True,
            borrowed14_and_callerC_restored=self.bridge_returns,source_status_AXYP_and_scoreA_preserved=self.status_callbacks)


class CPU(Existing.CPU):
    recorder=None


def opening(image,name):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,name);costs=[]
    for _ in range(8):costs.append(T.normal_nmi(m))
    assert(T.N.get(m,'XgAudioCharacter'),T.N.get(m,'RgAudioCharacter'))==(0xf4,22)
    return dict(passed=True,name=name,source=r.result(),NMI_peak=max(costs)),m


def lifecycle(image):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,'FF FIGHTER');s=C.program()['symbols'];roles=[]
    def tick(**fields):
        if fields:T.N.put(m,**fields)
        T.clear(m);return T.normal_nmi(m)
    for field,expected in(('AreaMusicQueue',list(range(1,8))),('EventMusicQueue',[8,9,10,11,9,10,12])):
        for bit,role in enumerate(expected):
            before=len(r.inits);tick(AreaMusicQueue=1<<bit if field=='AreaMusicQueue'else 0,EventMusicQueue=1<<bit if field=='EventMusicQueue'else 0)
            assert T.N.get(m,'RgAudioSong')==role and len(r.inits)==before+1
            assert r.inits[-1]==C.program()['tracks'][role-1];tick();roles.append(role)
    assert set(roles)==set(range(1,13))
    for queue in('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in range(8):tick(**{queue:1<<bit});tick()
    tick(GamePauseStatus=1);held=T.peek(m,0x7400,0x7465);before=r.plays
    for _ in range(8):tick();assert T.peek(m,0x7400,0x7465)==held and r.plays==before
    tick(AreaMusicQueue=4,EventMusicQueue=1)
    assert T.N.get(m,'RgAudioRequest')==8 and r.plays==before
    tick(GamePauseStatus=0);assert T.N.get(m,'RgAudioSong')==8 and r.inits[-1]==0x52
    tick();tick(EventMusicQueue=128);before=r.plays
    for _ in range(3):tick();assert r.plays==before
    tick(AreaMusicQueue=1);assert r.inits[-1]==0x44 and T.N.get(m,'RgAudioSilenced')==0
    for fields in(dict(RgAudioCharacter=3),dict(XgAudioCharacter=0xfc)):
        before=len(r.inits);tick(**fields);assert len(r.inits)==before+1
    tick(OperMode=0,CrossoverMenuState=0);assert T.N.get(m,'XgAudioCharacter')!=0xf4
    tick(OperMode=1);assert T.N.get(m,'XgAudioCharacter')==0xf4
    tick(SelectedCharacter=6);assert T.N.get(m,'XgAudioCharacter')!=0xf4
    tick(SelectedCharacter=22);assert T.N.get(m,'XgAudioCharacter')==0xf4
    return dict(passed=True,all12_roles=roles,all24_current_world_SFX_bits=True,pause8_and_deferred_event_priority=True,
        Silence_and_area_restart=True,both_owner_mismatches=True,title_foreign_release_and_reacquire=True,source=r.result())


def direct(m,entry,tag,a=15,p=0x24):
    m.raw_page((entry-0x8000)//8192,tag);c=CPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=a,37,91,p,224;c.stPushWord(0x5aff)
    T.execute(c,(0x5b00,224),bound=100000);return c


def status_contract(m):
    CPU.recorder=None;s=C.program()['symbols'];cases=0
    T.N.put(m,OperMode=1,SelectedCharacter=22,RgAudioCharacter=22,XgAudioCharacter=0xf4,XgAudioStatus=0,CurrentBank=0x9d,CurrentBankC=C.CORE_TAG)
    for flags in range(64):
        physical=0x20|sum((flags>>bit&1)<<place for bit,place in enumerate((0,1,2,3,6,7)))
        for mask in(0,8):
            m[s['GuestMixMask']]=mask;m.raw_page(1,C.SCORE_TAG)
            c=direct(m,s['FfHostStatus'],C.CORE_TAG,p=physical)
            assert(c.a,c.x,c.y,c.p&0xcf)==(15,37,91,physical&0xcf)and m.rawtags[1]==C.SCORE_TAG
            assert m[s['GuestCombinedEnable']]==15;cases+=1
    m.raw_page(1,C.SCORE_TAG);m.raw_page(2,C.CORE_TAG);m.raw_page(3,0xed)
    c=direct(m,0xeceb,0xed,p=0x24)
    assert m.rawtags[1]==0x9d and T.N.get(m,'CurrentBank')==0x9d
    assert m.rawtags[2]==C.CORE_TAG
    return dict(passed=True,C_status_cases=cases,scoreA48_preserved=True,fixed_ECEB_observed_return_A9D=True,
        fixed_callback_is_not_used_by_FF_core=True,original_fixed_return_contract_unchanged=True)


def foreign(raw,image):
    CPU.recorder=None;rows=[]
    for name in('MARIO','MINI MARIO','SMB1 BOWSER','KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER','CHIP','DALE','SONIC','ROGUE DAWN'):
        models=[T.Q.P.start(raw,name),T.Q.P.start(image,name)]
        for frame in range(3):
            for m in models:T.clear(m);T.normal_nmi(m)
            a,b=models
            assert T.peek(a,0,0x100)==T.peek(b,0,0x100)and T.peek(a,0x140,0x17b)==T.peek(b,0x140,0x17b)
            assert T.peek(a,0x200,0x8000)==T.peek(b,0x200,0x8000),('Foreign RAM',name,frame,[(hex(i),a[i],b[i])for i in range(0x200,0x8000)if a[i]!=b[i]][:10])
            io=lambda m:[(at,v)for at,v in m.joint_io_writes if at not in(0x5115,0x5116,0x5117)]
            assert io(a)==io(b),('Foreign hardware',name,frame)
        rows.append(name)
    return dict(passed=True,names=rows,normal_NMI_pairs=3*len(rows),complete_nonstack_RAM_SMC_and_ordered_hardware_exact=True)


def ui_packet(m):
    offset=T.N.get(m,'VRAM_Buffer1_Offset');at=T.W.address(m.bundle,'VRAM_Buffer1')
    assert offset==78 and m[at+offset]==0
    packet=T.peek(m,at,at+offset+1);rows={};cursor=0
    while cursor<offset:
        address=packet[cursor]<<8|packet[cursor+1];size=packet[cursor+2]
        rows[address]=packet[cursor+3:cursor+3+size];cursor+=3+size
    assert cursor==offset
    return packet,rows


def music_test(raw,image):
    CPU.recorder=None;ui=C.Ui.program();pair=[T.Q.P.start(raw,'MARIO'),T.Q.P.start(image,'MARIO')];old_pairs=0
    for index in range(41):
        for kind in(0,1):
            packets=[]
            for side,m in enumerate(pair):
                if side==0 and index>=37:continue
                T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=kind,
                    SoundTestIndex=0,SoundTestPlaying=0,VRAM_Buffer1_Offset=0,R5=(index*73+kind+11)&255)
                T.N.invoke(m,'SoundTestQueue');packet,rows=ui_packet(m)
                assert rows[0x2145]==ui['all_names'][index]
                assert T.N.get(m,'R5')==(index*73+kind+11)&255
                packets.append(packet)
            if index<37:assert packets[0]==packets[1];old_pairs+=1
    # Exercise real assembled Down/Up bounds instead of staging Reserved22.
    m=pair[1];T.N.put(m,SoundTestHero=36,SoundTestKind=0,SoundTestPlaying=0,CrossoverMenuState=8)
    for expected in(37,38,39,40,0):
        T.N.put(m,CrossoverMenuPressed=4,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
        assert T.N.get(m,'SoundTestHero')==expected
    T.N.put(m,CrossoverMenuPressed=8,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');assert T.N.get(m,'SoundTestHero')==40
    rows=[]
    for index in range(37,41):
        r=Recorder();CPU.recorder=r
        T.N.put(m,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,
            CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0,FfVariant=3)
        T.N.invoke(m,'SoundTestInput')
        assert T.N.get(m,'SoundTestReserved')==22 and T.N.get(m,'FfVariant')==index-37
        preserved=tuple(T.N.get(m,n)for n in('OperMode','SelectedCharacter','GamePauseStatus','PlayerStatus','Player_State','GameEngineSubroutine','MmDeathFlag','MmChargeFrames'))
        for _ in range(12):
            T.normal_nmi(m)
            assert tuple(T.N.get(m,n)for n in('OperMode','SelectedCharacter','GamePauseStatus','PlayerStatus','Player_State','GameEngineSubroutine','MmDeathFlag','MmChargeFrames'))==preserved
            assert T.N.get(m,'XgAudioCharacter')==0xf4
        assert len(r.inits)==1 and r.inits==[0x44]and r.plays==11,('Registered MusicTest lifetime',index,r.result())
        before=r.plays
        T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
        assert r.plays==before and T.N.get(m,'XgAudioCharacter')!=0xf4 and T.N.get(m,'FfVariant')==3
        rows.append(dict(index=index,name=ui['names'][index-37],source=r.result(),Stop_releases=True,variant_restored=True))
    cue_rows=[];roles=list(range(1,8))+[8,9,10,11,9,10,12]
    for index,role in enumerate(roles):
        r=Recorder();CPU.recorder=r
        T.N.put(m,SoundTestHero=37,SoundTestKind=0,SoundTestIndex=index,SoundTestPlaying=0,
            CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0,FfVariant=3)
        T.N.invoke(m,'SoundTestInput')
        assert T.N.get(m,'SoundTestReserved')==22 and T.N.get(m,'FfVariant')==0
        for _ in range(5):
            T.normal_nmi(m)
            assert (T.N.get(m,'XgAudioCharacter'),T.N.get(m,'RgAudioCharacter'))==(0xf4,22)
        expected=([C.program()['tracks'][0]]if index>=7 else[])+[C.program()['tracks'][role-1]]
        assert r.inits==expected and T.N.get(m,'RgAudioSong')==role,('Registered MusicTest cue',index,role,r.result())
        assert r.plays==5-len(expected)
        before=r.plays
        T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
        assert r.plays==before and T.N.get(m,'XgAudioCharacter')!=0xf4 and T.N.get(m,'FfVariant')==3
        cue_rows.append(dict(index=index,role=role,source=r.result(),Stop_releases=True))
    transitions=[]
    for index in range(37,41):
        r=Recorder();CPU.recorder=r
        T.N.put(m,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,
            CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0,FfVariant=3)
        T.N.invoke(m,'SoundTestInput')
        for _ in range(3):T.normal_nmi(m)
        assert T.N.get(m,'XgAudioCharacter')==0xf4
        before=r.plays
        T.N.put(m,CrossoverMenuPressed=32,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
        assert T.N.get(m,'SoundTestKind')==1 and T.N.get(m,'SoundTestPlaying')==0 and T.N.get(m,'FfVariant')==3
        T.N.put(m,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
        assert T.N.get(m,'SoundTestReserved')==6 and T.N.get(m,'FfVariant')==index-37
        for _ in range(3):
            T.normal_nmi(m)
            assert r.plays==before and T.N.get(m,'XgAudioCharacter')!=0xf4
        T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
        assert r.plays==before and T.N.get(m,'FfVariant')==3
        transitions.append(dict(index=index,Music_to_common_SFX_raw6=True,FF_clock_stopped=True,variant_restored=True,source=r.result()))
    CPU.recorder=None
    return dict(passed=True,actual_registered_rows=ui['metadata']['new_rows'],all_old37_Music_and_SFX_display_packets_exact=old_pairs,
        Down37_38_39_40_wrap0_and_Up_wrap40=True,registered_playback_rows=rows,registered_all14_cues=cue_rows,
        Music_to_common_SFX_transitions=transitions,
        scope='Assembled SoundTestQueue/Input APIs and complete outer normal NMIs. No native/controller UI test or screenshot claim.')


def fresh_inverse(raw,image):
    class ROM:
        def read_bytes(self):return image
    C.plan.cache_clear();C.program.cache_clear();C.Ui.program.cache_clear();C.Joint.plan.cache_clear();C.Joint.program.cache_clear()
    with patch.object(C.Joint,'ROM',ROM()):
        restored=C.inverse(image);assert restored==raw and C.parent()==raw
    return dict(passed=True,all_constructor_program_and_plan_caches_cleared=True,fake_installed_addon_SHA256=C.H(image),
        exact_parent_recovered=C.H(restored),actual_Downloads_untouched=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--stage',choices=('opening','lifecycle','foreign','music_test','all'),default='all');args=ap.parse_args()
    prior=json.loads(C.OUT.read_bytes())if C.OUT.exists()else{}
    raw=C.parent();image=C.compose(raw);q=C.describe(raw);q['passed']=False;q['stages']={}
    rejected=list(prior.get('rejected_preliminary_stages',[]))
    if prior.get('error'):
        rejected.append(dict(parent_SHA256=prior.get('parent_SHA256'),candidate_SHA256=prior.get('candidate_SHA256'),
            receipt_SHA256=C.H(C.OUT.read_bytes()),error=prior['error'],bindings=prior.get('bindings'),
            disposition='Unqualified preliminary packet; early old70 Finish symbol shadow was corrected. The source oracle now receives the actual canonical caller I bit instead of assuming I=1.'))
    q['rejected_preliminary_stages']=rejected
    q['prior_9b08_diagnostic']=dict(receipt_SHA256='9b08d728595e9b756f8181fe0bd96085c3a78ec61b46d031f44162d1d9669b35',candidate_SHA256='616ac0179af786ddaf606e9e8bf6a3933616171ef70155ebdf4c2e2886d9226e',
        disposition='Gameplay prefix diagnostic only; independent review found missing outerMusicTest keep/registration and installed-addon inverse dependency. Superseded by current UI/journal fixes.')
    def save():
        q['bindings'][str(Path(__file__).resolve())]=C.H(Path(__file__).read_bytes())
        C.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            if args.stage in('opening','all'):
                rows=[]
                for name in('FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF'):
                    row,seed=opening(image,name);rows.append(row);q['stages']['openings']=rows;save();print('FF_HOST_OPENING '+json.dumps(row,separators=(',',':')),flush=True)
                q['stages']['status_contract']=status_contract(seed);save()
            if args.stage in('lifecycle','all'):q['stages']['lifecycle']=lifecycle(image);save()
            if args.stage in('foreign','all'):q['stages']['foreign']=foreign(raw,image);save()
            if args.stage in('music_test','all'):q['stages']['music_test_source_UI']=music_test(raw,image);save()
        q['stages']['fresh_installed_addon_inverse']=fresh_inverse(raw,image);save()
        q['passed']=all(k in q['stages']for k in('openings','status_contract','lifecycle','foreign','music_test_source_UI','fresh_installed_addon_inverse'))
        q['bindings_unchanged_at_end']=all(C.H(Path(name).read_bytes())==digest for name,digest in q['bindings'].items())
        assert q['bindings_unchanged_at_end'],'Source dependency advanced during this test'
        q['source_host_prefix_qualified']=q['passed'];save()
        print('FF_HOST_SOURCE '+json.dumps(dict(passed=q['passed'],candidate_SHA256=q['candidate_SHA256'],stages=list(q['stages']),receipt_SHA256=C.H(C.OUT.read_bytes())),separators=(',',':')),flush=True)
    except Exception as error:
        q['error']=repr(error);save();traceback.print_exc();raise
    finally:CPU.recorder=None


if __name__=='__main__':main()
