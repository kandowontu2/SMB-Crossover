"""Strict C2 service decoder qualification; candidates/fixtures stay in memory."""
import argparse
import ast
from collections import Counter
import inspect
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

import compose_shared_cf_service_index_1130 as C
import profile_current_cpu_pages_1130 as P
import check_shared_c1_frame_unroll_1130 as Prior
import check_mike_draw_return_1130 as Strict
import compose_shared_callback_current_1130 as Frozen

N,W,B,Shared=P.N,P.W,P.B,P.E.Shared
ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
NAMES=('BURNS','SMITH','IRON','BEANS','MARIO','BASS','MINI MARIO','HULK HOGAN',
       'SONIC','SHINOBI','PRINCE PERSIA','DONKEY KONG JR','BUB','EXCITEBIKE','FF FIGHTER')
LABELS=C.program()[1]
TAG=2
EXECUTED_SOURCE=Path(__file__).read_text(encoding='utf-8')
EXECUTED_SHA256=C.H(EXECUTED_SOURCE.encode())


def point(c):
    return(c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1,c.pc)


def finish(c,stop,bound=2500000):
    for _ in range(bound):
        if(c.pc,c.sp)==stop:return
        assert c.memory[c.pc],('CF continuation BRK',point(c),c.sp)
        c.step()
    raise AssertionError(('CF continuation bound',point(c),c.sp,stop))


def normalized_ram(a,b,parent,image):
    """Only immutable, exact owning code/cookie bytes may differ in RAM2."""
    result=[]
    for bank,(old,new)in enumerate(zip(a.ram,b.ram,strict=True)):
        comparable=bytearray(new)
        for at,(x,y)in enumerate(zip(old,new,strict=True)):
            if x==y:continue
            assert bank==2,('CF changed foreign RAM',bank,hex(at),x,y)
            if C.START&8191<=at<C.END&8191:
                assert(x,y)==(parent[C.C2+at],image[C.C2+at]),('CF altered owned code',hex(at),x,y)
            elif 0x1fe4<=at<0x1ff0:
                ix=at-0x1fe0
                fault=x^parent[C.COOKIE_FILES[0]+ix]
                assert fault in(0,1)and y==image[C.COOKIE_FILES[0]+ix]^fault,('CF altered cookie',hex(at),x,y)
            elif at in(0x2ec,0x2ed):
                assert bytes(old[0x2ec:0x2ef])==bytes.fromhex('40df03')
                assert bytes(new[0x2ec:0x2ef])==(LABELS['Maturity']+8192).to_bytes(2,'little')+b'\x03'
            else:raise AssertionError(('CF RAM2 state difference',hex(at),x,y))
            comparable[at]=x
        result.append(bytes(comparable))
    return tuple(result)


def equal(a,b,parent,image,label):
    sa,sb=Shared.state(a),list(Shared.state(b))
    sb[4]=normalized_ram(a,b,parent,image)
    assert sa==tuple(sb),(label,'full native/SMC/WRAM/maps/CHR/PPU state',
        [(hex(i),a[i],b[i])for i in range(0x800)if not 0x100<=i<0x200 and a[i]!=b[i]][:20],
        [(hex(i),a[i],b[i])for i in range(0x15a,0x17b)if a[i]!=b[i]])
    assert a.ppu_log==b.ppu_log,(label,'ordered PPU')
    ports=lambda m:[(at,v)for at,v in m.writes if 0x4000<=at<=0x4017 or at in(0x5115,0x5116)]
    assert ports(a)==ports(b),(label,'ordered APU/controller/mapper')


def cpu_pair(a,b,parent,image,label):
    assert(a.a,a.x,a.y,a.p,a.sp,a.pc)==(b.a,b.x,b.y,b.p,b.sp,b.pc),(label,'full AXYP/SP/PC',
        (a.a,a.x,a.y,a.p,a.sp,a.pc),(b.a,b.x,b.y,b.p,b.sp,b.pc))
    assert bytes(a.memory[0x101+a.sp:0x200])==bytes(b.memory[0x101+b.sp:0x200]),(label,'live stack')
    equal(a.memory,b.memory,parent,image,label)


class Flat(bytearray):
    rawtags=[-1]*4


