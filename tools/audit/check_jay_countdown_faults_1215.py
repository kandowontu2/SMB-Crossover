"""Reject bad decoded bytes and recover after a foreign character mount."""
from unittest.mock import patch
from pathlib import Path
import json
import check_jay_countdown_1215 as gate
import qualify_jay_output_tail_faults_1215 as f

T,N,Q,S=f.T,f.N,f.Q,f.S

class CPU(S.CPU):
    compare_pc=0xba68
    def phase(self,m):
        return m.ram[1][0x1836]

    def step(self):
        m=self.memory
        if self.pc==self.compare_pc and m.rawtags[1]==1 and getattr(m,'inject',None):
            if (self.phase(m),m.rawtags[2],m[3]+256*m[4])==m.inject:
                self.a^=1
                m.inject=None
        return super().step()

def run():
    raw=T.ROM.read_bytes()
    image=gate.build.compose(raw)
    data=json.loads(gate.out.read_bytes())
    record=data['jay_countdown_1215']
    assert record['image']==gate.test.H(image)
    cases=exercise(image,record['results'])
    record.update(faults=cases,retries=4,fault_test=gate.test.H(Path(__file__).read_bytes()))
    gate.out.write_text(json.dumps(data))

def exercise(image,names,CPU=CPU):
    cookie=gate.build.pages.P.P.carrier(image)[0x39d:0x3ad]
    cases=[]
    with patch.object(S,'Bus',Q.Bus),patch.object(S,'CPU',CPU):
        for name in names:
            seed,_=S.cold(image,name)
            with T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',S.Profile.normal_nmi):
                Q.fields(seed)
                reads=seed.ppu_reads
                Q.call(seed,0xa696)
                assert seed.ppu_reads==reads
                f.foreign_then_retire(seed)
                clean=N.fork(seed)
                expected=T.regs(Q.call(clean,0xa696))
                for phase in (0,1):
                    for bank,addr in ((2,0xc100),(2,0xc1ee),(2,0xc500),(3,0xdf1f)):
                        m=N.fork(seed)
                        m.inject=(phase,bank,addr)
                        n=len(m.jay_returns)
                        Q.call(m,0xa696)
                        assert m.inject is None and len(m.jay_returns)==n+1
                        assert not m.jay_returns[-1]['AXYP_SP'][3]&1
                        assert m.ram[2][0x1fe0]==m.ram[3][0x1fe0]==0
                        if bank==3:
                            Q.fields(m)
                            assert T.regs(Q.call(m,0xa696))==expected
                            Q.equal(clean,m,cookie,cookie)
                        cases.append((name,phase,bank,addr))
                        print(cases[-1],flush=True)
    return cases

if __name__=='__main__':
    run()
