"""Actual private WWF updater/source lockstep and song-ending restarts.

One numeric receipt. Authenticated candidate packet and supplied original
driver remain in memory. This is an audio-API fixture, not a full NMI/native
or controller-earned room claim. Root owns those separate checks.
"""
from collections import Counter
from hashlib import sha256
import inspect
import json
from pathlib import Path
import traceback

import compose_wwf_continuous_1212 as C
import check_shared_wwf_readmapped_extent_1203 as Extent
import audit_wrestler_music_1212 as Audit
from verify_native_relocation import NesMPU

ROOT,H=C.ROOT,C.H
OUT=ROOT/'build/wwf-track-1212/receipt.json'
PIN='49c43b0fa56d658f24d90db10f95c3d694e3bd48c547862752910734a3b2b5f8'
DISPLACED=(0xa7ac,0xa7b2)


def graph(raw):
    # Re-run the complete old immutable data grammar with an additional
    # assertion at its actual virtual-to-linked read mapping. No old file is
    # edited; the existing graph still supplies all other source assertions.
    source=inspect.getsource(Extent.qualify)
    old='reads.add(addr);mapped.add(physical);max_y=max(max_y,y)'
    new=old+'\n        assert not 0xa7ac<=physical<0xa7b2, ("Displaced source data", hex(addr), hex(physical))'
    assert source.count(old)==1;namespace=dict(Extent.__dict__)
    exec(compile(source.replace(old,new),str(Path(__file__))+':source-graph','exec'),namespace)
    q=namespace['qualify'](raw)
    return dict(passed=True,graph_states=q['graph_states'],source_reads=q['read_addresses'],
        source_themes=list(Audit.THEMES),SFX_entries=13,displaced_linked=list(DISPLACED),
        displaced_original=[0xe900,0xe906],displaced_reads=0,
        original_source_graph_SHA256=H(source.encode()))


def source_call(memory,pc,c):
    original=NesMPU(memory=memory,pc=pc)
    original.a,original.x,original.y,original.p,original.sp=c.a,c.x,c.y,c.p,224
    original.stPushWord(0x5aff);memory.apu=[]
    for _ in range(30000):
        if(original.pc,original.sp)==(0x5b00,224):break
        memory.executing_pc=original.pc;memory.executing_x=original.x
        assert memory.m[original.pc];original.step()
    else:raise AssertionError('Supplied source call bound')
    return original,tuple(memory.apu)


class Original(Audit.Source.Bus):
    def __init__(self,bank):
        super().__init__(bank);self.writers={}
    def __setitem__(self,address,value):
        if address in(7,8):self.writers[address]=(self.executing_pc,self.executing_x,value)
        return super().__setitem__(address,value)


class Bus(list):
    def __init__(self,a1,c2,c3,sy):
        super().__init__([0]*65536);self.a1=bytearray(a1);self.c2=bytearray(c2);self.c3=bytearray(c3)
        self.sy=sy;self.C=2;self.events=[];self.capture=False;self.writers={}
        self.a1[sy['WfAudioScratch']&8191:(sy['WfAudioScratch']&8191)+10]=bytes(10)
        self.c2[0x500:0x5c0]=bytes(192)
        self.a1[sy['WfAudioSavedP']&8191]=0x31
        list.__setitem__(self,3,0xa5);list.__setitem__(self,4,0x5a)
    def __getitem__(self,address):
        if isinstance(address,int):
            if 0xa000<=address<0xc000:return self.a1[address&8191]
            if 0xc000<=address<0xe000:return(self.c2 if self.C==2 else self.c3)[address&8191]
        return list.__getitem__(self,address)
    def __setitem__(self,address,value):
        value&=255
        if 0xa000<=address<0xc000:
            assert self.sy['WfAudioScratch']<=address<self.sy['WfAudioScratch']+10,('Unexpected A1 write',hex(address))
            if address in(self.sy['WfAudioScratch']+7,self.sy['WfAudioScratch']+8):
                self.writers[address-self.sy['WfAudioScratch']]=(self.executing_pc,self.executing_x,value)
            self.a1[address&8191]=value;return
        if 0xc000<=address<0xe000:
            assert self.C==2 and 0x500<=(address&8191)<0x5c0,('Non-audio C2 write',self.C,hex(address))
            self.c2[address&8191]=value;return
        if address==0x5116:self.C=value;assert value==3
        if self.capture:
            apu=self.sy['GuestNativeApu']
            if apu<=address<apu+16:self.events.append((0x4000+address-apu,value))
            elif 0x4000<=address<=0x4017:self.events.append((address,value))
        return list.__setitem__(self,address,value)