def arithmetic(parent,image):
    """Execute the original and typed decoder to its common semantic cut."""
    cpus=[];counts=Counter();hist=Counter()
    for raw in(parent,image):
        m=Flat(65536);m[0xDE6E:0xDFE0]=raw[C.C2+(C.START&8191):C.C2+(C.END&8191)]
        cpus.append(N.NesMPU(memory=m))
    def run(c,new,x,low,flags,raw_original=False):
        c.memory[0x16c]=low;c.pc=(LABELS['OriginalRaw'if raw_original else'Typed']+8192 if new else 0xDFA9)
        c.x,c.a,c.y,c.p,c.sp=x,0x84,2,flags,0xE0;c.processorCycles=0
        target=(LABELS['Special']+8192 if new else 0xDFB8)
        for _ in range(500):
            if c.pc in(target,0xB0E4):
                return c.pc==target,c.x,c.processorCycles
            c.step()
        raise AssertionError(('CF flat arithmetic bound',x,low,flags,hex(c.pc)))
    for offset in range(256):
        for flags in range(256):
            low=(offset+32)&255
            a=run(cpus[0],False,offset,low,flags);b=run(cpus[1],True,offset,low,flags,raw_original=not flags&1)
            assert a[:2]==b[:2],('CF coherent decoder',offset,low,flags,a,b)
            hist[a[2]-b[2]]+=1
            counts['all256_offsets_all128_C1_P_typed'if flags&1 else'all256_offsets_all128_C0_P_OriginalRaw']+=1
            adjusted=offset-(not flags&1)
            assert a[0]==(0<=adjusted<108 and adjusted%3==0),('CF exact acceptance',offset,flags,a)
    # Carry-clear bypass must depend only on original X, even with arbitrary
    # incoherent FarLo. Carry-set coherence is established by actual native87.
    for offset in range(256):
        for low in range(256):
            a=run(cpus[0],False,offset,low,0x30);b=run(cpus[1],True,offset,low,0x30,raw_original=True)
            assert a[:2]==b[:2],('CF carry-clear incoherence',offset,low,a,b)
            counts['all256_X_all256_incoherent_FarLo_C0_OriginalRaw']+=1
    negative=[run(cpus[j],bool(j),3,32,0x31)[:2]for j in range(2)]
    assert negative==[(True,1),(True,0)]
    C0negative=[run(cpus[j],bool(j),0,32,0x30)[:2]for j in range(2)]
    assert C0negative==[(False,0),(True,0)]
    return dict(passed=True,cases=dict(counts),saved_cycle_histogram=dict(hist),
        original_invalid_C1_offsets_and_explicit_OriginalRaw_C0_exact=True,
        C1_FarLo_coherence_precondition='Unchanged native87 B0B3 JMP DFA9; full ingress separately executes ADC E0/TAX and matching CPY C=1',
        internal_Typed_is_not_a_new_public_API=True,strict_unsupported_opcodes=0,
        retained_out_of_contract_incoherent_negative=dict(X=3,FarLo=32,C=1,old_index=1,new_index=0,
            reachable_from_native87=False,no_arbitrary_incoherent_fallback_claim=True),
        retained_direct_C0_out_of_contract_negative=dict(X=0,FarLo=32,C=0,old_accepts=False,new_accepts=True,
            reachable_from_matching_native_CPY=False,no_direct_C0_DFA9_equivalence_claim=True))


def ingress(parent,image):
    cpus=[];count=Counter();routes=Counter()
    for raw in(parent,image):
        m=Flat(65536);m[0xB020:0xB100]=raw[C.off(87,0xB020):C.off(87,0xB100)]
        cpus.append(N.NesMPU(memory=m))
    def one(owner,low,marker,mapping,flags=0x31):
        outs=[]
        for j,c in enumerate(cpus):
            m=c.memory;m[0x100:0x200]=Strict.STACK
            m[0x6002],m[0x16c],m[0x1fa],m[0x7da1]=owner,low,marker,mapping
            c.pc,c.a,c.x,c.y,c.p,c.sp=0xB08E,83,71,109,flags,0xE0
            c.processorCycles=0;target=LABELS['Typed']+8192 if j else 0xDFA9
            for _ in range(30):
                if c.pc in(0xB0B6,0xB0E4,target):break
                c.step()
            else:raise AssertionError(('CF native ingress bound',owner,low,marker,mapping))
            typed=c.pc==target
            if typed:assert c.p&1 and c.x==(low-32)&255 and c.y==mapping==(owner>>1)-13
            outs.append((typed,0 if typed else c.pc,(c.a,c.x,c.y,c.p,c.sp),bytes(m[0x100:0x200]),c.processorCycles))
        assert outs[0]==outs[1],('CF real native87 prefix',owner,low,marker,mapping,flags,outs)
        eligible=owner in(27,29,31,33)and marker==0x84 and mapping==(owner>>1)-13
        assert outs[0][0]==eligible
        routes['typed'if eligible else('slow'if owner in(27,29,31,33)else'reject')]+=1
        if eligible:count['C2_worker'if mapping==2 else'matching_foreign_C0_C1_C3_prefix']+=1
    for owner in range(256):
        for low in range(256):
            # The actual gate algebra includes forged foreign scope tuples.
            # Only class2 maps this C2 code; authentication ancestry is a
            # separate protocol obligation, not an extra native predicate.
            for marker in(0x83,0x84):
                for mapping in(0,1,2,3,0xD0):
                    one(owner,low,marker,mapping);count['all_owner_low_marker_mapping']+=1
    for low in range(256):
        for flags in range(256):one(31,low,0x84,2,flags);count['all_low_all_P_typed']+=1
    return dict(passed=True,cases=dict(count),routes=dict(routes),
        actual_unchanged_native87_ADC_E0_TAX_CPY_executed=True,
        full_prefix_AXYP_SP_page1_cycles_exact=True,all_prefix_fast_entries_C1_X_FarLo_minus32=True,
        C2_worker_entry_requires_owner31_Y2_CurrentC2=True,
        exact_native_fast_predicate='owner in27/29/31/33;Y=(owner>>1)-13;marker84;CurrentC==Y',
        all_matching_foreign_C0_C1_C3_prefixes_and_native_JMP_are_byte_exact=True)


