"""Inject the fixed MMC5 split IRQ at each new lookup step, including PHP/PLP."""
import json
import compose_turtle_variants_1213 as Build
import check_kirby_joint_irq_1211 as IRQ
from verify_native_relocation import NesMPU

def state(c):
    return c.pc,c.sp,c.a,c.x,c.y,c.p

def check(raw,image):
    p=Build.Selector.component()
    s=p['symbols']
    fixed=IRQ.fixed(raw,image)
    mem=bytearray(65536)
    for bank,pc in ((126,0x8000),(102,0xa000),(50,0xc000),(110,0xe000)):
        at=Build.off(bank,pc)
        mem[pc:pc+8192]=image[at:at+8192]
    assert mem[0xfffe:]==bytes([0,128])
    assert mem[0x8000:0x8044]==image[Build.off(104,0x8000):Build.off(104,0x8044)]
    cuts=0
    for variant,row in enumerate(p['tracks']):
        mem[s['TnVariant']]=variant
        for role,song in enumerate(row):
            mem[s['JParam']]=role
            mem[0x137]=role*19
            mem[0x138]=variant&1
            c=NesMPU(memory=mem,pc=p['hook_pc'])
            # py65 sets the synthetic B bit when RTI/PLP restores status.
            c.sp,c.p,c.y=0xbe,0x71,0xa5
            for _ in range(40):
                if c.pc==s['TnNativeInit']:break
                for pending in (0,128):
                    mem[0x5204]=pending
                    before=state(c)
                    live=bytes(mem[0x101+c.sp:0x200])
                    low=bytes(mem[:0x100])
                    clock=c.processorCycles
                    c.irq()
                    for _ in range(80):
                        if (c.pc,c.sp)==before[:2]:break
                        c.step()
                    assert state(c)==before and c.processorCycles-clock==120,(before,state(c),c.processorCycles-clock)
                    assert mem[0x101+c.sp:0x200]==live and mem[:0x100]==low
                    cuts+=1
                c.step()
            assert c.pc==s['TnNativeInit'] and (c.a,c.x,c.y)==(song-1,role,0xa5)
    return dict(passed=True,fixed=fixed,cuts=cuts,cycles=120,variants=4,roles=12,
                scope='Lookup through native Init entry only, IRQ-enabled fixture, both split status values.')

if __name__=='__main__':
    raw=Build.Lease.ROM.read_bytes()
    image=Build.compose(raw)
    result=check(raw,image)
    out=Build.ROOT/'build/turtle-irq-1213/receipt.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(result,candidate=Build.H(image)))+'\n')
    print(result['cuts'])
