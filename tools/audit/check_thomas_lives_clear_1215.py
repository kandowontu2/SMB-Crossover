"""Compare Thomas B000 through return from AE35, including saved scratch."""
from pathlib import Path
from random import Random
from py65.devices.mpu6502 import MPU
import study_thomas_lives_clear_1215 as trial


def run(image, seed):
    start = trial.AT - 0xe35
    memory = bytearray(seed)
    memory[0xa000:0xc000] = image[start:start+8192]
    cpu = MPU(memory=memory, pc=0xb000)
    cpu.a, cpu.x, cpu.y, cpu.p = seed[:4]
    cpu.sp = 0xe0
    for _ in range(16000):
        if cpu.pc == 0xb03e:
            return (cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp, memory[:0xa000],
                    memory[0xc000:]), cpu.processorCycles
        cpu.step()
    raise AssertionError(hex(cpu.pc))


if __name__ == '__main__':
    raw = (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    before, after = trial.parent.compose(raw), trial.compose(raw)
    assert trial.inverse(after) == raw
    rng = Random(1215)
    for index in range(64):
        seed = rng.randbytes(65536)
        left, old = run(before, seed)
        right, new = run(after, seed)
        assert left == right and new < old, index
    print('64 matched B000-B03E states, cycles', old, new)