def blocks(parent,image):
    counts=Counter();hist=Counter()
    # Four existing map-store pairs become fixed MapC calls. A,X,Y,P,SP and
    # the precise shadow-then-port stores are equal; two dead stack cells differ.
    for flags in range(256):
        for value in range(256):
            outs=[]
            for new in(False,True):
                m=Prior.Memory(65536);m.rawtags=[-1]*4;m[0x80C2:0x80C9]=bytes.fromhex('8da17d8d165160')
                m[0x9000:0x9006]=bytes.fromhex('20c280eaeaea'if new else'8da17d8d1651')
                c=N.NesMPU(memory=m,pc=0x9000);c.a,c.x,c.y,c.p,c.sp=value,flags^255,value^85,flags,224
                m.watch=True;m.writes=[];finish(c,(0x9003 if new else 0x9006,224),bound=10)
                outs.append(((c.a,c.x,c.y,c.p,c.sp),[(a,v)for a,v in m.writes if not 0x100<=a<0x200],c.processorCycles))
            assert outs[0][:2]==outs[1][:2]and outs[1][2]-outs[0][2]==12
            counts['all_A_all_P_MapC']+=1
    for scoped in(False,True):
        for sp in(0x90,0xB8,0xD0,0xF0):
            for flags in range(256):
                for incoming,published in((0,2),(2,2),(3,2),(0x88,2),(0xD0,2),(255,2),(2,3),(0xD0,0x88)):
                    outs=[]
                    for new,raw in((False,parent),(True,image)):
                        m=Flat(65536);m[0xA000:0xC000]=raw[C.C2:C.C2+8192]
                        m[0x80C2:0x80C9]=bytes.fromhex('8da17d8d165160')
                        m[0x100:0x200]=Strict.STACK;m[0x7da1]=m[0x5116]=published
                        m[0x101+sp:0x104+sp]=bytes((incoming,0x64,0x83))
                        c=N.NesMPU(memory=m);c.pc=(LABELS['ReturnScoped'if scoped else'ReturnNormal']if new else(0xBF1C if scoped else 0xBF18))
                        c.a,c.x,c.y,c.p,c.sp=21,31,41,flags,sp;c.processorCycles=0
                        finish(c,(0x8365,sp+3),bound=60)
                        expected=incoming if not scoped or published==2 else published
                        assert(c.a,c.x,c.y,c.p,c.sp,m[0x7da1],m[0x5116])==(21,31,41,flags|0x30,sp+3,expected,expected)
                        outs.append(((c.a,c.x,c.y,c.p,c.sp),bytes(m[0x101+c.sp:0x200]),m[0x7da1],m[0x5116],c.processorCycles))
                    assert outs[0][:4]==outs[1][:4],('CF return factoring',scoped,sp,flags,incoming,published,outs)
                    hist[outs[0][4]-outs[1][4]]+=1;counts['all_P_four_SP_eight_C_pairs_both_returns']+=1
    return dict(passed=True,cases=dict(counts),return_saved_cycle_histogram=dict(hist),
        full_AXYP_SP_live_stack_and_mapper_exact=True,MapC_overhead_cycles_per_call=12,
        extra_JSR_dead_stack_bytes=2,live_stack_scopes_nonwrapped=True)


class Trace:
    def __init__(self,*,snapshots=None,cuts=None):
        self.snapshots=snapshots;self.cuts=cuts;self.count=Counter();self.offsets=[]
        self.minimum=255;self.map_minimum=255;self.frames=[]
        self.end=None;self.live_stack=None
    def run(self,c,stop):
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:
                self.end=(c.a,c.x,c.y,c.p,c.sp,c.pc)
                self.live_stack=bytes(c.memory[0x101+c.sp:0x200])
                return
            m=c.memory;tag,pc=point(c)
            while self.frames and(c.pc,c.sp)==self.frames[-1]:self.frames.pop()
            if(tag,pc)==(2,0xBF94):self.count['Main_scope']+=1
            if(tag,pc)in((2,0xDFA9),(2,LABELS['Typed']+8192)):
                assert c.p&1 and c.x==(m[0x16c]-32)&255 and c.y==m[0x7da1]==2
                self.count['typed']+=1;self.offsets.append(c.x)
                if self.snapshots is not None:self.snapshots.setdefault(('typed',c.x),Shared.clone(c))
            if(tag,pc)==(2,C.START):
                self.count['slow']+=1
                if self.snapshots is not None:self.snapshots.setdefault(('slow',m[0x16c]),Shared.clone(c))
            if(tag,pc)==(254,0x80C2):self.map_minimum=min(self.map_minimum,c.sp)
            # Capture actual changed instructions and both shadow/port gaps.
            watched=(tag==2 and(C.START<=pc<C.END or 0xDE6E<=pc<0xDFE0))or(tag==215 and 0xB08E<=pc<=0xB0B6)
            fixed=tag==254 and pc in(0x80C2,0x80C5,0x80C8)
            if self.cuts is not None and(watched or fixed):
                key=(tag,pc,c.p&4,m[0x7da1],m.rawtags[2])
                if key not in self.cuts or c.sp<self.cuts[key][0].sp:
                    assert len(self.cuts)<800,len(self.cuts)
                    self.cuts[key]=(Shared.clone(c),stop)
            self.minimum=min(self.minimum,c.sp)
            assert c.sp>=0x7B,('CF overlaps page1 SMC',point(c),c.sp)
            assert m[pc],('CF Main BRK',point(c));c.step()
        raise AssertionError(('CF Main bound',point(c),stop))


