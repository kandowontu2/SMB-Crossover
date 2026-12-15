"""Actual menu caller, authored frame, continuation and ISR walking proof."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_menu_walk_preview_1214 as C
import qualify_lives_portrait_isr_1214 as ISR

I,F,T,N=C.Funding.I,C.Funding.F,C.Funding.T,C.Funding.N
H=lambda b:sha256(b).hexdigest()


def probe(c,kind):
    """Exact ISR loan, with the original FRC's two mapper-store prefixes.

    At0166/0175 CurrentBank already holds the next A mapping. Busy NMI may
    publish it early. The very next foreground instruction is RAM-resident
    STA5115, so prove convergence after that store before any ROM fetch.
    No other map mismatch or relaxed register/stack/SMC loan is accepted.
    """
    assert N.get(c.memory,'NmiDisable')==255
    m=ISR.clone(c.memory);m.walk_interrupt_arena=True
    cpu=N.NesMPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
    before=T.regs(cpu);frame=T.peek(m,0x101+cpu.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    storage=ISR.loan(m);maps=tuple(m.rawtags),m.upper,m.low_bank,tuple(m.chr_latches)
    assert kind=='NMI'or not cpu.p&4,('Actual menu IRQ masked',T.point(c))
    if kind=='IRQ':cpu.irq()
    else:cpu.nmi()
    minimum=cpu.sp
    for steps in range(200000):
        if(cpu.pc,cpu.sp)==(before[5],before[4]):break
        minimum=min(minimum,cpu.sp);assert m[cpu.pc]
        cpu.step()
    else:raise AssertionError(('Menu original ISR bound',kind,T.point(cpu)))
    assert T.regs(cpu)==before,(kind,'Menu raw AXYP/SP/PC')
    assert T.peek(m,0x101+cpu.sp,0x200)==frame and T.peek(m,0x15a,0x17b)==smc
    assert ISR.loan(m)==storage and not m.blocked,(kind,'Menu native/OAM/queue/actor loan')
    assert m.upper==maps[1]and m.low_bank==maps[2]
    prefix=None
    if tuple(m.rawtags)!=maps[0]:
        assert kind=='NMI'and T.point(c)in((-1,0x166),(-1,0x175)),('Unexpected ISR mapper mismatch',kind,T.point(c))
        assert T.peek(m,c.pc,c.pc+3)==bytes.fromhex('8d1551')
        assert c.a==c.memory[0x145] and all(m.rawtags[i]==maps[0][i]for i in(0,2,3))
        reference=ISR.clone(c.memory);reference.walk_interrupt_arena=True
        regular=N.NesMPU(memory=reference,pc=c.pc);regular.a,regular.x,regular.y,regular.p,regular.sp=c.a,c.x,c.y,c.p,c.sp
        regular.step();cpu.step()
        assert T.regs(regular)==T.regs(cpu)and reference.rawtags==m.rawtags
        assert ISR.loan(reference)==ISR.loan(m)and T.peek(reference,0x15a,0x17b)==T.peek(m,0x15a,0x17b)
        prefix=dict(PC=c.pc,instruction='STA$5115',foreground_instructions_to_exact_map=1,no_ROM_fetch_before_convergence=True)
    if kind=='NMI':
        assert tuple(m.chr_latches)==maps[3]
        assert not any(a in(0x2006,0x2007,0x4014)for a,v in m.joint_io_writes)
    return dict(masked=False,minimum_SP=minimum,steps=steps,cycles=cpu.processorCycles,original_FRC_prefix=prefix)


def one(raw,name,interrupts=False):
    image=C.compose(raw);inventory=json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())['all_roster_palette_preview_pair_v2_1214']
    row=inventory['rows'][name];reached=set();minimum=255;counts={'IRQ':0,'NMI':0};prefixes=[]
    Base=F.CurrentAuditCPU
    class CPU(Base):
        def step(self):
            nonlocal minimum
            m=self.memory
            if not getattr(m,'walk_interrupt_arena',False):
                if T.point(self)==(0xc2,C.HOOK):
                    m.walk_stop=((m[0x101+self.sp]|m[0x102+self.sp]<<8)+1,(self.sp+2)&255)
                active=getattr(m,'walk_stop',None)
                if active and(self.pc,self.sp)==active:m.walk_stop=None;active=None
                if interrupts and active and m.bundle['raw']==image:
                    key=T.point(self)
                    if key not in reached:
                        reached.add(key)
                        for kind in('IRQ','NMI'):
                            try:result=probe(self,kind)
                            except AssertionError as error:raise AssertionError((name,kind,key,'Reached menu ISR cut',str(error),tuple(m.rawtags),T.regs(self)))from error
                            assert not result['masked'],('Actual menu IRQ enabled',name,key)
                            counts[kind]+=1;minimum=min(minimum,result['minimum_SP'])
                            if result.get('original_FRC_prefix'):prefixes.append(result['original_FRC_prefix'])
            return super().step()
    # ISR's arena marker must suppress recursive cut observation in this CPU.
    original_clone=ISR.clone
    def clone(m):
        result=original_clone(m);result.walk_interrupt_arena=True;return result
    original_loan=ISR.loan
    def loan(m):return original_loan(m)+(T.peek(m,3,13),T.peek(m,0x6de,0x6df))
    with T.context(),patch.object(T.W,'ControllerBus',F.P.Bus64),patch.object(N,'Bus',F.P.Bus64),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
         patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi),patch.object(ISR,'clone',clone),patch.object(ISR,'loan',loan):
        a=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),row['slot'])
        for _ in range(row['select_cycle']):T.Q.P.O.UI.key(a,32)
        assert T.Q.P.O.UI.menu_name(a)[0]==name
        F.P.normal_nmi(a);b=N.fork(a);b.bundle=dict(b.bundle,raw=image)
        frames=[];active_cycles=[];guard_cycles=[]
        for phase in range(32):
            for m in(a,b):N.put(m,FrameCounter=phase);T.W.clear_logs(m)
            old=T.Q.P.O.UI.key(a,0);new=T.Q.P.O.UI.key(b,0)
            assert [old[k]for k in('A','X','Y','P')]==[new[k]for k in('A','X','Y','P')],('Public menu AXYP',name,phase,old,new)
            x,y=T.peek(a,0,0x8000),T.peek(b,0,0x8000)
            delta={i for i,(u,v)in enumerate(zip(x,y))if u!=v}
            allowed=set(range(0x100,0x1e1))|set(range(0x15a,0x17b))|set(range(0x200,0x300))
            assert delta<=allowed,('Persistent native prefs/scratch',name,phase,sorted(delta-allowed))
            assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
            assert a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.low_bank==b.low_bank
            if name not in('MARIO','MEGA MAN'):assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300)
            F.P.normal_nmi(a);F.P.normal_nmi(b)
            assert a.vram==b.vram and a.chr_latches==b.chr_latches
            audio=lambda m:[(at,v)for at,v in m.joint_io_writes if 0x4000<=at<=0x4017 and at!=0x4014 or 0x5000<=at<=0x5015]
            assert audio(a)==audio(b),('Ordered music/APU writes',name,phase,audio(a),audio(b))
            pixels=I.pixel_summary(b)
            if phase%8==0:frames.append(dict(phase=phase,pixels=pixels['normalized_indexed_pixels_SHA256'],parts=pixels['visible_parts'],CHR_pages=pixels['physical_CHR_pages']))
            cycles=new.get('CPU',new.get('cycles'));(active_cycles if phase%8==0 else guard_cycles).append(cycles)
        if name in('MARIO','MEGA MAN'):assert len({r['pixels']for r in frames})==3,('Real private worker authored walk',name,frames)
        for m in(a,b):
            begin=T.Q.P.O.UI.key(m,16)
            N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=begin['A'],x=begin['X'],y=begin['Y'],p=begin['P'])
            N.invoke(m,'PauseRoutine',a=0)
        for step in range(300):
            for m in(a,b):T.B.main_step(m,0,I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176)for m in(a,b)):break
        else:raise AssertionError(('Walk actual menu-to-stage bound',name))
        for _ in range(4):
            for m in(a,b):T.B.main_step(m,0,I.Hot.Main.Calls())
        assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
        assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300)and a.vram==b.vram
        assert a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
        return dict(passed=True,name=name,phases=32,frames=frames,active_public_call_cycles=active_cycles,guard_public_call_cycles=guard_cycles,
            original_menu_public_AXYP_live_stack_prefs_scratch_exact=True,all_actor_music_WRAM1_7_and_ordered_APU_exact=True,
            original_confirm_lives_and_actual_stage_OAM_VRAM_maps_exact=True,stage_updates=step+5,
            ISR=dict(enabled=interrupts,reached_heads=len(reached),counts=counts,minimum_SP=minimum,original_FRC_prefixes=prefixes),
            publication='Normal initialized GameLoop setsNmiDisableFF before its menu call. Every cut uses that actual busy NMI and original IRQ; no normal-NMI body substitution or partial OAM DMA is permitted.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--interrupts',action='store_true');p.add_argument('names',nargs='*');a=p.parse_args()
    raw=I.ROM.read_bytes();image=C.compose(raw);path=a.output/'receipt.json';aggregate=json.loads(path.read_bytes())
    key='Menu_walk_preview_ISR_1214'if a.interrupts else'Menu_walk_preview_source_1214';q=aggregate.setdefault(key,dict(rows={}))
    q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(C.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    for name in a.names or('MARIO','MEGA MAN','LUIGI'):
        q['rows'][name]=one(raw,name,a.interrupts);path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
        print('MENU_WALK_QUALIFIED',name,q['rows'][name]['ISR'],flush=True)
