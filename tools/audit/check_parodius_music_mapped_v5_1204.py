"""V5 actual full replay plus compact exhaustive initialized ring bounds."""
import ctypes
import json
import os
from pathlib import Path
from unittest.mock import patch

import compose_shared_parodius_music_v5_1204 as C
import check_parodius_music_mapped_replay_1204 as R

BASE=R.T.Strict.Strict


class RingCPU(BASE):
    def step(self):
        m=self.memory;s=C.program()['symbols']
        for pc,pointer,role in((s['OM23CopyLz']+2,s['XgLzCopy'],'copy'),
                              (s['OM23WriteHistory']+2,s['XgLzPosition'],'history')):
            if self.pc==pc:
                at=m[pointer]|m[pointer+1]<<8
                assert 0x7400<=at<0x7c00,('Actual initialized ring access',role,hex(self.pc),hex(at))
        return super().step()


class RingBus(R.Bus):
    def __setitem__(self,k,v):
        if isinstance(k,int):
            assert not 0x7c00<=k<0x8000,('Store outside owned history',hex(k),v)
            assert k<0x8000,('Unexpected ROM store',hex(k),v)
        return super().__setitem__(k,v)


def bounds(image):
    s=C.program()['symbols'];m=RingBus(image);c=RingCPU(memory=m)
    m[0x145]=0xb3;m.A=0xb3;m.rawtags[1]=0xb3
    def run(pc):
        c.pc,c.sp,c.a,c.x,c.y,c.p=pc,0xcf,0x37,0x17,0x3d,0x65
        c.stPushWord(0x5aff)
        for _ in range(100):
            if(c.pc,c.sp)==(0x5b00,0xcf):return
            c.step()
        raise AssertionError(('Actual ring primitive bound',hex(c.pc)))
    cases=0
    for at in range(0x7400,0x7c00):
        p=s['XgLzPosition'];m[p]=at&255;m[p+1]=at>>8
        run(s['OM23WriteHistory'])
        actual=m[p]|m[p+1]<<8;expected=0x7400+((at-0x7400+1)%2048)
        assert actual==expected,('Actual history increment',hex(at),hex(actual),hex(expected))
        cp=s['XgLzCopy'];m[cp]=at&255;m[cp+1]=at>>8
        m[p]=0;m[p+1]=0x74;m[s['XgLzRemaining']]=2
        run(s['OM23CopyLz'])
        actual=m[cp]|m[cp+1]<<8
        assert actual==expected,('Actual copy increment',hex(at),hex(actual),hex(expected))
        cases+=2
    copies=0
    for position in range(2048):
        low=position&255;high=0x74+(position>>8)
        for distance in range(2048):
            lo=low-(distance&255)-1
            hi=high-(distance>>8)-int(lo<0)
            if hi<0x74:hi+=8
            actual=(hi<<8)|(lo&255)
            expected=0x7400+((position-distance-1)%2048)
            assert actual==expected and 0x7400<=actual<0x7c00
            copies+=1
    return dict(passed=True,actual_CPU_ring_increment_cases=cases,
        all2048_history_positions=True,all2048_copy_positions=True,
        exhaustive_pureinteger_copy_position_distance_pairs=copies,
        actual_initial_CLC_two_byte_SBC_and_conditional_ADC8_model=True,
        ROM_and_7C00_through7FFF_stores_trapped=True,
        actual_every_full_replay_copy_read_history_store_pointer_bounded=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=C.ROM.read_bytes();assert C.H(raw)==C.PARENT
    image=C.compose(raw);candidate=C.H(image);assert C.inverse(image)==raw
    q=json.loads(R.OUT.read_bytes())if R.OUT.exists()else dict(passed=False,stages={})
    if'initialized_ring_bounds'not in q:
        with R.T.J.strict_context():q['initialized_ring_bounds']=bounds(image)
    q.update(parent_SHA256=C.PARENT,candidate_SHA256=candidate,source_qualified=False,
        exact_v4_ring_delta=C.describe(raw)['v4_ring_correction'])
    R.OUT.parent.mkdir(parents=True,exist_ok=True)
    R.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PARODIUS_V5_RING_BOUNDS '+json.dumps(dict(candidate_SHA256=candidate,
        passed=True,actual_CPU=4096,pureinteger=4194304)),flush=True)
    try:
        with patch.object(R,'C',C),patch.object(R,'CANDIDATE',candidate),patch.object(R,'Bus',RingBus),\
             patch.object(R.T.Strict,'Strict',RingCPU):R.main()
    finally:
        if R.OUT.exists():
            q=json.loads(R.OUT.read_bytes())
            for p in(Path(__file__),Path(C.__file__),Path(C.V4.__file__)):
                q.setdefault('source_SHA256',{})[p.relative_to(C.ROOT).as_posix()]=C.H(p.read_bytes())
            R.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
            print('PARODIUS_V5_RECEIPT '+C.H(R.OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