def profiles(parent,image,names=None,*,cuts=None):
    rows=[];snapshots={};seeds={}
    for name in names or NAMES:
        models=[P.start(raw,name)for raw in(parent,image)]
        equal(*models,parent,image,(name,'actual cold/menu/Start'))
        cycles=[0,0];counts=[Counter(),Counter()];offsets=[Counter(),Counter()];minimum=255
        for i,pad in enumerate((0,0,1,1,129,64,64,0)):
            endpoints=[]
            for j,m in enumerate(models):
                Shared.clear(m);t=Trace(snapshots=snapshots if j==0 else None,cuts=cuts if j else None)
                cycles[j]+=B.main_step(m,pad,t)[0];counts[j].update(t.count);offsets[j].update(t.offsets)
                minimum=min(minimum,t.minimum)
                endpoints.append((t.end,t.live_stack))
            assert endpoints[0]==endpoints[1]and endpoints[0][0]is not None,(name,'full Main AXYP/SP/PC/live stack',i,pad,endpoints)
            equal(*models,parent,image,(name,'Main',i,pad))
        assert counts[0]==counts[1]and offsets[0]==offsets[1],(name,counts,offsets)
        row=dict(name=name,updates=8,cycles=cycles,saved=cycles[0]-cycles[1],saved_per_Main=(cycles[0]-cycles[1])/8,
            calls=dict(counts[0]),typed_offsets=dict(offsets[0]),minimum_SP=minimum)
        rows.append(row);seeds[name]=models[0];print('CF_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,strict_full_Main=True,full_AXYP_SP_PC_live_stack_endpoints_exact=True,
        full_state_ordered_ports_exact=True),snapshots,seeds


def transport(parent,image):
    """Full actual router/mapper/restore, with explicit effect-worker returns."""
    bundle=W.Symbols.bundle();machines=[];counts=Counter();hist=Counter();minimum=255
    for raw in(parent,image):
        m=N.Bus(dict(bundle,raw=raw));machines.append(m)
        for tag in(1,2,3):m.ram[tag][:]=raw[C.CARRIER+(tag-1)*8192:C.CARRIER+tag*8192]
    def one(route,offset,flags=0x31,oldC=2,poison=None,group=0,mismatch=False,late=None):
        nonlocal minimum
        outs=[];workers=[]
        for j,(raw,m)in enumerate(zip((parent,image),machines,strict=True)):
            m.ram[2][:]=raw[C.C2:C.C2+8192]
            m.ram[2][0x1fe0:0x1ff0]=raw[C.COOKIE_FILES[0]:C.COOKIE_FILES[0]+16]
            m.ram[2][0x1fe2]=(group>>3)&3
            if poison is not None:m.ram[2][0x1fe0+poison]^=1
            if mismatch:m.ram[2][0x1fe2]^=1
            m[0x100:0x200]=Strict.STACK;m[0x15a:0x17b]=raw[8208:8241]
            m.raw_page(1,2 if route=='slow'else 215);m.raw_page(2,oldC)
            m[0x145]=2 if route=='slow'else 215;m[0x7da1]=oldC
            m[0x6002]=31;m[0x5fe8]=group;m[0x1fa]=0x84
            if late is not None:m.ram[2][0x2df],m[0x1f2]=late
            m[0x16c:0x16e]=bytes((offset if route=='slow'else(offset+32)&255,0xB0))
            c=N.NesMPU(memory=m,pc=C.START if route=='slow'else 0xB08E)
            c.a,c.x,c.y,c.p,c.sp=83,71,109,flags,0xE0;c.stPushWord(0x5AFF)
            Shared.clear(m);worker=None
            for _ in range(1200):
                if(c.pc,c.sp)==(0x5B00,0xE0):break
                if point(c)==(2,0xCA0B):
                    assert worker is None
                    args=bytes(m.ram[2][0x2ec:0x2ef])
                    if args[-1]==3 and args[:2]==(LABELS['Maturity']+8192 if j else 0xDF40).to_bytes(2,'little'):
                        args=b'\x40\xdf\x03'
                    # The callee receives the full original caller registers;
                    # the slow route's relocated internal JSR word is dead to it.
                    extra=2 if route=='slow'else 0
                    worker=((c.a,c.x,c.y,c.p,c.sp),args,bytes(m[0x101+c.sp+extra:0x200]),tuple(m.rawtags))
                    c.a,c.x,c.y,c.p=242,84,165,(flags^197)|48
                    c.pc=(c.stPopWord()+1)&65535;c.processorCycles+=6;continue
                minimum=min(minimum,c.sp)
                assert c.sp>=0x7B
                assert m[c.pc],('CF transport BRK',route,offset,flags,oldC,poison,point(c))
                c.step()
            else:raise AssertionError(('CF transport bound',route,offset,flags,oldC,poison,point(c)))
            outs.append(c);workers.append(worker)
        assert workers[0]==workers[1],('CF worker ABI',route,offset,flags,oldC,poison,workers)
        cpu_pair(*outs,parent,image,('CF transport',route,offset,flags,oldC,poison,group,mismatch))
        hist[outs[0].processorCycles-outs[1].processorCycles]+=1
        counts[route]+=1
        if route=='slow':assert bool(workers[0])==(offset<108 and poison is None and not mismatch)
        else:assert bool(workers[0])==(offset<108 and offset%3==0)
    for flags in range(256):
        for row in range(36):
            one('slow',row*3,flags);one('typed',row*3,flags)
    for offset in range(256):
        for route in('slow','typed'):one(route,offset)
    for oldC in(0,1,2,3,0x88,0xD0,255):
        for row in range(36):one('slow',row*3,oldC=oldC)
    for group in(0,8,16,24):
        for at in range(16):
            for row in(0,6,8,23,34,35):one('slow',row*3,poison=at,group=group)
        for row in range(36):one('slow',row*3,group=group,mismatch=True)
    for flags in range(256):
        for marker in(0,127,128,255):
            for nativeC in(0,2,0xD0,255):
                for route in('slow','typed'):one(route,18,flags,late=(marker,nativeC))
    return dict(passed=True,cases=dict(counts),saved_cycle_histogram=dict(hist),minimum_SP=minimum,
        full_router_and_real_mapper_code=True,effect_workers_are_explicit_return_fixtures=True,
        full_AXYP_SP_live_stack_SMC_state_and_mapper_order_exact=True,
        all36rows_all256P_both_routes=True,all256_slow_offsets_preserve_floor_division=True,
        all16_cookie_corruptions_and_four_dynamic_class_mismatches_reject=True,
        late_service6_marker_sign_native_C_all_P_preserved=True,
        maturity_pointer_relocation='Only exact DF40->'+hex(LABELS['Maturity']+8192)+' pointer normalized; identical6B body separately bound')


