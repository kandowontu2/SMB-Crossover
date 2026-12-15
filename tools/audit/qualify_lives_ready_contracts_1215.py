"""Typed caller/timer and active warm-life closure for the Ready child.

Runs only initialized source machines. The warm UI arena supplies the same
screen-flow controls as the prior portrait qualification, preserving actual
actor health/power/private state and active music from32 real B+A updates.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_lives_ready_1215 as Q
import study_lives_release_contract_1214 as Release

C,T,N,F=Q.C,Q.T,Q.N,Q.F
H=lambda b:sha256(b).hexdigest()


def view(m,data):
    result=Q.ISR.clone(m);result.bundle=dict(result.bundle,raw=data);return result


def abi(parent,image):
    _,seed=Q.capture(parent,'MARIO');cases=0
    # Every nonzero timer follows the identical native13-cycle guard. Its
    # result depends only on LDA/BNE/RTS; no new helper is entered.
    assert parent[C.off(3,0xb325):C.off(3,0xb325)+5]==image[C.off(3,0xb325):C.off(3,0xb325)+5]==bytes.fromhex('ad9d07d01a')
    assert image[C.off(3,0xb344)]==0x60
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU):
        for timer in(1,7,255):
            for p in range(256):
                if p&0x30!=0x30:continue
                pair=[]
                for data in(parent,image):
                    m=view(seed,data);N.put(m,ScreenTimer=timer)
                    result=N.invoke(m,'ResetSpritesAndScreenTimer',a=0x39,x=0x57,y=0xa3,p=p)
                    pair.append((m,result))
                a,b=pair
                assert a[1]==b[1]and a[1]['CPU']==66,('Identical native timer hot guard plus53-cycle invocation relay',timer,p,a[1],b[1])
                assert T.peek(a[0],0,0x8000)==T.peek(b[0],0,0x8000)
                cases+=1
        timeup=0
        for players,current in((0,0),(1,0),(1,1)):
            for p in range(256):
                if p&0x30!=0x30:continue
                pair=[]
                for data in(parent,image):
                    m=view(seed,data);N.put(m,ScreenRoutineTask=4,GameTimerExpiredFlag=1,DisableScreenFlag=1,ScreenTimer=0,
                        NumberOfPlayers=players,CurrentPlayer=current,NmiDisable=255,FamilyMainCommit=1)
                    result=N.invoke(m,'DisplayTimeUp',a=0x39,x=0x57,y=0xa3,p=p);pair.append((m,result))
                a,b=pair
                assert all(a[1][k]==b[1][k]for k in('A','X','Y','P')),('Ordinary shared-tail AXYP',players,current,p,a[1],b[1])
                assert all(tuple(N.get(m,k)for k in('ScreenRoutineTask','DisableScreenFlag','ScreenTimer'))==(5,0,7)for m,r in pair)
                dirty={at for at in range(0x8000)if a[0][at]!=b[0][at]}
                assert dirty<=set(range(0x100,0x17b))|set(range(0x17b,0x1e1)),('Ordinary TimeUp persistent state',players,current,p,sorted(dirty)[:30])
                assert tuple(map(bytes,a[0].ram))==tuple(map(bytes,b[0].ram))and a[0].rawtags==b[0].rawtags and a[0].chr_latches==b[0].chr_latches
                timeup+=1
    flows=[]
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU):
        for name,controls,task in(('NoTimeUp',dict(ScreenRoutineTask=4,GameTimerExpiredFlag=0),6),
            ('GameOver',dict(OperMode=3,ScreenRoutineTask=6),6),
            ('AltEntrance',dict(AltEntranceControl=1,ScreenRoutineTask=6),8),
            ('DisableIntermediate',dict(AreaType=1,DisableIntermediate=1,ScreenRoutineTask=6),8),
            ('Title',dict(OperMode=0,ScreenRoutineTask=6),8)):
            pair=[]
            for data in(parent,image):
                m=view(seed,data);fields=dict(OperMode=1,AltEntranceControl=0,DisableIntermediate=0,ScreenTimer=0,DisableScreenFlag=1);fields.update(controls);N.put(m,**fields)
                result=N.invoke(m,'DisplayTimeUp'if name=='NoTimeUp'else'DisplayIntermediate',a=0x39,x=0x57,y=0xa3,p=0x30);pair.append((m,result))
            (a,left),(b,right)=pair
            assert all(left[k]==right[k]for k in('A','X','Y','P')),('Excluded normal UI producer AXYP',name,left,right)
            assert a[0x73f]==b[0x73f]==task
            dirty={at for at in range(0x8000)if a[at]!=b[at]}
            assert dirty<=set(range(0x100,0x1e1)),('Excluded normal UI producer persistent state',name,sorted(dirty))
            assert tuple(map(bytes,a.ram))==tuple(map(bytes,b.ram))and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
            flows.append(dict(name=name,passed=True,resulting_task=task,public_AXYP_and_all_persistent_outputs_exact=True))
    return dict(passed=True,nonzero_guard_cases=cases,nonzero_guard_cycles=13,timers=[1,7,255],all64_flags=True,
        ordinary_actual_DisplayTimeUp_cases=timeup,ordinary_players_current=[[0,0],[1,0],[1,1]],ordinary_task5_flag0_timer7=True,
        exact_shared_tail_AXYP_and_all_persistent_outputs=True,normal_excluded_producers=flows,normal_source_producer_binding=Release.producer_bindings(C.Parent.P.ROM.read_bytes()))


def warm(parent,image,name):
    _,seed=Q.capture(parent,name)
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for updates in range(260):
            T.B.main_step(seed,0,Q.I.Hot.Main.Calls())
            if tuple(N.get(seed,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8):break
        else:raise AssertionError(('Warm Ready actual first stage bound',name))
        for _ in range(32):T.B.main_step(seed,192,Q.I.Hot.Main.Calls())
        pair=[]
        for data in(parent,image):
            m=view(seed,data)
            N.put(m,OperMode_Task=1,ScreenRoutineTask=6,DisableIntermediate=0,AltEntranceControl=0,
                ScreenTimer=0,NmiDisable=255,DisableScreenFlag=1)
            result=N.invoke(m,'DisplayIntermediate');pair.append((m,result))
        (a,left),(b,right)=pair
        assert all(left[k]==right[k]for k in('A','X','Y','P')),('Warm whole DisplayIntermediate AXYP',name,left,right)
        assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('Warm actor/music private state',name)
        assert tuple(a.rawtags)==tuple(b.rawtags)and a.chr_latches==b.chr_latches
        for m in(a,b):F.P.normal_nmi(m)
        assert b[0x4af]==b[0x146]==0
        N.invoke(b,'ResetSpritesAndScreenTimer',a=0,x=0,y=1,p=0x30)
        assert tuple(N.get(b,k)for k in('ScreenRoutineTask','DisableScreenFlag','ScreenTimer'))==(7,0,7)
        for updates in range(260):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8)for m in(a,b)):break
        else:raise AssertionError(('Warm Ready actual reentry bound',name))
        for _ in range(4):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
        assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('Warm next-stage actor/music exact',name)
        assert a.vram==b.vram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches,('Warm next-stage PPU/maps exact',name)
        visible=lambda m:[T.peek(m,p,p+4)for p in range(0x200,0x300,4)if m[p]<239]
        assert visible(a)==visible(b),('Warm next-stage first4 OAM exact',name)
    return dict(passed=True,name=name,actual_warm_B_A_updates=32,whole_UI_AXYP_actor_music_exact=True,
        actual_normalNMI_flush_and_ready_release=True,first4_reentered_stage_OAM_PPU_CHR_actor_music_exact=True,
        scope='Typed new-life UI-call arena after genuine first stage and32 real B+A updates; supplies only normal screen-flow controls. No health/weapon/power/score/private music fields are replaced. Not a physical-death simulation.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--abi',action='store_true');p.add_argument('names',nargs='*');a=p.parse_args()
    raw=C.Parent.P.ROM.read_bytes();parent=C.Names.compose(C.Parent.compose(raw,grant=True));image=C.compose(parent)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='Lives_ready_call_contracts_1215'if a.abi else'Lives_ready_warm_1215'
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(parent),candidate_SHA256=H(image),rows={});outer[key]=q
    if a.abi:q['contracts']=abi(parent,image)
    else:
        for name in a.names or('GETSU FUMA','PRINCE PERSIA','DONKEY KONG','THOMAS','ROGUE DAWN'):
            q['rows'][name]=warm(parent,image,name);path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('LIVES_READY_WARM',name,flush=True)
    q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print(key,'PASS',flush=True)


if __name__=='__main__':main()
