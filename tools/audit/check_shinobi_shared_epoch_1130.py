"""Actual source-CPU Main/dispatcher comparisons; all fixtures stay in memory."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from unittest.mock import patch
from py65.devices.mpu6502 import MPU

import compose_shinobi_shared_epoch_1130 as C
import profile_roster_empty_draw_1123 as R
import check_shared_header_pair_1130 as Shared

N,W,B=R.N,R.W,R.B
OWNERS={'SHINOBI':(10,1),'PRINCE PERSIA':(29,1),'DONKEY KONG JR':(27,1),
    'MINI MARIO':(0,8),'SONIC':(25,3),'BUB':(25,1),'EXCITEBIKE':(29,0)}


def equal(a,b,name):
    assert Shared.state(a)==Shared.state(b),(name,'full native/SMC/WRAM/mapper/PPU state',
        [i for i,(x,y)in enumerate(zip(Shared.state(a),Shared.state(b)))if x!=y],
        [(hex(i),a[i],b[i])for i in range(0x800)if not 0x100<=i<0x200 and a[i]!=b[i]][:30],
        [(hex(i),a[i],b[i])for i in range(0x15a,0x17b)if a[i]!=b[i]],
        [(hex(i),a[i],b[i])for i in range(0x5c00,0x8000)if a[i]!=b[i]][:25])
    assert a.ppu_log==b.ppu_log,(name,'ordered PPU writes')


class Trace:
    def __init__(self,collect=False,cuts=None):self.count=Counter();self.rows=[];self.snapshots={};self.collect=collect;self.cost=0;self.cuts=cuts
    def run(self,c,stop):
        m=c.memory
        for _ in range(400000):
            if(c.pc,c.sp)==stop:
                self.cost=c.processorCycles
                if stop[1]==252 and N.get(m,'SelectedCharacter')==36:
                    headers=[w for w in m.ram_writes if w[0]in(2,3)and 0x1fe0<=w[1]<0x1ff0]
                    assert not headers,('Genuine Sh foreground header writer',headers)
                    for at in(0x802,0x803):
                        writes=[w for w in m.ram_writes if w[:2]==(2,at)]
                        assert len(writes)==1,(hex(at),writes)
                return
            tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
            if(tag,c.pc)==(193,0xaf23):
                self.count['full_headers']+=1;self.rows.append((m[0x16c],m[0x16d],m[14]))
            if(tag,c.pc)==(193,0xa800):self.count['ShCheckCode']+=1
            if(tag,c.pc)==(213,0xa8dc):self.count['epoch']+=1
            if self.collect and(tag,c.pc)==(193,0xaaf7):
                key=m[0x16d],m[0x16c]
                if key not in self.snapshots:self.snapshots[key]=Shared.clone(c)
            watched=(tag==193 and(0xa743<=c.pc<0xa7c5 or 0xab1d<=c.pc<0xab4f or 0xa849<=c.pc<0xa87f))or(tag==213 and(0xa8dc<=c.pc<0xa900 or 0xb06b<=c.pc<0xb0fe))or(tag==254 and 0x80c2<=c.pc<0x80c9)
            if self.cuts is not None and watched:
                key=tag,c.pc,c.p&4
                if key not in self.cuts or c.sp<self.cuts[key][0].sp:
                    assert len(self.cuts)<300,len(self.cuts)
                    self.cuts[key]=(Shared.clone(c),stop)
            assert m[c.pc],('Actual Main BRK',hex(c.pc),tag)
            c.step()
        raise AssertionError(('Actual Main bound',hex(c.pc)))


class Cold:
    def run(self,c,stop):
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:return
            assert c.memory[c.pc],('Actual cold BRK',hex(c.pc),c.memory.rawtags)
            c.step()
        raise AssertionError(('Actual compressed cold bound',hex(c.pc)))


def profiles(raw,image,names=('SHINOBI',),frames=3,cuts=None):
    rows=[];seeds={};snapshots={}
    bundle=W.Symbols.bundle()
    with patch.dict(R.ROSTER,OWNERS):
        for name in names:
            main_step=B.main_step
            def startup(m,pad,trace=None):return main_step(m,pad,trace or Cold())
            with patch.object(B,'main_step',startup):machines=[R.start(x,bundle,name)for x in(raw,image)]
            for m in machines:
                assert bytes(m[0x16e:0x171])==bytes.fromhex('8d7901')
                assert m[0x178]==0xa9 and m[0x17a]==0x60
            equal(*machines,(name,'real cold/menu settle'))
            phases={}
            for phase,pad in(('idle',0),('Right',1),('release',0)):
                costs=[0,0];counts=[Counter(),Counter()];full=[[],[]]
                for i in range(frames):
                    traces=[Trace(name=='SHINOBI' and i==0 and phase=='idle'),Trace(cuts=cuts if name=='SHINOBI' and i==0 and phase=='idle' else None)]
                    for j,(m,t)in enumerate(zip(machines,traces)):
                        Shared.clear(m);costs[j]+=B.main_step(m,pad,t)[0];counts[j].update(t.count);full[j]=t.rows
                    equal(*machines,(name,phase,i))
                    if name=='SHINOBI':
                        assert traces[0].count['full_headers']==8,traces[0].count
                        assert traces[1].count['full_headers']==2,(traces[1].count,traces[1].rows)
                        snapshots.update(traces[0].snapshots)
                phases[phase]=dict(updates=frames,cycles=costs,saved_per_Main=(costs[0]-costs[1])/frames,
                    counts=list(map(dict,counts)),last_full_rows=full)
            rows.append(dict(name=name,phases=phases));seeds[name]=machines[0]
            print('SHINOBI_EPOCH_MAIN '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,full_native_SMC_WRAM_maps_PPU_exact=True),snapshots,seeds


def selector_domain(raw,image):
    cpus=[MPU(memory=bytearray(65536))for _ in range(2)]
    for c,r in zip(cpus,(raw,image)):c.memory[0xa000:0xc000]=r[C.off(65,0xa000):C.off(65,0xa000)+8192]
    cases=0;sh=0
    for owner in range(256):
        for high in(0xaa,0xaf,0xb0,0xb1):
            for low in range(256):
                outs=[]
                for i,c in enumerate(cpus):
                    c.pc,c.sp,c.p=0xa743,210,0x31
                    c.memory[0x6002]=owner;c.memory[0x16c]=low;c.memory[0x16d]=high
                    for _ in range(60):
                        if c.pc in(0xa738,0xa779,0xa791,0xb031):break
                        if c.pc==0xa800 and owner==36:break
                        assert c.memory[c.pc],('Selector domain BRK',owner,high,low,hex(c.pc))
                        c.step()
                    else:raise AssertionError(('Selector domain bound',owner,high,low))
                    outs.append(c.pc)
                eligible=owner==36 and high==0xaa and 0x88<=low<0xf7
                if eligible:
                    assert outs==[0xa800,0xa738],(owner,high,low,outs)
                    assert cpus[1].sp==209 and cpus[1].memory[0x1d2]==low-0x88
                    assert bytes(cpus[1].memory[0x16c:0x16e])==b'\xb0\xb0'
                    sh+=1
                else:assert outs[0]==outs[1],(owner,high,low,outs)
                cases+=1
    return dict(passed=True,cases=cases,all256_owners_and_lows=True,highs=[0xaa,0xaf,0xb0,0xb1],
        only_raw36_AA_services_0_through110_newly_admitted=sh,
        all_other_selector_routes_exact=True)


def wrap(raw,image,seed):
    pair=[N.fork(seed),N.fork(seed)];pair[1].bundle=dict(pair[1].bundle,raw=image)
    for win,tag in enumerate(tuple(pair[1].rawtags)):
        if tag&128:pair[1].raw_page(win,tag)
    for m in pair:m[14]=255;m.ram[2][0x802]=255;m.ram[2][0x803]=1
    rows=[]
    for frame,expected in((0,8),(1,2)):
        ts=[Trace(),Trace()]
        for m,t in zip(pair,ts):B.main_step(m,0,t)
        equal(*pair,('actual FrameCounter wrap',frame))
        assert pair[0][14]==frame and ts[1].count['full_headers']==expected
        rows.append(dict(FrameCounter=frame,full_headers=[t.count['full_headers']for t in ts]))
    return dict(passed=True,rows=rows,zero_epoch_falls_back=True)


def dispatch(snapshot,image,mutate=lambda m:None):
    c=Shared.clone(snapshot,image);m=c.memory;mutate(m);Shared.clear(m)
    sp=c.sp;stop=((m[0x101+sp]+256*m[0x102+sp]+1)&65535,sp+2)
    t=Trace();t.run(c,stop)
    return c,t


def fixtures(raw,image,snapshots):
    cold=snapshots[(0xaa,0x88)];later=snapshots[(0xaa,0x88+39)]
    pre=snapshots[(0xaa,0x88+87)]
    assert pre.memory[0x1f9:0x1fb]==[0xf2,0x82],list(pre.memory[0x1f9:0x1fb])
    assert cold.memory[0x1f9:0x1fb]==later.memory[0x1f9:0x1fb]==[0x52,0x83]
    tests=[('warm_post_Movement',later,lambda m:None),('pre_Main_row29_stays_full',pre,lambda m:None)]
    for key,value in(('Last',0),('Have',0),('Ready',0),('engine',7),('timer',1),('pause',1),('frame',0),('root_hi',0),('root_lo',0),('family',0)):
        def alter(m,k=key,v=value):
            if k in('Last','Have','Ready'):m.ram[2][dict(Last=0x802,Have=0x803,Ready=0x800)[k]]=v
            else:m[dict(engine=15,timer=0x74a,pause=0x777,frame=14,root_hi=0x1fa,root_lo=0x1f9,family=0x5fff)[k]]=v
        tests.append(('fallback_'+key,later,alter))
    for bank in(2,3):
        for at in range(16):
            tests.append((f'first_Movement_full_header_{bank}_{at}',cold,
                lambda m,b=bank,a=at:m.ram[b].__setitem__(0x1fe0+a,m.ram[b][0x1fe0+a]^1)))
        for at in(0,1):
            tests.append((f'late_live_prefix_{bank}_{at}',later,
                lambda m,b=bank,a=at:m.ram[b].__setitem__(0x1fe0+a,m.ram[b][0x1fe0+a]^1)))
    out=[]
    for name,s,alter in tests:
        a,at=dispatch(s,raw,alter);b,bt=dispatch(s,image,alter)
        assert(a.a,a.x,a.y,a.p,a.sp,a.pc)==(b.a,b.x,b.y,b.p,b.sp,b.pc),(name,'public registers')
        equal(a.memory,b.memory,name)
        assert bytes(a.memory[0x101+a.sp:0x200])==bytes(b.memory[0x101+b.sp:0x200]),(name,'live stack')
        if name!='warm_post_Movement':assert bt.count['full_headers']==at.count['full_headers'],(name,at.count,bt.count)
        out.append(dict(name=name,headers=[at.count['full_headers'],bt.count['full_headers']],
            cycles=[at.cost,bt.cost]))
    return dict(passed=True,cases=len(out),public_AXYP_stack_maps_state_exact=True,rows=out)


def finish(c,stop,bound=400000):
    for _ in range(bound):
        if(c.pc,c.sp)==stop:return
        assert c.memory[c.pc],('Actual interrupt continuation BRK',hex(c.pc),c.memory.rawtags)
        c.step()
    raise AssertionError(('Actual interrupt continuation bound',hex(c.pc),c.sp,stop))


def interrupts(raw,cuts):
    counts=Counter();minimum=255;pending=Counter();saw_result=False;clock_effects=Counter()
    def view(c):
        m=c.memory
        return ((c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),
            bytes(m[0x15a:0x17b]),bytes(m[3:16]),tuple(m.rawtags),tuple(map(bytes,m.ram)))
    for key,(original,stop)in cuts.items():
        if key[0]==193 and 0xab35<=key[1]<0xab4f:saw_result=True
        for kind in('busy_NMI',)+(('IRQ',)if not original.p&4 else()):
            ref=Shared.clone(original);c=Shared.clone(original);isrbase=Shared.clone(original,raw)
            for z in(c,ref,isrbase):N.put(z.memory,NmiDisable=255);Shared.clear(z.memory)
            before=view(c);point=c.pc,c.sp
            for z in(c,isrbase):
                if kind=='busy_NMI':z.nmi()
                else:z.irq()
                finish(z,point)
            assert view(c)==view(isrbase),(kind,key,'baseline actual ISR parity')
            equal(c.memory,isrbase.memory,(kind,key,'baseline actual ISR state/clock parity'))
            expected=list(before)
            if tuple(c.memory.rawtags)!=before[4]:
                mapping=list(before[4]);mapping[2]=c.memory[0x7da1];expected[4]=tuple(mapping)
                assert bytes(c.memory[c.pc:c.pc+3])in(bytes.fromhex('8e1651'),bytes.fromhex('8d1651')),(kind,key,'unexpected mapper reconciliation')
                pending[kind]+=1
            assert view(c)==tuple(expected),(kind,key,'exact ISR register/SMC/0179/WRAM restore',
                [i for i,(a,b)in enumerate(zip(view(c),expected))if a!=b])
            minimum=min(minimum,c.sp)
            # Current native busy NMI genuinely advances the shared physical
            # clock at7324 (actual bank166:CA96). Its effect is identical on
            # parent/candidate above. Apply that proven effect to the otherwise
            # uninterrupted continuation rather than ignoring a RAM range.
            changed=[a for a in range(0x5c00,0x8000)if c.memory[a]!=ref.memory[a]]
            assert not changed or changed==[0x7324],(kind,key,'unexpected ISR native state',changed)
            for a in changed:
                assert c.memory[a]==(ref.memory[a]+1)&255
                ref.memory[a]=c.memory[a];clock_effects[kind]+=1
            Shared.clear(c.memory);Shared.clear(ref.memory)
            finish(c,stop);finish(ref,stop)
            assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==(ref.a,ref.x,ref.y,ref.p,ref.sp,ref.pc),(kind,key,'Main endpoint registers')
            equal(c.memory,ref.memory,(kind,key,'Main endpoint'))
            assert bytes(c.memory[0x101+c.sp:0x200])==bytes(ref.memory[0x101+ref.sp:0x200])
            counts[kind]+=1
    assert saw_result,'No actual result-copy interruption cuts'
    return dict(passed=True,cuts=len(cuts),vectors=dict(counts),minimum_foreground_SP=minimum,
        pending_C_port_reconciliations=dict(pending),actual0179_returned_A_unchanged_at_every_ISR=True,
        actual_result_copy_cuts=True,full_Main_continuations_exact=True,
        baseline_identical_native_physical_clock_effects=dict(clock_effects))


def lifecycle(raw,image,seeds):
    # The existing public owner wrapper saves/restores every public register,
    # ZP and SMC byte. ShRetire's now-dead private AXYP are never consumed.
    proof,_=Shared.lifecycle(raw,image,full=True)
    rows=[];bundle=W.Symbols.bundle()
    for name,models,target in(
        ('Sh_cold',[Shared.seed(x,bundle,36)for x in(raw,image)],0xa87f),):
        for phase in('cold','warm'):
            outs=[Shared.invoke(m,target)for m in models]
            assert outs[0]['regs']==outs[1]['regs'],(name,phase,'registers')
            assert outs[0]['live_stack']==outs[1]['live_stack']
            equal(*models,(name,phase))
            rows.append(dict(name=name,phase=phase,cycles=[v['cycles']for v in outs]))
    for at in range(-1,32):
        pair=[N.fork(seeds['SHINOBI'])for _ in range(2)]
        pair[1].bundle=dict(pair[1].bundle,raw=image)
        for win,tag in enumerate(tuple(pair[1].rawtags)):
            if tag&128:pair[1].raw_page(win,tag)
        for m in pair:
            N.put(m,SelectedCharacter=0)
            if at>=0:
                bank,pos=2+at//16,at%16;m.ram[bank][0x1fe0+pos]^=1
        outs=[Shared.invoke(m,0xae0a)for m in pair]
        assert outs[0]['regs']==outs[1]['regs'],('Sh independent retire',at)
        assert outs[0]['live_stack']==outs[1]['live_stack']
        equal(*pair,('Sh independent retire',at))
        for bank in(2,3):
            assert(pair[0].ram[bank][0x1fe0]==0)==(at<0 or bank!=2+at//16),('Sh individual match invalidation',at,bank)
    return dict(passed=True,shared=proof,Sh_load_rows=rows,Sh_independent_header_retire_cases=33)


def raw42(raw,image):
    """Typed normalized5 route; deliberately make no menu/name assertion."""
    bundle=W.Symbols.bundle();seeds=[Shared.seed(r,bundle,42)for r in(raw,image)]
    for m in seeds:
        loaded=Shared.invoke(m,0xae00)
        assert loaded['regs'][3]&1
    equal(*seeds,'raw42 genuine cold packet')
    tests=[('valid_frame1',lambda m:m.__setitem__(14,1)),
        ('zero_epoch',lambda m:m.__setitem__(14,0)),
        ('stale_FrameCounter2',lambda m:m.__setitem__(14,2))]
    for bank in(2,3):
        for at in(0,1):tests.append((f'live_prefix_{bank}_{at}',
            lambda m,b=bank,a=at:m.ram[b].__setitem__(0x1fe0+a,m.ram[b][0x1fe0+a]^1)))
    rows=[];native=N.NesMPU
    for service,name,alter in((service,name,alter)for service in(1,13)for name,alter in tests):
        models=[N.fork(m)for m in seeds];counts=[]
        for m in models:
            alter(m);m[0x1f9:0x1fb]=[0x52,0x83]
        class Count(native):
            def __init__(self,*a,**kw):super().__init__(*a,**kw);self.seen=Counter();counts.append(self.seen)
            def step(self):
                tag=self.memory.rawtags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else-1
                if(tag,self.pc)==(193,0xaf23):self.seen['full']+=1
                if(tag,self.pc)==(213,0xa8dc):self.seen['epoch']+=1
                return super().step()
        with patch.object(N,'NesMPU',Count):outs=[Shared.invoke(m,0xb08c+3*service)for m in models]
        assert outs[0]['regs']==outs[1]['regs'],('raw42',name,'registers')
        assert outs[0]['live_stack']==outs[1]['live_stack']
        equal(*models,('raw42',name))
        expected=1 if service==1 else 0
        assert len(counts)==2 and all(c['full']==expected and c['epoch']==0 for c in counts),(service,name,counts)
        rows.append(dict(service=service,name=name,full_headers=[c['full']for c in counts],epoch=[c['epoch']for c in counts]))
    return dict(passed=True,raw_owner=42,Co37_normalized=5,menu_identity='Not asserted',
        genuine_cold_packet=True,actual_public_rows=[1,13],cases=len(rows),rows=rows,
        legacy_row13_A7E4_scalar_CLC_bypass_unchanged=True,
        full_route_retained_on_valid_zero_stale_and_header_prefix_cases=True,
        public_AXYP_live_stack_full_state_exact=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--all',action='store_true');ap.add_argument('--interrupts',action='store_true');ap.add_argument('--lifecycle',action='store_true');args=ap.parse_args()
    raw=C.BASE.read_bytes();assert sha256(raw).hexdigest()==C.PIN
    image,_=C.transform(raw)
    cuts={}if args.interrupts else None
    proof,snapshots,seeds=profiles(raw,image,tuple(OWNERS)if args.all else('SHINOBI',),cuts=cuts)
    proof['fixtures']=fixtures(raw,image,snapshots)
    if args.interrupts:
        proof['interrupts']=interrupts(raw,cuts);print('SHINOBI_EPOCH_ISR '+json.dumps(proof['interrupts']),flush=True)
    if args.lifecycle:
        proof['lifecycle']=lifecycle(raw,image,seeds);print('SHINOBI_EPOCH_LIFECYCLE '+json.dumps({k:v for k,v in proof['lifecycle'].items()if k!='shared'}),flush=True)
    print('SHINOBI_EPOCH_CPU '+json.dumps(dict(passed=True,ROM_SHA256=sha256(image).hexdigest(),
        Main=proof['rows'],fixtures={k:v for k,v in proof['fixtures'].items()if k!='rows'},outputs=0,Mesen=False),separators=(',',':')),flush=True)