class Oracle:
    def __init__(self,m,prg,sy):
        self.m=m;self.sy=sy;self.original=Original(prg[65536:98304]);self.projected=Counter()
        self.source_dispatch=prg[65536+0x65e9:65536+0x6609]
        at=sy['WfAudio_E5E9']&8191;self.linked_dispatch=bytes(m.a1[at:at+32])
        self.pending=None;self.calls=Counter();self.requests=[];self.intents=0;self.digest=sha256()
        self.readmapped=0;self.readmapped_addresses=set();self.minimum=255
        self.entries={sy['WfAudio_E22E']:('Boot',0xe22e),sy['WfAudio_E249']:('InitTrack',0xe249),sy['WfAudio_E4DE']:('Play',0xe4de)}
    def compare_state(self):
        m=self.m;s=self.sy['WfAudioScratch']&8191
        scratch=bytes(m.a1[s+1:s+9]);expected=bytearray(self.original.m[1:9])
        for byte,source_pc in((7,0xe5dd),(8,0xe5e2)):
            writer=self.original.writers.get(byte)
            if writer and writer[0]==source_pc:
                target=m.writers[byte];index=writer[1]
                assert target[0]==self.sy['WfAudio_%04X'%source_pc]and target[1]==index
                assert 0<=index<=30 and not index&1
                index+=byte==8
                assert expected[byte-1]==self.source_dispatch[index]
                assert scratch[byte-1]==self.linked_dispatch[index]
                expected[byte-1]=self.linked_dispatch[index];self.projected[byte]+=1
        assert scratch==expected,('Original live scratch byte projection',scratch.hex(),expected.hex(),self.original.writers,m.writers)
        assert m.c2[0x500:0x5c0]==bytes(self.original.m[0x500:0x5c0]),'Complete original192-byte channel RAM'
        apu=self.sy['GuestNativeApu']
        assert bytes(list.__getitem__(m,slice(apu,apu+16)))==bytes(self.original.m[0x4000:0x4010]),'Original16 register buffer'
    def watch(self,c):
        m=self.m;m.executing_pc=c.pc;m.executing_x=c.x;self.minimum=min(self.minimum,c.sp)
        if self.pending and(c.pc,c.sp)==self.pending['stop']:
            p=self.pending;actual=tuple(m.events)
            assert actual==p['events'],('Ordered source register intents',p['kind'],actual,p['events'])
            ref=p['source_cpu'];assert(c.a,c.x,c.y,c.p&0xcf)==(ref.a,ref.x,ref.y,ref.p&0xcf),'Original AXYP'
            assert bytes(list.__getitem__(m,slice(3,5)))==p['R0R1']
            assert bytes(list.__getitem__(m,slice(0x15a,0x17b)))==p['SMC']
            assert bytes(list.__getitem__(m,slice(0x101+p['SP'],0x200)))==p['live']
            self.compare_state();self.calls[p['kind']]+=1;self.intents+=len(actual)
            for at,v in actual:self.digest.update(bytes((at&255,v)))
            self.pending=None;m.capture=False
        if c.pc==self.sy['WfAudioReadMapped']:
            addr=(list.__getitem__(m,3)|(list.__getitem__(m,4)<<8))+c.y;addr&=65535
            assert not DISPLACED[0]<=addr<DISPLACED[1],('Actual ReadMapped entered moved table',hex(addr))
            self.readmapped+=1;self.readmapped_addresses.add(addr)
        if c.pc in self.entries:
            assert self.pending is None
            kind,source_pc=self.entries[c.pc]
            if kind=='InitTrack':
                request=m.a1[(self.sy['WfAudioScratch']&8191)+1]
                assert request in Audit.THEMES,('Unnamed original request',request)
                self.requests.append(request);self.original.m[1]=request
            ref,events=source_call(self.original,source_pc,c)
            ret=list.__getitem__(m,0x101+c.sp)|list.__getitem__(m,0x102+c.sp)<<8
            self.pending=dict(kind=kind,stop=((ret+1)&65535,c.sp+2),events=events,source_cpu=ref,
                R0R1=bytes(list.__getitem__(m,slice(3,5))),SMC=bytes(list.__getitem__(m,slice(0x15a,0x17b))),
                SP=c.sp,live=bytes(list.__getitem__(m,slice(0x101+c.sp,0x200))))
            m.events=[];m.capture=True
    def frame(self,queue=0):
        m=self.m;m.C=2;list.__setitem__(m,self.sy['CurrentBankC'],2)
        list.__setitem__(m,self.sy['AreaMusicQueue'],queue)
        dirty=self.sy['GuestNativeDirty'];list.__setitem__(m,slice(dirty,dirty+16),bytes(16))
        c=NesMPU(memory=m,pc=self.sy['WfAudioNativeEntry']);c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,224
        before=self.calls['InitTrack'];clock=self.calls['Play'];identity=m.c2[0x2b]
        for _ in range(40000):
            self.watch(c)
            if(c.pc,c.sp)==(self.sy['WfAudioFinishC'],224):break
            assert 0xa000<=c.pc<0xbff8 and(m.C==2 or m.C==3 and c.pc==self.sy['WfReturn']+8),('Driver updater escaped',hex(c.pc),m.C)
            assert m[c.pc];c.step()
        else:raise AssertionError('Driver updater bound')
        assert self.pending is None and m.C==3 and list.__getitem__(m,self.sy['CurrentBankC'])==3
        assert m.c2[0x2b]==identity,'Constructed wrestler identity unchanged'
        assert self.calls['Play']==clock+1
        self.compare_state()
        # This is the existing caller's queue-clear operation at FinishC.
        list.__setitem__(m,self.sy['AreaMusicQueue'],0)
        return self.calls['InitTrack']-before
    def done(self):return not any(self.m.c2[0x500+i]for i in(0,4,8,12))
    def force_done(self):
        for i in(0,4,8,12):self.m.c2[0x500+i]=self.original.m[0x500+i]=0
    def result(self):
        return dict(calls=dict(self.calls),intents=self.intents,ordered_source_SHA256=self.digest.hexdigest(),
            actual_ReadMapped_reads=self.readmapped,unique_ReadMapped_addresses=len(self.readmapped_addresses),
            displaced_ReadMapped_reads=0,minimum_SP=self.minimum,all_live_source_scratch_channel_RAM_and_register_buffer_exact=True,
            bank_specific_dispatch_byte_projections=dict(self.projected),all_other_scratch_bytes_literal=True)


