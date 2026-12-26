"""Unchanged installed Celeste host against explicit MMC5 status semantics.

Only current local packets execute in memory. No ROM, driver, mapper allocation
or emulator is changed. This is a functional register model, not an N8 capture.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import test_celeste_frames_1214 as Existing
import study_card_music_bpl_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
KEY='Celeste_current_MMC5_status_audit_1225'
H=lambda b:sha256(b).hexdigest()
TAILS={91:224,386:128,388:128,390:128,392:128,704:64,705:192,706:192,707:160,715:128,721:128,727:160}
EXPECTED=('d7abef1ff71445a04226ced740c34c00fcf9578052a9bbf9665da3239be378ff',
    '7accf3382cb000cc520a215cb384c82e8251f7878f606094da178438f9322687')
LENGTH=(10,254,20,2,40,4,80,6,160,8,60,10,14,12,26,14,12,16,24,18,48,20,96,22,192,24,72,26,16,28,32,30)


def decode(raw):
    payload=b''.join(raw[1048592+p*1024+s:1048592+(p+1)*1024]for p,s in TAILS.items())
    source=iter(payload);banks=[];consumed=[];cursor=0
    def read():
        nonlocal cursor
        cursor+=1;return next(source)
    for _ in range(2):
        out=bytearray()
        while len(out)<8192:
            t=read()
            if t<128:out.extend(read()for _ in range(t+1))
            else:
                delta=(t&15)*256+read()-4096;n=(t>>4)-5
                if n==10:n=read()or 256
                assert 0<-delta<=len(out)
                for _ in range(n):out.append(out[delta])
            assert len(out)<=8192
        banks.append(bytes(out));consumed.append(cursor)
    assert tuple(map(H,banks))==EXPECTED and consumed==[4823,10294]
    return banks,dict(pure_parse=True,tail_bytes=len(payload),input_cursors=consumed,
        output_SHA256s=list(map(H,banks)),host_DB00_DD00_SHA256=H(banks[1][0x1b00:0x1d00]))


class Bus(Existing.Bus):
    def __init__(self,mode):
        super().__init__(65536);self.mode=mode;self.enabled=0;self.length=[0,0];self.halt=[False,False]
        self.status_reads=[];self.samples=Counter();self.events=[];self.phase='fixture';self.frame=-1
    def __getitem__(self,a):
        if a==0x5015:
            status=sum((1<<i)for i,v in enumerate(self.length)if v)
            result=status if self.mode=='length_status'else self.enabled
            self.status_reads.append(dict(frame=self.frame,result=result,length_status=status,enable_latch=self.enabled))
            return result
        return super().__getitem__(a)
    def __setitem__(self,a,v):
        if isinstance(a,int):
            if a==0x5015:
                self.enabled=v&3
                for i in range(2):
                    if not self.enabled&(1<<i):self.length[i]=0
            elif a in(0x5000,0x5004):self.halt[(a-0x5000)//4]=bool(v&32)
            elif a in(0x5003,0x5007):
                i=(a-0x5003)//4
                if self.enabled&(1<<i):self.length[i]=LENGTH[v>>3]
        return super().__setitem__(a,v)
    def clocks(self):
        # Four length clocks per logical update; the observed steady source
        # uses halt=1, making its counter result independent of this phase.
        for _ in range(4):
            for i in range(2):
                if not self.halt[i]and self.length[i]:self.length[i]-=1


def prefix_cases(code):
    from verify_native_relocation import NesMPU
    rows=[]
    for status in range(4):
        m=Bus('length_status');m[0xc000:0xe000]=code
        m.enabled=3;m.length=[10 if status&(1<<i)else 0 for i in range(2)]
        for a in(0xde70,0xde71,0xdeb8,0xdeb9):m[a]=0x42
        m.events=[];c=NesMPU(memory=m,pc=0xdb8a)
        for _ in range(20):
            if c.pc==0xdba6:break
            c.step()
        assert c.pc==0xdba6
        stores=[(a,v)for a,v in m.events if a==0x5015]
        hi=[m[a]for a in(0xde70,0xde71,0xdeb8,0xdeb9)]
        assert stores==([]if status==3 else[(0x5015,3)])
        assert hi==([0x42]*4 if status==3 else[255]*4)
        rows.append(dict(enable_latch_before=3,length_status=status,enable_writes=stores,
            high_caches_after=hi,ordinary_enabled_channels_misclassified=status!=3))
    return rows


def natural(raw,banks,role,mode):
    m=Bus(mode);m[0x7da1]=0x84;m[:3]=b'abc';m[0xde:0xe1]=b'def'
    m[0xa000:0xe000]=b''.join(banks)
    at=16+125*8192;m[0xe000:]=raw[at:at+8192]
    rows=[];writes=Counter();high_frames=[];checks=[]
    m[0x101]=1<<role
    for frame in range(64):
        m.frame=frame;start=len(m.status_reads)
        cycles=Existing.tick(m,dict(songinit=0xc6cd,m_play=0xc124,v_cursong=0xde8f))
        counts=Counter(a for a,v in m.events);writes.update(counts)
        if counts[0x4003]or counts[0x4007]:high_frames.append(frame)
        reads=m.status_reads[start:];checks.extend(reads)
        rows.append(dict(frame=frame,reads=reads,enable_writes=[v for a,v in m.events if a==0x5015],
            MMC5_high_writes=[(a,v)for a,v in m.events if a in(0x5003,0x5007)],
            APU_high_writes=[(a,v)for a,v in m.events if a in(0x4003,0x4007)],
            status_after=sum(1<<i for i,v in enumerate(m.length)if v),lengths=list(m.length),halts=list(m.halt),cycles=cycles))
        m[0x101]=0;m.clocks()
    assert not any(a in(0x5010,0x5011)for a in writes)
    return dict(mode=mode,role=role,actual_song=m[0xde8f],updates=64,
        register_write_counts={f'{a:04X}':n for a,n in sorted(writes.items())},
        status_read_histogram=dict(Counter(r['result']for r in checks)),
        APU_high_write_frames=high_frames,rows=rows,
        scope='Unchanged current host/core and local score bytes, existing logical host fixture. Only5015read semantics/length storage differ. No waveform, physical cadence or observedN8 status claim.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes()
    assert H(raw)in(Store.PIN,'eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0')
    banks,binding=decode(raw);code=banks[1]
    assert code[0x1b8a:0x1ba6]==bytes.fromhex('ad15502903c903f013a9038d1550a9ff8d70de8d71de8db8de8db9de')
    q=dict(source_only=True,read_only_driver=True,Mesen=False,ROM_files=0,new_allocation=False,
        input_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),binding=binding,
        current_block=dict(PC='WRAM6:DB8A..<DBA6',hex=code[0x1b8a:0x1ba6].hex()),
        prefix_cases=prefix_cases(code),cases=[])
    for role in(0,3):
        pair=[natural(raw,banks,role,mode)for mode in('enable_readback_legacy_fixture','length_status')]
        q['cases'].append(dict(role=role,legacy=pair[0],status_aware=pair[1],
            base_APU_high_write_delta=sum(pair[1]['register_write_counts'].get(a,0)-pair[0]['register_write_counts'].get(a,0)for a in('4003','4007'))))
    q['functional_counterexample']=any(c['base_APU_high_write_delta']>0 for c in q['cases'])
    q['hardware_root_cause_proven']=False
    q['docs']=[dict(URL='https://www.nesdev.org/wiki/MMC5_audio',contract='5015reads lengthstatus; enable writes do not themselves reload length. MMC5 no sweep or4017sequencer; halt/envelope behavior applies.'),
        dict(URL='https://www.nesdev.org/wiki/APU_Pulse',contract='High-period writes restart phase/envelope; a spurious repeated write can alter sound without changing note data.')]
    q['retained_native_scope']='Historical celeste-cues1214 observes5015enable3once percue plus source init15writes; nativecounts do not record5015read values. Hardware/N8Prostatus behavior and currenthost integrated5015foreign writes remain open.'
    q['fixture_source_SHA256']=H(Path(Existing.__file__).read_bytes())
    with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('CELESTE_STATUS_AUDIT',q['functional_counterexample'],[(c['role'],c['legacy']['actual_song'],c['base_APU_high_write_delta'])for c in q['cases']],flush=True)


if __name__=='__main__':main()
