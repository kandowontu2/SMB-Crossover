"""Bounded source CPU qualification of the exact Celeste entry candidate.

Functional APU status/enable/DMC-buffer semantics; no waveform/native timing
claim. Fully decoded current packets remain in memory. No ROM or emulator.
"""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from unittest.mock import patch
import argparse,json
from verify_native_relocation import NesMPU
import plan_celeste_dmc_entry_1225 as P
import study_card_music_bpl_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
KEY='EB8C_Celeste_DMC_entry_CPU_1225'
H=lambda b:sha256(b).hexdigest()
PERIODS=(428,380,340,320,286,254,226,214,190,160,142,128,106,84,72,54)
LENGTH=(10,254,20,2,40,4,80,6,160,8,60,10,14,12,26,14,12,16,24,18,48,20,96,22,192,24,72,26,16,28,32,30)


class Bus:
    def __init__(self,raw,banks):
        self.raw=raw;self.ram=[bytearray(8192)for _ in range(8)];self.ram[5][:]=banks[0];self.ram[6][:]=banks[1]
        self.base=bytearray(65536);self.tags=[254,191,240,255];self.pc=0;self.time=0;self.frame=0;self.events=[];self.all_counts=Counter()
        self.enabled=0;self.length=[0]*4;self.mmc_enabled=0;self.mmc_length=[0,0];self.halt=[False]*4;self.mmc_halt=[False,False]
        self.remaining=0;self.ptr=0xc000;self.buffer=None;self.shift=0;self.bits=8;self.silence=True;self.period=428;self.timer=428
        self.pending=None;self.fetches=0;self.stalls=0;self.level=0;self.starts=0;self.dac_after_start=[];self.stack_writes=[];self.cpu_stack_dead=set();self.cpu_stack_history=set();self.cpu_stack_current=set();self.stack_reads=0;self.irq_push=False
        self[0x0145]=191;self[0x7da1]=240;self[0x6002]=0;self[0x730a]=4;self[0x0771]=1;self[0x72da]=255;self[0x727d]=255
        self.base[:3]=b'abc';self.base[0xde:0xe1]=b'def'
        self.events=[]
    def point(self):
        return self.tags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else -1,self.pc
    def get(self,a):
        if a<0x2000:return self.base[a&2047]
        if 0x6000<=a<0x8000:return self.ram[0][a-0x6000]
        if a>=0x8000:
            tag=self.tags[(a-0x8000)//8192]
            return self.raw[P.off(tag&127,a)]if tag&128 else self.ram[tag&7][a&8191]
        return self.base[a]
    def __getitem__(self,a):
        if not isinstance(a,int):raise AssertionError('No sliced mapped access')
        if a in self.cpu_stack_history:
            assert self.get(self.pc)in(0x68,0x28,0x60,0x40),('Nontransportstackreader',self.point(),hex(a))
            assert a in self.cpu_stack_current,('Stalestackread',self.point(),hex(a))
            self.cpu_stack_current.remove(a);self.stack_reads+=1
        if a==0x4015:
            value=sum(1<<i for i,v in enumerate(self.length)if v)|(16 if self.remaining else 0)
            self.events.append((self.point(),a,value,'read',self.remaining,self.time));return value
        if a==0x5015:
            value=sum(1<<i for i,v in enumerate(self.mmc_length)if v)
            self.events.append((self.point(),a,value,'read',self.remaining,self.time));return value
        return self.get(a)
    def __setitem__(self,a,v):
        assert isinstance(a,int)and 0<=v<256
        if a<0x2000:
            if 0x100<=a<0x200:
                self.stack_writes.append((self.point(),a,v))
                if self.irq_push or self.pc>=0x8000 and self.get(self.pc)in(0x20,0x48,0x08):
                    assert 0x180<=a<=0x1d0,('Stack/publicfieldcollision',self.point(),hex(a))
                    self.cpu_stack_dead.add(a);self.cpu_stack_history.add(a);self.cpu_stack_current.add(a)
            self.base[a&2047]=v;return
        if 0x6000<=a<0x8000:self.ram[0][a-0x6000]=v;return
        if a>=0x8000:
            tag=self.tags[(a-0x8000)//8192];assert not tag&128,('PRGwrite',self.point(),hex(a))
            self.ram[tag&7][a&8191]=v;return
        if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015:
            self.events.append((self.point(),a,v,'write',self.remaining,self.time));self.all_counts[a]+=1
        if a in(0x5114,0x5115,0x5116,0x5117):self.tags[a-0x5114]=v
        if a==0x4010:
            assert not v&0xc0,('Loop/IRQunexpected',self.point(),v);self.period=PERIODS[v&15]
        if a==0x4011:
            if self.remaining or not self.silence or self.buffer is not None:self.dac_after_start.append((self.point(),v,self.remaining,self.time))
            self.level=v&127
        if a==0x4015:
            self.enabled=v&15
            for i in range(4):
                if not v&(1<<i):self.length[i]=0
            if not v&16:self.remaining=0
            elif not self.remaining:
                self.remaining=self.base[0x4013]*16+1;self.ptr=0xc000+self.base[0x4012]*64;self.starts+=1;self.request()
        if a in(0x4000,0x4004,0x400c):self.halt[{0x4000:0,0x4004:1,0x400c:3}[a]]=bool(v&32)
        if a==0x4008:self.halt[2]=bool(v&128)
        if a in(0x4003,0x4007,0x400b,0x400f):
            i=(a-0x4003)//4
            if self.enabled&(1<<i):self.length[i]=LENGTH[v>>3]
        if a==0x5015:
            self.mmc_enabled=v&3
            for i in range(2):
                if not v&(1<<i):self.mmc_length[i]=0
        if a in(0x5000,0x5004):self.mmc_halt[(a-0x5000)//4]=bool(v&32)
        if a in(0x5003,0x5007):
            i=(a-0x5003)//4
            if self.mmc_enabled&(1<<i):self.mmc_length[i]=LENGTH[v>>3]
        self.base[a]=v
    def request(self):
        if self.buffer is None and self.remaining and self.pending is None:self.pending=4
    def advance(self,cycles):
        before=self.stalls
        while cycles:
            step=min(cycles,self.timer,self.pending if self.pending is not None else cycles)
            assert step>0
            self.time+=step;cycles-=step;self.timer-=step
            if self.pending is not None:self.pending-=step
            if self.pending==0:
                if self.remaining:
                    assert self.tags[3]==253,('DMCEmap',self.tags,self.ptr)
                    self.buffer=self.get(self.ptr);self.ptr=0xc000 if self.ptr==0xffff else self.ptr+1
                    self.remaining-=1;self.fetches+=1;self.stalls+=4
                self.pending=None
            if self.timer==0:
                self.timer=self.period
                if not self.silence:
                    if self.shift&1:
                        if self.level<=125:self.level+=2
                    elif self.level>=2:self.level-=2
                    self.shift>>=1
                self.bits-=1
                if not self.bits:
                    self.bits=8;self.silence=self.buffer is None
                    if self.buffer is not None:self.shift=self.buffer;self.buffer=None
                    self.request()
        return self.stalls-before
    def until(self,time):
        assert time>=self.time;self.advance(time-self.time)


def invoke(m,PC=0xf05d,p=0x30,inject=None,bound=100000):
    c=NesMPU(memory=m,pc=PC);c.a,c.x,c.y,c.p,c.sp=73,37,91,p,208
    m.cpu_stack_current=set();m.irq_push=True;c.stPushWord(0x7aff);m.irq_push=False
    m.events=[];m.stack_writes=[];m.cpu_stack_dead=set();start=c.processorCycles;heads=[];injected=False;raw_return=None
    for _ in range(bound):
        if (c.pc,c.sp)==(0x7b00,208):break
        m.pc=c.pc
        if c.pc==0xf0eb:raw_return=(c.a,c.x,c.y,c.p,c.sp)
        if inject is not None and not injected and c.pc==inject:
            before=(c.a,c.x,c.y,c.p,c.sp,c.pc);m.irq_push=True;c.irq();m.irq_push=False;assert c.pc==0x8000
            for n in range(50):
                m.pc=c.pc;c.step()
                if c.pc==before[-1]and c.sp==before[-2]:break
            else:raise AssertionError('IRQreturnbound')
            assert (c.a,c.x,c.y,c.p,c.sp,c.pc)==before;injected=True
        tag=m.point()[0];heads.append((tag,c.pc))
        before=c.processorCycles;assert m.get(c.pc)!=0,('BRK',m.point(),m.tags)
        c.step();stall=m.advance(c.processorCycles-before)
        if stall:c.processorCycles+=stall;m.advance(stall)
    else:raise AssertionError(('callbound',m.point(),m.tags,c.sp))
    assert c.sp==208
    if inject is not None:assert injected
    return dict(cycles=c.processorCycles-start,registers=(c.a,c.x,c.y,c.p,c.sp),raw_return=raw_return,heads=heads)


def observable(m,dead_stack=frozenset()):
    # Page1 contains livequeues/maps/SMC. Onlyaddressesactuallywrittenby
    # genuineJSR/PHA/PHP/IRQ stacktransport belowreturnedSP are dead.
    low=bytes(v for at,v in enumerate(m.base[:0x800])if at not in dead_stack)
    banks=[bytes(b)for b in m.ram];banks[6]=banks[6][:0x1b00]+banks[6][0x1d00:]
    return low,banks,bytes(m.base[0x5c00:0x6000]),m.tags


def events(m):
    return [((tag&127 if tag&128 else tag),pc,a,v)for (tag,pc),a,v,kind,remaining,t in m.events if kind=='write'and(0x4000<=a<=0x4017 or 0x5000<=a<=0x5015)]


def compare(a,b,ra,rb,label,owned=True):
    assert ra['registers']==rb['registers'],('publicregisters',label,ra['registers'],rb['registers'])
    dead=a.cpu_stack_history|b.cpu_stack_history
    assert all(0x180<=at<=0x1d0 for at in dead)
    if observable(a,dead)!=observable(b,dead):
        low=[(at,x,y)for at,(x,y)in enumerate(zip(a.base[:0x800],b.base[:0x800]))if x!=y and at not in dead]
        bank=[(i,at,x,y)for i in range(8)for at,(x,y)in enumerate(zip(a.ram[i],b.ram[i]))if x!=y and not(i==6 and 0x1b00<=at<0x1d00)]
        owners=[(at,[w for w in a.stack_writes if w[1]==at][-1:],[w for w in b.stack_writes if w[1]==at][-1:])for at,x,y in low]
        raise AssertionError(('publicmemory/maps',label,low[:20],bank[:20],owners[:20],a.tags,b.tags))
    ea,eb=events(a),events(b)
    if owned:
        # Exactrole projection only at the three deliberately changed
        # wrapper sites. Core/nativeSFX packet contents retain their order.
        ea=[r for r in ea if not(r[0]==5 and r[1]in(0xaa2e,0xaa33,0xaadc))and not(r[0]==6 and r[1]==0xc126)]
        eb=[r for r in eb if not(r[0]==6 and r[1]in(0xdb1a,0xdb26))]
        # The newownedStopDAC0 replaces theoldnativeDAC0 site.
        eb=[r for r in eb if not(r[0]==6 and r[2]==0x4011)]
    assert [(r[2],r[3])for r in ea]==[(r[2],r[3])for r in eb],('APUpacket',label,ea,eb)
    if ra['raw_return']is not None and rb['raw_return']is not None:
        x,y=ra['raw_return'],rb['raw_return'];assert x[1:3]==y[1:3]and x[4]==y[4]and(x[3]&~0x82)==(y[3]&~0x82),('typedreturn',label,x,y)


def pair(raw,image,banks,revised):
    return Bus(raw,banks),Bus(image,revised)


def pause_hoist(raw,image,obj):
    memories=[]
    for code in(raw,image):
        m=bytearray(65536);m[0xa000:0xc000]=code[P.off(5,0xa000):P.off(5,0xa000)+8192];memories.append(m)
    cases=0
    for length in range(256):
        for buffer in range(256):
            for carry in range(2):
                outputs=[]
                for index,m in enumerate(memories):
                    for at,v in((0x7d8,length),(0x7dd,buffer),(0x7c7,165),(0x7d5,90),
                        (0x100,73),(0x101,83),(0x102,91),(0x103,101),(0x104,109),(0x105,127)):m[at]=v
                    c=NesMPU(memory=m,pc=0xaa89 if index==0 else obj['engine_labels']['PauseDec']);c.a,c.x,c.y,c.p=115,27,91,0x74|carry
                    for _ in range(40):
                        if c.pc==0xaac8:break
                        c.step()
                    else:raise AssertionError(('pauseleafbound',length,buffer,index,hex(c.pc)))
                    outputs.append(((c.a,c.x,c.y,c.p,c.sp),bytes(m[:0x800]),m[0x4015]))
                assert outputs[0]==outputs[1],('pausehoist',length,buffer,carry,outputs[0][0],outputs[1][0])
                cases+=1
    return dict(cases=cases,all_byte_length_and_buffer=True,input_C=[0,1],boundary='AftergenuineAAC5LDY07D5atAAC8',
        same='AXYP/SP/nativeRAM/4015 afterallpausedDEC/expirybranches',scope='Isolatedall-byteprivatepauseleaf proof, notmanufacturedgameplaystateorfullframeadmission.')


def music(raw,image,obj,frames):
    rows=[];worst=0;dmc=0;raw_delta=None
    for role in range(14):
        a,b=pair(raw,image,obj['banks'],obj['revised_banks']);a[0x101+role//7]=b[0x101+role//7]=1<<(role%7)
        digest=sha256();peak=0;starts=0
        for frame in range(frames):
            a.frame=b.frame=frame;ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,('role',role,frame))
            assert sum(e[1]==0x4017 and e[3]=='write'for e in b.events)==1,('Clockcount',role,frame)
            peak=max(peak,rb['cycles']);digest.update(bytes(str([(r[2],r[3])for r in events(b)]),'ascii'))
            assert all(not(v&16)or(tag==6 and pc<0xdb00)for(tag,pc),at,v,kind,n,t in b.events if at==0x4015 and kind=='write')
            if raw_delta is None and ra['raw_return']!=rb['raw_return']:raw_delta=dict(role=role,frame=frame,parent=ra['raw_return'],candidate=rb['raw_return'])
            a.until((frame+1)*29781);b.until((frame+1)*29781)
        assert not any(0xdb00<=point[1]<0xdd00 for point,v,n,t in b.dac_after_start),('ownedDACafterstart',role,b.dac_after_start[:2])
        starts=b.starts;dmc+=starts;worst=max(worst,peak)
        rows.append(dict(role=role,frames=frames,source_song=b.ram[6][0x1e8f],peak_CPU_cycles_with_conservative_DMC_stalls=peak,
            DMC_starts=starts,DMC_fetches=b.fetches,APU_transcript_SHA256=digest.hexdigest()))
        print('MUSIC_ROLE',role,frames,peak,starts,flush=True)
    return dict(rows=rows,worst_CPU_cycles=worst,DMC_starts=dmc,raw_typed_return_delta=raw_delta,
        scope='Decodedvalidcurrentmusicpackets + exactcurrentfullF05D API and8-bankmapper fixture. Onecallerupdateevery29781modeledCPUcycles; noPPU/NMIphaseclaim.')


def routes(raw,image,obj):
    rows=[]
    for menu,kind,command,cue in((8,0,1,1),(8,1,0,0)):
        a,b=pair(raw,image,obj['banks'],obj['revised_banks'])
        for m in(a,b):
            m[0x771]=0;m[0x7307]=menu;m[0x73c9]=66;m[0x73ca]=kind;m[0x73cc]=1;m[0x73cd]=command;m[0x73cf]=cue;m[0x73d0]=0
            if kind:m[0x105]=128
        for frame in range(8):
            ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,('BGM',kind,frame));a.until((frame+1)*29781);b.until((frame+1)*29781)
        rows.append(dict(route='BGMHero66',Kind=kind,frames=8,complete_outer_restore=True))
    for rawid,alt,mode,menu in((0,0,1,0),(0,1,1,0),(8,4,1,0),(0,4,0,2)):
        a,b=pair(raw,image,obj['banks'],obj['revised_banks'])
        for m in(a,b):m[0x6002]=rawid;m[0x730a]=alt;m[0x771]=mode;m[0x7307]=menu
        ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,('foreign',rawid,alt,mode),owned=False)
        rows.append(dict(route='ForeignnativeSoundEngine',raw=rawid,alt=alt,Mode=mode,menu=menu,APU_packets_literal=True))
    return rows


def sfx_pause_stop(raw,image,obj):
    rows=[]
    for channel in(0x105,0x104,0x103):
        values=(1,2,3)if channel==0x103 else(1,2,4,8,16,32,64,128,255)
        for value in values:
            a,b=pair(raw,image,obj['banks'],obj['revised_banks']);a[0x101]=b[0x101]=1
            ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,('SFXinit',channel,value))
            a[channel]=b[channel]=value
            for frame in range(80):
                ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,('SFX',channel,value,frame))
                a.advance(24000);b.advance(24000)
            rows.append(dict(channel=channel,queue=value,frames=80,software_and_remaining_APU_packet_equal=True))
    a,b=pair(raw,image,obj['banks'],obj['revised_banks']);a[0x101]=b[0x101]=1
    for frame in range(324):
        ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,('pause_preroll',frame));a.until((frame+1)*29781);b.until((frame+1)*29781)
    pause=[]
    for command in(1,2):
        a[0x100]=b[0x100]=command
        for frame in range(50):
            native_pause=bool(a.get(0x7c7)or a.get(0x100)==1)
            ra,rb=invoke(a),invoke(b)
            assert ((6,0xdb0c)in rb['heads'])==native_pause
            # Pause route uses retainednativeSndOn andDAC; mapold/newengine
            # PCs differ, while completeorderedregister/valuepackets match.
            compare(a,b,ra,rb,('pause',command,frame),owned=not native_pause)
            a.advance(25000);b.advance(25000)
        pause.append(dict(command=command,PauseModeFlag=b.get(0x7c7),enable=b.enabled,pulse_lengths=b.length[:2]))
    assert b.get(0x7c7)==0 and b.enabled==15 and any(b.length[:2]),('unpause_noenable',pause)
    a[0x101]=b[0x101]=128
    ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,'Stop')
    stop=[e for e in b.events if e[1]==0x4011 and e[3]=='write']
    assert len(stop)==1 and stop[0][2]==0 and b.ram[6][0x1eaa]==0,('Stopphysicalstate',stop,b.tags,b.ram[6][0x1eaa])
    ra,rb=invoke(a),invoke(b);compare(a,b,ra,rb,'AfterStop')
    assert not any(e[1]==0x4011 and e[3]=='write'for e in b.events)
    return dict(SFX=rows,pause_resume=pause,owned_Stop_DAC_once=True,next_inactive_tick_DAC_writes=0)


