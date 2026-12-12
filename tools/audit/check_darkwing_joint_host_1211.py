"""Mapped original Darkwing host checks; one aggregate, no Mesen or ROM."""
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_1211 as C
import check_ff_joint_host_addon_1211 as Frozen

T,D=Frozen.T,C.Dw.D


def original_call(m,entry,a,p):
    c=D.NesMPU(memory=m,pc=entry);c.a=a;c.x=c.y=0;c.p=p;c.sp=253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[]
    for _ in range(100000):
        if(c.pc,c.sp)==(0x7f00,255):break
        m.current_pc=c.pc;assert D.MPU.disassemble[m[c.pc]][0]not in('BRK','???');c.step()
    else:raise AssertionError('Original Darkwing call bound')
    return c


class Recorder:
    def __init__(self):
        self.p=C.program();self.s=self.p['symbols'];self.dw=self.p['dw'];self.ds=self.dw['symbols']
        self.reference=None;self.pending=None;self.bridge=None;self.status=None
        self.inits=[];self.plays=0;self.stores=0;self.maps=0;self.bridges=0;self.statuses=0;self.digest=sha256()
        self.writers={self.ds[f'DwWrite{pc:04X}']:(at,mode)for pc,at,mode in self.dw['APU_writers']}
        self.mapper={self.ds[f'DwMapper{pc:04X}']:at for pc,at in self.dw['mapper_writers']}
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.status and(pc,c.sp)==self.status['stop']:
            assert(c.a,c.x,c.y,c.p&0xcf)==self.status['cpu']and m.rawtags[1]==self.status['A']
            self.status=None;self.statuses+=1
        if self.bridge and(pc,c.sp)==self.bridge['stop']:
            b=self.bridge
            assert T.peek(m,0xde,0xec)==b['ZP']and T.peek(m,3,5)==b['0304']
            assert m.rawtags[2]==b['C']and T.N.get(m,'CurrentBankC')==b['C']and m.rawtags[1]==0xe6
            self.bridge=None;self.bridges+=1
        if tag in(0xed,0xee)and pc==self.s['JDwCallBridge']:
            assert self.bridge is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.bridge=dict(stop=((ret+1)&65535,c.sp+2),ZP=T.peek(m,0xde,0xec),C=m.rawtags[2],**{'0304':T.peek(m,3,5)})
        if tag in(0xed,0xee)and pc==self.s['JCoreReturn']and self.pending:
            b=self.pending;ref=b['cpu']
            assert b['events']==self.reference.events,('DW ordered original APU',b)
            assert b['mapper']==self.reference.mapper,('DW logical original mapper',b)
            assert T.peek(m,0x7400,0x74a0)==D.projection(self.reference),'All160 original Darkwing state bytes'
            assert(c.a,c.x,c.y,c.p&0xcf)==(ref.a,ref.x,ref.y,ref.p&0xcf),'Original Darkwing physical AXYP'
            for at,v in b['events']:self.digest.update(bytes((at-0x4000,v)))
            self.stores+=len(b['events']);self.maps+=len(b['mapper']);self.pending=None
        if tag!=0xb3:return
        assert m.rawtags[1]in(0xb1,0xb2),('DW score A view',hex(pc),m.rawtags)
        if pc in(self.ds['DwNativeInit'],self.ds['DwNativePlay']):
            assert self.pending is None and(c.x,c.y)==(0,0)and not c.p&0xcb
            init=pc==self.ds['DwNativeInit']
            if init:
                assert T.peek(m,0x7400,0x74a4)==bytes(164),'No stale prior-owner history'
                self.reference=D.Memory(self.dw['source_payload']);self.inits.append(c.a)
            else:assert self.reference is not None;self.plays+=1
            ref=original_call(self.reference,0x8003 if init else 0x8000,c.a,c.p)
            self.pending=dict(cpu=ref,events=[],mapper=[])
        if pc in self.writers:
            at,mode=self.writers[pc];at+=c.x if mode=='abx'else c.y if mode=='aby'else 0
            assert self.pending is not None and(at==0x4015 and c.a==15 or 0x4000<=at<=0x400f)
            self.pending['events'].append((at,c.a))
        if pc in self.mapper:
            assert self.pending is not None;self.pending['mapper'].append((self.mapper[pc],c.a))
        if pc==self.ds['DwNoDmcStatus']:
            assert self.status is None;ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.status=dict(stop=((ret+1)&65535,c.sp+2),cpu=(c.a,c.x,c.y,c.p&0xcf),A=m.rawtags[1])
    def result(self):
        assert self.pending is self.bridge is self.status is None
        return dict(original_requests_zero_based=self.inits,original_play_calls=self.plays,ordered_APU_intents=self.stores,
            ordered_mapper_intents=self.maps,trace_SHA256=self.digest.hexdigest(),all160_source_bytes_and_API_AXYP_exact=True,
            borrowed14_plus03_04_and_callerC_restored=self.bridges,local_status_AXYP_and_scoreA_preserved=self.statuses)


