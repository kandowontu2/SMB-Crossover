"""Guarded MM3/Proto sharing: byte API and whole-host CPU proof, one receipt."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import re

import component_mm3_merge_1213 as C
import check_metroid_reclaim_1213 as Base

ROOT,ROM,H,N,W=C.ROOT,C.ROM,C.H,Base.N,Base.W
OUT=ROOT/'build/mm3-reclaim-1213/receipt.json'


class Bus(N.Bus):
    def __init__(self,b):self.forbid=False;self.pc=0;super().__init__(b)
    def __getitem__(self,at):
        if self.forbid and isinstance(at,int)and at>=0x8000:
            raw=self.rawtags[(at-0x8000)//8192]
            if raw==0x8b:
                pc=0xa000+(at&8191)
                assert not(0xa000<=pc<0xb378 or 0xb400<=pc<0xb500),('Retired MM3 read',hex(self.pc),hex(at))
        return super().__getitem__(at)


class Tests:
    def __init__(self,raw,image):
        self.b=W.Symbols.bundle();self.raw=raw;self.image=image;self.calls=0;self.events=0
        self.cycles=Counter();self.depth=Counter();self.kinds=Counter();self.digest=C.sha256()
    def seed(self,mode):
        out=[]
        for image in (self.raw,self.image):
            with patch.object(N,'Bus',Bus):m=N.fresh(dict(self.b,raw=image))
            N.put(m,SelectedCharacter=1,ProtoVariant=mode,OperMode=1,OperMode_Task=3,
                GameEngineSubroutine=8,GamePauseStatus=0,AreaMusicQueue=0,EventMusicQueue=0,
                GuestAudioCharacter=255)
            N.invoke(m,'MegaManAudioInit');out.append(m)
        out[1].forbid=True;return out
    def fork(self,pair):return [N.fork(m)for m in pair]
    def compare(self,pair,results,kind):
        a,b=pair;old,new=results
        for key in ('A','X','Y','P'):assert old[key]==new[key],(kind,key,old,new)
        ignored=set(range(0x100,0x200))|set(range(0x5114,0x5118))
        touched={at for m in pair for at,_ in m.writes if at<0x8000 and at not in ignored}
        differences=[(hex(at),list.__getitem__(a,at),list.__getitem__(b,at))for at in touched
            if list.__getitem__(a,at)!=list.__getitem__(b,at)]
        assert not differences,(kind,'Full other application state',differences[:20])
        writes=lambda m:[(at,v)for at,v in m.writes if at<0x8000 and at not in ignored]
        assert writes(a)==writes(b),(kind,'Other ordered writes')
        events=[(at,v)for at,v in a.writes if 0x4000<=at<=0x4017 or 0x5000<=at<=0x5015]
        assert events==[(at,v)for at,v in b.writes if 0x4000<=at<=0x4017 or 0x5000<=at<=0x5015]
        for at,value in events:self.digest.update(bytes((at&255,at>>8,value)))
        self.events+=len(events);self.calls+=1;self.kinds[kind]+=1
        self.cycles[new['CPU']-old['CPU']]+=1
        self.depth[new['minimum_SP']-old['minimum_SP']]+=1
    def api(self,pair,mode,pc,a,kind,flags=0x31):
        values=[]
        for i,m in enumerate(pair):
            m.raw_page(1,(11 if mode==0 and not i else 64)|128);Base.clear(m)
            c=Base.NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=a,7,91,flags,224
            c.stPushWord(0x5aff);low=c.sp
            for _ in range(200000):
                if(c.pc,c.sp)==(0x5b00,224):break
                m.pc=c.pc;low=min(low,c.sp)
                assert m[c.pc],('Direct source BRK',mode,kind,hex(pc),a,hex(c.pc))
                c.step()
            else:raise AssertionError(('Direct source bound',mode,kind,hex(pc),a,hex(c.pc)))
            values.append(dict(A=c.a,X=c.x,Y=c.y,P=c.p,CPU=c.processorCycles,minimum_SP=low))
        self.compare(pair,values,kind)
    def host(self,pair,kind,**fields):
        values=[]
        for m in pair:
            N.put(m,**fields);Base.clear(m);values.append(N.invoke(m,'AudioUpdate'))
        assert pair[0].rawtags==pair[1].rawtags,(kind,'Full host maps restore')
        self.compare(pair,values,kind)
    def report(self):
        return dict(calls=self.calls,scenarios=dict(self.kinds),ordered_APU_events=self.events,
            ordered_APU_SHA256=self.digest.hexdigest(),AXYP_and_all_other_application_state_exact=True,
            all_other_ordered_writes_exact=True,CPU_cycle_delta_histogram=dict(self.cycles),
            minimum_SP_delta_histogram=dict(self.depth),unused_stack_bytes_excluded=True,
            physical11_retired_sound_reads_rejected=True)


def proof(raw,image):
    poison=bytearray(image)
    for bank,a,z in C.FREED:
        at=C.off(bank,a);poison[at:at+z-a]=bytes((bank*13+i*11)&255 for i in range(z-a))
    t=Tests(raw,bytes(poison))
    for mode in (0,1):
        seed=t.seed(mode)
        for request in range(256):
            pair=t.fork(seed);t.api(pair,mode,0xa003,0xf0,'API_reset')
            t.api(pair,mode,0xa003,request,'all256_queue_bytes')
            for _ in range(8):t.api(pair,mode,0xa000,0,'API_play')
        print('MM3_ALL_BYTES',mode,t.calls,flush=True)
        for flags in range(256):
            pair=t.fork(seed);t.api(pair,mode,0xa003,(0,1,2,3,19,31,51,52,57,63,65,66,67)[flags%13],'all256_flags',flags)
        for request in (0,1,2,3,19,20,21,22,23,24,25,27,28,29,52,57,58,59,60,61,62,63,64,65,66,67):
            pair=t.fork(seed);t.api(pair,mode,0xa003,request,'API_sustain_start')
            for _ in range(128):t.api(pair,mode,0xa000,0,'API_sustain')
        for area in (1,2,4,8,16,32,64):
            pair=t.fork(seed)
            for frame in range(256):t.host(pair,'host_music',AreaMusicQueue=area if not frame else 0,FrameCounter=frame&255)
        for value in (0,20,21,22,23,24,25,26,28,29,58,59,60,61,62,63,64,65,66,67,0xf2):
            pair=t.fork(seed);t.host(pair,'host_prime',AreaMusicQueue=1)
            for frame in range(64):t.host(pair,'host_SFX',SsAudioRequest=value if not frame else 0,FrameCounter=frame&255)
        for area in (1,2,4,8,16,32,64):
            for event in (1,2,4,8,16,32,64,128):
                pair=t.fork(seed);t.host(pair,'host_transition',AreaMusicQueue=area)
                t.host(pair,'host_transition',EventMusicQueue=event)
                t.host(pair,'host_pause',GamePauseStatus=1);t.host(pair,'host_resume',GamePauseStatus=0)
        print('MM3_HOST_MODE',mode,t.calls,flush=True)
    return t.report()


def lookup_leaf(raw,image):
    cases=0;deltas=Counter()
    for mode in (0,1):
        memories=[]
        for number,code in enumerate((raw,image)):
            memory=bytearray(65536);bank=11 if mode==0 and number==0 else 64
            memory[0xa000:0xc000]=code[C.off(bank,0xa000):C.off(bank,0xa000)+8192]
            memory[0x73dd]=mode;memories.append(memory)
        cpus=[Base.NesMPU(memory=m)for m in memories]
        for index in range(64):
            for flags in range(256):
                for cpu in cpus:
                    cpu.pc,cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=C.LOOKUP,index,37,91,flags,224
                    cpu.processorCycles=0
                    for _ in range(32):
                        if cpu.pc==C.LOOKUP+9:break
                        cpu.step()
                    else:raise AssertionError(('Lookup leaf bound',mode,index,flags,hex(cpu.pc)))
                a,b=cpus
                regs=lambda c:(c.a,c.x,c.y,c.p,c.sp,c.pc)
                assert regs(a)==regs(b),('Complete lookup leaf AXYP/SP',mode,index,flags,regs(a),regs(b))
                assert memories[0][:0x100]==memories[1][:0x100]
                assert memories[0][0x200:0x8000]==memories[1][0x200:0x8000]
                deltas[b.processorCycles-a.processorCycles]+=1;cases+=1
    return dict(cases=cases,all64_normalized_indices=True,all256_input_flags=True,both_owner_modes=True,
        exact_AXYP_SP_and_all_nonstack_RAM=True,CPU_cycle_delta_histogram=dict(deltas),
        no_private_memory_writes=True,stack_balance_exact=True)


def main():
    observed=ROM.read_bytes();raw=observed;recovery=None
    if H(raw)!=C.PARENT:
        assert H(raw)=='035fc60aa62f1f79946622b2a6925e166504ae6c16e38450e038277e7ee4a49f'
        import install_metal_music_1213 as Metal
        journal=ROOT/'docs/qa/metal-delivery-1213.json'
        raw=Metal.inverse(raw,json.loads(journal.read_bytes())['undo'])
        recovery=dict(observed_successor_SHA256=H(observed),recovered_parent_SHA256=H(raw),
            delivery_journal_SHA256=H(journal.read_bytes()),ROM_writes=0)
    assert H(raw)==C.PARENT
    image=C.build(raw);rows=C.plan(raw)
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,
        ROM_writes=0,Mesen=False,Git=False,freed=C.FREED,gross_and_net_reusable_bytes=5240,
        largest_contiguous_bytes=4984,additional_storage_bytes=0,
        retained_foreign=C.RETAINED_FOREIGN,
        deltas=[dict(bank=r['bank'],CPU=r['CPU'],offset=r['offset'],bytes=len(r['after']),
            before_SHA256=H(r['before']),after_SHA256=H(r['after']),role=r['role'])for r in rows])
    if recovery:
        successor_rows=C.plan(observed)
        assert all(a['offset']==b['offset']and a['before']==b['before']and a['after']==b['after']for a,b in zip(rows,successor_rows))
        q['in_memory_parent_recovery']=recovery
        q['Metal_Storm_successor_candidate_SHA256']=H(C.build(observed))
    try:
        assert C.inverse(image,rows)==raw
        assert raw[C.off(11,0xa000):C.off(11,0xa000)+8192]==image[C.off(11,0xa000):C.off(11,0xa000)+8192]
        assert raw[C.off(64,0xb378):C.off(64,0xb400)]==image[C.off(64,0xb378):C.off(64,0xb400)]
        assert raw[C.off(64,0xbfdd):C.off(64,0xbfdd)+35]==image[C.off(64,0xbfdd):C.off(64,0xbfdd)+35]
        for name in ('audio/megaman3/imported.s','src/protoman_audio_kernel.inc'):
            text=(ROOT/name).read_text();refs=[s.strip()for s in text.splitlines()if re.search(r'\b(?:LDY|ORA|LDA) track_pointers',s)]
            assert refs==['LDY track_pointers + 1, X','ORA track_pointers, X','LDA track_pointers, X']
        q['lookup_leaf']=lookup_leaf(raw,image);print('MM3_LOOKUP_LEAF_PASS',flush=True)
        q['CPU']=proof(raw,image)
        q.update(passed=True,component_SHA256=H(Path(C.__file__).read_bytes()),checker_SHA256=H(Path(__file__).read_bytes()),
            scope='Guarded shared original driver; all256 queue bytes and all256 input flags in both owner modes, sustained source APIs and real AudioUpdate routes. No native/IRQ/helper-gameplay acceptance.',
            stable_successor_guards='Local source-clone, zero-directory and instruction preimages; builder accepts a disjoint Metal Storm successor.')
    except BaseException as error:q['failure']=repr(error);raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('MM3_RECLAIM',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
