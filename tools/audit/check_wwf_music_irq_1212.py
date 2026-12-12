"""WWF continuous-area lifecycle and genuine normal-NMI IRQ observations.

Only this aggregate is written. Original-driver lockstep uses supplied WWF
ROM bytes and actual API inputs. Audio queue/completion/owner fixtures are
explicit; controller actions and controller-earned pause are named separately.
"""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_wwf_continuous_1212 as C
import audit_wrestler_music_1212 as Audit
import check_mario_native_music_1211 as Flat
import check_kirby_joint_irq_1211 as IRQ
import check_parodius_retire_1212 as Ownership

ROOT,H,T,N=C.ROOT,C.H,Flat.T,Flat.N
OUT=ROOT/'build/wwf-music-irq-1212/receipt.json'
PIN='49c43b0fa56d658f24d90db10f95c3d694e3bd48c547862752910734a3b2b5f8'
BASE_TRACE=T.Trace


class Capture(BASE_TRACE):
    last=None
    def run(self,cpu,stop):
        type(self).last=cpu
        return super().run(cpu,stop)


class CPU(Flat.CurrentCPU):
    watch=None;probe=None
    def step(self):
        m=self.memory
        if not isinstance(m,T.AuditBus):return super().step()
        if type(self).watch:type(self).watch(self)
        previous=getattr(m,'wwf_read_context',None);m.wwf_read_context=T.point(self)
        try:return super().step()
        finally:m.wwf_read_context=previous


