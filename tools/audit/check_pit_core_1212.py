"""Compare the interpreter with every tick of the original measured periods."""
import json
from pathlib import Path
import compose_pit_core_1212 as C

S=C.S
OUT=C.OUT


class Bus(list):
    def __init__(self,raw):
        super().__init__([0]*65536)
        for bank,base in ((46,0xc000),(43,0xe000)):
            i=C.off(bank,base)
            list.__setitem__(self,slice(base,base+8192),raw[i:i+8192])
        for key,blob in C.program()['images'].items():
            a=C.SLOTS[key][0]
            list.__setitem__(self,slice(a,a+len(blob)),blob)
        self.writes=[]
    def __setitem__(self,at,v):
        if 0x4000<=at<0x4018:self.writes.append((at,v))
        else:
            assert 0x100<=at<=0x1ff or at in (0xe6,0xe7,0x730d) or 0x7400<=at<=0x7460 or 0x7282<=at<=0x72d9,(hex(at),v)
            list.__setitem__(self,at,v)


def tick(cpu,pc,t):
    m=cpu.memory
    vals=bytes([(t*37)&255,t&255])
    list.__setitem__(m,slice(0xe6,0xe8),vals)
    cost=S.invoke(cpu,pc)
    assert bytes(m[0xe6:0xe8])==vals
    return cost


def project(m,base):
    # Live channel counters, frequencies, duty, envelope and loop positions.
    return bytes(m[base:base+10]+m[base+32:base+48]+m[base+56:base+70]+m[base+91:base+96])


def sample(k,r,raw):
    m=S.Memory(S.SOURCE.read_bytes())
    a=S.MPU(memory=m)
    S.invoke(a,0xa000)
    m[0x385]=k
    b=Bus(raw)
    sy=C.program()['symbols']
    list.__setitem__(b,sy['JParam'],r['header'])
    c=S.MPU(memory=b)
    init=tick(c,sy['PiCold'],0)
    assert not b.writes
    costs=[]
    seq=S.sha256()
    notes=S.sha256()
    count=0
    for t in range(r['frames']):
        S.invoke(a,0xa003)
        costs.append(tick(c,sy['PiTick'],t))
        if m.writes!=b.writes:raise AssertionError((k,t,m.writes,b.writes))
        assert project(m,0x300)==project(b,0x7400),(k,t,project(m,0x300).hex(),project(b,0x7400).hex())
        assert bool(m[0x34f])==bool(b[0x744f])
        count+=len(m.writes)
        seq.update(bytes([len(m.writes)]+[v for at,value in m.writes for v in (at&255,value)]))
        notes.update(bytes([at&255 for at,_ in m.writes if at%4 in (2,3)]+[v for at,v in m.writes if at%4 in (2,3)]+[0]))
    return dict(request=k,frames=len(costs),writes=count,ordered_SHA256=seq.hexdigest(),pitch_SHA256=notes.hexdigest(),
                init=init,peak=max(costs),mean=round(sum(costs)/len(costs),2),period=r['repeat'][1],prefix=r['repeat'][0])


def main():
    raw=C.Gate.parent()
    rows=[]
    for k,r in C.program()['rows'].items():
        rows.append(sample(k,r,raw))
        print(k,rows[-1]['frames'],rows[-1]['peak'],rows[-1]['mean'],flush=True)
    assert len({r['pitch_SHA256']for r in rows})==len(rows)
    image=C.Prior.apply(raw,C.plan())
    assert C.Prior.apply(image,C.plan(),True)==raw
    doc=dict(passed=True,scope='In-memory C46 only. Source APU and live channel fields compared on every tick, no SFX mask, no host.',rows=rows,
             source=S.PIN,parent=C.PARENT,core_SHA256=C.H(image),bytes_by_section={k:len(v)for k,v in C.program()['images'].items()},
             bindings={Path(p).name:C.H(Path(p).read_bytes())for p in (__file__,C.__file__,C.PROFILE)})
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(doc,separators=(',',':'))+'\n')


if __name__=='__main__':main()