def interrupts(parent,cuts):
    counts=Counter();pending=Counter();windows=Counter();effects=Counter();minimum=255
    def protected(c):
        m=c.memory
        return((c.pc,c.a,c.x,c.y,c.p&0xEF,c.sp),bytes(m[0x101+c.sp:0x200]),
            bytes(m[3:16]),bytes(m[0x15A:0x17B]),tuple(m.rawtags),m[0x1fa])
    def until(c,stop):
        nonlocal minimum
        for _ in range(400000):
            minimum=min(minimum,c.sp);assert c.sp>=0x7B
            if(c.pc,c.sp)==stop:return
            assert c.memory[c.pc],('CF ISR BRK',point(c));c.step()
        raise AssertionError(('CF ISR bound',point(c),stop))
    for key,(original,stop)in cuts.items():
        window=original.memory.rawtags[2]!=original.memory[0x7da1]
        if window:assert bytes(original.memory[original.pc:original.pc+3])in(bytes.fromhex('8d1651'),bytes.fromhex('8e1651'))
        for kind in('nmi','irq'):
            if kind=='irq'and original.p&4:continue
            c=Shared.clone(original);old=Shared.clone(original,parent);reference=Shared.clone(original)
            # Parent ISR receives its own exact loaded input code/cookie.
            # Rebinding only native PRG would leave the candidate CHR-loaded
            # fingerprint in RAM and manufacture an authentication failure.
            source=c.memory.bundle['raw'];old.memory.ram[2][C.START&8191:C.END&8191]=parent[C.C2+(C.START&8191):C.C2+(C.END&8191)]
            for ix in range(4,16):
                at=0x1fe0+ix
                assert old.memory.ram[2][at]==source[C.COOKIE_FILES[0]+ix]
                old.memory.ram[2][at]=parent[C.COOKIE_FILES[0]+ix]
            if bytes(old.memory.ram[2][0x2ec:0x2ef])==(LABELS['Maturity']+8192).to_bytes(2,'little')+b'\x03':
                old.memory.ram[2][0x2ec:0x2ef]=bytes.fromhex('40df03')
            for z in(c,old,reference):N.put(z.memory,NmiDisable=255);Shared.clear(z.memory)
            before=protected(c);origin=c.pc,c.sp
            for z in(c,old):getattr(z,kind)();until(z,origin)
            assert protected(c)==protected(old),(kind,key,'same parent ISR protected state')
            equal(old.memory,c.memory,parent,c.memory.bundle['raw'],(kind,key,'same original ISR effects'))
            assert c.memory.writes==old.memory.writes and c.memory.ram_writes==old.memory.ram_writes,(kind,key,'ISR ordered writes')
            expected=list(before)
            if tuple(c.memory.rawtags)!=before[4]:
                tags=list(before[4]);tags[2]=c.memory[0x7da1];expected[4]=tuple(tags)
                assert window;pending[kind]+=1
            assert protected(c)==tuple(expected),(kind,key,'foreground preservation')
            # Preserve only exact original ISR side effects in the control.
            for at in set(a for a,v in old.memory.writes):
                if at<0x800 and not 0x100<=at<0x200 or 0x5C00<=at<0x8000:
                    value=old.memory[at]
                    if reference.memory[at]!=value:reference.memory[at]=value;effects[kind,at]+=1
            for bank,at,value in old.memory.ram_writes:reference.memory.ram[bank][at]=value
            reference.memory.ppuctrl=c.memory.ppuctrl
            Shared.clear(c.memory);Shared.clear(reference.memory)
            finish(c,stop);finish(reference,stop)
            cpu_pair(c,reference,c.memory.bundle['raw'],c.memory.bundle['raw'],(kind,key,'complete actual continuation'))
            counts[kind]+=1;windows[kind]+=window
    assert windows['nmi']and pending['nmi'],('CF missing actual pending C gap',windows,pending)
    return dict(passed=True,cuts=len(cuts),vectors=dict(counts),pending_C_windows=dict(windows),
        reconciled_C_windows=dict(pending),minimum_handler_SP=minimum,
        full_foreground_AXYP_live_stack_SMC_R0_scope_marker_restored=True,
        actual_IRQ_NMI_effects_exact_against_parent=True,complete_Main_continuations_exact=True,
        parent_matched_native_effects=[(k,hex(a),n)for(k,a),n in sorted(effects.items())])