class Probe:
    def __init__(self,actor,old,new,prg):
        self.actor=actor;self.old=old;self.new=new;self.prg=prg;self.role_raw=None
        self.s=old['symbols'];self.scratch=self.s['WfAudioScratch']&8191;self.state=self.s['WfState']&8191
        self.calls=Counter();self.requests=[];self.pending=None;self.intents=0;self.digest=sha256();self.sfx_plays=0
        self.driver={r['pc']for r in old['instructions']if not 0xa077<=r['pc']<0xa097 and r['pc']<0xbfb1}
        self.selector={r['pc']for r in new['instructions']};self.seen=set();self.IRQ_counts=Counter();self.IRQ_cycles=Counter();self.IRQ_heads=set()
        self.api={self.s['WfAudio_'+format(k,'04X')]:k for k in(0xe22e,0xe249,0xe4de)}
        source_bank=prg[65536:98304];table=self.s['WfAudio_E5E9']-0xa000
        pairs=[(int.from_bytes(source_bank[0x65e9+i:0x65eb+i],'little'),
            int.from_bytes(old['image'][table+i:table+i+2],'little'))for i in range(0,32,2)]
        self.to_native=dict(pairs);self.to_original={b:a for a,b in pairs}
        assert all(self.to_native[a]==b and self.to_original[b]==a for a,b in pairs)
        self.original_table=source_bank[0x65e9:0x6609];self.native_table=old['image'][table:table+32]
        self.scratch_writers={self.s['WfAudio_'+format(pc,'04X')]:(pc,at)for pc,at in
            ((0xe256,7),(0xe31a,7),(0xe5dd,7),(0xe261,8),(0xe34c,8),(0xe3f8,8),(0xe5e2,8))}
        self.ports={}
        bundle=T.W.Symbols.bundle();base=T.W.address(bundle,'GuestNativeApu');enable=T.W.address(bundle,'GuestNativeEnable')
        for r in old['instructions']:
            if r['op']not in('STA','STX','STY'):continue
            at=r.get('operand');mode=r['mode']
            if mode not in('abs','abx','aby'):continue
            if base-16<=at<base+16:self.ports[r['pc']]=(0x4000+at-base,mode,r['op'])
            elif at==enable:self.ports[r['pc']]=(0x4015,mode,r['op'])
            elif at==0x4017:self.ports[r['pc']]=(0x4017,mode,r['op'])
    def identity(self,m):
        role=list.__getitem__(m,0x5fe8)
        if self.role_raw is None:self.role_raw=role
        actual=(N.get(m,'SelectedCharacter'),role,m.ram[2][self.state+0x2b])
        assert actual==(29,self.role_raw,self.actor),('Wrestler identity changed',actual,(29,self.role_raw,self.actor))
    def state_music(self,m):return bytes(m.ram[2][self.state+0x500:self.state+0x5c0])
    def latch(self,m):return m.ram[1][self.scratch]
    def observe(self,c):
        m=c.memory;self.identity(m);tag,pc=T.point(c)
        if self.pending and(pc,c.sp)==self.pending['stop']:
            row=self.pending;src=row['source'];ref=row['cpu']
            assert row['actual']==src.apu,('Original ordered logical APU',row['entry'],row['actual'],src.apu)
            actual=bytes(m.ram[1][self.scratch:self.scratch+9]);expected=bytes(src.m[:9])
            assert actual[0]==row['latch0'],'Original driver modified new raw latch0'
            assert actual[1:7]==expected[1:7],('Original live scratch1..6',row['entry'],actual.hex(),expected.hex())
            assert row['scratch_actual']==row['scratch_expected'],('Typed per-byte scratch7/8 writer trace',row['entry'],row['scratch_actual'],row['scratch_expected'])
            assert actual[7:9]==row['scratch_final'],('Final scratch7/8 from exact writer provenance',row['entry'],actual[7:9],row['scratch_final'])
            assert bytes(m.ram[2][self.state+0x400:self.state+0x800])==bytes(src.m[0x400:0x800]),('Original audio state',row['entry'])
            assert(c.a,c.x,c.y,c.p&0xcf)==(ref.a,ref.x,ref.y,ref.p&0xcf),('Original API physical AXYP',row['entry'])
            self.intents+=len(src.apu)
            for at,v in src.apu:self.digest.update(bytes((at&255,at>>8,v)))
            self.calls[row['entry']]+=1;self.pending=None
        if tag!=1:return
        if pc in self.api:
            assert self.pending is None
            entry=self.api[pc];src=Audit.Source.Bus(self.prg[65536:98304])
            src.m[:10]=m.ram[1][self.scratch:self.scratch+10]
            src.m[0x400:0x800]=m.ram[2][self.state+0x400:self.state+0x800]
            ref=Audit.Driver.NesMPU(memory=src,pc=entry);ref.a,ref.x,ref.y,ref.p,ref.sp=c.a,c.x,c.y,c.p,253;ref.stPushWord(0x7eff)
            scratch_expected=[];scratch_final=bytearray(src.m[7:9])
            for _ in range(100000):
                if ref.pc==0x7f00:break
                pc0=ref.pc;opcode=src.m[pc0];assert opcode,('Original BRK',entry,pc0)
                if opcode==0xb1:
                    ptr=src.m[pc0+1];address=((src.m[ptr]|src.m[(ptr+1)&255]<<8)+ref.y)&65535
                    assert ptr in(4,7)and(0x8018<=address<0x88d7 or 0xe84e<=address<0xf83c),('Original live virtual data pointer',pc0,address)
                if opcode==0x6c:
                    assert src.m[pc0+1:pc0+3]==[7,0]and(src.m[7]|src.m[8]<<8)in self.to_native,'Original closed command jump'
                writer=(src.m[pc0+1]if opcode in(0x85,0x86,0x84)else None);x0=ref.x
                ref.step()
                if writer in(7,8):
                    value=src.m[writer]
                    if pc0 in(0xe5dd,0xe5e2):
                        assert x0<32 and x0%2==0
                        index=x0+(pc0==0xe5e2)
                        assert value==self.original_table[index]
                        value=self.native_table[index]
                    scratch_expected.append((pc0,writer,value));scratch_final[writer-7]=value
            else:raise AssertionError('Original WWF API bound')
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.pending=dict(entry=entry,source=src,cpu=ref,stop=((ret+1)&65535,c.sp+2),actual=[],latch0=m.ram[1][self.scratch],
                scratch_expected=scratch_expected,scratch_actual=[],scratch_final=bytes(scratch_final))
            if entry==0xe249:self.requests.append(m.ram[1][self.scratch+1])
            if entry==0xe4de and any(m.ram[2][self.state+0x500+i]for i in(0x10,0x18,0x1c)):self.sfx_plays+=1
        if self.pending and pc in self.ports:
            at,mode,op=self.ports[pc];at+=c.x if mode=='abx'else c.y if mode=='aby'else 0
            self.pending['actual'].append((at,c.a if op=='STA'else c.x if op=='STX'else c.y))
        if self.pending and pc in self.scratch_writers:
            source_pc,at=self.scratch_writers[pc];self.pending['scratch_actual'].append((source_pc,at,c.a))
    def result(self):
        assert self.pending is None
        return dict(raw_5FE8_role=self.role_raw,calls={hex(k):v for k,v in self.calls.items()},requests=list(self.requests),logical_APU_intents=self.intents,
            logical_APU_SHA256=self.digest.hexdigest(),original_live_scratch1_6_typed_writer_provenance7_8_full_C400_C7FF_and_physical_AXYP_each_API_exact=True,
            raw_latch0_checked_independently=True,authenticated_dispatch_mapping_slots=16,
            active_original_SFX_plays=self.sfx_plays,IRQ_counts=dict(self.IRQ_counts),IRQ_cycles=dict(self.IRQ_cycles),
            IRQ_head_SP_I_states=len(self.seen),IRQ_reached_private_A1_heads=len(self.IRQ_heads))


