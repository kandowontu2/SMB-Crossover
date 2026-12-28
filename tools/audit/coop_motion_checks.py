"""Compare P2 terrain probes with the last verified single-pixel walker."""
from hashlib import sha256
import ast
import subprocess
from itertools import product
from py65.devices.mpu6502 import MPU
import coop_alias_checks as audit


def original_walker(candidate):
    # Recover just the previous source literal, without executing old code.
    source=subprocess.check_output(['git','show','4bd4542c:tools/audit/coop_mario_kernel.py'])
    node=next(n for n in ast.parse(source).body if isinstance(n,ast.Assign)
              and getattr(n.targets[0],'id',None)=='SOURCE')
    result=bytearray(candidate)
    start=16+43*8192
    code=audit.K.assemble(ast.literal_eval(node.value),0xa880)
    for lo,hi in ((0x880,0xbcc),(0xc0b,0xd0a)):
        result[start+lo:start+hi]=code[lo-0x880:hi-0x880]
    assert sha256(result[start+0x880:start+0xd0a]).hexdigest()=='4f7f291dee8e9f0914ab2d4ef5e163e85ee4a018852ca9edd17c659cc1264cc8'
    # Match the new air rule above row zero. These trajectories begin
    # at Y >= 48 with a maximum eight-pixel rise, so the new top stop
    # at Y=16 cannot be reached. Check that boundary independently.
    source=ast.literal_eval(node.value)
    assert source.count('bcc @roof')==1
    sky=audit.K.assemble(source.replace('bcc @roof','bcc @air'),0xa880)
    assert len(code)==len(sky) and sum(a!=b for a,b in zip(code,sky))==1
    result[start+0x880:start+0xbcc]=sky[:0x34c]
    return result


def check_bump(candidate):
    """Enter the shot worker with a queued head hit. Stop at the native block handler."""
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    at=16+110*8192
    m[0xa000:0xc000]=candidate[at:at+8192]
    count=0
    for page,x,offset,scroll in product((0,1),(0,5,13,240),(3,12),range(256)):
        world=page*256+x+offset+scroll
        m[0x71d],m[0x71f],m[0x753]=page,scroll,1
        m[0x5d9d],m[0x5da5],m[0x5da6],m[0x5da7]=x,offset-1,95,48
        row=(scroll%13)*16
        m[0x5daa]=scroll%3
        m[5]=offset-1
        m[0x5dba],m[0x5dbb]=0x51,row+(world//16)%16
        cpu.pc,cpu.sp=0xa880,255
        for _ in range(100):
            if cpu.pc==0x9ef5:break
            cpu.step()
        assert cpu.pc==0x9ef5
        assert m[5]==row and m[0xbd]==row+(32 if m[0x5daa] else 16)
        assert m[0x5c]*256+m[0x75]==world&0xfff0
        assert m[9]+256*m[10]==0x300+208*((world//256)%2)+(world//16)%16
        count+=1
    return count


def compare(candidate):
    assert check_bump(candidate)==4096
    reference=original_walker(candidate)
    cpus=[MPU(memory=bytearray(65536)) for _ in range(2)]
    base=16+43*8192
    for cpu,image in zip(cpus,(reference,candidate)):
        cpu.memory[0xa000:0xc000]=image[base:base+8192]
        cpu.memory[0xc000:0xe000]=image[16+78*8192:16+79*8192]
    def tick(cpu):
        m=cpu.memory
        m[15],m[0xdd],m[0x768]=8,pad,49
        m[0x71d],m[0x71f]=page,cam
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x5d9c:0x5da0]=bytes((194,x,y,v&255))
        m[0x5da1],m[0x5daa]=cam,form
        cpu.pc,cpu.sp,cpu.p=0xa880,255,48
        cpu.stPushWord(0x7fff)
        start=cpu.processorCycles
        for _ in range(1500):
            if cpu.pc in (0x15a,0x8000):break
            cpu.step()
        else:raise AssertionError(cpu.pc)
        hit=m[0x5dba]
        bump=(m[0x5da5]+(cpu is cpus[1]),m[0x5da6],m[0x5da7],m[0x5dbb]) if hit>1 else None
        return (cpu.pc,cpu.sp,m[0x5d9c:0x5da5],m[0x5da8:0x5dbb],bump),cpu.processorCycles-start
    stats={}
    for terrain in (0,1,2):
        tiles=bytes((0,0x51,0xc2,0,0xc3,0xc0,0,0)[(i*5+i//16+terrain)%8] if terrain else 0 for i in range(416))
        for cpu in cpus:cpu.memory[0x300:0x4a0]=tiles
        for form,v,pad,offset in product((0,1,2),range(-8,7),(0,1,2),range(32)):
            x=(0,6,13,240)[offset%4]
            y=(48 if offset<16 else 192)+(offset%16)
            cam=(offset*17-x)&255
            page=offset%5
            old,a=tick(cpus[0])
            new,b=tick(cpus[1])
            assert old==new,(terrain,form,v,pad,offset,old,new)
            key='rise' if v<0 else 'fall' if v else 'level'
            row=stats.setdefault(key,[0,0,0])
            row[0]+=1
            row[1]+=a
            row[2]+=b
    print(stats)
    assert all(new<old for _,old,new in stats.values()),stats
    return stats


if __name__=='__main__':
    new=audit.M.compose(audit.K.probe(audit.N.Lives.T.B.ROM.read_bytes()))
    compare(new)