def ownership(parent,image):
    C.guard(parent);C.guard(image,True);assert C.inverse(image)==parent
    spans=C.static_extents(parent);owned={at+i for at,a,b in spans for i in range(len(a))}
    assert all(a==b or i in owned for i,(a,b)in enumerate(zip(parent,image)))
    assert len(parent)==len(image)and parent[:16]==image[:16]
    code,labels=C.program();assert len(code)==370 and labels['Main']==0xBF94
    assert code[labels['Maturity']-C.START:labels['Maturity']-C.START+6]==bytes.fromhex('48b51f0a6860')
    assert labels['Typed']==0xBFA9 and parent[C.off(87,0xB020):C.off(87,0xB100)]==image[C.off(87,0xB020):C.off(87,0xB100)]
    assert parent[C.C2+0x1e00:C.C2+0x1e6e]==image[C.C2+0x1e00:C.C2+0x1e6e]==bytes.fromhex('4c6ebe')*36+bytes.fromhex('1860')
    # Existing shared four-component proofs and all their bound files are
    # checked, never edited or rerun by this new component.
    Frozen.evidence()
    frozen={str(p):digest for p,(digest,_,_)in Frozen.PROOFS.items()}
    # All native bytes except the two required authenticated-cookie literals
    # remain exact, including native87's four-owner JMP DFA9.
    assert parent[1048592:C.CARRIER]==image[1048592:C.CARRIER]
    assert parent[C.CARRIER:C.C2]==image[C.CARRIER:C.C2]
    assert parent[C.C2+8192:]==image[C.C2+8192:]
    cookies=[image[p:p+16]for p in C.COOKIE_FILES]
    assert cookies[0]==cookies[1]==bytes.fromhex('a71f0005')+bytes.fromhex(C.H(image[C.CARRIER:C.CARRIER+24576]))[:12]
    assert image[C.C2+0x1fe0:C.C2+0x2000]==parent[C.C2+0x1fe0:C.C2+0x2000]==bytes(32)
    # Authenticate the still-live compact source metadata rather than treating
    # literal sprite bytes20 00 DF/20 40 DF as executable C2 ingress.
    dbg=ROOT/'build/contra-force-projectile-contact-1031-v3/kernel/runtime.dbg'
    assert C.H(dbg.read_bytes())=='d98abb1cc9701fb2b4674c99cbeef7fe03411a8d00cefd0752522af06aad4f82'
    text=dbg.read_text();assert 'name="CF_BODY_META",start=0x00CA46,size=0x12F4' in text
    assert all('name="'+name+'"'in text for name in('CfBodyPose44','CfBodyPose46','CfBodyPose48','CfBodyPose50'))
    data_leads=[];external=[]
    page=parent[C.C2:C.C2+8192]
    for i in range(8190):
        dest=int.from_bytes(page[i+1:i+3],'little')
        if page[i]not in(0x20,0x4C):continue
        if not(0xDE6E<=dest<0xDFE0 or 0xBE6E<=dest<0xBFE0):continue
        if C.START&8191<=i<C.END&8191:continue
        if i<0x1e6e and 0xBE6E<=dest<0xBFE0:
            assert i in range(0x1e00,0x1e6c,3)and dest==C.START
            external.append((i+0xA000,dest));continue
        assert i in(0x1284,0x12c4,0x1324,0x1364)and 0xA46<=i<0x1D3A
        data_leads.append((i+0xC000,dest))
    assert len(external)==36 and len(data_leads)==4
    cross=[]
    for tag in(1,3):
        data=parent[C.CARRIER+(tag-1)*8192:C.CARRIER+tag*8192]
        cross.extend((tag,0xA000+i,int.from_bytes(data[i+1:i+3],'little'))for i in range(8190)
            if data[i]in(0x20,0x4C)and 0xDE6E<=int.from_bytes(data[i+1:i+3],'little')<0xDFE0)
    assert cross==[(1,0xB247,0xDEB2)]
    assert 'name="CF_CHUNK_1166",start=0x00B23C,size=0x0028' in text
    assert parent[C.CARRIER+0x123c:C.CARRIER+0x1264]==bytes.fromhex('20bcbcad23c02907f0034c4cb2dec8c4bdc8c4291fc91c90034c3ab2291ff0034c62b29dc8c41860')
    # B247 is the low operand byte of genuine B246 JMP B24C; the next
    # instruction is B249 DEC C4C8,X. It is not an executable C2 transfer.
    assert parent[C.CARRIER+0x1246:C.CARRIER+0x124c]==bytes.fromhex('4c4cb2dec8c4')
    # Every native standard FarCall macro using bank2 is searched; no literal
    # setup publishes a moved interior address. Public row production remains
    # the unchanged native87 veneers/resolver and scoped Main's stable BF94.
    far=[]
    native_DFA9=[]
    pattern=bytes.fromhex('a9')+b'.'+bytes.fromhex('8d6c01a9')+b'.'+bytes.fromhex('8d6d01a902')
    for bank in range(128):
        data=parent[16+bank*8192:16+(bank+1)*8192]
        native_DFA9.extend((bank,0xA000+i,data[i])for i in range(8190)
            if data[i]in(0x20,0x4C)and data[i+1:i+3]==bytes.fromhex('a9df'))
        for match in re.finditer(pattern,data,re.S):
            p=match.group();dest=p[1]+256*p[6]
            if 0xBE6E<dest<0xBFE0 or 0xDE6E<=dest<0xDFE0:far.append((bank,match.start(),dest))
    assert not far,far
    assert native_DFA9==[(87,0xB0B3,0x4C)],native_DFA9
    private_DFA9=[]
    for tag in(1,2,3):
        data=parent[C.CARRIER+(tag-1)*8192:C.CARRIER+tag*8192]
        private_DFA9.extend((tag,i,data[i])for i in range(8190)
            if data[i]in(0x20,0x4C)and data[i+1:i+3]==bytes.fromhex('a9df'))
    assert not private_DFA9,private_DFA9
    assert parent[C.off(69,0xBF47):C.off(69,0xBFAD)]==image[C.off(69,0xBF47):C.off(69,0xBFAD)]
    return dict(passed=True,lease=dict(C2_half_open=[C.START,C.END],bytes=370,table_bytes=72,
        assembled_code_bytes=296,padding_bytes=2,Main_public_entry=0xBF94),
        all_native87_ingress_bytes_unchanged=True,C2_Typed_fixed_entry=0xDFA9,
        native_DFA9_control_census=native_DFA9,private_DFA9_control_census=private_DFA9,
        slow_public_entry_and_all36_veneers_exact=True,CF_RAM2_control_ingress=external,
        apparent_C2_control_words_are_CF_BODY_META=data_leads,body_metadata_source=str(dbg.relative_to(ROOT)),
        body_metadata_SHA256=C.H(dbg.read_bytes()),literal_bank2_interior_far_setups=far,
        CF_A1_A3_C2_control_word_census=cross,A1_B247_false_JMP_DEB2_instruction_alignment_bound=True,
        outer69_full_authentication_and_admission_exact=True,inner15_cookie_plus_dynamic_class_comparisons_retained=True,
        CHR_payload_headers_zero_until_loader_publication=True,both_required_SHA_cookie_bindings_exact=True,
        A1_A3_assets_all_native_unowned_bytes_header_capacity_exact=True,no_new_RAM_or_CHR_or_PRG_capacity=True,
        relocated_maturity_body_exact=True,source_inverse_exact=True,frozen_prior_four_proofs=frozen,
        extents=[dict(file=at,bytes=len(a),before_SHA256=C.H(a),after_SHA256=C.H(b))for at,a,b in spans])