def frame(m,p,fields=None,irq=False):
    if fields:N.put(m,**fields)
    p.identity(m);seed=N.fork(m)if irq else None;before=p.calls[0xe4de]
    CPU.probe=p;CPU.watch=p.observe
    try:cost=T.normal_nmi(m)
    finally:CPU.watch=None
    assert p.pending is None;p.identity(m);reference=Capture.last
    if irq:
        def watch(c):
            p.identity(c.memory);tag,pc=T.point(c)
            if tag!=1 or pc not in p.driver|p.selector:return
            key=(tag,pc,c.sp,bool(c.p&4))
            if key in p.seen:return
            p.seen.add(key);p.IRQ_heads.add(pc)
            if c.p&4:
                regs=T.regs(c);clock=c.processorCycles;c.irq();assert T.regs(c)==regs and c.processorCycles==clock
                p.IRQ_counts['masked']+=1;return
            for pending in(0,128):
                CPU.watch=None
                try:cycles,_=IRQ.vector(c,pending,reference)
                finally:CPU.watch=watch
                p.IRQ_counts['IRQ_'+str(pending)]+=1;p.IRQ_cycles[cycles]+=1
        CPU.watch=watch
        try:T.normal_nmi(seed)
        finally:CPU.watch=None
        assert T.J.state(seed)==T.J.state(m)
    return p.calls[0xe4de]-before,cost


