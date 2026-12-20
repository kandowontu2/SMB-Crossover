"""Private trial splitting roster stores at Y=176 on fresh starts only."""
import study_lives_reset_mirrors_1215 as Parent
import study_lives_early_roster_1215 as Early


def blocks():
    (inventory, _, merged), (guest, _, skipped) = Early.blocks()
    first, _ = Early.Base.F.assemble('''lda #0
 ldy #74
Loop:
 sta $7bec,y
 sta $7ca1,y
 sta $6bbc,y
 sta $6cbc,y
 sta $6dbc,y
 iny
 bne Loop
 ldx #177
 stx $073f''', 0xa200)
    # The overlapping last span only contributes $6F06..$6F36.
    second, _ = Early.Base.F.assemble('''lda $073f
 and #176
 tay
 lda #0
Loop:
 sta $6c06,y
 sta $6d06,y
 sta $6e06,y
 sta $6e37,y
 iny
 bne Loop
 ldx #111
 stx $04
 ldx #55
 stx $03
 sec''', 0xb4af)
    assert len(first) <= len(merged) and len(second) == len(skipped)
    return [(inventory, merged, first.ljust(len(merged), b'\xea')), (guest, skipped, second)]


def change(image, reverse):
    data = bytearray(image)
    for at, old, new in blocks():
        if reverse:
            old, new = new, old
        assert data[at:at+len(old)] == old
        data[at:at+len(old)] = new
    return bytes(data)


def compose(raw):
    return change(Parent.compose(raw), False)


def inverse(image):
    return Parent.inverse(change(image, True))


def check_memory():
    from py65.devices.mpu6502 import MPU
    class Bus(list):
        def __setitem__(self, addr, value):
            if isinstance(addr, int):
                writes.add(addr)
            super().__setitem__(addr, value)
    writes = set()
    ram = Bus([0xa5]*65536)
    first, second = [entry[2] for entry in blocks()]
    ram[0xa200:0xa21f] = first
    ram[0xb4af:0xb4cf] = second
    guest = set(range(0x6c06, 0x6f37))
    inventory = set(range(0x7c36, 0x7da1))
    early = {base+i for base in (0x6c06, 0x6d06, 0x6e06) for i in range(182)}
    for task in range(16):
        for fresh in (False, True):
            ram[0x6c06:0x6f37] = [0xa5]*len(guest)
            ram[0x7c36:0x7da1] = [0xa5]*len(inventory)
            ram[0x73f] = task
            writes.clear()
            cpu = MPU(memory=ram, pc=0xa200)
            if fresh:
                while cpu.pc != 0xa21f:
                    assert 0xa200 <= cpu.pc < 0xa21f and cpu.processorCycles < 8000
                    cpu.step()
                assert writes == inventory | early | {0x73f}
                assert ram[0x73f] == 0xb1 and cpu.a == cpu.y == 0
            cpu.pc = 0xb4af
            while cpu.pc != 0xb4cf:
                assert 0xb4af <= cpu.pc < 0xb4cf and cpu.processorCycles < 12000
                cpu.step()
            expected = guest | (inventory if fresh else set())
            assert writes == expected | {3, 4} | ({0x73f} if fresh else set())
            assert all(ram[i] == 0 for i in expected)
            assert (cpu.a,cpu.x,cpu.y,ram[3],ram[4],cpu.p&1) == (0,55,0,55,111,1)
    print('32 isolated memory cases passed. Intermediate readers not covered.')


if __name__ == '__main__':
    check_memory()