def actual_UI_cold(parent,image):
    calls={C.START+i for i in range(len(C.program()[0])-2)if C.program()[0][i:i+3]==bytes.fromhex('20c280')}
    assert len(calls)==4
    cuts={};counts=Counter();call_min=255;callee_min=255
    class Observe(Strict.Strict):
        def step(self):
            nonlocal call_min,callee_min
            tag,pc=point(self);m=self.memory
            if tag==2 and pc in calls:
                call_min=min(call_min,self.sp);counts[pc]+=1
                key=(tag,pc,self.p&4,m[0x7da1],m.rawtags[2])
                if key not in cuts or self.sp<cuts[key][0].sp:cuts[key]=(Shared.clone(self),(pc+3,self.sp))
            if tag==254 and pc in(0x80C2,0x80C5,0x80C8):
                caller=m[0x101+self.sp]+256*m[0x102+self.sp]+1
                if caller in{p+3 for p in calls}:
                    callee_min=min(callee_min,self.sp)
                    key=(tag,pc,self.p&4,m[0x7da1],m.rawtags[2])
                    if key not in cuts or self.sp<cuts[key][0].sp:cuts[key]=(Shared.clone(self),(caller,self.sp+2))
            return super().step()
    with patch.object(N,'NesMPU',Observe),patch.object(P.O.UI.F,'NesMPU',Observe):P.start(image,'BURNS')
    assert counts and call_min-callee_min==2
    return dict(passed=True,genuine_cold_menu_Start=True,MapC_call_sites=dict(counts),
        minimum_added_call_SP=call_min,minimum_added_callee_SP=callee_min,
        extra_hardware_stack_bytes=2,interrupts=interrupts(parent,cuts))


def bindings():
    mods=(C,P,Prior,Strict,N,W,B,Shared,P.E,P.O,P.Current,Frozen,P.O.UI.F)
    paths={Path(m.__file__).resolve()for m in mods}|{Path(__file__).resolve(),Path(C.Asm.__file__).resolve(),
        Path(inspect.getsourcefile(Strict.ORIGINAL_MPU)).resolve()}
    return{p.relative_to(ROOT).as_posix():C.H(p.read_bytes())for p in sorted(paths)}


STAGES=('ownership','arithmetic','ingress','blocks','transport','main','ISR','UIcold')


def executed_AST(stage,source=EXECUTED_SOURCE):
    shared={'point','finish','normalized_ram','equal','cpu_pair'}
    own=dict(ownership={'ownership'},arithmetic={'Flat','arithmetic'},ingress={'Flat','ingress'},
        blocks={'Flat','blocks'},transport={'transport'},main={'Trace','profiles'},
        ISR={'Trace','profiles','interrupts'},UIcold={'actual_UI_cold','interrupts'})[stage]
    names=shared|own|{'qualify'}
    nodes=[n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in names]
    return C.H(ast.dump(ast.Module(body=nodes,type_ignores=[]),include_attributes=False).encode())


def qualify(parent,stage,names=None):
    assert C.H(parent)==C.PARENT
    image=C.compose(parent);assert C.inverse(image)==parent
    result=dict(passed=True,parent_SHA256=C.H(parent),candidate_SHA256=C.H(image),source_CPU_only=True,
        Mesen=False,installed=False,outputs=0,strict_pre_step_KIL_unknown_trap=True,
        stage=stage,executed_checker_SHA256=EXECUTED_SHA256,executed_stage_AST_SHA256=executed_AST(stage),
        strict_UI_import_alias_also_patched=True)
    with Strict.strict_opcodes(),patch.object(P.O.UI.F,'NesMPU',Strict.Strict):
        if stage=='ownership':result['ownership']=ownership(parent,image)
        elif stage=='arithmetic':result['arithmetic']=arithmetic(parent,image)
        elif stage=='ingress':result['ingress']=ingress(parent,image)
        elif stage=='blocks':result['blocks']=blocks(parent,image)
        elif stage=='transport':result['transport']=transport(parent,image)
        elif stage=='main':result['Main']=profiles(parent,image,names=names)[0]
        elif stage=='ISR':
            cuts={};result['Main']=profiles(parent,image,names=('BURNS',),cuts=cuts)[0]
            print('CF_ISR_BEGIN '+str(len(cuts)),flush=True)
            result['interrupts']=interrupts(parent,cuts)
        elif stage=='UIcold':result['UIcold']=actual_UI_cold(parent,image)
        else:raise ValueError(stage)
    result['bindings']=bindings()
    return image,result


