"""Actual publication and stage controls for the separate Rogue child."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_lives_rogue_palette_1215 as C
import compose_ready_ui_checkpoint_1215 as Full
import compose_thomas_lives_pose_1215 as Pose
import compose_thomas_lives_palette_1215 as Thomas
import qualify_lives_ready_1215 as Q
import qualify_lives_ready_contracts_1215 as Contracts
import qualify_thomas_lives_palette_1215 as Interrupts

T,N,F=Q.T,Q.N,Q.F
H=lambda b:sha256(b).hexdigest()


def static():
    offsets=[0xd1,0xd2,0xd3,0xd5,0xd6,0xd7,0xd9,0xda,0xdb,0xdd,0xde,0xdf,0xe1,0xe2,0xe3]
    y=0xe3;actual=[]
    for x in range(14,-1,-1):
        actual.append((x,y));y=(y-1)&255
        if y&3==0:y=(y-1)&255
    assert actual==list(reversed(list(enumerate(offsets))))
    raw=C.Parent.Parent.P.ROM.read_bytes();assert raw[C.off(4,0xa325):C.off(4,0xa325)+9]==bytes.fromhex('a0008cde06a9f88d00')
    return dict(passed=True,all15_OAM_offsets_exact=True,all_Y_cells_untouched=True,
        source_X0='The sole Output caller is after actual native A1, which restores X1 then DEX to X0 before lives count/WORLD handling; each actual caller below asserts X0.',
        marker='Task6 alwaysLSRs marker before onlysixSaveChr publishesA7. Task7 hold has no OAM producer; bit7 is equivalent toA7 on this typed lifetime. Task5 does not restore any loan.',
        MoveSprites_arg='Current4:A325 beginsLDY0/STYCurrentOAMOffset/LDAF8; incomingA/SafecallA is overwritten before any semantic read.')


def one(parent,image,name):
    old,a=Q.capture(parent,name);new,b=Q.capture(image,name)
    assert a.ready_A1==b.ready_A1 and a.ready_A1[0][1]==0,('Exact actual post-A1/X0 caller',name,a.ready_A1,b.ready_A1)
    assert a.ready_return==b.ready_return
    assert old['pixels']['normalized_indexed_pixels_SHA256']==new['pixels']['normalized_indexed_pixels_SHA256']and old['pixels']['pixel_bounds']==new['pixels']['pixel_bounds']
    assert T.peek(a,3,11)==T.peek(b,3,11),('All native R0..R7 retained',name)
    assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300)and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('All actor/music banks exact',name)
    allowed={0x3f10,0x3f11,0x3f12,0x3f13}if name=='ROGUE DAWN'else set()
    assert all(x==y or at in allowed for at,(x,y)in enumerate(zip(a.vram,b.vram))),('Only owned Rogue palette differs',name)
    if allowed:assert list(b.vram[0x3f10:0x3f14])==[15,12,0,54]
    else:assert old['pixels']['sprite_palette']==new['pixels']['sprite_palette']
    assert(a[0x73f],a[0x775],a[0x79d])==(b[0x73f],b[0x775],b[0x79d])==(7,1,0)
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for step in range(260):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8)for m in(a,b)):break
        else:raise AssertionError(('Rogue child actual stage bound',name))
        for _ in range(4):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
    assert T.peek(a,3,11)==T.peek(b,3,11)and a.vram==b.vram and a.chr_latches==b.chr_latches and a.rawtags==b.rawtags
    visible=lambda m:[T.peek(m,at,at+4)for at in range(0x200,0x300,4)if m[at]<239]
    assert visible(a)==visible(b)
    return dict(passed=True,name=name,actual_post_A1_X0=True,public_AXYP_and_R0_R7_exact=True,
        only_Rogue_palette_changes=name=='ROGUE DAWN',first_lives_OAM_CHR_actor_music_maps_exact=True,
        first4_stage_OAM_VRAM_CHR_R0_R7_actor_music_maps_exact=True,actual_updates_to_stage=step+5,bounds=new['pixels']['pixel_bounds'])


def isr(image,name):
    reached=set();counts=Counter();minimum=255;phases=set();original=Q.I.recorder
    def watch(cpu):
        nonlocal minimum
        m=cpu.memory
        if getattr(m,'portrait_isr_arena',False):return
        tag,pc=T.point(cpu)
        if(tag,pc)==(0xf9,C.Funding.TAIL):
            m.rogue_palette_stop=((m[0x101+cpu.sp]|m[0x102+cpu.sp]<<8)+1,(cpu.sp+2)&255)
        if(cpu.pc,cpu.sp)==getattr(m,'rogue_palette_stop',None):m.rogue_palette_stop=None
        owned=(tag==0xef and(C.Parent.CORE<=pc<C.Parent.CORE_END or C.Parent.TAIL<=pc<C.Parent.TAIL_END))or(tag==0xc2 and(C.Parent.EXTRA<=pc<C.Parent.EXTRA_END or C.RETURN<=pc<C.RETURN_END))or(tag==0xf9 and C.Funding.TAIL<=pc<C.Funding.END)or(tag==0x83 and(0xb325<=pc<0xb345 or 0xb43d<=pc<0xb446))
        if not(owned or getattr(m,'rogue_palette_stop',None))or N.get(m,'NmiDisable')!=255 or N.get(m,'OperMode')!=1 or m[0x73f]not in(6,7):return
        assert N.get(m,'FamilyMainCommit')==1
        key=tag,pc,m[0x73f],cpu.sp
        if key in reached:return
        reached.add(key);phases.add(m[0x73f])
        for kind in('IRQ','NMI'):
            result=Interrupts.probe_current(cpu,kind);counts[kind+'_masked'if result['masked']else kind]+=1;minimum=min(minimum,result['minimum_SP'])
            if result['pending_mapper']:counts[kind+'_pending_mapper']+=1
    def recorder(base):
        previous=original(base)
        class CPU(previous):
            def step(self):watch(self);return super().step()
        return CPU
    with patch.object(Q.I,'recorder',recorder):_,m=Q.capture(image,name)
    with T.context(),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        class CPU(F.CurrentAuditCPU):
            def step(self):watch(self);return super().step()
        with patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
            for step in range(260):
                T.B.main_step(m,0,Q.I.Hot.Main.Calls())
                if tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8):break
            else:raise AssertionError(('Rogue ISR nextstage bound',name))
    assert {6,7}<=phases and counts['IRQ']and counts['NMI']
    return dict(passed=True,name=name,reached_heads=len(reached),counts=dict(counts),minimum_SP=minimum,screen_tasks=sorted(phases),
        natural_updates_to_stage=step+1,scope='Actual initialized publication/pending/retirement heads, new29B/new7B return, and every nested new Rogue palette call. Real current IRQ/busyNMI preserves raw/live/33SMC/ZP/OAM/text/actor/maps. Exact shadow-before-MMIO seam converges after its unchanged next store; native raw0 keeps original BankSwitchCHR behavior.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--isr',action='store_true');p.add_argument('--warm',action='store_true');p.add_argument('--abi',action='store_true');p.add_argument('names',nargs='*');a=p.parse_args()
    raw=C.Parent.Parent.P.ROM.read_bytes();parent=C.Funding.compose(Thomas.compose(Pose.compose(Full.compose(raw))));image=C.compose(parent)
    assert C.inverse(image,H(parent))==parent
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(parent),candidate_SHA256=H(image),
        static=static(),rows={})
    key='Rogue_late_lives_palette_ISR_1215'if a.isr else'Rogue_late_lives_palette_warm_1215'if a.warm else'Rogue_late_lives_palette_ABI_1215'if a.abi else'Rogue_late_lives_palette_publication_1215';outer[key]=q
    if a.abi:
        q['result']=Contracts.abi(parent,image);q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print(key,'PASS',flush=True);return
    for name in a.names or('ROGUE DAWN','SAMUS ARAN','DONKEY KONG','THOMAS','GETSU FUMA','PRINCE PERSIA','METAL STORM','SHINOBI','EXCITEBIKE','DONKEY KONG JR','MARIO'):
        q['rows'][name]=isr(image,name)if a.isr else Contracts.warm(parent,image,name)if a.warm else one(parent,image,name);path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print(key,name,flush=True)
    q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
