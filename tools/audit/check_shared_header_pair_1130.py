"""Actual current shared cold/retire/header and ISR tests; stdout only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import inspect_shared_header_pair_1130 as Build
import check_hogan_current_bounded_v1 as N
from check_ff_stdout_controller_source_1110 import W


def fields(m,owner):
    m.raw_page(2,2)
    N.put(m,SelectedCharacter=owner,OperMode=1,OperMode_Task=3,GameEngineSubroutine=8,
        NmiDisable=255,FamilyMainCommit=1,DisableScreenFlag=1,CurrentBankC=2,
        TimerControl=0,GamePauseStatus=0,FrameCounter=1,Player_X_Position=48,
        Player_PageLoc=0,Player_Y_Position=176,Player_Y_HighPos=1,NumberofLives=2,
        Mirror_PPUMASK=0,Mirror_PPUCTRL=160,ReloadCHRBank=0)
    m[0x0775]=1;m.ppuctrl=160;m[0x2001]=0


def clear(m):
    for name in('writes','ram_writes','ppu_log','blocked'):getattr(m,name).clear()


def seed(raw,bundle,owner):
    m=N.Bus(dict(bundle,raw=raw))
    for bank in(1,2,3):m.ram[bank][:]=bytes([157])*8192
    for bank in(2,3):m.ram[bank][0x1FE0:0x1FF0]=bytes(16)
    fields(m,owner);N.put(m,CurrentBank=215);m.raw_page(1,215)
    clear(m);return m


def clone(cpu,raw=None):
    m=N.fork(cpu.memory)
    if raw is not None:
        m.bundle=dict(m.bundle,raw=raw)
        for win,tag in enumerate(tuple(m.rawtags)):
            if tag&128:m.raw_page(win,tag)
    clear(m)
    c=N.NesMPU(memory=m,pc=cpu.pc)
    c.a,c.x,c.y,c.p,c.sp=cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp
    c.processorCycles=cpu.processorCycles
    return c


def state(m):
    return (bytes(m[:0x100]),bytes(m[0x15A:0x17B]),bytes(m[0x200:0x800]),
        bytes(m[0x5C00:0x8000]),tuple(map(bytes,m.ram)),tuple(m.rawtags),
        tuple(m.chr_latches),bytes(m.vram),m.ppuctrl)


def invoke(m,target,*,cuts=None,edges=None,bound=6000000):
    clear(m);m[0x16A]=83;m[0x16C:0x16E]=target.to_bytes(2,'little')
    c=N.NesMPU(memory=m,pc=0x15A)
    c.a,c.x,c.y,c.p,c.sp=193,71,109,0x31,224;c.stPushWord(0x5AFF)
    minimum=c.sp
    for steps in range(bound):
        if(c.pc,c.sp)==(0x5B00,224):break
        tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
        pc=c.pc;op=m[pc]
        if edges is not None and tag==193:
            if op in(0x20,0x4C):dest=m[pc+1]+256*m[pc+2]
            elif op in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):dest=(pc+2+(m[pc+1]if m[pc+1]<128 else m[pc+1]-256))&65535
            else:dest=-1
            if 0xAF0B<=dest<0xAF4F and not 0xAF0B<=pc<0xAF4F:edges[tag,pc,dest,op]+=1
        watched=(tag==193 and(0xAF0B<=pc<0xAF4F or 0xAEE2<=pc<0xAF0B))or(tag==254 and 0x80C2<=pc<0x80C9)
        if cuts is not None and watched:
            key=tag,pc,c.sp,c.p&5
            if key not in cuts:
                # Bound the aggregate in-memory snapshot count.
                assert len(cuts)<220,len(cuts)
                cuts[key]=clone(c)
        assert op,('Actual public cold/header BRK',hex(pc),m.rawtags)
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Actual shared call bound',hex(c.pc),m.rawtags))
    return dict(regs=(c.a,c.x,c.y,c.p,c.sp),cycles=c.processorCycles,minimum_SP=minimum,
        instructions=steps,ppu_reads=m.ppu_reads,
        live_stack=bytes(m[0x101+c.sp:0x200]),
        mapper_writes=[(a,v)for a,v in m.writes if a in(0x5115,0x5116,0x7DA1,0x145)])


def lifecycle(parent,image,full=False):
    bundle=W.Symbols.bundle();seeds={};rows=[];edges=[Counter(),Counter()];cuts={}
    def paired(name,models,target,capture=False):
        outs=[invoke(m,target,cuts=cuts if capture and i else None,edges=edges[i])for i,m in enumerate(models)]
        assert outs[0]['regs']==outs[1]['regs'],(name,outs)
        assert outs[0]['live_stack']==outs[1]['live_stack'],name
        assert outs[0]['mapper_writes']==outs[1]['mapper_writes'],(name,'mapper writes')
        assert state(models[0])==state(models[1]),(name,'full native/WRAM/PPU state')
        assert models[0].ppu_log==models[1].ppu_log,(name,'PPU log')
        rows.append(dict(name=name,cycles=[o['cycles']for o in outs],saved=outs[0]['cycles']-outs[1]['cycles'],
            minimum_SP=[o['minimum_SP']for o in outs],ppu_reads=outs[0]['ppu_reads']))
        for m in models:clear(m)
        return outs
    owners=tuple(range(37,44))
    for owner in owners:
        pair=[seed(raw,bundle,owner)for raw in(parent,image)]
        out=paired(f'cold_{owner}',pair,0xAE00)
        assert out[0]['regs'][3]&1,(owner,out)
        assert all(m.ram[2][0x1FE0:0x1FF0]==m.ram[3][0x1FE0:0x1FF0]and m.ram[2][0x1FE0]==167 for m in pair)
        seeds[owner]=pair
        paired(f'warm_{owner}',[N.fork(m)for m in pair],0xAE00,capture=owner==38)
        print('HEADER_LIFECYCLE '+json.dumps(dict(owner=owner,cold_saved=rows[-2]['saved'],warm_saved=rows[-1]['saved'])),flush=True)
    transitions=[(a,b)for a in owners for b in owners]if full else[(a,owners[(i+1)%len(owners)])for i,a in enumerate(owners)]
    for old,new in transitions:
        pair=[N.fork(m)for m in seeds[old]]
        for m in pair:fields(m,new)
        out=paired(f'transition_{old}_{new}',pair,0xAE00)
        assert out[0]['regs'][3]&1
    for owner in owners:
        pair=[N.fork(m)for m in seeds[owner]]
        for m in pair:N.put(m,SelectedCharacter=0)
        out=paired(f'foreign_selected_retire_{owner}',pair,0xAE0A,capture=owner==38)
        assert out[0]['regs'][3]&1
        assert all(m.ram[2][0x1FE0]==m.ram[3][0x1FE0]==0 for m in pair)
        for bank in(2,3):
            for at in range(16):
                pair=[N.fork(m)for m in seeds[owner]]
                for m in pair:m.ram[bank][0x1FE0+at]^=1
                outs=paired(f'public_header_reject_{owner}_{bank}_{at}',pair,0xAEE2,
                    capture=owner==38 and at==15)
                assert not outs[0]['regs'][3]&1
    return dict(passed=True,owners=list(owners),cold_pairs=7,warm_pairs=7,
        ordered_transitions=len(transitions),foreign_selected_retire_pairs=7,
        actual_public_rejections=7*32,actual_public_call_rows=rows,
        actual_ingress_edges=[list((tag,pc,dest,op,count))for group in edges for(tag,pc,dest,op),count in sorted(group.items())],
        full_native_ZP_SMC_WRAM_live_stack_maps_CHR_PPU_exact=True),cuts


def interrupts(parent,cuts):
    counts=Counter();reconciled=Counter();minimum=255
    def view(c):
        m=c.memory
        return ((c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),
            bytes(m[0x15A:0x17B]),bytes(m[3:16]),tuple(m.rawtags),tuple(map(bytes,m.ram)))
    def finish(c,stop):
        nonlocal minimum
        for _ in range(100000):
            if(c.pc,c.sp)==stop:return
            minimum=min(minimum,c.sp)
            assert c.memory[c.pc],('Actual header ISR BRK',hex(c.pc),c.memory.rawtags)
            c.step()
        raise AssertionError(('Actual header ISR bound',hex(c.pc),c.sp))
    for original in cuts.values():
        for kind in('busy_NMI',)+(('IRQ',)if not original.p&4 else()):
            c=clone(original);ref=clone(original,parent)
            for z in(c,ref):N.put(z.memory,NmiDisable=255);clear(z.memory)
            before=view(c);stop=c.pc,c.sp
            expected=list(before);mapping=list(before[4])
            opcode=bytes(c.memory[c.pc:c.pc+3])
            if opcode in(bytes.fromhex('8e1651'),bytes.fromhex('8d1651')):
                mapping[2]=c.memory[0x7DA1];expected[4]=tuple(mapping)
            if kind=='busy_NMI':c.nmi();ref.nmi()
            else:c.irq();ref.irq()
            finish(c,stop);finish(ref,stop)
            assert view(c)==view(ref),('Original paired ISR',kind,hex(original.pc))
            if view(c)[4]!=before[4]:reconciled[kind,original.pc]+=1
            else:expected[4]=before[4]
            assert view(c)==tuple(expected),('ISR foreground restore',kind,hex(original.pc),
                [i for i,(a,b)in enumerate(zip(view(c),expected))if a!=b])
            assert c.memory.writes==ref.memory.writes and c.memory.ram_writes==ref.memory.ram_writes and c.memory.ppu_log==ref.memory.ppu_log
            # Continue the actual entered public call, with and without ISR.
            a=clone(original);b=c
            for z in(a,b):finish(z,(0x5B00,224))
            assert view(a)==view(b),('Foreground endpoint after ISR',kind,hex(original.pc))
            counts[kind]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(counts),minimum_SP=minimum,
        pending_C_store_reconciliations=[dict(kind=k,PC=pc,count=n)for(k,pc),n in sorted(reconciled.items())],
        real_unchanged_native_IRQ_and_busy_NMI=True,full_foreground_endpoints_exact=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--full',action='store_true');ap.add_argument('--interrupts',action='store_true');args=ap.parse_args()
    raw=Build.BASE.read_bytes();image,composition=Build.proposal(raw)
    proof,cuts=lifecycle(raw,image,args.full)
    print('HEADER_LIFECYCLE_PASS '+json.dumps({k:v for k,v in proof.items()if k not in('actual_public_call_rows','actual_ingress_edges')})+' cuts='+str(len(cuts)),flush=True)
    if args.interrupts:proof['interrupts']=interrupts(raw,cuts)
    proof.update(base_SHA256=sha256(raw).hexdigest(),proposal_memory_SHA256=sha256(image).hexdigest(),
        source_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),outputs_written=0,Mesen=False)
    print('SHARED_HEADER_QUALIFICATION '+json.dumps(proof,separators=(',',':')),flush=True)
