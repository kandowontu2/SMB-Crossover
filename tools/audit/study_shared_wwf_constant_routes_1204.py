"""Read-only current WWF constant-route cost/ABI study; no candidate writer."""
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_sonic_point_read_1204 as Point
import compose_shared_lag_pair_1204 as Pair
import study_shared_frame_cache_costs_1203 as P

ROOT=Point.ROOT
H=lambda b:sha256(b).hexdigest()
PARENT=Point.CANDIDATE
OFF=lambda bank,pc:16+bank*8192+(pc&8191)


def inputs(raw):
    assert H(raw)==PARENT
    c6=Point.inverse(raw);old=Pair.inverse(c6)
    for bank in(87,96):
        assert raw[OFF(bank,0xa000):OFF(bank,0xa000)+8192]==old[OFF(bank,0xa000):OFF(bank,0xa000)+8192]
    q=raw[OFF(96,0xb7dc):OFF(96,0xb7dc)+108]
    rows=[(int.from_bytes(q[i:i+2],'little'),q[i+2])for i in range(0,108,3)]
    assert raw[OFF(96,0xb2cb):OFF(96,0xb2cb)+4]==bytes.fromhex('38601860')
    return dict(profile_parent_SHA256=H(old),current_SHA256=H(raw),
        unchanged_native_banks={str(b):H(raw[OFF(b,0xa000):OFF(b,0xa000)+8192])for b in(87,96)},
        table=rows,constant_No_rows=[i for i,v in enumerate(rows)if v==(0xb2cd,0xe0)],
        constant_Yes_rows=[i for i,v in enumerate(rows)if v==(0xb2cb,0xe0)])


class Trace(P.Cost):
    def __init__(self):
        super().__init__('WWF service rows');self.services=[];self.open=[]

    def run(self,c,stop):
        saved=c.step
        def observe():
            m=c.memory;tag,pc=P.T.point(c)
            for r in self.open[:]:
                if(pc,c.sp)==r['_stop']:
                    self.open.remove(r)
                    r['source_cycles_including_nested']=self.clock(c)-r.pop('_begin')
                    r['end_AXYP_SP']=list(P.T.regs(c))
                    r['end_SMC33']=P.T.peek(m,0x15a,0x17b).hex()
                    r.pop('_stop');self.services.append(r)
            if tag==0xd7 and 0xb020<=pc<0xb08c and(pc-0xb020)%3==0:
                self.open.append(dict(row=(pc-0xb020)//3,entry=pc,entry_AXYP_SP=list(P.T.regs(c)),
                    entry_SMC33=P.T.peek(m,0x15a,0x17b).hex(),
                    _begin=self.clock(c),_stop=(0x16e,(c.sp+2)&255),resolved=[]))
            if tag==0xe0 and pc==0xb797:
                for r in self.open:r['resolved'].append(c.a)
            return saved()
        c.step=observe
        try:super().run(c,stop)
        finally:c.step=saved
        assert not self.open,self.open


def qualify(raw):
    proof=inputs(raw)
    with P.T.context():
        m=P.T.Q.P.start(raw,'HULK HOGAN')
        for _ in range(16):P.T.B.main_step(m,0,P.Cost('warm'))
        samples=[]
        for phase,pad in(('idle',0),('Right',1)):
            P.T.clear(m);tr=Trace();P.T.B.main_step(m,pad,tr)
            samples.append(dict(phase=phase,source_Main_cycles=tr.cycles,services=tr.services,
                resolver_calls=tr.far[0xe0,0xb797],
                constants_reached=[r for r in tr.services if r['row']in proof['constant_No_rows']+proof['constant_Yes_rows']]))
    return dict(passed=True,qualification=False,source_CPU_only=True,Mesen=False,ROM_files=0,
        inputs=proof,samples=samples,
        scope='One genuine Hogan cold/menu/Start;16 idle warm updates, then one idle and one Right Main. Cost observations only; no rewrite, ISR, failure or native claim.')


if __name__=='__main__':
    print('WWF_CONSTANT_STUDY '+json.dumps(qualify(Point.ROM.read_bytes()),separators=(',',':')),flush=True)