def global_AST(source):
    nodes=[n for n in ast.parse(source).body if isinstance(n,(ast.Import,ast.ImportFrom,ast.Assign,ast.AnnAssign))]
    return C.H(ast.dump(ast.Module(body=nodes,type_ignores=[]),include_attributes=False).encode())


def aggregate(parent,bundle):
    completed=bundle['stages'];sources=bundle.get('executed_sources',{})
    assert set(completed)==set(STAGES)-{'main'}|{'main_cf','main_controls'}
    image=C.compose(parent);rows=[]
    for key,proof in completed.items():
        stage='main'if key.startswith('main_')else key
        assert proof['passed']and proof['source_CPU_only']and not proof['Mesen']and not proof['installed']
        assert(proof['parent_SHA256'],proof['candidate_SHA256'])==(C.H(parent),C.H(image))
        assert proof['stage']==stage and proof['executed_stage_AST_SHA256']==executed_AST(stage),(key,'changed executed stage AST')
        digest=proof['executed_checker_SHA256']
        if digest==EXECUTED_SHA256:source=EXECUTED_SOURCE
        elif digest in sources:source=sources[digest]
        else:
            source=EXECUTED_SOURCE;patches=bundle['executed_source_patches'][digest]
            assert all(0<=start<=end<=len(source)for start,end,text in patches)
            assert all(a[1]<=b[0]for a,b in zip(patches,patches[1:]))
            for start,end,text in reversed(patches):source=source[:start]+text+source[end:]
        assert C.H(source.encode())==digest,(key,'unbound historical executed checker source')
        assert executed_AST(stage,source)==proof['executed_stage_AST_SHA256']
        assert global_AST(source)==global_AST(EXECUTED_SOURCE),(key,'changed top-level declarations/constants/imports AST')
        proof['executed_global_AST_SHA256']=global_AST(source)
        proof['executed_full_source_hash_authenticated']=True
        for filename,digest in proof['bindings'].items():
            if Path(filename).name!=Path(__file__).name:assert C.H(Path(filename).read_bytes())==digest,(key,filename)
        if stage=='main':rows.extend(proof['Main']['rows'])
    assert sorted(r['name']for r in rows)==sorted(NAMES)
    assert all(r['saved_per_Main']==508 for r in rows if r['name']in NAMES[:4])
    return dict(passed=True,parent_SHA256=C.H(parent),candidate_SHA256=C.H(image),source_CPU_only=True,
        Mesen=False,installed=False,outputs=1,strict_UI_and_Main_KIL_unknown_trap=True,
        exact_inverse=C.inverse(image)==parent,completed_stages=completed,bindings=bindings(),
        executed_source_patches=bundle.get('executed_source_patches',{}),
        scoped_literal_normalization='Only exact owning370B code, expected loaded SHA-cookie bytes (plus declared XOR1 corruption fixtures), and DF40->'+hex(LABELS['Maturity']+8192)+' identical6B maturity target pointer are translated; all other native/SMC/WRAM state and live stack is literal exact.',
        scope='Typed C2 service index and required within-lease funding only. Qualified source CPU; no native cadence/gameplay/all-powerup/full-stage claim.',
        typed_coherence_scope='Unchanged native87 B0B3 JMP DFA9 establishes C1 and X=(FarLo-32)&255; only physical C2 contains this optimization. Real native prefix IRQ/NMI cuts and complete continuation are covered. Direct C0 and arbitrary incoherent C1 tuples are explicitly outside the internal typed entry contract.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage',choices=STAGES,default='main')
    ap.add_argument('--names',nargs='+')
    ap.add_argument('--completed-stdin',action='store_true')
    ap.add_argument('--receipt',type=Path)
    args=ap.parse_args()
    parent=ROM.read_bytes()
    if args.completed_stdin:
        proof=aggregate(parent,json.loads(sys.stdin.readline()))
        assert args.receipt
        import build_storage_guard_v1 as Storage
        proof['storage_before_receipt']=Storage.preflight(private_root=args.receipt.parent,reserved_files=1,reserved_bytes=131072,fresh=True)
        assert not args.receipt.exists();args.receipt.parent.mkdir(parents=True,exist_ok=True)
        args.receipt.write_text(json.dumps(proof,indent=2)+'\n')
        print('CF_FINAL_JSON '+json.dumps(dict(passed=True,candidate=proof['candidate_SHA256'],receipt=str(args.receipt),receipt_SHA256=C.H(args.receipt.read_bytes()))),flush=True)
        raise SystemExit(0)
    assert not args.receipt,'Only a complete aggregate receipt may be persisted'
    _,proof=qualify(parent,args.stage,args.names)
    print('CF_STAGE_JSON '+json.dumps(proof,separators=(',',':')),flush=True)