def main():
    q=dict(passed=False,source_only=True,Mesen=False,Git=False,ROM_files=0,Downloads_writes=0,natural=[],forced=[],queue_masks=[])
    if OUT.exists():
        prior=json.loads(OUT.read_bytes())
        if prior.get('failure'):q['prior_observer_failure']=dict(receipt_SHA256=H(OUT.read_bytes()),failure=prior['failure'],
            correction='07/08 are separate overloaded temporaries. Project each last E5DD/E5E2 table-byte writer at its authenticated X index; other values remain literal. No candidate change.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        files=[__file__,C.__file__,C.First.__file__,C.Packet.__file__,Extent.__file__,Audit.__file__,Audit.Source.__file__]
        bindings={Path(f).resolve().relative_to(ROOT).as_posix():H(Path(f).read_bytes())for f in files}
        raw=C.parent();image=C.compose(raw);assert H(image)==PIN and C.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=PIN,full_NMI_or_gameplay_claim=False)
        q['displaced_static_graph']=graph(raw)
        baseline=C.Packet.source_program();sy=dict(baseline['symbols']);sy.update(C.program()['symbols'])
        bundle=Audit.T.W.Symbols.bundle()
        for n in('GuestNativeApu','GuestNativeDirty','GuestNativeEnable'):sy[n]=Audit.T.W.address(bundle,n)
        packet=C.Packet.Packet.packet(image);prg=Audit.Source.raw()
        def make(actor):
            m=Bus(packet[0],packet[1],packet[2],sy);m.c2[0x2b]=actor
            return Oracle(m,prg,sy)
        for actor,name in enumerate(C.NAMES):
            r=make(actor);observed=[];pending_done=False
            for frame in range(2400):
                expected=1 if frame==0 or pending_done else 0
                count=r.frame(1 if frame==0 else 0)
                assert count==expected,('Natural ending/restart',name,frame,count,expected)
                assert r.requests[-1]==C.THEMES[actor]
                assert r.m.a1[sy['WfAudioScratch']&8191]==C.THEMES[actor]
                if pending_done:observed[-1]['restart_frame']=frame
                pending_done=r.done()
                if pending_done:observed.append(dict(done_frame=frame))
            if pending_done:
                assert r.frame()==1;observed[-1]['restart_frame']=2400
            q['natural'].append(dict(name=name,theme=C.THEMES[actor],frames=2400,
                genuine_song_done=observed,source=r.result()));save();print('WWF_TRACK_NATURAL_PASS',name,len(observed),flush=True)
        for actor,name in enumerate(C.NAMES):
            for area,request in enumerate(C.TRACKS[actor]):
                r=make(actor);assert r.frame(1<<area)==1
                for _ in range(7):r.frame()
                r.force_done();assert r.frame()==1 and r.requests[-1]==request
                assert r.m.a1[sy['WfAudioScratch']&8191]==request
                # Same-song cue after restart must not reset the phase again.
                ending=r.done();assert r.frame(1<<area)==int(ending)
                q['forced'].append(dict(actor=actor,area=area,request=request,passed=True,source=r.result()))
            print('WWF_TRACK_FORCED_PASS',name,flush=True);save()
        for actor,name in enumerate(C.NAMES):
            r=make(actor);r.frame(1);ambiguous=0
            for mask in range(256):
                low=mask&31;prior=r.m.a1[sy['WfAudioScratch']&8191]
                request=C.TRACKS[actor][low.bit_length()-1]if low else prior
                ending=r.done();count=r.frame(mask)
                assert r.requests[-1]==request and r.m.a1[sy['WfAudioScratch']&8191]==request
                assert count==int(request!=prior or ending)
                ambiguous+=bool(low and low&(low-1))
            q['queue_masks'].append(dict(actor=actor,all256_values=True,ambiguous_low_masks=ambiguous,
                selected_policy='highest set bit of mask&1F; no low bits retain latch',source=r.result()));save()
        assert all(H((ROOT/f).read_bytes())==value for f,value in bindings.items())
        q['bindings']=bindings;q['bindings_unchanged_at_end']=True
        q.update(passed=True,original_ROM_SHA256=Audit.Source.SHA,natural_updater_frames=14400,
            forced_actor_area_restarts=30,queue_mask_fixtures=1536,
            same_song_requests_preserve_source_phase=True,
            scope='Actual authenticated private updater with original-ROM lockstep at every Boot/Init/Play return. Declared audio state/actor-index fixtures, no full NMI/IRQ/pause/native timing claim.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:
        q['writer_stopped']=True;save();print('WWF_TRACK_RECEIPT',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
