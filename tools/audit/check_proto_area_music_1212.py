"""Strict mapped Proto music checks; one aggregate, no emulator/ROM output."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
from py65.devices.mpu6502 import MPU
import compose_proto_area_music_1212 as C
import check_ff_joint_host_addon_v2_1211 as V

T=V.Frozen.T
CPU=V.Frozen.CPU
ROOT=C.ROOT
OUT=ROOT/'build/proto-area-music-1212/receipt.json'
SIZES=T.SIZES


class Recorder:
    def __init__(self):
        self.tick=0;self.queues=[];self.plays=Counter();self.hardware=sha256();self.hardware_writes=0
    def write(self,at,value):
        if 0x4000<=at<=0x4015 or 0x5000<=at<=0x5007 or at==0x5015:
            self.hardware.update(bytes((at&255,at>>8,value&255)));self.hardware_writes+=1
    def hardware_result(self):return [self.hardware_writes,self.hardware.hexdigest()]
    def reset_hardware(self):self.hardware=sha256();self.hardware_writes=0
    def watch(self,c):
        tag,pc=T.point(c)
        if tag not in (0x89,0xc0):return
        if pc==0xa003:
            self.queues.append([self.tick,tag,c.a])
            assert len(self.queues)<1024
        if pc==0xa000:self.plays[tag]+=1


class Bus(T.AuditBus):
    def __setitem__(self,at,value):
        if isinstance(at,int) and CPU.recorder:CPU.recorder.write(at,value)
        return super().__setitem__(at,value)


def cfg(raw,roots):
    todo=list(roots);heads={};edges=[]
    while todo:
        pc=todo.pop()
        if pc in heads:continue
        assert 0xd368<=pc<0xdb46,('Private C65 code domain',hex(pc))
        op=raw[C.off(pc)];name,mode=MPU.disassemble[op]
        assert name not in ('???','BRK'),(hex(pc),name)
        size=SIZES[mode];data=raw[C.off(pc):C.off(pc)+size]
        value=data[1] if size==2 else int.from_bytes(data[1:],'little') if size==3 else None
        heads[pc]=dict(name=name,mode=mode,size=size,value=value)
        destinations=[]
        if mode=='rel':destinations=[pc+size,pc+size+(value if value<128 else value-256)]
        elif name=='JSR':
            destinations=[pc+size]
            if 0xd368<=value<0xdb46:destinations.append(value)
        elif name=='JMP':
            assert mode=='abs'
            if 0xd368<=value<0xdb46:destinations=[value]
        elif name not in ('RTS','RTI'):destinations=[pc+size]
        for target in destinations:edges.append((pc,target));todo.append(target)
    return heads,edges


def layout(raw,image):
    p=C.program();begin,end=p['save_span']
    roots=[p['symbols'][name] for name in ('Update','RushBegin','RushEnd')]
    before,oldedges=cfg(raw,roots);after,newedges=cfg(image,roots)
    external=[(pc,target) for pc,target in oldedges if not begin<=pc<end and begin<=target<end]
    assert external==[(begin-2,begin)],external
    # All named old compiled symbols inside the changed block are absent;
    # its public SaveZp name remains seven bytes before this block.
    b=p['bundle'];names=[]
    for name,s in b['syms'].items():
        if 'seg' not in s:continue
        try:pc=C.W.address(b,name);at=C.W.location(b,name)
        except (KeyError,ValueError):continue
        if (at-16)//8192==65 and begin<=pc<end:names.append(name)
    assert not names,names
    rawleads=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            if data[i] in (0x20,0x4c) and begin<=int.from_bytes(data[i+1:i+3],'little')<end:
                rawleads.append([bank,i,data[i:i+3].hex()])
    # These are untyped byte leads (including score/graphics), not executed
    # references. The actual private CFG has no branch/call into the interior.
    changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b]
    assert changed and all((i-16)//8192==65 for i in changed)
    assert image[C.off(0xda34):C.off(0xe000)]==raw[C.off(0xda34):C.off(0xe000)]
    assert all(image[16+bank*8192:16+(bank+1)*8192]==raw[16+bank*8192:16+(bank+1)*8192] for bank in (9,11,12,64))
    tracks=bytes(image[C.off(p['symbols']['ProtoTracks']):C.off(p['symbols']['ProtoTracks'])+11])
    assert tracks==bytes.fromhex('01020303020303010201f0')
    source=(ROOT/'src/protoman_native_audio.inc').read_text().split('.endproc',1)[0]
    assert source.count('SaveZp:')==1 and source.count('Continue:')==1
    assert rawleads==[[21,7626,'4c88d4'],[36,5298,'4c83d4'],[97,5242,'2093d4'],[97,5547,'2093d4']],rawleads
    flare_lo=C.W.location(b,'BillFlareLate23')
    flare_source=(ROOT/'src/bill_flare_lifetime.inc').read_text().split('BillFlareLate23:',1)[1].split('BillFlareLate24:',1)[0]
    flare=bytes(int(value.strip(),0) for line in flare_source.splitlines() if line.strip().startswith('.byte')
                for value in line.split('.byte',1)[1].split(','))
    assert len(flare)==1024 and raw[flare_lo:flare_lo+1024]==flare
    assert flare_lo<=16+21*8192+7626<flare_lo+1024
    assert C.W.location(b,'SophiaFindTarget::NoAdd')+9==16+36*8192+5298
    assert C.W.address(b,'SophiaFindTarget::SquareBit')==0xd483
    for label,offset in (('RdaNB47A',5242),('RdaNB5AB',5547),('RdaNB493',5267)):
        assert C.W.location(b,label)==16+97*8192+offset
    return dict(passed=True,changed_bytes=len(changed),changed_bank=65,
                old_CFG_heads=len(before),new_CFG_heads=len(after),old_incoming_edges=external,
                no_exported_interior_symbols=True,raw_untyped_absolute_leads=rawleads,
                raw_lead_classification=['C21:1DCA is within the literal 1024-byte BillFlareLate23 data record.',
                    'C36:D4B2 is SophiaFindTarget NoAdd+9 JMP SquareBit at C36:D483, in its own unchanged C-window bank; it does not target C65.',
                    'C97:D47A and D5AB are RdaNB47A/RdaNB5AB JSR RdaNB493 at C97:D493 in their own unchanged C-window bank; they do not target C65.'],
                old_tail_art_data_and_helpers_literal=True,MM2_MM3_and_Mega_banks_literal=True,
                assembly=p['assembly'],ranges=[dict(PC=r['PC'],bytes=len(r['before']),role=r['role'],
                    old=r['before'].hex(),new=r['after'].hex()) for r in p['rows']])


def tick(m,recorder,**fields):
    CPU.recorder=recorder
    if fields:T.N.put(m,**fields)
    T.clear(m);recorder.tick+=1
    return T.normal_nmi(m)


def audio(m):
    b=m.bundle
    get=lambda n:T.W.address(b,n)
    return (T.peek(m,get('Mm2AudioRam'),get('Mm2AudioRam')+128),
            T.peek(m,get('Mm3AudioRam'),get('Mm3AudioRam')+128),
            T.peek(m,get('Mm2AudioZp'),get('Mm2AudioZp')+0x36),
            T.peek(m,get('Mm3AudioZp'),get('Mm3AudioZp')+0x36),
            T.peek(m,get('GuestNativeApu'),get('GuestNativeApu')+16),
            tuple(T.N.get(m,n) for n in ('GuestNativeEnable','GuestCombinedEnable','GuestMixMask')))


def handoff(raw,image):
    models=[];rs=[]
    for code in (raw,image):
        r=Recorder();CPU.recorder=r
        models.append(T.Q.P.start(code,'PROTO MAN'));rs.append(r)
    peaks=[0,0];ticks=0
    while True:
        if T.N.get(models[1],'MmAudioCurrentSong')==1 and T.N.get(models[1],'ProtoAudioState')==2:break
        assert ticks<1600,('Whistle failed to hand off',T.N.get(models[1],'MmAudioCurrentSong'))
        for side,(m,r) in enumerate(zip(models,rs)):
            peaks[side]=max(peaks[side],tick(m,r))
        a,b=models
        assert T.J.state(a)==T.J.state(b),('Unchanged whistle/ground complete state',ticks)
        assert a.joint_io_writes==b.joint_io_writes and a.joint_reads==b.joint_reads
        ticks+=1
        if ticks%200==0:print('PROTO_WHISTLE',ticks,flush=True)
    assert rs[0].queues==rs[1].queues and rs[0].plays==rs[1].plays
    assert T.J.state(models[0])==T.J.state(models[1]),'Complete cold handoff state'
    assert rs[0].hardware_result()==rs[1].hardware_result(),('Complete cold whistle APU hardware',rs[0].hardware_result(),rs[1].hardware_result())
    assert all(tag==0xc0 for t,tag,request in rs[1].queues)
    requests=[r[2] for r in rs[1].queues]
    assert 1 in requests and requests[-1]==2,requests
    return models[1],dict(passed=True,paired_post_cold_ticks=ticks,source_queue_requests=rs[1].queues,
        play_counts=dict(rs[1].plays),NMI_peak=peaks,whistle_and_actual_ending_handoff_exact=True,
        complete_cold_hardware=rs[1].hardware_result(),
        no_early_MM2_playback=True)


def areas(seed):
    cases=[];hashes=[]
    for name,queue,role,engine,request in (('ground',1,1,3,2),('water',2,3,2,7),
            ('cave',4,2,2,0),('castle',8,4,2,11),('sky',16,5,3,3)):
        m=T.N.fork(seed);r=Recorder();tick(m,r,AreaMusicQueue=queue,EventMusicQueue=0)
        assert T.N.get(m,'MmAudioCurrentSong')==role and T.N.get(m,'MmAudioEngine')==engine
        expected_tag=0x89 if engine==2 else 0xc0
        assert any(tag==expected_tag and value==request for _,tag,value in r.queues),(name,r.queues)
        if engine==2:
            assert [value for _,tag,value in r.queues if tag==0xc0]==[0xf0]
        digest=sha256();costs=[]
        for frame in range(128):
            costs.append(tick(m,r))
            at=T.W.address(m.bundle,'GuestNativeApu')
            for index in (2,3,6,7,10,11,14):digest.update(bytes((index,m[at+index])))
        hashes.append(digest.hexdigest())
        cases.append(dict(name=name,area_queue=queue,role=role,engine=engine,source_request=request,
                    queues=r.queues,plays=dict(r.plays),pitch_SHA256=hashes[-1],
                    post_handoff_ticks=128,NMI_peak=max(costs)))
    assert len(set(hashes))==5,hashes
    return dict(passed=True,cases=cases,five_distinct_post_whistle_pitch_sequences=True)


def sfx(seed):
    rows=[]
    for role,queue in ((2,4),(3,2),(4,8)):
        proto=T.N.fork(seed);mega=T.N.fork(seed);pr=Recorder();mr=Recorder()
        T.N.put(mega,ProtoVariant=0)
        for m,r in ((proto,pr),(mega,mr)):
            tick(m,r,AreaMusicQueue=queue,EventMusicQueue=0)
            for _ in range(8):tick(m,r)
        left,right=audio(proto),audio(mega)
        assert left==right,('MM2 source/oracle audio state',role,
            [(section,[(i,a,b) for i,(a,b) in enumerate(zip(x,y)) if a!=b][:12])
             for section,(x,y) in enumerate(zip(left,right)) if x!=y])
        # Existing Mega Man's actual MM2+MM3-SFX path is the independent host
        # oracle. Both execute identical literal C9/MM2 and C64/C11 MM3 code.
        cases=0
        for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
            for bit in range(8):
                pr.reset_hardware();mr.reset_hardware()
                for m,r in ((proto,pr),(mega,mr)):
                    tick(m,r,**{field:1<<bit});tick(m,r)
                # C64 and C11 keep bank-specific MM3 private data pointers.
                # Compare the full MM2 state and actual ordered hardware APU.
                assert audio(proto)[:1]+audio(proto)[2:3]==audio(mega)[:1]+audio(mega)[2:3],('MM2 full state',role,field,bit)
                assert pr.hardware_result()==mr.hardware_result(),('MM2+MM3 ordered hardware APU',role,field,bit,pr.hardware_result(),mr.hardware_result())
                cases+=1
        rows.append(dict(role=role,queue=queue,SFX_bits=cases,actual_Mega_MM2_MM3_audio_oracle_exact=True,
                         proto_queues=pr.queues,mega_queues=mr.queues))
    return dict(passed=True,rows=rows)


def controls(seed):
    m=T.N.fork(seed);r=Recorder();tick(m,r,AreaMusicQueue=2)
    saved=audio(m);plays=dict(r.plays)
    for _ in range(8):tick(m,r,GamePauseStatus=1)
    assert dict(r.plays)==plays
    tick(m,r,AreaMusicQueue=4)
    assert T.N.get(m,'MmAudioDesiredSong')==2 and dict(r.plays)==plays
    tick(m,r,GamePauseStatus=0)
    assert T.N.get(m,'MmAudioCurrentSong')==2 and T.N.get(m,'MmAudioEngine')==2
    tick(m,r,EventMusicQueue=64)
    assert T.N.get(m,'MmAudioCurrentSong')==8 and T.N.get(m,'MmAudioEngine')==3
    hurry_ticks=0
    while T.N.get(m,'MmAudioHurryTimer'):
        assert hurry_ticks<166
        tick(m,r);hurry_ticks+=1
    assert T.N.get(m,'MmAudioCurrentSong')==2 and T.N.get(m,'MmAudioEngine')==2
    events=[]
    for bit in range(8):
        tick(m,r,EventMusicQueue=1<<bit)
        events.append([bit,T.N.get(m,'MmAudioCurrentSong'),T.N.get(m,'MmAudioEngine')])
        assert T.N.get(m,'MmAudioEngine')==3
        tick(m,r)
    plays=dict(r.plays);tick(m,r,OperMode=0)
    assert dict(r.plays)==plays,'Proto playback stops in title mode'
    return dict(passed=True,pause_ticks=8,deferred_cave_resume=True,event_roles=events,
                all_events_return_to_MM3=True,hurry_ticks=hurry_ticks,hurry_returns_to_MM2_cave=True,
                title_stops_Proto_playback=True,title_final_shared_enable=T.N.get(m,'GuestNativeEnable'))


def run():
    raw=C.ROM.read_bytes();image=C.compose(raw);assert C.inverse(image)==raw
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,captures=0,
        parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),stages={},
        negative_prior=dict(candidate_SHA256='c5585ba34aba31cf31d1b1812fd5905b7e5116a667c031dfb9f5fa5cd1758359',
            finding='Repeated MM3 F0 reset changed saved C3 (12 versus established MM2-host 2). Revised constructor skips the second MM3 music request and preserves the complete ProtoTracks table; no scratch masking is used for the quiet MM2 host comparison.'),
        bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
                  (__file__,C.__file__,V.__file__,V.Frozen.__file__,ROOT/'src/protoman_native_audio.inc',
                   ROOT/'src/protoman_audio_kernel.inc',ROOT/'src/megaman_audio.s',ROOT/'audio/megaman2/imported.s',
                   ROOT/'src/bill_flare_lifetime.inc',ROOT/'src/sophia_math.s',ROOT/'src/rogue_dawn_audio_scheduled_native_v5.inc')})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    def stage(name,value):q['stages'][name]=value;save();print('PROTO_AREA',name,flush=True)
    try:
        stage('layout',layout(raw,image))
        with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            seed,proof=handoff(raw,image);stage('whistle_handoff',proof)
            stage('five_areas',areas(seed))
            stage('SFX_oracle',sfx(seed))
            stage('controls',controls(seed))
        assert C.ROM.read_bytes()==raw
        assert all(C.H(Path(p).read_bytes())==h for p,h in q['bindings'].items())
        q.update(passed=True,scope='Mapped current-image source execution; actual initial whistle handoff, five late pitch windows, 72 SFX/oracle cases, pause/events/title. No native cadence/audio-output qualification.')
    except BaseException as e:
        q['failure']=repr(e);raise
    finally:CPU.recorder=None;save()


if __name__=='__main__':run()
