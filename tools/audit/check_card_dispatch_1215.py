"""Verify portrait destination and return chain for both screen callers."""
from py65.devices.mpu6502 import MPU
import capture_lives_native_1214 as native
import study_card_schedule_1215 as schedule


def trace(m, owner, timer, caller, status):
    m[0x6002], m[0x73f8] = owner, timer
    cpu = MPU(memory=m, pc=0xb345)
    cpu.sp, cpu.p = 0xf2, status
    cpu.stPushWord(caller-1)
    for _ in range(80):
        if cpu.pc in (0x15a,caller):
            break
        cpu.step()
    assert cpu.pc == (0x15a if owner else caller)
    if owner:
        # STA patched accumulator operand, then LDA mapper shadow.
        # This is the live FarCall prefix; the LDA replaces N and Z.
        assert m[0x15a:0x160] == [0x8d,0x62,1,0xad,0x45,1]
        cpu.step()
        cpu.step()
        ret = cpu.stPopWord()+1
        if ret != caller:
            assert m[ret]==0x60
            ret = cpu.stPopWord()+1
        assert ret==caller
    else:
        # The zero-owner RTS lands on LDA #0, or STA $0179 / PLA.
        if caller==0xb41f:
            cpu.step()
        else:
            cpu.step()
            cpu.step()
    assert cpu.sp==0xf2+(not owner and caller==0x16e)
    return (cpu.a,cpu.x,cpu.y,cpu.p,m[0x162],m[0x16a:0x16e],
            [m[a] for a in (0x6e1,0x147,0x146,0xbd,0x5c,0xa4,0x587,0x75,0x53e)])


def check():
    raw=native.T.B.ROM.read_bytes()
    image=schedule.compose(raw)
    assert schedule.inverse(image)==raw
    memory=[0]*65536
    memory[0x15a:0x160]=bytes.fromhex('8d6201ad4501')
    memory[0x145]=0x83
    memory[0x16e:0x172]=bytes.fromhex('8d790168')
    assert raw[16+3*8192+0x141f:16+3*8192+0x1421]==bytes.fromhex('a900')
    memory[0xb41f:0xb421]=[0xa9,0]
    for owner in range(256):
        for timer in (0,1):
            for caller in (0xb41f,0x16e):
                for status in (0x30,0xf7):
                    pair=[]
                    for data in (raw,image):
                        m=memory.copy()
                        m[0xb345:0xb3ec]=data[16+3*8192+0x1345:16+3*8192+0x13ec]
                        pair.append(trace(m,owner,timer,caller,status))
                    assert pair[0]==pair[1],(owner,timer,caller,status,pair)
    print('2048 dispatch comparisons passed')


if __name__=='__main__':
    check()
