"""Retire only the two Scrooge captures. Exhaustively execute the resident branch."""
from collections import Counter
from pathlib import Path
import json
from check_pit_ingress_1212 import Bus,NesMPU
import compose_scrooge_area_1212 as C

H,off,Host=C.H,C.off,C.Host
OUT=C.ROOT/'build/scrooge-host-1212/receipt.json'


def registry(raw,image):
    db=Host.Joint.authority()
    placements={r['id']:r for r in db['packing']['placements']}
    assert len(placements)==54
    aliases={29:0,47:38}
    a=off(38,0xc0fc)
    def descriptor(data,i):
        return (data[a+i],data[a+66+i]|data[a+132+i]<<8)
    retired=[placements[i]['new_span']for i in aliases]
    assert sum(z-b for b,z in retired)==1819
    counts=Counter()
    for i in range(66):
        dest=aliases.get(i,i)
        assert descriptor(image,i)==descriptor(raw,dest)
        bank,pc=descriptor(image,i)
        assert all(not b<=off(bank,pc)<z for b,z in retired)
    for i,r in placements.items():
        assert descriptor(raw,i)==tuple(r['new_root'])
        b,z=r['new_span']
        assert H(raw[b:z])==r['SHA256']
        if i not in aliases:
            assert raw[b:z]==image[b:z]
            assert all(z<=p or b>=q for p,q in retired)
    # The last two family slots no longer contain registered selector tables.
    for table in range(4):
        for family in range(6,13):
            for role in range(7):
                addr=off(38,0xc000+63*table+(family-6)*7+role)
                old,new=raw[addr],image[addr]
                assert new==aliases.get(old,old) and new not in aliases
                assert (old!=new)==(family==12 and table<2)
                counts['retired'if old!=new else 'kept']+=1
    assert counts==dict(kept=182,retired=14)
    assert raw[off(38,0xc8ee):off(38,0xc8f8)]==bytes.fromhex('4cf8c8')+b'\xea'*7
    assert image[off(38,0xc8ee):off(38,0xc8f8)]==bytes.fromhex('4cf8c88d15514c60beea')
    return dict(redirects=aliases,selectors=counts,descriptors=66,retained_streams=52,retired=retired)


def gate(raw,image):
    before,after=Bus(raw),Bus(image)
    hist=Counter()
    for who in range(256):
        for flags in range(256):
            pair=[]
            for m in (before,after):
                m.A=0xd7;m.io=[];m[0x6002]=who;m[0x145]=0xb2
                cpu=NesMPU(memory=m,pc=0xdfe8)
                cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=0xa5,37,91,flags,224
                cpu.stPushWord(0x5aff)
                for _ in range(20):
                    if cpu.pc in (0x99fe,0xbe60):break
                    cpu.step()
                else:raise AssertionError((who,flags,cpu.pc))
                assert (cpu.x,cpu.y,cpu.sp,m[0x145],m[223+256],m[224+256])==(37,91,222,0xb2,0xff,0x5a)
                pair.append(cpu)
            a,b=pair
            if who==12:
                assert (a.pc,a.a,b.pc,b.a)==(0x99fe,12,0xbe60,0xe6)
                assert b.p==a.p|1 and not before.io and after.io==[(0x5115,0xe6)]
            else:
                assert (a.pc,a.a,a.p,before.io,before.A)==(b.pc,b.a,b.p,after.io,after.A)
            assert b.pc==(0xbe60 if who in (6,12,18)else 0x99fe)
            hist[b.processorCycles-a.processorCycles]+=1
    return dict(raw_x_flags=sum(hist.values()),cycle_changes=hist,direct=[6,12,18])


def run(raw,image,out=OUT):
    assert C.inverse(image)==raw
    q=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),source=Host.source_order(),
           registry=registry(raw,image),gate=gate(raw,image),passed=True,
           tracks={k:C.SONGS[i] for k,i in zip(C.ROLES,C.TRACKS)},
           bindings={Path(p).name:H(Path(p).read_bytes())for p in (__file__,C.__file__,Host.__file__)})
    print(q['registry'],q['gate'])
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


if __name__=='__main__':run(C.parent(),C.compose(C.parent()))
