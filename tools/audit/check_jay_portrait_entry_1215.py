"""Check the real JSR argument frame when retiring the redundant A save."""
from py65.devices.mpu6502 import MPU
import study_jay_pending_portrait_1215 as trial


def check():
    programs = (trial.ORIGINAL_PROGRAM(), trial.program())
    memories = []
    for program in programs:
        m = [0]*65536
        m[0xaf32:0xaf32+len(program[2])] = program[2]
        m[0x80c2] = 0x60
        m[0x4000:0x4004] = [0x20, 0x32, 0xaf, 0xea]
        memories.append(m)

    def enter(index, a, flags, selected, groups, mode):
        m = memories[index]
        m[0x6002], m[0x730b], m[0x771] = selected, groups, mode
        m[0x757] = m[0x753] = m[0x76e] = 0
        m[0x7da1], m[0xdfcb], m[0x16a] = 0x83, 0, a
        cpu = MPU(memory=m, pc=0x4000)
        cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = a, 0x67, 0x99, flags, 0xdf
        for _ in range(140):
            if cpu.pc == 0x15a:
                assert m[0x16a] == a
                assert m[0x16c:0x16e] == [0, 0xbe] and cpu.a == 0xd4
                stack = bytes(m[0x101+cpu.sp:0x1e0])
                if selected == 16 and groups in (32, 64) and mode == 1:
                    ret = programs[index][3]['AfterScene']-1
                    assert stack[:2] == ret.to_bytes(2, 'little')
                    stack = b'\0\0'+stack[2:]
                return cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp, stack
            cpu.step()
        raise AssertionError('Native far-call entry not reached')

    cases = 0
    for a in range(256):
        for flags in (0, 1, 0x24, 0x65, 0xa4, 0xe5):
            for selected, groups, mode in ((0,0,0),(16,0,1),(16,32,0),
                    (16,32,1),(16,64,1),(16,96,1),(16,32,3),(31,32,1)):
                assert enter(0,a,flags,selected,groups,mode) == enter(1,a,flags,selected,groups,mode)
                cases += 1
    print(cases, 'genuine JSR frames match at original native far-call entry', flush=True)
    return cases


if __name__ == '__main__':
    check()
