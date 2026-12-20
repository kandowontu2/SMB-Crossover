"""Exercise raw failure at each transfer boundary and a clean scene retry."""
from unittest.mock import patch
from pathlib import Path
import json
import check_jay_raw_pages_1215 as check
import qualify_jay_output_tail_faults_1215 as fixture

S,Q,T,N=check.S,check.Q,fixture.T,fixture.N
build=check.build


class Bus(Q.Bus):
    inject=None
    fired=False


class CPU(S.CPU):
    def step(self):
        m=self.memory
        if isinstance(m,Bus) and m.inject and self.pc==0xb892 and m.rawtags[1]==1:
            if (m.ram[1][0x1836],m[3]+256*m[4]+self.y)==m.inject:
                assert m[self.pc]==0xd1
                self.a^=1
                m.fired=True
                m.inject=None
        return super().step()


def run():
    raw=T.ROM.read_bytes()
    image=build.compose(raw)
    cookie=build.P.P.carrier(image)[0x39d:0x3ad]
    cases=[]
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        with patch.object(S,'Bus',Bus),patch.object(S,'CPU',CPU):
            seed,_=S.cold(image,name)
            with (T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),
                  patch.object(T.B.Profile,'normal_nmi',S.Profile.normal_nmi)):
                Q.fields(seed)
                reads=seed.ppu_reads
                Q.call(seed,0xa696)
                assert seed.ppu_reads==reads
                fixture.foreign_then_retire(seed)
                clean=N.fork(seed)
                expected=T.regs(Q.call(clean,0xa696))
                for phase in (0,255):
                    for addr in (0xc400,0xc4ff,0xc500,0xd7ff,0xd3be):
                        m=N.fork(seed)
                        m.inject=(phase,addr)
                        n=len(m.jay_returns)
                        call=Q.call(m,0xa696)
                        assert m.fired and len(m.jay_returns)==n+1
                        assert not m.jay_returns[-1]['AXYP_SP'][3]&1
                        assert m.ram[2][0x1fe0]==m.ram[3][0x1fe0]==0
                        cases.append((name,phase,addr,T.regs(call)))
                        if addr==0xd3be:
                            Q.fields(m)
                            assert T.regs(Q.call(m,0xa696))==expected
                            assert all(bytes(m.ram[b][0x1fe0:0x1ff0])==cookie for b in (1,2,3))
                            Q.equal(clean,m,cookie,cookie)
                        print(name,phase,hex(addr),'rejected',flush=True)
    data=json.loads(check.OUT.read_bytes())
    data['jay_raw_retry_1215']=dict(image=check.test.H(image),cases=cases,
        retries=4,source=check.test.H(Path(build.__file__).read_bytes()),
        test=check.test.H(Path(__file__).read_bytes()))
    check.OUT.write_text(json.dumps(data))


if __name__=='__main__':
    run()