def irq(raw,image,obj):
    body=raw[P.off(126,0x8000):P.off(126,0x8000)+68]
    assert H(body)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    assert all(raw[P.off(e,0xfffe):P.off(e,0xfffe)+2]==bytes.fromhex('0080')for e in P.ALIASES)
    rows=[]
    # Startatthereadwindow witha callerframe aswhole-entrywouldown. The
    # actualfixedIRQreturnsatthesameinstructionwithallregistersrestored.
    for remaining in(0,1,2):
        for cut in(0xdb1d,0xdb20,0xdb22,0xdb24,0xdb26):
            m=Bus(image,obj['revised_banks']);m.tags=[254,133,6,253];m.pc=cut;m.remaining=remaining;m.enabled=15
            m.base[0x4010]=15;m.base[0x4012]=224;m.base[0x4013]=3;m.period=54;m.timer=1
            c=NesMPU(memory=m,pc=cut);c.a,c.x,c.y,c.p,c.sp=0,37,91,0x30,208
            before=(c.a,c.x,c.y,c.p,c.sp,c.pc);m.events=[];m.irq_push=True;c.irq();m.irq_push=False;assert c.pc==0x8000
            for _ in range(50):
                m.pc=c.pc;c.step()
                if(c.pc,c.sp)==(before[-1],before[-2]):break
            else:raise AssertionError('actualIRQbound')
            assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==before
            assert not any(e[1]in(0x4010,0x4015)and e[3]=='write'for e in m.events)
            assert m.remaining==remaining
            rows.append(dict(remaining=remaining,cut=cut,actual_fixed_IRQ_no_new_start=True))
    return dict(cases=rows,current_IRQ68_SHA256=H(body),I0=True,all7_vector_aliases=True,
        logic='Read1skipswriteevenifDMAfinishes. Read0constant0FcannotrestartorclearunreadbytesunlessanotherCPUwriterstartsDMCbetween; actualI0IRQhasno4010/15write andnoPRGmapchange. DMCloop/IRQbits0boundbyeveryexecutedsourcewrite.',
        nonnested_NMI_scope='ActualNMIphase/reentrybound isnotestablishedbythisfunctionalfixture. NmiDisablesoftflagdoesnotmaskNMI; rootnativeentry/RTIphasewatchremainsrequired.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--frames',type=int,default=384);p.add_argument('--smoke',action='store_true');a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==P.PIN
    obj=P.program(raw);records,archive=P.local_records(raw);image=P.apply(raw,records)
    q=dict(source_only=True,passed=False,Mesen=False,ROM_files=0,new_allocation=False,source_SHA256=H(Path(__file__).read_bytes()),
        plan_source_SHA256=H(Path(P.__file__).read_bytes()),parent_SHA256=P.PIN,candidate_SHA256=H(image),archive=archive,
        hardware_model='Functional4015length/DMCbytesstatusseparatefromenable, retainedsamplebuffer/outputafterdisable, loaded7bitDAC, MMC5lengthstatus, loop/IRQ0. Conservative4CPUstall/get and instruction-boundaryregisterreads; notcycleaccurateAPU/DMA/PPUorwaveform.',
        typed_return_scope='OnlyactualF0E8→F0EBJMPF0CE→PLAA/NZkillacceptedbyroot. Rawreturnrecordretained; nootherpublicA/Pmask.',
        initialized_fixture_scope='ExactF05D/nativeSoundEngine/wrapper executed with8physicalRAMbanks populatedbyindependentlyverifiedcurrentdecode. TypedAPIcallfixtures, notnaturalcontrollerstartup/nativeNMIqualification.',
        projection_correction='Firstsmokeusedtoobroadpage1stackprojection. Itisnotfullpublicmemoryevidence. Currentruncompareslivepage1queues/maps/SMC, excludingonlyactualJSR/PHA/PHP/IRQstackwriteaddresses180..1D0consumedbelowreturnedSP.',checks={})
    q['physical_state_correction']='AfterfullF05DrestoresCshadowF0, DE8F/DEAA debugreads mustusephysicalRAM6, notcurrentCPUmap. PriorStopobserverassertanddiagnosticswereunboundphysicalreads; candidate/CPUcomparisonsunchanged.'
    try:
        q['checks']['routes']=routes(raw,image,obj)
        q['checks']['music']=music(raw,image,obj,2 if a.smoke else a.frames)
        if not a.smoke:
            q['checks']['pause_all_byte_hoist']=pause_hoist(raw,image,obj)
            q['checks']['SFX_pause_Stop']=sfx_pause_stop(raw,image,obj)
            q['checks']['I0_IRQ']=irq(raw,image,obj)
        q['passed']=True;q['smoke_only']=a.smoke
    except BaseException as e:
        q['failure']=repr(e);raise
    finally:
        old=json.loads((a.output/'receipt.json').read_bytes()).get(KEY)
        if old:q['prior_attempt']=dict(source_SHA256=old['source_SHA256'],passed=old['passed'],smoke_only=old.get('smoke_only'),failure=old.get('failure'),checks_completed=list(old['checks']),prior_attempt=old.get('prior_attempt'))
        with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('CELESTE_DMC_ENTRY_CPU',q['passed'],q['candidate_SHA256'],flush=True)


if __name__=='__main__':main()
