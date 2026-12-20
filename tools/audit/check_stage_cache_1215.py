"""Execute the packed card helper against cold, occupied and partially warm slots."""
from unittest.mock import patch
from py65.devices.mpu6502 import MPU
import study_stage_tokens_1215 as trial

pack = trial.parent.cache.refill.pack


def decode(image):
    class Source(pack.P.G.Source):
        def __init__(self, raw):
            self.raw = raw
            self.page, self.start = 672, 960
            self.remaining = self.consumed = 0
            self.parts = []
    with patch.object(pack.P.G, 'Source', Source):
        banks, parts = pack.P.G.decode(image)
    assert len(parts) == 58
    return b''.join(banks)


def run():
    raw = pack.P.Binding.ROM.read_bytes()
    image = trial.compose(raw)
    assert trial.inverse(image) == raw
    source, data = decode(raw), decode(image)
    assert pack.pages(source) == pack.pages(data)
    pages = [v for v,_ in pack.pages(source)]
    desired = pack.P.PAGES
    helper = pack.P.START
    assert data[0x3f3c:0x3f3f] == bytes((0x20, helper & 255, helper >> 8))
    assert data[0x3f00:0x3f0a] == bytes.fromhex('0878ad7907297f8d0020')
    peak = 0
    cases = 0
    for start in range(8):
        for mask in range(64):
            m = bytearray(65536)
            m[0xa000:0xe000] = data
            m[0x771],m[0x773],m[0x73f] = 1,1,7
            m[0xde31] = 0
            m[0xde50] = start
            m[0xdeb0:0xdef1] = b'\xff'*65
            for slot in range(8):
                page = desired[slot] if mask & (1<<slot) else slot
                if not mask:
                    m[0xde40+slot] = 255
                else:
                    m[0xde40+slot] = page
                    m[0xdeb0+page] = slot
                    pos = 0xa000+slot*256
                    m[pos:pos+256] = pages[page]
                m[0xde48+slot] = int(bool(mask))
            for tick in range(16):
                missing = [p for p in desired if m[0xdeb0+p] == 255]
                m[0x1e1:0x1e3] = bytes((0xff,0x8f))
                cpu = MPU(memory=m,pc=helper)
                cpu.x,cpu.y,cpu.sp,cpu.p = 131,177,224,0x34 | (mask&3)
                before = cpu.p
                while cpu.pc != 0x9000:
                    assert 0xd600 <= cpu.pc < 0xdc00 and cpu.processorCycles < 30000
                    cpu.step()
                peak = max(peak,cpu.processorCycles)
                assert (cpu.a,cpu.x,cpu.y,cpu.sp,cpu.p) == (0,131,177,226,before|2)
                assert m[0xde31] == 0
                for p in range(65):
                    slot = m[0xdeb0+p]
                    if slot != 255:
                        assert slot < 8 and m[0xde40+slot] == p
                        pos = 0xa000+256*slot
                        assert m[pos:pos+256] == pages[p]
                cases += 1
                if not missing:
                    break
                assert m[0xdeb0+missing[0]] < 8
            else:
                raise AssertionError((start,mask,missing))
    print('All 65 score pages identical, 512 cache layouts, calls', cases, 'peak cycles', peak)


if __name__ == '__main__':
    run()
