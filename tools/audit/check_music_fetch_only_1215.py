"""Run the actual shared bank selector and compare loaded banks on every route."""
from pathlib import Path
import compose_music_fetch_only_1215 as change
import qualify_zelda2_loader_workspace_1214 as q


class Bus(q.C.Routes.S.D.Bus):
    def __getitem__(self,at):
        if at==0x2007:
            self.trace.append((self.page,self.ppu_address))
        return super().__getitem__(at)


def run():
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=change.compose(raw)
    assert change.inverse(image)==raw
    print(q.H(image),flush=True)
    obj=q.C.program(raw,True)['new']
    machines=[]
    for data in (raw,image):
        m=Bus(data,data[1048592+743*1024:1048592+756*1024])
        m.trace=[]
        m[0x7c4]=0xa5
        machines.append(m)
    summary=[]
    for target in (None,*range(1,16),0,12,0,7,0):
        states=[]
        cycles=[]
        for m in machines:
            m.trace=[]
            cpu=q.C.Routes.S.D.NesMPU(memory=m,pc=0xd900 if target is None else obj['symbols']['Route'])
            cpu.a=target or 0
            cpu.sp=0xd7
            cpu.p=0x75
            cpu.stPushWord(0x7aff)
            for _ in range(8000000):
                if cpu.pc==0x7b00 and cpu.sp==0xd7:
                    break
                assert m[cpu.pc], (target,hex(cpu.pc))
                cpu.step()
            else:
                raise AssertionError((target,hex(cpu.pc)))
            if target is None:
                assert bytes(m.ram[4][0x1ff0:0x1ff4])==bytes((83,89,11,3))
                list.__setitem__(m,slice(q.C.Routes.S.START,q.C.Routes.S.END),obj['images']['HOOK'])
            assert m.low==0 and m.c==4
            states.append((cpu.a,cpu.x,cpu.y,cpu.p,m.trace,bytes(m.ram[4][0x1ff0:0x1ff4]),
                           [q.H(bank) for bank in m.ram[5:8]],q.H(m.ram[4][0x1c00:0x1f68])))
            cycles.append(cpu.processorCycles)
        assert states[0]==states[1],(target,[i for i,(a,b) in enumerate(zip(*states)) if a!=b])
        assert cycles[1]<=cycles[0]
        print(target,len(m.trace),cycles[0]-cycles[1],flush=True)
        summary.append(dict(target=target,reads=len(m.trace),cycles=cycles,banks=states[0][6]))
    return summary


if __name__=='__main__':
    run()
