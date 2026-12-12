"""Measure source music paths and repeating state, retaining only numeric metadata."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import assess_pit_source_1212 as S

OUT=S.ROOT/'build/pit-music-profile-1212/receipt.json'
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
REQUESTS=[(0x385,1<<i)for i in range(8)]+[(0x384,16),(0x384,32)]


def spans(addresses):
    groups=[]
    for a in sorted(addresses):
        if groups and groups[-1][1]==a:groups[-1][1]+=1
        else:groups.append([a,a+1])
    return groups


class Trace(list):
    def __init__(self,raw):
        super().__init__(S.Memory(raw))
        self.pc=0
        self.data=defaultdict(set)
        self.reg=defaultdict(set)
        self.rng=set()
        self.code=set()
        self.writes=[]
        self.low=set()
    def __getitem__(self,a):
        if type(a)==int:
            if a>=0x8000:
                if not self.pc<=a<self.end:self.data[self.pc].add(a)
            elif a in (0xef,0xf0,0x31f):self.rng.add(self.pc)
            elif a>=0x800:raise AssertionError((hex(self.pc),hex(a)))
        return list.__getitem__(self,a)
    def __setitem__(self,a,v):
        if 0x4000<=a<=0x4017:
            self.reg[self.pc].add(a)
            self.writes.append((a,v))
        elif a<0x800:self.low.add(a)
        else:raise AssertionError((hex(self.pc),hex(a)))
        list.__setitem__(self,a,v)
    def step(self,cpu):
        pc=self.pc=cpu.pc
        self.code.add(pc)
        self.end=pc+SIZES[cpu.disassemble[list.__getitem__(self,pc)][1]]
        cpu.step()


def call(c,start):
    m=c.memory
    c.pc=start
    c.a=c.x=c.y=0
    c.sp=0xfd
    c.p=0x24
    m.writes.clear()
    m[0x1fe]=0xff
    m[0x1ff]=0x7e
    before=c.processorCycles
    for i in range(16000):
        if c.pc==0x7f00:
            assert c.sp==255
            return c.processorCycles-before
        m.step(c)
    raise AssertionError('Unbounded source call')


def key(m):
    return bytes(m[:0xef]+m[0xf1:0x100]+m[0x300:0x31f]+m[0x320:0x400])


def sample(raw,q,mask,limit=16000):
    m=Trace(raw)
    c=S.MPU(memory=m)
    call(c,0xa000)
    m.code.clear()
    m.rng.clear()
    m.reg.clear()
    m.low.clear()
    m.data.clear()
    m[q]=mask
    seen={}
    sequence=[]
    peak=total=0
    repeat=None
    for n in range(limit):
        cost=call(c,0xa003)
        total+=cost
        peak=max(peak,cost)
        state=key(m)
        assert all(not (at==0x4015 and v&0x10) for at,v in m.writes)
        sequence.append(sha256(state+bytes(b for at,v in m.writes for b in (at&255,v))).digest())
        if not repeat and state in seen:
            intro=seen[state]+1
            period=n+1-intro
            repeat=(intro,period)
        if repeat and n+1==intro+period*2:
            assert sequence[intro:intro+period]==sequence[intro+period:]
            break
        seen[state]=n
    assert all(0xa25f<=pc<=0xa275 for pc in m.rng),m.rng
    return dict(queue=q,mask=mask,frames=n+1,repeat=repeat,peak=peak,mean=round(total/(n+1),2),
                sequence_SHA256=S.H(b''.join(sequence)),code=sorted(m.code),
                data={pc:spans(v)for pc,v in sorted(m.data.items())},
                apu={pc:sorted(v)for pc,v in sorted(m.reg.items())},RAM=spans(m.low))


def merged(rows):
    code={pc for r in rows for pc in r['code']}
    data=defaultdict(set)
    for r in rows:
        for pc,groups in r['data'].items():
            for lo,hi in groups:data[int(pc)].update(range(lo,hi))
    return sorted(code),dict(sorted(data.items()))


def main():
    raw=S.SOURCE.read_bytes()
    assert S.H(raw)==S.PIN
    rows=[]
    OUT.parent.mkdir(parents=True,exist_ok=True)
    for q,k in REQUESTS:
        row=sample(raw,q,k)
        rows.append(row)
        code,data=merged(rows)
        print(hex(q),k,row['repeat'],row['mean'],len(code),len(set().union(*data.values())),flush=True)
        doc=dict(passed=len(rows)==len(REQUESTS) and all(r['repeat'] and r['frames']==sum(r['repeat'])+r['repeat'][1]for r in rows),
                 source=S.PIN,script=S.H(Path(__file__).read_bytes()),rows=rows)
        OUT.write_text(json.dumps(doc,separators=(',',':'))+'\n')


if __name__=='__main__':main()
