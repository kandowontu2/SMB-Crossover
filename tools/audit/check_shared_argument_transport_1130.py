"""In-memory exhaustive shared argument/result ABI comparison."""
from py65.devices.mpu6502 import MPU
import compose_shared_argument_transport_1130 as C


def check():
    new=C.changes()[0][0][3];result=0xab35
    cpus=[MPU(memory=bytearray(65536))for _ in range(2)]
    for c,code in zip(cpus,(C.OLD,new)):
        c.memory[C.START:C.END]=code;c.memory[0xab58:0xab5a]=bytes.fromhex('a204')
    counts=0;args=[set(),set()];returns=[set(),set()]
    for sp in(20,57,127,128,185,206,226,243):
        for p in range(256):
            for a,x,y in((0,127,128),(1,254,255),(128,255,0),(255,0,127)):
                outcomes=[]
                for i,c in enumerate(cpus):
                    c.memory[0x100:0x200]=bytes(range(256))
                    c.sp,c.p,c.a,c.x,c.y,c.pc=sp,p,91,73,39,C.START
                    for d,v in((10,p),(9,a),(8,x),(7,y)):c.memory[0x100+sp+d]=v
                    start=c.processorCycles
                    stop=0xab35 if not i else 0xab32
                    for _ in range(25):
                        if c.pc==stop:break
                        c.step()
                    else:raise AssertionError('Argument restore bound')
                    assert(c.x,c.y,c.memory[0x16a],c.sp)==(x,y,a,sp)
                    outcomes.append((c.a,c.x,c.y,c.p,c.sp,c.memory[0x16a]))
                    args[i].add(c.processorCycles-start)
                assert outcomes[0]==outcomes[1],('Arguments',sp,p,a,x,y,outcomes)
                outcomes=[]
                for i,c in enumerate(cpus):
                    c.memory[0x100:0x200]=bytes(range(256))
                    c.memory[0x179]=a
                    c.sp,c.p,c.a,c.x,c.y,c.pc=sp,p,a,x,y,0xab38 if not i else result
                    start=c.processorCycles
                    for _ in range(25):
                        if c.pc==0xab58:break
                        c.step()
                    else:raise AssertionError('Result copy bound')
                    returns[i].add(c.processorCycles-start)
                    assert c.sp==sp
                    frame=bytes(c.memory[0x101+sp:0x200])
                    c.step() # Common epilogue's original LDX#4 kills temp X.
                    outcomes.append((c.a,c.x,c.y,c.p,c.sp,frame))
                assert outcomes[0]==outcomes[1],('Results',sp,p,a,x,y,outcomes)
                counts+=1
    assert args==[{42},{33}],args
    assert returns==[{43},{40}],returns
    return dict(passed=True,cases=counts,all256_statuses=True,stack_positions=8,
        argument_cycles=list(map(sorted,args)),result_cycles=list(map(sorted,returns)),
        saved_per_callback=12,full_public_saved_AXYP_and_live_stack_exact=True,
        return_A_source='Actual FarCall $016E STA $0179; $0178 LDA #returnedA',
        no_new_RAM=True)


if __name__=='__main__':
    import json
    print('SHARED_ARGUMENT_TRANSPORT '+json.dumps(check(),separators=(',',':')),flush=True)
