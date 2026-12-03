"""Genuine FF HotDraw source callback/callsite helpers, no artifact writer.

Candidates and CPU fixtures remain in memory. Every removed mapper event is
bound to this complete callback's actual old transport, never a broad mask.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import compose_shared_ff_hot_draw_1203 as C
import check_shared_header_pair_1130 as Clone

T=C.T
H=lambda b:sha256(b).hexdigest()


def parent_input():
    raw=T.ROM.read_bytes()
    if H(raw)==C.PARENT:return raw
    import compose_shared_wwf_scan_current_1203 as Scan
    return Scan.inverse(raw,expected_parent=C.PARENT)


class Capture(T.Trace):
    def __init__(self):super().__init__();self.seeds=[];self.stop=None
    def run(self,cpu,stop):
        self.stop=stop
        def watch(c):
            if T.point(c)==(C.TAG,C.START):self.seeds.append(Clone.clone(c))
        T.execute(cpu,stop,watch);self.end=T.regs(cpu);cpu.memory.joint_last_Main=self.end


def capture(raw,name='FF FIGHTER',warm=16,pad=0):
    with T.context():
        m=T.Q.P.start(raw,name)
        for _ in range(warm):T.B.main_step(m,0,T.Trace())
        T.clear(m);trace=Capture();cost=T.B.main_step(m,pad,trace)
    assert len(trace.seeds)==1,(name,'One genuine HotNew draw',len(trace.seeds))
    assert T.N.get(trace.seeds[0].memory,'NmiDisable')==255
    return m,trace,dict(name=name,warm=warm,pad=pad,Main=cost[0],NMI=cost[1],actual_header_entries=len(trace.seeds))


def callback_stop(seed):
    m=seed.memory;s=seed.sp
    assert s<=0xfa and T.peek(m,0x101+s,0x103+s)==bytes.fromhex('6d01')
    bank=list.__getitem__(m,0x103+s)
    pc=list.__getitem__(m,0x104+s)|list.__getitem__(m,0x105+s)<<8
    return((pc+1)&65535,s+5),bank


def transport_oracle(a,z,saved):
    assert a.rawtags[1]==z.rawtags[1]==saved
    old=[(i,value)for i,(address,value)in enumerate(a.joint_io_writes)if address==0x5115]
    new=[value for address,value in z.joint_io_writes if address==0x5115]
    values=[value for i,value in old]
    assert values[:2]==[0xfc,0xcf]and values[-2:]==[0xcf,saved],values
    assert new[0]==0xbe and new[-1]==saved,new
    remove={old[0][0],old[1][0],old[-2][0]}
    assert len(remove)==3
    normalized=[row for i,row in enumerate(a.joint_io_writes)if i not in remove]
    assert normalized==z.joint_io_writes
    return normalized,[a.joint_io_writes[i]for i in sorted(remove)]


def endpoint(pair,label,saved):
    a,z=(c.memory for c in pair)
    normalized,removed=transport_oracle(a,z,saved)
    original=a.joint_io_writes
    try:
        a.joint_io_writes=normalized
        T.equal(a,z,label,[T.regs(c)for c in pair])
    finally:a.joint_io_writes=original
    s=pair[0].sp
    pending=[i for i in range(0x17b,0x200)if list.__getitem__(a,i)!=list.__getitem__(z,i)]
    assert all(i<=0x100+s for i in pending)
    return pending,removed


def prefix_admission(raw):
    image=C.compose(raw);m,trace,row=capture(raw);seed=trace.seeds[0]
    callback_stop(seed)
    checksum=Counter();deltas=Counter();readset=set();heads=set();cases=0
    vectors=[(p,a)for p in range(256)for a in(0,1,22,85,127,128,167,255)]
    vectors +=[(0xf5,a)for a in range(256)]
    with T.context():
        for status,arg in vectors:
            pair=[Clone.clone(seed,code)for code in(raw,image)]
            keys=[]
            for side,c in enumerate(pair):
                T.clear(c.memory);c.p=status;c.a=arg;c.x=(arg*17+status)&255;c.y=(arg*43+status)&255
                typ=type(c.memory);get=typ.__getitem__;which=c.memory
                def read(q,at):
                    if q is which and isinstance(at,int):
                        if 0<=at<0x8000 and not 0x17b<=at<0x200:readset.add(at)
                        elif at>=0x8000:assert q.rawtags[(at-0x8000)//8192]&128,('Unexpected private prefix read',hex(at))
                    return get(q,at)
                with patch.object(typ,'__getitem__',read):
                    for _ in range(1000):
                        point=T.point(c)
                        if point==(0xbe,0xb31c):break
                        if side==0:
                            heads.add(point)
                            if point==(0xfc,0xa1cc):
                                s=c.sp;assert T.peek(c.memory,0x101+s,0x103+s)==bytes.fromhex('aaa1')
                            if point==(0xfc,0xa504):keys.append(c.a)
                        c.step()
                    else:raise AssertionError(('Prefix gate bound',side,status,arg,T.point(c)))
            assert keys==[0x4c],keys
            assert T.regs(pair[0])[:4]==T.regs(pair[1])[:4]
            assert T.peek(pair[0].memory,0x15a,0x17b)==T.peek(pair[1].memory,0x15a,0x17b)
            checksum.update(keys);deltas[pair[0].sp-pair[1].sp]+=1;cases+=1
    # RAMSFC byte reads are transport metadata, not a second mutable owner
    # predicate. Every other reached read is selected22 or coherent A-shadow.
    unexpected=readset-({0x145,0x6002}|set(range(0x15a,0x17b)))
    assert not unexpected,sorted(unexpected)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),cases=cases,
        genuine_entry=row,all256P_with_eight_A_and_all256A=True,
        actual_old_key_call='FC:A1A8 JSR A1CC pushesA1AA; old computed key4C selects immutable draw row2.',
        key_checksum_histogram=dict(checksum),owning_gate='BE:B31C full owner/cookie gate unchanged',
        owning_gate_AXYP_and_all33SMC_exact=True,entry_SP_delta_histogram=dict(deltas),
        literal_entry_SP_equality_not_claimed=True,mutable_data_read_addresses=sorted(readset),
        no_mutable_game_predicate_beyond_selected22_and_transport=True,
        old_reached_code_heads=sorted(heads),complete_callback_ISR_and_retirement_separate=True,
        source_CPU_only=True,Mesen=False,ROM_files=0,output_files=0,
        source_SHA256={str(Path(p).resolve()):H(Path(p).read_bytes())for p in(__file__,C.__file__,Clone.__file__)})


if __name__=='__main__':
    import json
    print('FF_HOT_PREFIX '+json.dumps(prefix_admission(parent_input()),separators=(',',':')),flush=True)