def lifecycle(image,name,old,new,prg):
    CPU.watch=None;p=Probe(C.NAMES.index(name),old,new,prg);m=T.Q.P.start(image,name);p.identity(m)
    assert p.latch(m)==C.THEMES[p.actor]and(m.ram[1][p.scratch+1]>>3)-1==p.latch(m)
    areas=[]
    for i,bit in enumerate((1,2,4,8,16)):
        expected=C.TRACKS[p.actor][i];prior=p.latch(m);before=p.calls[0xe249]
        assert frame(m,p,dict(AreaMusicQueue=bit,EventMusicQueue=0,NoiseSoundQueue=1),irq=True)[0]==1
        assert p.latch(m)==expected and(m.ram[1][p.scratch+1]>>3)-1==expected
        assert p.calls[0xe249]-before==(prior!=expected),'Changed area initializes once; identical song continues'
        before=p.calls[0xe249];assert frame(m,p,dict(AreaMusicQueue=bit,EventMusicQueue=0),irq=True)[0]==1
        assert p.calls[0xe249]==before,'Explicit same-area request restarted music'
        for _ in range(2):assert frame(m,p)[0]==1
        areas.append(dict(bit=bit,request=expected,same_request_continuous=True))
    # Intro/Star/Silence and every event bit retain the selected song.
    selected=p.latch(m);unsupported=[]
    for field,bit in [('AreaMusicQueue',32),('AreaMusicQueue',64),('AreaMusicQueue',128)]+[('EventMusicQueue',1<<i)for i in range(8)]:
        before=len(p.requests);assert frame(m,p,dict(AreaMusicQueue=0,EventMusicQueue=0)|{field:bit})[0]==1
        assert p.latch(m)==selected and all(k==selected for k in p.requests[before:])
        unsupported.append(dict(field=0 if field=='AreaMusicQueue'else 1,bit=bit,request=selected))
    # Declare only the four original music-channel completion bytes. Actual
    # actor/SFX state and the selected raw latch stay unchanged.
    for i in(0,4,8,12):m.ram[2][p.state+0x500+i]=0
    before=p.calls[0xe249];assert frame(m,p,irq=True)[0]==1
    assert p.calls[0xe249]==before+1 and p.requests[-1]==selected
    # Genuine controller actions; the source frame itself enqueues actor SFX.
    old_pending=N.get(m,'WfCuePending');old_sfx=p.sfx_plays
    CPU.watch=p.observe
    try:
        for pad in(0,64,0,128,0,0):T.B.main_step(m,pad)
    finally:CPU.watch=None
    p.identity(m);controller_SFX=dict(cue_pending_before=old_pending,cue_pending_after=N.get(m,'WfCuePending'),
        original_SFX_plays=p.sfx_plays-old_sfx)
    # Natural Start edge pause/resume, not a staged pause flag.
    CPU.watch=p.observe
    try:T.B.main_step(m,16)
    finally:CPU.watch=None
    assert N.get(m,'GamePauseStatus')&1
    before=p.calls[0xe4de];held=p.state_music(m);latch=p.latch(m)
    for _ in range(5):assert frame(m,p,irq=True)[0]==0
    assert p.calls[0xe4de]==before and p.state_music(m)==held and p.latch(m)==latch
    CPU.watch=p.observe
    try:
        for _ in range(45):T.B.main_step(m,0)
        assert p.calls[0xe4de]==before and p.state_music(m)==held and p.latch(m)==latch
        T.B.main_step(m,16);T.B.main_step(m,0)
    finally:CPU.watch=None
    assert not N.get(m,'GamePauseStatus')&1 and p.latch(m)==latch,('Controller resume after natural debounce',N.get(m,'GamePauseStatus'),p.latch(m),latch)
    assert frame(m,p,irq=True)[0]==1
    assert p.IRQ_counts['IRQ_0']and p.IRQ_counts['IRQ_128']and set(p.IRQ_cycles)=={120}
    return dict(passed=True,name=name,actor=p.actor,genuine_cold_menu_Start=True,areas=areas,unsupported_cues=unsupported,
        declared_four_channel_completion_restarts_selected_latch=True,controller_actions=controller_SFX,
        controller_pause_five_held_NMIs_45_released_Main_and_resume=True,identity_unchanged=True,source=p.result())


def main():
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,rows=[])
    if OUT.exists():
        previous=json.loads(OUT.read_bytes());q['prior_failures']=previous.get('prior_failures',[])
        if previous.get('failure'):q['prior_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=previous['failure']))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw and H(image)==PIN
        old=C.Packet.source_program();new=C.program();prg=Audit.Source.raw()
        latch=old['symbols']['WfAudioScratch'];writers=[]
        for r in old['instructions']:
            if r['op']in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')and r.get('operand')==latch:writers.append(r['pc'])
        assert not writers,'Original driver overwrites raw latch scratch0'
        before=Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),bindings=before,raw_latch_original_writers=writers,
            packet_edits=[dict(PC=pc,bytes=len(after))for pc,prior,after in new['rows']],fixed_IRQ=IRQ.fixed(raw,image));save()
        original_get=T.AuditBus.__getitem__
        def get(m,at):
            context=getattr(m,'wwf_read_context',None);probe=CPU.probe
            if isinstance(at,int)and context and probe and 0xa7ac<=at<0xa7b2 and m.rawtags[1]==1:
                tag,pc=context
                assert tag!=1 or pc not in probe.driver,('Original driver read relocated theme table sourceE900',pc,at)
            return original_get(m,at)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            stack.enter_context(patch.object(T,'Trace',Capture));stack.enter_context(patch.object(IRQ,'CPU',CPU));stack.enter_context(patch.object(T.AuditBus,'__getitem__',get))
            for name in C.NAMES:
                q['running']=name;save();q['rows'].append(lifecycle(image,name,old,new,prg));save()
                print('WWF_MUSIC_IRQ_PASS '+name,flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.pop('running',None);q.update(passed=True,bindings_unchanged_at_end=True,
            scope='Six genuine starts and explicit area/event/completion audio APIs, actual controller SFX attempts and pause/resume; actual selector/driver I-state IRQ cuts with all-ZP/full resumed-NMI comparison. No full tune recurrence, second NMI, native Mesen, DMA timing or full-stage claim.')
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:CPU.watch=CPU.probe=None;q['writer_stopped']=True;save();print('WWF_MUSIC_IRQ_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
