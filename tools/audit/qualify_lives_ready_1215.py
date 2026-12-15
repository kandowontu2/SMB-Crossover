"""Actual first-lives publication and pending/ready controls, no emulator."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_lives_ready_1215 as C
import audit_lives_portraits_1214 as I
import qualify_empty_actor_music_m0_1214 as F
import qualify_lives_portrait_isr_1214 as ISR

T,N=I.T,I.T.N
H=lambda b:sha256(b).hexdigest()


def capture(raw,name):
    machines=[];Original=I.recorder
    class Bus(F.P.Bus64):
        def __init__(self,*args,**kw):super().__init__(*args,**kw);machines.append(self)
    def recorder(base):
        Parent=Original(base)
        class CPU(Parent):
            def step(self):
                m=self.memory;active=getattr(m,'lives_active',None)
                if T.point(self)==(0x83,0xb43d):m.ready_A1=(T.regs(self),T.peek(m,0x4af,0x503))
                if active and(self.pc,self.sp)==(active['return_PC'],active['return_SP']):
                    m.ready_return=T.regs(self);m.ready_pre_NMI=ISR.clone(m)
                return super().step()
        return CPU
    with patch.object(I,'recorder',recorder),patch.object(I.Hot,'Bus64',Bus):row=I.observe(raw,name)
    m,=machines
    return row,m


def one(parent,image,name):
    old,a=capture(parent,name);new,b=capture(image,name)
    assert a.ready_A1==b.ready_A1,('Exact post-A1 caller/packet',name)
    assert a.ready_return==b.ready_return,('Public DisplayIntermediate AXYP/SP/PC',name,a.ready_return,b.ready_return)
    assert(a[0x73f],b[0x73f],a[0x775],b[0x775],a[0x79d],b[0x79d])==(7,7,0,1,7,0),('Two-phase life tuple',name)
    assert b[0x4af]==0 and b[0x146]==0,('First actual normalNI consumed queue andCHR',name)
    assert old['pixels']['normalized_indexed_pixels_SHA256']==new['pixels']['normalized_indexed_pixels_SHA256']
    assert T.peek(a,0x200,0x2f6)==T.peek(b,0x200,0x2f6)and T.peek(a,0x2f7,0x300)==T.peek(b,0x2f7,0x300)
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
    assert a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    allowed={0x3f12}if name=='DONKEY KONG'else set()
    assert all(x==y or at in allowed for at,(x,y)in enumerate(zip(a.vram,b.vram))),('Whole VRAM/palette except scopedDKshade',name,[(hex(at),x,y)for at,(x,y)in enumerate(zip(a.vram,b.vram))if x!=y][:20])
    if name=='DONKEY KONG':assert list(b.vram[0x3f11:0x3f14])==[48,54,6]
    else:assert old['pixels']['sprite_palette']==new['pixels']['sprite_palette']
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU):
        early=b.ready_pre_NMI;before=(T.peek(early,0x200,0x300),T.peek(early,0x4af,0x503),early[0x775],early[0x79d],early[0x73f],early[0x146],tuple(map(bytes,early.ram[1:8])))
        result=N.invoke(early,'ResetSpritesAndScreenTimer',a=0,x=0,y=1,p=0x30)
        after=(T.peek(early,0x200,0x300),T.peek(early,0x4af,0x503),early[0x775],early[0x79d],early[0x73f],early[0x146],tuple(map(bytes,early.ram[1:8])))
        assert before==after,('Catch-up Main cannot release beforeflush',name)
        oam=T.peek(b,0x200,0x300);metadata=T.peek(b,0x147,0x153)+T.peek(b,0x73e0,0x73ef)
        result=N.invoke(b,'ResetSpritesAndScreenTimer',a=0,x=0,y=1,p=0x30)
        assert(b[0x775],b[0x79d],b[0x73f])==(0,7,7),('Ready release sets visible hold without advancingtask',name)
        assert T.peek(b,0x200,0x300)==oam and T.peek(b,0x147,0x153)+T.peek(b,0x73e0,0x73ef)==metadata
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for updates in range(260):
            for m in(a,b):T.B.main_step(m,0,I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176)for m in(a,b)):break
        else:raise AssertionError(('Ready actual lives-to-stage bound',name))
        for _ in range(4):
            for m in(a,b):T.B.main_step(m,0,I.Hot.Main.Calls())
        assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('Stage actor/music data exact',name)
        assert a.vram==b.vram and a.chr_latches==b.chr_latches and a.rawtags==b.rawtags,('Stage palette/VRAM/CHR/maps exact',name)
        visible=lambda m:[T.peek(m,at,at+4)for at in range(0x200,0x300,4)if m[at]<239]
        assert visible(a)==visible(b),('First4 ordinary stage OAM exact',name)
    return dict(passed=True,name=name,published_pixels=new['pixels']['normalized_indexed_pixels_SHA256'],bounds=new['pixels']['pixel_bounds'],
        old_tuple=[0,7,7],pending_tuple=[1,0,7],released_tuple=[0,7,7],exact_A1_and_public_return=True,
        catchup_before_flush_retains_pending=True,first_real_normal_NMI_flush_complete=True,release_retains_OAM_CHR_loan=True,
        actor_music_WRAM1_7_exact_after_first_NMI=True,scoped_DK_shade36=name=='DONKEY KONG',actual_stage_updates=updates+5,first4_stage_OAM_VRAM_palette_CHR_actor_music_exact=True)


def isr(image,name):
    reached=set();counts=Counter();minimum=255;phases=set();symbols=C.program()['symbols']
    def probe(c,kind):
        m=ISR.clone(c.memory);m.portrait_isr_arena=True
        cpu=N.NesMPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
        before=T.regs(cpu);frame=T.peek(m,0x101+cpu.sp,0x200);smc=T.peek(m,0x15a,0x17b)
        native_chr=kind=='NMI'and m[0x6002]==0
        def storage():
            value=ISR.loan(m)
            return(value[0],value[1][1:],*value[2:])if native_chr else value
        saved=storage();maps=tuple(m.rawtags),m.upper,tuple(m.chr_latches);reload=m[0x146]
        if kind=='IRQ'and cpu.p&4:return dict(masked=True,minimum_SP=cpu.sp)
        if kind=='IRQ':cpu.irq()
        else:cpu.nmi()
        minimum=cpu.sp
        for steps in range(200000):
            if(cpu.pc,cpu.sp)==(before[5],before[4]):break
            minimum=min(minimum,cpu.sp);assert m[cpu.pc],('Ready ISR BRK',kind,T.point(cpu));cpu.step()
        else:raise AssertionError(('Ready ISR bound',kind,T.point(cpu)))
        assert T.regs(cpu)==before and T.peek(m,0x101+cpu.sp,0x200)==frame and T.peek(m,0x15a,0x17b)==smc,('Ready raw/live/33SMC',kind,T.point(c))
        assert storage()==saved,('Ready loan/ZP/OAM/queue/actor preservation',kind,T.point(c))
        assert tuple(m.rawtags)==maps[0]and m.upper==maps[1],('Ready actual mapper restore',kind,T.point(c))
        if kind=='NMI':
            if native_chr:assert m[0x146]==0,('Existing raw0 busy BankSwitchCHR clearsReload',reload,m[0x146])
            else:assert tuple(m.chr_latches)==maps[2],('Guest busyNMI retains hardwareCHR',T.point(c))
            assert not any(at in(0x2006,0x2007,0x4014)for at,v in m.joint_io_writes),('Ready busyNMI cannot consume partial queue/OAM',T.point(c))
        assert not m.blocked
        return dict(masked=False,minimum_SP=minimum,steps=steps,cycles=cpu.processorCycles)
    def watch(cpu):
        nonlocal minimum
        m=cpu.memory
        if getattr(m,'portrait_isr_arena',False):return
        tag,pc=T.point(cpu)
        owned=(tag==0xef and(C.CORE<=pc<C.CORE_END or C.TAIL<=pc<C.TAIL_END))or(tag==0xc2 and C.Names.WORKER<=pc<C.EXTRA_END)or(tag==0x83 and(0xb325<=pc<0xb345 or 0xb43d<=pc<0xb446))
        if not owned or N.get(m,'NmiDisable')!=255 or N.get(m,'OperMode')!=1 or m[0x73f]not in(6,7):return
        assert N.get(m,'FamilyMainCommit')==1,('Actual lives commit guard',tag,pc)
        key=tag,pc,m[0x73f]
        if key in reached:return
        reached.add(key);phases.add(m[0x73f])
        for kind in('IRQ','NMI'):
            result=probe(cpu,kind)
            counts[kind+'_masked'if result['masked']else kind]+=1
            minimum=min(minimum,result['minimum_SP'])
    original=I.recorder
    def recorder(base):
        parent=original(base)
        class CPU(parent):
            def step(self):watch(self);return super().step()
        return CPU
    with patch.object(I,'recorder',recorder):row,m=capture(image,name)
    with T.context(),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        class CPU(F.CurrentAuditCPU):
            def step(self):watch(self);return super().step()
        with patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
            for updates in range(260):
                T.B.main_step(m,0,I.Hot.Main.Calls())
                if tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8):break
            else:raise AssertionError(('Ready ISR actual stage bound',name))
    assert {6,7}<=phases and counts['IRQ']and counts['NMI']and not counts['IRQ_masked'],('Actual ready phases/interrupt cuts',name,phases,counts)
    return dict(passed=True,name=name,reached_heads=len(reached),counts=dict(counts),minimum_SP=minimum,
        actual_screen_tasks=sorted(phases),natural_updates_to_stage=updates+1,
        scope='Actual menu/Start, mode1/task6 publication, first normalNMI, pending release and natural task7 expiry. Each reached new head gets real current IRQ and busyNMI with rawAXYP/live stack/all33SMC/ZP03..0A/OAM/full queue/CHR loan/actor/maps preservation. Existing raw0 busyNMI may run BankSwitchCHR and clearReload, as the unchanged vector specifies; guest busyNMI retains hardwareCHR. All must retain partial PPU/OAM and actual music may progress.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--isr',action='store_true');p.add_argument('names',nargs='*');args=p.parse_args()
    raw=C.Parent.P.ROM.read_bytes();parent=C.Names.compose(C.Parent.compose(raw,grant=True));image=C.compose(parent)
    path=args.output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(C.__file__).read_bytes()),
        parent_SHA256=H(parent),candidate_SHA256=H(image),rows={})
    key='Lives_ready_ISR_1215'if args.isr else'Lives_ready_publication_1215'
    previous=outer.get(key,{})
    if all(previous.get(k)==q[k]for k in('source_SHA256','component_source_SHA256','parent_SHA256','candidate_SHA256')):q['rows']=previous.get('rows',{})
    outer[key]=q
    for name in args.names or('MARIO','DONKEY KONG','GETSU FUMA'):
        q['rows'][name]=isr(image,name)if args.isr else one(parent,image,name);path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print(key,name,flush=True)
    q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
