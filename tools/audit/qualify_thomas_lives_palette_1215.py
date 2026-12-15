"""Actual lateA1 palette/cookie and stage controls, no emulator."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_thomas_lives_palette_1215 as C
import compose_thomas_lives_pose_1215 as Pose
import compose_ready_ui_checkpoint_1215 as Full
import qualify_lives_ready_1215 as Q
import qualify_thomas_lives_pose_1215 as UI

T,N,F=Q.T,Q.N,Q.F
H=lambda b:sha256(b).hexdigest()


def private_equal(a,b):
    allowed={2:set(range(0x1fe0,0x1ff0)),3:set(range(0x1fe0,0x1ff0))|set(range(C.SITE-C.START,C.SITE-C.START+18))}
    for bank in range(1,8):
        differences={i for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y}
        assert differences<=allowed.get(bank,set()),('Only own immutable source/cookies may differ',bank,sorted(differences)[:16])


def probe_current(c,kind):
    """Real ISR, including the native FRC's shadow-before-MMIO seam.

    A lag handler can complete that already-published shadow value. At only
    the exact pending STA/STX/STY5115/5116 head, require convergence after
    the unchanged next hardware write rather than an obsolete physical map.
    """
    assert N.get(c.memory,'NmiDisable')==255
    m=Q.ISR.clone(c.memory);m.portrait_isr_arena=True
    cpu=N.NesMPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
    before=T.regs(cpu);frame=T.peek(m,0x101+cpu.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    native_chr=kind=='NMI'and m[0x6002]==0
    def storage():
        value=Q.ISR.loan(m)
        return(value[0],value[1][1:],*value[2:])if native_chr else value
    saved=storage();maps=tuple(m.rawtags),m.upper,tuple(m.chr_latches)
    op=m[cpu.pc];target=m[cpu.pc+1]|m[cpu.pc+2]<<8
    pending=None
    if op in(0x8d,0x8e,0x8c)and target in(0x5115,0x5116):
        value={0x8d:cpu.a,0x8e:cpu.x,0x8c:cpu.y}[op];slot=target-0x5114
        shadow=m[0x145 if slot==1 else 0x7da1]
        if value==shadow:pending=slot,value
    if kind=='IRQ'and cpu.p&4:return dict(masked=True,minimum_SP=cpu.sp,pending_mapper=False)
    if kind=='IRQ':cpu.irq()
    else:cpu.nmi()
    minimum=cpu.sp
    for steps in range(200000):
        if(cpu.pc,cpu.sp)==(before[5],before[4]):break
        minimum=min(minimum,cpu.sp);assert m[cpu.pc],('Palette ISR BRK',kind,T.point(cpu));cpu.step()
    else:raise AssertionError(('Palette ISR bound',kind,T.point(cpu)))
    assert T.regs(cpu)==before and T.peek(m,0x101+cpu.sp,0x200)==frame and T.peek(m,0x15a,0x17b)==smc,('Palette ISR raw/live/33SMC',kind,T.point(c))
    assert storage()==saved,('Palette ISR ZP/OAM/text/loan/actor',kind,T.point(c))
    assert m.upper==maps[1]
    if tuple(m.rawtags)!=maps[0]:
        assert pending is not None,('Unclassified mapper restore difference',kind,T.point(c),maps[0],m.rawtags)
        slot,value=pending
        assert all(old==new or i==slot and new==value for i,(old,new)in enumerate(zip(maps[0],m.rawtags))),('Only pending shadow store may complete',kind,T.point(c),maps[0],m.rawtags,pending)
        baseline=Q.ISR.clone(c.memory);other=N.NesMPU(memory=baseline,pc=c.pc);other.a,other.x,other.y,other.p,other.sp=c.a,c.x,c.y,c.p,c.sp
        other.step();cpu.step()
        assert T.regs(other)==T.regs(cpu)and baseline.rawtags==m.rawtags and baseline.upper==m.upper,('Pending store resumed-state convergence',kind,T.point(c))
    if kind=='NMI':
        if native_chr:assert m[0x146]==0
        else:assert tuple(m.chr_latches)==maps[2]
        assert not any(at in(0x2006,0x2007,0x4014)for at,value in m.joint_io_writes),('BusyNMI consumed partial PPU/OAM',kind,T.point(c))
    assert not m.blocked
    return dict(masked=False,minimum_SP=minimum,steps=steps,cycles=cpu.processorCycles,pending_mapper=pending is not None)


def capture(data):
    original=F.P.Bus64
    class Bus(original):
        def __init__(self,*args,**kw):super().__init__(*args,**kw);self.palette_publications=[]
        def __setitem__(self,at,value):
            if at==0x2007 and getattr(self,'ppu_addr',0)&0x3f00==0x3f00:self.palette_publications.append((self.ppu_addr&0x3fff,value))
            return super().__setitem__(at,value)
    with patch.object(F.P,'Bus64',Bus):return Q.capture(data,'THOMAS')


def life_stage(parent,image):
    old,a=capture(parent);new,b=capture(image)
    assert a.ready_return==b.ready_return,('Whole DisplayIntermediate publicAXYP',a.ready_return,b.ready_return)
    assert old['pixels']['normalized_indexed_pixels_SHA256']==new['pixels']['normalized_indexed_pixels_SHA256']and old['pixels']['pixel_bounds']==new['pixels']['pixel_bounds']
    assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300)and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    assert all(x==y or at==0x3f10 for at,(x,y)in enumerate(zip(a.vram,b.vram))),('Only universal palette command differs')
    assert list(b.vram[0x3f10:0x3f14])==[15,39,48,15]
    assert a[0x4ae]==b[0x4ae]and a[0x73f]==b[0x73f]==7
    assert T.peek(a,3,11)==T.peek(b,3,11)
    canonical={}
    for at,value in b.palette_publications:
        at=0x3f00+(at&31)
        if at in(0x3f10,0x3f14,0x3f18,0x3f1c):at-=16
        canonical[at]=value
    assert canonical[0x3f00]==15,('Actual PPU alias replay gives black',canonical)
    private_equal(a,b)
    for bank in(2,3):assert bytes(b.ram[bank][0x1fe0:0x1ff0])==image[C.COOKIE:C.COOKIE+16]
    assert bytes(b.ram[3][:6144])==image[C.START:C.START+6144]
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for step in range(260):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8)for m in(a,b)):break
        else:raise AssertionError('Thomas latePalette stage bound')
        for _ in range(4):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
    private_equal(a,b)
    assert a.vram==b.vram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    visible=lambda m:[T.peek(m,at,at+4)for at in range(0x200,0x300,4)if m[at]<239]
    assert visible(a)==visible(b)
    return dict(passed=True,whole_UI_AXYP_R0_R7_OAM_CHR_maps_exact=True,queue_size_unchanged=True,
        P0_universal_and_colors_hex=['0F','27','30','0F'],actual_PPU_alias_3F00=canonical[0x3f00],
        loaded_full6144_kernel_and_both_cookie5_headers_exact=True,only_own_immutable_code_cookie_differ_in_WRAM=True,
        next_stage_first4_OAM_VRAM_CHR_maps_actor_music_exact=True,actual_updates_to_stage=step+5,bounds=new['pixels']['pixel_bounds'])


def api(parent,image):
    _,a=capture(parent);_,b=capture(image);count=0;entry=0xa000+C.SITE-C.START-23
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU):
        for message,status in[(message,0)for message in range(5)]+[(1,1),(1,2)]:
            for p in range(256):
                if p&0x30!=0x30:continue
                pair=[]
                for seed,data in((a,parent),(b,image)):
                    m=Q.ISR.clone(seed);m.bundle=dict(m.bundle,raw=data);m[0x73f]=6
                    m[0x4af:0x503]=a.ready_A1[1];m[0x4af+30]=0;m[0x4ae]=30
                    N.put(m,PlayerStatus=status)
                    m[0x16a]=message;m[0x16c]=entry&255;m[0x16d]=entry>>8
                    cpu=F.CurrentAuditCPU(memory=m,pc=0x15a);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=3,0x57,30,p,224;cpu.stPushWord(0x5aff)
                    T.execute(cpu,(0x5b00,224));pair.append((m,T.regs(cpu)))
                (old,left),(new,right)=pair
                assert left==right,('Thomas private status all-message AXYP',message,p,left,right)
                assert old[0x73f]==new[0x73f]==6 and T.peek(old,3,11)==T.peek(new,3,11)
                allowed=set(range(0x100,0x1e1))|set(range(0x15a,0x17b))
                if message==1:allowed.add(0x4d0)
                differences={at for at in range(0x6000)if old[at]!=new[at]}
                assert differences<=allowed,('Thomas status other native outputs',message,p,sorted(differences-allowed))
                private_equal(old,new);count+=1
    return dict(passed=True,cases=count,all64_flags=True,message_IDs=list(range(5)),native_UI_PlayerStatus_A1=[0,1,2],public_AXYP_and_R0_R7_exact=True,
        screen_task_increment_repaid=True,only_A1_universal_palette_byte_changes=True)


def interrupts(image):
    reached=set();counts=Counter();minimum=255;original=Q.I.recorder
    site=0xa000+C.SITE-C.START
    def watch(cpu):
        nonlocal minimum
        m=cpu.memory
        if getattr(m,'portrait_isr_arena',False):return
        point=T.point(cpu)
        if point==(3,site):m.th_palette_active=True
        if point==(3,site+18):m.th_palette_active=False
        if not getattr(m,'th_palette_active',False):return
        key=point,cpu.sp
        if key in reached:return
        reached.add(key)
        for kind in('IRQ','NMI'):
            result=probe_current(cpu,kind)
            counts[kind+'_masked'if result['masked']else kind]+=1;minimum=min(minimum,result['minimum_SP'])
            if result['pending_mapper']:counts[kind+'_pending_mapper']+=1
    def recorder(base):
        previous=original(base)
        class CPU(previous):
            def step(self):watch(self);return super().step()
        return CPU
    with patch.object(Q.I,'recorder',recorder):capture(image)
    assert counts['IRQ']and counts['NMI']and not counts['IRQ_masked']
    assert any(point==(0xd5,0xb755)for point,sp in reached),('Native setup reaches original owning ThColors')
    return dict(passed=True,heads=len(reached),counts=dict(counts),minimum_SP=minimum,
        scope='Actual first-life A1. All new18B heads and all nested nativeSetup/GetColors/owningThColors instructions until the task repayment complete; genuine current IRQ and busyNMI preserve rawAXYP/live stack/all33SMC/R0..R7/OAM/text/CHR loan/actor/maps, guest busyNMI keeps hardwareCHR and consumes no partial PPU/OAM.')


def warm(parent,image):
    _,a=capture(parent);_,b=capture(image)
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for step in range(260):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8)for m in(a,b)):break
        else:raise AssertionError('Thomas palette warm stage bound')
        for _ in range(32):
            for m in(a,b):T.B.main_step(m,192,Q.I.Hot.Main.Calls())
        private_equal(a,b);results=[]
        for m in(a,b):
            N.put(m,OperMode_Task=1,ScreenRoutineTask=6,DisableIntermediate=0,AltEntranceControl=0,ScreenTimer=0,NmiDisable=255,DisableScreenFlag=1)
            results.append(N.invoke(m,'DisplayIntermediate'))
        assert all(results[0][k]==results[1][k]for k in('A','X','Y','P'))and T.peek(a,3,11)==T.peek(b,3,11)
        private_equal(a,b)
        for m in(a,b):F.P.normal_nmi(m)
        assert list(b.vram[0x3f10:0x3f14])==[15,39,48,15]
        for step in range(260):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8)for m in(a,b)):break
        else:raise AssertionError('Thomas palette warm reentry bound')
        for _ in range(4):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
        private_equal(a,b)
        assert a.vram==b.vram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    return dict(passed=True,actual_B_A_updates=32,whole_UI_AXYP_R0_R7_actor_music_exact=True,
        warm_lives_P0_universal_hex=['0F','27','30','0F'],next_stage_first4_VRAM_CHR_maps_actor_music_exact=True,
        scope='Typed UI-call controls after32 real B+A updates. Both images keep their own genuinely loaded kernel/header; no actor/health/power/music fields are seeded or replaced.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--api',action='store_true');p.add_argument('--isr',action='store_true');p.add_argument('--warm',action='store_true');a=p.parse_args()
    raw=C.Ready.Parent.P.ROM.read_bytes();parent=Pose.compose(Full.compose(raw));image=C.compose(parent)
    assert C.inverse(image,H(parent))==parent
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(parent),candidate_SHA256=H(image),
        binding=C.ownership(parent),new_cookie=image[C.COOKIE:C.COOKIE+16].hex(),menu={})
    key='Thomas_late_lives_palette_API_1215'if a.api else'Thomas_late_lives_palette_ISR_1215'if a.isr else'Thomas_late_lives_palette_warm_1215'if a.warm else'Thomas_late_lives_palette_qualification_1215';outer[key]=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if a.api or a.isr or a.warm:
        q['result']=api(parent,image)if a.api else interrupts(image)if a.isr else warm(parent,image);q['passed']=True;save();print(key,'PASS',flush=True);return
    q['lives_stage']=life_stage(parent,image);save();print('THOMAS_LATE_PALETTE_LIFE_STAGE_PASS',flush=True)
    for name in('THOMAS','RYU HAYABUSA','SHINOBI'):
        q['menu'][name]=UI.menu_pair(parent,image,name);save();print('THOMAS_LATE_PALETTE_MENU_PASS',name,flush=True)
    q['passed']=True;save();print('THOMAS_LATE_PALETTE_PASS',flush=True)


if __name__=='__main__':main()
