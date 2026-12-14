"""Original/merged Metroid host CPU, ordered APU and SFX comparison.

One bounded numeric receipt; all fixtures and poisoned freed banks in memory.
No ROM, capture, emulator or Git writes.
"""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json

import component_metroid_merge_1213 as C
import check_metroid_reclaim_1213 as Base

N,W,H,ROOT,ROM=C.N if hasattr(C,'N')else Base.N,Base.W,C.H,C.ROOT,C.ROM
OUT=ROOT/'build/metroid-merge-1213/receipt.json'


class Bus(Base.N.Bus):
    def __init__(self,b):self.forbid_old=False;super().__init__(b)
    def __getitem__(self,at):
        if self.forbid_old and isinstance(at,int)and at>=0x8000:
            raw=self.rawtags[(at-0x8000)//8192]
            assert not(raw&128 and raw&127 in (15,16)and at&8191>=4096),('Freed upper-half read',raw,hex(at))
        return super().__getitem__(at)


class Comparison:
    def __init__(self,raw,image):
        self.b=W.Symbols.bundle();self.ticks=0;self.cycles=Counter();self.apu_events=0
        self.translated_words=0;self.apu_hash=C.sha256();self.scenarios=Counter()
        self.source=raw;self.image=image
        base=W.address(self.b,'SmAudioRam');zp=W.address(self.b,'SmAudioZp')
        self.words=(base+0x30,base+0x32,base+0x34,base+0x36,zp+6)
        self.pointer_bytes={at+i for at in self.words for i in (0,1)}
    def seed(self):
        pair=[]
        for raw in (self.source,self.image):
            with patch.object(N,'Bus',Bus):m=N.fresh(dict(self.b,raw=raw))
            N.put(m,SelectedCharacter=2,RdVariant=0,OperMode=1,OperMode_Task=3,
                GameEngineSubroutine=8,GamePauseStatus=0,AreaMusicQueue=0,EventMusicQueue=0,
                GuestAudioCharacter=255)
            N.invoke(m,'SamusAudioInit');pair.append(m)
        pair[1].forbid_old=True
        return pair
    def fork(self,pair):return [N.fork(m)for m in pair]
    def tick(self,pair,label,flags=0x31,**fields):
        executions=[]
        for m in pair:
            N.put(m,**fields);Base.clear(m)
            executions.append(N.invoke(m,'AudioUpdate',p=flags))
        a,b=pair;left,right=executions
        assert left==right,(label,'Exact AXYP/cycles/SP',left,right)
        apu=lambda m:[(at,v)for at,v in m.writes if 0x4000<=at<=0x4017 or 0x5000<=at<=0x5015]
        events=apu(a);assert events==apu(b),(label,'Ordered native/world/APU events')
        for at,v in events:self.apu_hash.update(bytes((at&255,at>>8,v)))
        self.apu_events+=len(events);self.cycles[0]+=1
        word=lambda m,at:list.__getitem__(m,at)|list.__getitem__(m,at+1)<<8
        for at in self.words:
            p,q=word(a,at),word(b,at)
            if p!=q:
                expected={dest+p-0xb000 for _,_,dest,n in C.SCORES if 0xb000<=p and p+255<0xb000+n}
                assert q in expected,(label,'Typed stream-pointer translation',hex(at),hex(p),hex(q),expected)
                self.translated_words+=1
        touched={at for m in pair for at,_ in m.writes if at<0x8000}
        excluded=self.pointer_bytes|set(range(0x100,0x200))|set(range(0x5114,0x5118))
        differences=[(hex(at),list.__getitem__(a,at),list.__getitem__(b,at))for at in touched-excluded
            if list.__getitem__(a,at)!=list.__getitem__(b,at)]
        assert not differences,(label,'Exact other application state',differences[:20])
        def maps(m,old):
            return [(at,0x91 if old and at==0x5115 and value in (0x8f,0x90)else value)
                    for at,value in m.writes if 0x5114<=at<=0x5117]
        assert maps(a,True)==maps(b,False),(label,'Only physical native publication differs',maps(a,True),maps(b,False))
        assert a.rawtags==b.rawtags and N.get(a,'SmAudioBank')==N.get(b,'SmAudioBank')
        assert N.get(a,'SmAudioCurrent')==N.get(b,'SmAudioCurrent')
        # Final foreground ZP is compared above. Inside the borrowed phase,
        # E6/E7 and their saved image carry the translated score pointer.
        ordered_excluded=excluded|{0xe6,0xe7}
        writes=lambda m:[(at,v)for at,v in m.writes if at<0x8000 and at not in ordered_excluded]
        assert writes(a)==writes(b),(label,'Other ordered writes')
        self.ticks+=1;self.scenarios[label.split(':')[0]]+=1
    def report(self):
        return dict(ticks=self.ticks,scenarios=dict(self.scenarios),ordered_APU_events=self.apu_events,
            ordered_APU_SHA256=self.apu_hash.hexdigest(),CPU_cycle_delta_histogram=dict(self.cycles),
            AXYP_live_stack_depth_and_other_application_state_exact=True,
            logical_bank_and_current_ID_exact=True,translated_private_pointer_words_checked=self.translated_words,
            exact_other_ordered_writes=True,freed_upper_half_reads_rejected=True,
            pointer_fields=[hex(at)for at in self.words],unused_stack_bytes_excluded=True)


def qualify(raw,image):
    # Poison every newly freed byte. The read guard rejects accesses before
    # they can influence execution, so this also proves independence from
    # the currently retained preimage bytes in those upper halves.
    poison=bytearray(image)
    for physical,a,z in C.FREED:
        at=C.off(physical,a);poison[at:at+z-a]=bytes((physical*23+i*7)&255 for i in range(z-a))
    test=Comparison(raw,bytes(poison));seed=test.seed()
    for area in (1,2,4,8,16,32,64):
        pair=test.fork(seed)
        for frame in range(2048):
            test.tick(pair,f'area:{area}',FrameCounter=frame&255,AreaMusicQueue=area if not frame else 0,EventMusicQueue=0)
        print('METROID_MERGE_AREA',area,test.ticks,flush=True)
    for area in (1,2,4):
        base=test.fork(seed);test.tick(base,'prime',AreaMusicQueue=area)
        for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue','SmSfx'):
            for value in range(256):
                pair=test.fork(base);test.tick(pair,'all_masks',**{field:value})
            for value in (1,2,4,8,16,32,64,128):
                pair=test.fork(base)
                for frame in range(128):
                    test.tick(pair,'SFX_continuations',FrameCounter=frame&255,**({field:value}if not frame else {}))
        print('METROID_MERGE_SFX',area,test.ticks,flush=True)
    for area in (1,2,4):
        for event in (1,2,4,8,16,32,64,128):
            pair=test.fork(seed);test.tick(pair,'prime',AreaMusicQueue=area)
            for frame in range(64):test.tick(pair,'events',EventMusicQueue=event if not frame else 0,FrameCounter=frame&255)
    for first in (1,2,4,8,16,32,64):
        for second in (1,2,4,8,16,32,64):
            pair=test.fork(seed);test.tick(pair,'transition',AreaMusicQueue=first)
            test.tick(pair,'transition',AreaMusicQueue=second)
            test.tick(pair,'pause',GamePauseStatus=1);test.tick(pair,'resume',GamePauseStatus=0)
            test.tick(pair,'silence',AreaMusicQueue=128);test.tick(pair,'restart',AreaMusicQueue=first)
            test.tick(pair,'title',OperMode=0);test.tick(pair,'return',OperMode=1,AreaMusicQueue=second)
    for ident in (13,14):
        pair=test.fork(seed);test.tick(pair,'prime',AreaMusicQueue=1)
        for frame in range(128):test.tick(pair,'sampled_SFX',**({'AvAudioRequest':ident}if not frame else {}))
    for flags in range(256):
        pair=test.fork(seed);test.tick(pair,'input_flags',flags=flags,AreaMusicQueue=(1,2,4)[flags%3])
    return test.report()


def main():
    raw=ROM.read_bytes();image=C.build(raw);rows=C.plan(raw)
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,
        ROM_writes=0,Mesen=False,Git=False,APIs=['build(raw)->bytes','plan(raw)','inverse(image)->bytes'],
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),
        deltas=[dict(bank=r['bank'],CPU=r['CPU'],offset=r['offset'],bytes=len(r['after']),
            before_SHA256=H(r['before']),after_SHA256=H(r['after']),role=r['role'])for r in rows],
        freed_upper_halves=C.FREED,new_data_bytes=950,net_reusable_bytes=7242,
        A17_unoccupied_gaps=[[0xa22b,0xa300],[0xa48b,0xb000]],
        physical_publisher=dict(old=C.OLD_MAP.hex(),new=C.NEW_MAP.hex(),bytes=5,cycles=6,
            all7_E_copies=True,logical_ID_storage_unchanged=True))
    try:
        assert C.inverse(image)==raw
        permitted={at for r in rows for at in range(r['offset'],r['offset']+len(r['after']))}
        assert all(a==b or i in permitted for i,(a,b)in enumerate(zip(raw,image)))
        assert raw[:16]==image[:16]and raw[1048592:]==image[1048592:]
        q['score_views']=C.view_proof(raw,C.bank(image,17));print('METROID_MERGE_VIEWS_PASS',flush=True)
        q['CPU']=qualify(raw,image)
        assert ROM.read_bytes()==raw,'Installed parent changed during proof'
        q.update(passed=True,component_SHA256=H(Path(C.__file__).read_bytes()),checker_SHA256=H(Path(__file__).read_bytes()),
            scope='Initialized Samus music, native and supplemental SFX, area/event/pause/title transitions and input flags. Source CPU only; root owns IRQ/native/controller acceptance and allocation of the freed ranges.')
    except BaseException as error:q['failure']=repr(error);raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('METROID_MERGE',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