class CPU(Frozen.CPU):recorder=None


def opening(image):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,'DARKWING DUCK');costs=[]
    for _ in range(8):costs.append(T.normal_nmi(m))
    assert(T.N.get(m,'XgAudioCharacter'),T.N.get(m,'RgAudioCharacter'))==(0xf5,12)
    assert all(at not in(0x8000,0x8001)for at,v in m.joint_io_writes)
    return dict(passed=True,source=r.result(),NMI_peak=max(costs)),m


def lifecycle(m):
    r=Recorder();CPU.recorder=r
    # Acquire a fresh reference through a genuine owner mismatch.
    T.N.put(m,XgAudioCharacter=255)
    roles=[]
    def tick(**fields):
        if fields:T.N.put(m,**fields)
        T.clear(m);return T.normal_nmi(m)
    for field,expected in(('AreaMusicQueue',list(range(1,8))),('EventMusicQueue',[8,9,10,11,9,10,12])):
        for bit,role in enumerate(expected):
            before=len(r.inits)
            tick(AreaMusicQueue=1<<bit if field=='AreaMusicQueue'else 0,EventMusicQueue=1<<bit if field=='EventMusicQueue'else 0)
            assert len(r.inits)>before and r.inits[-1]==C.program()['dw']['host_tracks'][role-1]
            assert T.N.get(m,'RgAudioSong')==role;tick();roles.append(role)
    for queue in('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in range(8):tick(**{queue:1<<bit});tick()
    tick(GamePauseStatus=1);held=T.peek(m,0x7400,0x74a4);before=r.plays
    for _ in range(8):tick();assert r.plays==before and T.peek(m,0x7400,0x74a4)==held
    tick(AreaMusicQueue=4,EventMusicQueue=1);assert r.plays==before and T.N.get(m,'RgAudioRequest')==8
    tick(GamePauseStatus=0);assert T.N.get(m,'RgAudioSong')==8;tick()
    tick(EventMusicQueue=128);before=r.plays
    for _ in range(3):tick();assert r.plays==before
    tick(AreaMusicQueue=1);assert r.inits[-1]==4
    tick(DarkwingVariant=0);assert T.N.get(m,'XgAudioCharacter')!=0xf5
    tick(DarkwingVariant=1);assert T.N.get(m,'XgAudioCharacter')==0xf5
    tick(OperMode=0,CrossoverMenuState=0);assert T.N.get(m,'XgAudioCharacter')!=0xf5
    tick(OperMode=1);assert T.N.get(m,'XgAudioCharacter')==0xf5
    tick(SelectedCharacter=6);assert T.N.get(m,'XgAudioCharacter')!=0xf5
    tick(SelectedCharacter=12);assert T.N.get(m,'XgAudioCharacter')==0xf5
    return dict(passed=True,all12_roles=roles,all24_current_SFX_bits=True,pause8_and_pending_event=True,
        Silence_restart_variant_title_foreign_release_and_reacquire=True,source=r.result())


def menu(image):
    CPU.recorder=None;m=T.Q.P.start(image,'MARIO');r=Recorder();CPU.recorder=r
    T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,SoundTestHero=16,SoundTestKind=0,SoundTestIndex=0,
        SoundTestPlaying=0,DarkwingVariant=0,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
    T.N.invoke(m,'SoundTestInput')
    assert T.N.get(m,'SoundTestReserved')==12 and T.N.get(m,'DarkwingVariant')==1
    saved=tuple(T.N.get(m,n)for n in('OperMode','SelectedCharacter','GamePauseStatus','PlayerStatus','Player_State','GameEngineSubroutine','MmDeathFlag','MmChargeFrames'))
    for _ in range(12):
        T.normal_nmi(m);assert T.N.get(m,'XgAudioCharacter')==0xf5
        assert tuple(T.N.get(m,n)for n in('OperMode','SelectedCharacter','GamePauseStatus','PlayerStatus','Player_State','GameEngineSubroutine','MmDeathFlag','MmChargeFrames'))==saved
    assert r.inits==[4]and r.plays==11
    before=r.plays
    T.N.put(m,CrossoverMenuPressed=32,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
    assert T.N.get(m,'DarkwingVariant')==0
    T.N.put(m,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
    assert T.N.get(m,'SoundTestReserved')==6
    for _ in range(3):T.normal_nmi(m);assert r.plays==before and T.N.get(m,'XgAudioCharacter')!=0xf5
    T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
    assert T.N.get(m,'DarkwingVariant')==0
    return dict(passed=True,actual_existing_Darkwing_UI_row16=True,one_Init_plus11_Play=True,all8_temporary_fields_restored=True,
        Music_to_common_SFX_and_Stop_release=True,original_variant_restored=True,source=r.result(),scope='Assembled UI Input API plus complete outer normalNMIs; native/controller proof remains separate.')


def foreign(raw,image):
    CPU.recorder=None;rows=[]
    for name in('SCROOGE MCDUCK','FF FIGHTER','KIRBY','SMB3 MARIO','CHIP','MINI MARIO','ROGUE DAWN','BASS'):
        pair=[T.Q.P.start(q,name)for q in(raw,image)]
        for _ in range(2):
            for m in pair:T.clear(m);T.normal_nmi(m)
            a,b=pair
            assert T.peek(a,0,0x100)==T.peek(b,0,0x100)and T.peek(a,0x140,0x17b)==T.peek(b,0x140,0x17b)
            assert T.peek(a,0x200,0x8000)==T.peek(b,0x200,0x8000),('Foreign RAM',name)
            io=lambda m:[(at,v)for at,v in m.joint_io_writes if at not in(0x5115,0x5116,0x5117)]
            assert io(a)==io(b),('Foreign ordered hardware',name)
        rows.append(name)
    return dict(passed=True,names=rows,normal_NMI_pairs=2*len(rows),complete_nonstack_RAM_SMC_hardware_exact=True)


def fresh_inverse(raw,image):
    class ROM:
        def read_bytes(self):return image
    for f in(C.program,C.plan,C.FROZEN_FF_PROGRAM,C.FROZEN_FF_PLAN,C.FF.FROZEN_PROGRAM,C.FF.FROZEN_PLAN,C.Joint.program,C.Joint.plan):f.cache_clear()
    with patch.object(C.Joint,'ROM',ROM()):assert C.inverse(image)==raw and C.parent()==raw
    return dict(passed=True,cold_constructor_caches=True,fake_installed_DW_inverse_exact=True,actual_Downloads_untouched=True)


def main():
    prior=json.loads(C.OUT.read_bytes())if C.OUT.exists()else{}
    raw=C.parent();image=C.compose(raw);q=C.describe(raw);q['passed']=False;q['stages']={}
    q['rejected_preliminary_checks']=list(prior.get('rejected_preliminary_checks',[]))
    if prior.get('error'):q['rejected_preliminary_checks'].append(dict(receipt_SHA256=C.H(C.OUT.read_bytes()),candidate_SHA256=prior['candidate_SHA256'],
        error=prior['error'],disposition='Checker used short UI label SCROOGE instead of authenticated gameplay roster SCROOGE MCDUCK; opening/lifecycle/menu had passed. No production code change.'))
    q['bindings'][str(Path(__file__).resolve())]=C.H(Path(__file__).read_bytes())
    def save():C.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['stages']['opening'],m=opening(image);save();print('DW_HOST_OPENING_PASS',flush=True)
            q['stages']['lifecycle']=lifecycle(m);save();print('DW_HOST_LIFECYCLE_PASS',flush=True)
            q['stages']['menu']=menu(image);save();print('DW_HOST_MENU_PASS',flush=True)
            q['stages']['foreign']=foreign(raw,image);save();print('DW_HOST_FOREIGN_PASS',flush=True)
        q['stages']['fresh_inverse']=fresh_inverse(raw,image)
        q['bindings_unchanged_at_end']=all(C.H(Path(name).read_bytes())==value for name,value in q['bindings'].items())
        assert q['bindings_unchanged_at_end'];q['passed']=True;save()
        print('DW_HOST_SOURCE '+C.H(C.OUT.read_bytes()),flush=True)
    except Exception as error:
        q['error']=repr(error);save();traceback.print_exc();raise
    finally:CPU.recorder=None


if __name__=='__main__':main()
