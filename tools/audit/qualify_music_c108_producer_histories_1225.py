"""Genuine initialized producer histories, observed before original publisher.

AEC2 controls only. No new candidate CPU execution, forced NMI, cache/mode
fabrication or native emulator. Existing public TerminateGame fixture is
identified explicitly rather than called a controller-earned GameOver.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,time,traceback
import audit_jay_start_admission_1215 as A
import qualify_music_shared_fetch_context_1221 as Context
import qualify_music_c108_nonadmitted_1225 as Store

R,T,N=A.R,A.T,A.N;H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_actual_producer_histories_1225'
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
LONG=Context.Frames.Q.ISR.Prior.Long.LongCold
WATCH=set(range(0x147,0x153))|set(range(0x73e0,0x73ef))|set(range(0x15a,0x17b))|{0x7d9e,0x7d9f,0x7e05,0x7e06,0x727d,0x72da,0x5130,*range(0x5120,0x512c)}


class PublisherReached(Exception):pass


def snapshot(m):
    return dict(mode=N.get(m,'OperMode'),task=N.get(m,'OperMode_Task'),menu=N.get(m,'CrossoverMenuState'),raw=m[0x6002],variant=m[0x730b],
        queue_head=m[0x4af],queue_offset=m[0x4ae],AddrCtrl=m[0x774],Reload=m[0x146],Disable=m[0x775],Mirror=m[0x77a],pending=m[0x2fb],
        modes=bytes(m[0x73e0:0x73ec]).hex(),upper=bytes(m[0x73ec:0x73ef]).hex(),HUDactive=m[0x7d9e],HUDphysical=m[0x7d9f],SSactive=m[0x7e05],SSphysical=m[0x7e06],
        RgAudioCharacter=m[0x727d],GuestAudioCharacter=m[0x72da],outlines=N.get(m,'PlayerOutlinesOff'),cheats=N.get(m,'CheatInvincible'),cache=bytes(m.ram[4][0x1ff0:0x1ff4]).hex())


def profile_ok(s):
    return s['modes']=='80'+'00'*11 and s['upper']=='000001'and s['HUDactive']==s['SSactive']==0


def classes(active):
    class Bus(R.Bus):
        def __init__(self,*a,**kw):
            self.producer_point=None;self.producer_NMI=False;self.producer_writes=[];self.producer_heads=Counter();self.producer_NMIs=[]
            self.producer_load=None;self.producer_publish=None;super().__init__(*a,**kw)
        def __setitem__(self,at,val):
            if getattr(self,'producer_NMI',False)and isinstance(at,int)and at in WATCH:
                self.producer_writes.append(dict(point=self.producer_point,address=at,value=val&255))
            return super().__setitem__(at,val)
    class CPU(R.CPU):
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else-1;m.producer_point=(tag,pc)
                if m.producer_NMI and(tag,pc)in((0xe0,0xbedf),(0xe0,0xbef7),(0xff,0xfe3b),(0xbf,0xb448),(0xbf,0xb600),(0xf4,0xce50)):
                    m.producer_heads[tag,pc]+=1
                if active.get('target')is not None and(tag,pc)==(0x8e,0xa3e5)and self.a==active['target']:
                    assert m.producer_load is None;m.producer_load=dict(snapshot(m),regs=[self.a,self.x,self.y,self.p,self.sp,self.pc])
                if m.producer_load and(tag,pc)==(0xbe,0xa03d)and m.ram[4][0x1ff0]=={10:99,11:100}[active['target']]:
                    m.producer_publish=dict(snapshot(m),regs=[self.a,self.x,self.y,self.p,self.sp,self.pc]);raise PublisherReached(m)
            return super().step()
    return Bus,CPU


def run(output,stage):
    started=time.monotonic();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    path=output/'receipt.json';initial=json.loads(path.read_bytes());q=initial.get(KEY,dict(source_only=True,CPU_control='Exact installedAEC2 only; no6aa candidateexecution',Mesen=False,ROM_files=0,installed=False,stages={},failures=[]))
    q.update(source_SHA256=H(Path(__file__).read_bytes()),current_ROM_SHA256=PIN,
        fixtures={n:H(Path(m.__file__).read_bytes())for n,m in [('Admission',A),('SharedContext',Context)]},
        setup_scope='Existing initialized full_menu/start fixtures and ordinary source normal-NMI scheduler. Extra routes use serial controller Mains. Gameplay exit invokes existing publicTerminateGame (not controller-earnedGameOver), without writing game state/cache.')
    active=dict(target=None);Bus,CPU=classes(active);ordinary=T.B.Profile.normal_nmi
    def normal(m):
        before=snapshot(m);m.producer_writes=[];m.producer_heads=Counter();m.producer_NMI=True
        try:result=ordinary(m)
        finally:m.producer_NMI=False
        after=snapshot(m)
        if before['mode']==0 and(before['RgAudioCharacter']==25 or before['upper']!=after['upper']or m.producer_writes):
            row=dict(before=before,after=after,writes=m.producer_writes[:128],heads=[dict(tag=t,PC=p,count=n)for(t,p),n in sorted(m.producer_heads.items())])
            # Retain unique compact signatures, not a per-frame proof forest.
            digest=H(json.dumps(row,separators=(',',':')).encode())
            if len(m.producer_NMIs)<32 and all(x['signature']!=digest for x in m.producer_NMIs):m.producer_NMIs.append(dict(signature=digest,**row))
        return result
    rows=[];unavailable=[]
    def save():
        with patch.object(Store,'KEY',KEY):Store.save(path,q)
    try:
        with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(R,'CPU',CPU),patch.object(R,'Bus',Bus),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.Q.P.E,'Cold',LONG),patch.object(T.B.Profile,'normal_nmi',normal):
            roster=R.Probe.I.Current.Cadence.Previous.roster(raw)
            def main(m,pad):return T.B.main_step(m,pad,R.Probe.I.Hot.Main.Calls())
            def press(m,pad):main(m,pad);main(m,0)
            histories=['SMB2 MARIO','PENTAROU','ROGUE DAWN']if stage=='gameplay'else['KAMIKAZE MARIO','CELESTE MARIO','SONIC','SUPER SONIC']
            for history in histories:
                active['target']=None
                if stage=='gameplay':
                    m=T.Q.P.start(raw,history)
                    for _ in range(8):main(m,0)
                    origin=snapshot(m)
                    N.invoke(m,'NativeRareRunGameOverCore::TerminateGame');A.title_ready(m)
                    title=snapshot(m);A.open_select(m)
                    history_kind='Existing initialized gameplay +8Main +publicTerminateGame/title'
                else:
                    m=R.full_menu(raw,0);main(m,0)
                    for _ in range(128):
                        if N.get(m,'OperMode_Task')==3:break
                        main(m,0)
                    press(m,64);A.title_ready(m);A.open_select(m);A.navigate(m,history,roster,raw)
                    origin=snapshot(m);press(m,64);A.title_ready(m);title=snapshot(m);A.open_select(m)
                    history_kind='Genuine serial prioralternate/menuBack/title'
                for target,name in((10,'JAY MCCRAY'),(11,'STEVE HERMANN')):
                    seed=R.Fork.clone(m);active['target']=None;A.navigate(seed,name,roster,raw)
                    before=snapshot(seed);seed.producer_load=None;seed.producer_publish=None;active['target']=target
                    try:
                        main(seed,16)
                        for _ in range(80):main(seed,0)
                    except PublisherReached as done:assert done.args[0]is seed
                    if seed.producer_publish is None:
                        unavailable.append(dict(history=history,target=name,reason='No genuine cold finalpublisher reached; no cache/state invalidation performed.',load=seed.producer_load));continue
                    load,pub=seed.producer_load,seed.producer_publish
                    admitted=load['mode']==0 and load['menu']==2 and load['AddrCtrl']==load['queue_head']==load['Reload']==load['Disable']==0 and load['Mirror']==30 and not(load['pending']&128)
                    row=dict(history=history,history_kind=history_kind,target=name,prior_owner=origin,title=title,before_Start=before,
                        actual_Load_entry=load,actual_original_finalpublisher=pub,assembly_gate_tuple_admits=admitted,publisher_profile_ok=profile_ok(pub),
                        retained_relevant_normal_NMIs=seed.producer_NMIs,source_State_writes='Observer metadata only; no mode/cache/HUD/CHR/audio repair.')
                    rows.append(row);q['stages'][stage]=dict(complete=False,rows=rows,unavailable=unavailable);save()
                    print('PRODUCER_HISTORY',history,name,admitted,row['publisher_profile_ok'],origin['RgAudioCharacter'],pub['RgAudioCharacter'],pub['upper'],flush=True)
                active['target']=None
        q['stages'][stage]=dict(complete=True,rows=rows,unavailable=unavailable,seconds=round(time.monotonic()-started,3))
        q['observed_admitted_profile_counterexamples']=[dict(stage=k,history=r['history'],target=r['target'],publisher=r['actual_original_finalpublisher'])for k,v in q['stages'].items()for r in v['rows']if r['assembly_gate_tuple_admits']and not r['publisher_profile_ok']]
        q['all_legitimate_histories_closed']=False;q['scope']='Finite genuine initialized source producer histories only; no arbitrary tuple/history closure, no forcedNMI or candidateCPU execution. Runtime exactprofile gate remains separate.';save()
    except BaseException as error:
        q['failures'].append(dict(stage=stage,error=repr(error),traceback=traceback.format_exc()[-7000:],source_SHA256=q['source_SHA256']))
        q['stages'][stage]=dict(complete=False,rows=rows,unavailable=unavailable);save();raise
    print('PRODUCER_HISTORIES_COMPLETE',stage,len(rows),len(unavailable),round(time.monotonic()-started,3),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',choices=('gameplay','alternates'),required=True)
    x=a.parse_args();run(x.output,x.stage)
