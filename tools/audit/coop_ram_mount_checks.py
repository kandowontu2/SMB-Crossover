"""Stdout-only CPU checks for the hypothetical CHR/WRAM12 mount.

Use the bounded runner, output build/coop-ram-mount, max-files1.
This creates no ROM, allocation, mapper-header change or native receipt.
The only overlays are hypothetical container/source bytes in this bus.
"""
from collections import Counter
from hashlib import sha256
from itertools import product
from functools import lru_cache
import json

from py65.devices.mpu6502 import MPU

import coop_ram_mount as M

PIN = '4eab0d8393ca9ccc43f1454e3aaab0e39b9ac7efc59534f51962ec18d1b53bbe'
GROUND = 'debe3adeeef93ac5c5fb59b09c149f797b85bc2d64fe3a99fd590606d5041ecc'
FLIGHT = 'c85acb0435b3a2a8e6752054e2027e319d780dbc575b4646f796c6f420a914c6'
H = lambda b: sha256(b).hexdigest()
OFF = lambda bank, pc: 16 + bank*8192 + (pc & 8191)


@lru_cache(maxsize=8)
def fixture(seed,banks):
    """Immutable seed patterns reused by the thousands of probe CPU cases."""
    return (bytes((i*29+seed*19+17) & 255 for i in range(65536)),
            tuple(bytes((i*13+b*7+seed*3+11) & 255 for i in range(8192))
                  for b in range(banks)))


def snapshots():
    import coop_alias_checks as a
    import coop_kirby_flight as f
    base = a.N.Lives.T.B.ROM.read_bytes()
    ground = a.M.compose(a.K.probe(base))
    flight = bytearray(ground)
    f.install(flight)
    result = [('installed', base), ('co-op ground', ground), ('co-op flight', bytes(flight))]
    assert [H(raw) for _, raw in result] == [PIN, GROUND, FLIGHT]
    return result


class Bus(list):
    """Mode3 MMC5; 1KiB CHR; buffered PPUDATA and v/t/x/w PPU state.

    Both16-bank and8-bank WRAM decodes are explicit, not derived from fill.
    Actual $809A/$A03D instructions execute from the supplied image.
    No call is intercepted. Container bytes are overlaid only in their
    chosen ROM tag; the source image remains immutable.
    """
    def __init__(self, image, program, *, banks=16, seed=0, wide=False,
                 fault=None, old4=None, old12=None):
        low, ram = fixture(seed,banks)
        super().__init__(low)
        self.image, self.program, self.bank_count = image, program, banks
        self.ram = [bytearray(bank) for bank in ram]
        self.tags = [254, 170, 206, 255]
        self.cpu = None
        self.writes, self.executed, self.rom_reads = [], Counter(), set()
        self.ram_reads, self.ram_writes = Counter(), Counter()
        self.fault, self.fault_hits = fault or {}, Counter()
        self.ppu_reads, self.ppu_source_reads = 0, Counter()
        self.upper, self.last_chr, self.chr_banks = 0, 11, [0]*12
        self.ctrl = (seed*17 & 0x7b) | (4 if seed & 1 else 0)
        self.mask, self.v, self.t, self.fine_x, self.w = 0, (seed*503+0x3f7) & 0x3fff, 0, 0, 0
        self.buffer = 0x65
        self.hscroll, self.vscroll = (seed*61+37) & 255, (seed*79+91) & 255
        self.t = ((self.ctrl & 3) << 10) | ((self.hscroll >> 3) & 31) | ((self.vscroll & 0xf8) << 2) | ((self.vscroll & 7) << 12)
        self.fine_x = self.hscroll & 7
        self.initial_ppu = (self.ctrl, self.mask, self.v, self.t, self.fine_x, self.w)
        list.__setitem__(self, 0x145, self.tags[1])
        list.__setitem__(self, 0x7da1, self.tags[2])
        list.__setitem__(self, 0x146, 0x39+seed & 255)
        for at, value in ((0x779,self.ctrl),(0x77a,self.mask),(0x73f,self.hscroll),(0x740,self.vscroll)):
            list.__setitem__(self, at, value)
        # The actual current compact publisher reads these existing flags.
        for at, value in ((0x73ee,int(wide)),(0x7e05,int(wide)),(0x7e06,0xf7),
                          (0x7d9e,int(wide)),(0x7d9f,0x79),(0x73ec,3),(0x73ed,2)):
            list.__setitem__(self, at, value)
        for i in range(12):
            list.__setitem__(self, 0x147+i, (seed*17+i*23+11) & 255)
            list.__setitem__(self, 0x73e0+i, (0x80 | (i & 3)) if wide and i % 3 else 0)
        # Build the entry CHR tuple by executing the real canonical publisher,
        # not by implementing a Python imitation of its branch selection.
        cpu = MPU(memory=self, pc=0x809a)
        self.cpu = cpu
        cpu.sp, cpu.p = 0xef, 0x34
        cpu.stPushWord(0x5aff)
        for _ in range(1000):
            if cpu.pc == 0x5b00:
                break
            self.step(cpu)
        else:
            raise AssertionError(('canonical publisher timeout', hex(cpu.pc)))
        assert self.upper == 0 and self.last_chr == 11 and self.tags == [254,170,206,255]
        self.initial_chr = tuple(self.chr_banks)
        list.__setitem__(self, 0x146, 0x39+seed & 255)
        # Exactly six source pages from this snapshot. Only the prefix is a
        # hypothetical new-source overlay; the actual ROM is never edited.
        self.pages = {p:bytearray(image[1048592+p*1024:1048592+(p+1)*1024]) for p in M.PAGES}
        if program['staged']:
            used = program['worker_used_bytes']
            self.pages[M.PAGES[0]][:used] = program['worker'][:used]
        self.payload = b''.join(bytes(self.pages[p]) for p in M.PAGES)
        # Every initial payload/staging byte differs from expected output, so
        # ignored writes cannot accidentally pass due to convenient fill.
        target = self.ram[12 % banks]
        if banks == 16:
            target[:6144] = bytes(v ^ 0x5a for v in self.payload)
            if program['staged']:
                target[6144:6400] = bytes(v ^ 0x5a for v in self.pages[M.PAGES[0]][:256])
        if old4 is not None:
            self.ram[4][0x1ff0] = old4
        if old12 is not None:
            self.ram[12 % banks][0x1ff0] = old12
        self.before_ram = [bytes(b) for b in self.ram]
        self.before_low = bytes(list.__getitem__(self, slice(0,0x8000)))
        self.writes.clear()
        self.ram_reads.clear()
        self.ram_writes.clear()
        self.executed.clear()
        self.fault_hits.clear()
        self.minimum_sp = 255
        self.worker_entries = 0
        self.origin_tag = self.tags[(program['origin']-0x8000)//8192]
        self.overlay = dict(enumerate(program['bootstrap'],program['origin']))

    def physical_ram(self, address):
        if 0xa000 <= address < 0xe000:
            tag = self.tags[(address-0x8000)//8192]
            if not tag & 128:
                return tag % self.bank_count, address & 8191
        return None

    def __getitem__(self, address):
        if not isinstance(address,int):
            return list.__getitem__(self,address)
        if address >= 0x8000:
            ram = self.physical_ram(address)
            if ram:
                bank, offset = ram
                self.ram_reads[ram] += 1
                value = self.ram[bank][offset]
                # A one-shot inconsistent probe read, before any mutation.
                if offset == 0x1ff0 and self.fault.get('unstable_bank') == bank and self.ram_reads[ram] == 2:
                    self.fault_hits['unstable'] += 1
                    return value ^ 1
                return value
            window = (address-0x8000)//8192
            tag = self.tags[window]
            if address in getattr(self,'overlay',{}) and tag == self.origin_tag:
                return self.overlay[address]
            at = OFF(tag & 127,address)
            self.rom_reads.add(at)
            return self.image[at]
        if address == 0x2002:
            self.w = 0
            return 0x80
        if address == 0x2007:
            self.ppu_reads += 1
            value = self.buffer
            if self.v < 0x2000:
                # In8x8 mode MMC5 uses sprite registers; in8x16 forced blank
                # it selects the set of the most recently written register.
                sprite = not self.ctrl & 0x20 or self.last_chr < 8
                slot = self.v // 1024 if sprite else 8 + (self.v // 1024 & 3)
                page = self.chr_banks[slot]
                self.ppu_source_reads[page] += 1
                assert page in self.pages, ('unexpected source page',page,hex(self.v))
                self.buffer = self.pages[page][self.v & 1023]
            else:
                self.buffer = (self.v*17+7) & 255
            self.v = (self.v + (32 if self.ctrl & 4 else 1)) & 0x7fff
            if self.fault.get('ppu_read') == self.ppu_reads:
                self.fault_hits['ppu_read'] += 1
                value ^= 0x40
            return value
        return list.__getitem__(self,address)

    def __setitem__(self,address,value):
        if not isinstance(address,int):
            return list.__setitem__(self,address,value)
        pc = self.cpu.pc if self.cpu else None
        ram = self.physical_ram(address)
        if ram:
            bank, offset = ram
            self.ram_writes[ram] += 1
            self.writes.append((pc,'RAM',bank,offset,value))
            skip = self.fault.get('ignore_write') == (bank,offset)
            if self.fault.get('ignore_nth_write') == (bank,offset,self.ram_writes[ram]):
                skip = True
            if self.fault.get('break_music_restore') and bank == 4 and offset == 0x1ff0 and self.ram_writes[ram] > 1:
                skip = True
            if skip:
                self.fault_hits['ignore_write'] += 1
                return
            self.ram[bank][offset] = value
            return
        assert address < 0x8000, ('unexpected ROM write',pc,hex(address),value)
        self.writes.append((pc,'CPU',address,value))
        list.__setitem__(self,address,value)
        if 0x5114 <= address <= 0x5117:
            self.tags[address-0x5114] = value
        elif address == 0x5130:
            self.upper = value & 3
        elif 0x5120 <= address <= 0x512b:
            self.last_chr = address-0x5120
            self.chr_banks[self.last_chr] = self.upper*256 + value
        elif address == 0x2000:
            self.ctrl = value
            self.t = (self.t & ~0xc00) | (value & 3) << 10
        elif address == 0x2001:
            self.mask = value
        elif address == 0x2005:
            if not self.w:
                self.t = (self.t & ~31) | value >> 3
                self.fine_x = value & 7
            else:
                self.t = (self.t & ~0x73e0) | ((value & 7) << 12) | ((value & 0xf8) << 2)
            self.w ^= 1
        elif address == 0x2006:
            if not self.w:
                self.t = (self.t & 255) | ((value & 63) << 8)
            else:
                self.t = (self.t & 0x7f00) | value
                self.v = self.t
            self.w ^= 1

    def step(self,cpu):
        key = (tuple(self.tags),cpu.pc)
        self.executed[key] += 1
        if self.program['staged'] and cpu.pc == self.program['worker_address']:
            self.worker_entries += 1
        cpu.step()


def execute(image, program, *, banks=16, seed=0, flags=0x71, wide=False,
            fault=None, old4=None, old12=None, refuse=None, prefix_only=False):
    m = Bus(image,program,banks=banks,seed=seed,wide=wide,fault=fault,old4=old4,old12=old12)
    cpu = MPU(memory=m,pc=program['origin'])
    m.cpu = cpu
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp = m.v >> 8,m.v & 255,(seed*73+0x67)&255,flags,0xef
    if refuse == 'v': cpu.a = 0x40
    if refuse == 'mask': list.__setitem__(m,0x77a,0x18)
    if refuse == 'nmi': list.__setitem__(m,0x779,m.ctrl|128)
    entry = (cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp)
    cpu.stPushWord(0x5aff)
    before_stack = bytes(list.__getitem__(m,slice(0x100,0x100+cpu.sp+1)))
    original_live_stack = bytes(list.__getitem__(m,slice(0x100+cpu.sp+1,0x200)))
    # Capture after this genuine caller frame is established.
    saved_z = bytes(list.__getitem__(m,slice(3,10)))
    saved_reload = list.__getitem__(m,0x146)
    initial_ppu_reads = m.ppu_reads
    reached_payload = False
    for steps in range(500000):
        if cpu.pc == 0x5b00:
            break
        if cpu.pc == program['symbols'].get('FirstPage',program['symbols'].get('MountBody')):
            reached_payload = True
            if prefix_only:
                break
        m.minimum_sp = min(m.minimum_sp,cpu.sp)
        m.step(cpu)
    else:
        raise AssertionError(('mount timeout',hex(cpu.pc),m.tags,program['window'],fault))
    if prefix_only and reached_payload:
        assert bytes(m.ram[4]) == m.before_ram[4]
        assert m.ram[12 % banks][0x1ff0] == m.before_ram[12 % banks][0x1ff0]
        return dict(prefix_passed=True,steps=steps)
    assert cpu.pc == 0x5b00 and cpu.sp == entry[4], (hex(cpu.pc),cpu.sp,entry)
    assert (cpu.x,cpu.y) == entry[1:3], ((cpu.a,cpu.x,cpu.y,cpu.p),entry)
    assert (cpu.p & 0x4c) == (entry[3] & 0x4c), (cpu.p,entry[3])
    assert (cpu.p & 1) == int(cpu.a != 0), (cpu.p,cpu.a)
    assert bytes(list.__getitem__(m,slice(3,10))) == saved_z
    assert list.__getitem__(m,0x146) == saved_reload
    assert m.tags == [254,170,206,255]
    assert (list.__getitem__(m,0x145),list.__getitem__(m,0x7da1)) == (170,206)
    assert tuple(m.chr_banks) == m.initial_chr and m.upper == 0 and m.last_chr == 11
    if not refuse:
        assert (m.ctrl,m.mask,m.v,m.t,m.fine_x,m.w) == m.initial_ppu, ((m.ctrl,m.mask,m.v,m.t,m.fine_x,m.w),m.initial_ppu)
    assert bytes(list.__getitem__(m,slice(0x100+0xed+1,0x200))) == original_live_stack
    # Retired stack is allowed to differ only at/above the measured low-water.
    assert bytes(list.__getitem__(m,slice(0x100,0x100+m.minimum_sp+1))) == before_stack[:m.minimum_sp+1]
    assert not any(row[1]=='CPU' and row[2] in (0x5113,0x5114,0x5117,0x5100,0x5101,0x5102,0x5103,0x2001,0x5204)
                   for row in m.writes)
    # Every caller-owned CPU RAM byte outside the separately checked genuine
    # stack remains literal. Mapper/PPU registers are checked as hardware state.
    assert all(list.__getitem__(m,at) == m.before_low[at]
               for at in range(0x8000)
               if not (0x100 <= at < 0x200 or 0x2000 <= at < 0x6000)
               and not (refuse == 'mask' and at == 0x77a)
               and not (refuse == 'nmi' and at == 0x779)), 'caller RAM changed'
    for bank in range(banks):
        if bank == 12:
            continue
        if fault and fault.get('break_music_restore') and bank == 4:
            continue
        assert bytes(m.ram[bank]) == m.before_ram[bank], ('foreign RAM changed',bank)
    if cpu.a == 0:
        assert banks == 16 and bytes(m.ram[12][:6144]) == m.payload
        assert bytes(m.ram[12][6400 if program['staged'] else 6144:]) == m.before_ram[12][6400 if program['staged'] else 6144:]
        if program['staged']:
            assert bytes(m.ram[12][6144:6400]) == bytes(m.pages[M.PAGES[0]][:256])
            assert m.worker_entries == 1
        expected_reads = 12300 + (514 if program['staged'] else 0)
        assert m.ppu_reads-initial_ppu_reads == expected_reads
    if banks == 8 or refuse:
        assert not reached_payload and m.ppu_reads == initial_ppu_reads and m.worker_entries == 0
        assert not any(row[1]=='RAM' and row[3] != 0x1ff0 for row in m.writes)
    if fault:
        assert m.fault_hits, ('unused negative',fault)
    return dict(status=cpu.a,cycles=cpu.processorCycles,steps=steps,
                minimum_SP=m.minimum_sp,PPUDATA_reads=m.ppu_reads-initial_ppu_reads,
                staged_worker_entries=m.worker_entries,fault_hits=dict(m.fault_hits),
                bootstrap_bytes=program['bootstrap_bytes'],worker_bytes=program['worker_used_bytes'],
                executed_PCs=len(m.executed),rom_reads=m.rom_reads,
                foreign_RAM_unchanged=not (fault and fault.get('break_music_restore')))


def check():
    images = snapshots()
    counts, maximum, minimum, dependency = Counter(), 0, 255, set()
    configs = [('C',0xa000,True),('A',0xc000,True),('C',0xe900,True),
               ('A',0x8500,True),('C',0xa783,False),('A',0xc9f3,False)]
    sizes = []
    for window,origin,staged in configs:
        p = M.build(origin,window=window,staged=staged)
        sizes.append(dict(window=window,origin=origin,staged=staged,
                          bootstrap_bytes=p['bootstrap_bytes'],worker_used_bytes=p['worker_used_bytes'],
                          bootstrap_SHA256=H(p['bootstrap']),worker_SHA256=H(p['worker'])))
        for name,image in images:
            for seed,wide,flags in product(range(4),(False,True),(0x30,0x75,0x79)):
                r = execute(image,p,seed=seed,wide=wide,flags=flags)
                assert r['status'] == 0
                counts['full_success'] += 1
                maximum,minimum = max(maximum,r['cycles']),min(minimum,r['minimum_SP'])
                dependency.update(r['rom_reads'])
            for refusal in ('mask','nmi','v'):
                assert execute(image,p,refuse=refusal)['status'] == 1
                counts['entry_refusal'] += 1
            for marker in range(256):
                r = execute(image,p,banks=8,old4=marker)
                assert r['status'] == 2 and r['PPUDATA_reads'] == 0
                counts['64KiB_alias_refusal'] += 1
        # CPU probe covers all256 marker values and the equal/complementary
        # independent-bank patterns; no full6KiB fixture per permutation.
        for marker,other in product(range(256),(False,True)):
            assert execute(images[-1][1],p,old12=marker,old4=marker^(255 if other else 0),prefix_only=True)['prefix_passed']
            counts['independent_probe'] += 1
        image = images[-1][1]
        for fault,expected in [({'ignore_write':(12,0x1ff0)},2),
                               ({'ignore_nth_write':(12,0x1ff0,2)},2),
                               ({'unstable_bank':4},2),({'unstable_bank':12},2)]:
            assert execute(image,p,fault=fault)['status'] == expected
            counts['probe_fault'] += 1
        for offset in (0,255,256,1023,1024,3071,4096,6143):
            r = execute(image,p,fault={'ignore_write':(12,offset)})
            assert r['status'] == 3
            counts['payload_write_fault'] += 1
        for raw_read in (2,256,1025,1027,2052,6149,6150,6152,12300):
            raw_read += 514 if staged else 0
            r = execute(image,p,fault={'ppu_read':raw_read})
            assert r['status'] == 3
            counts['unequal_source_fault'] += 1
        if staged:
            for fault in ({'ignore_write':(12,6144)}, {'ignore_write':(12,6399)},
                          {'ppu_read':2},{'ppu_read':259},{'ppu_read':514}):
                r = execute(image,p,fault=fault)
                assert r['status'] == 3 and r['staged_worker_entries'] == 0
                counts['unverified_worker_refusal'] += 1
        # Broken restoration is explicitly reported, never called safe.
        r = execute(image,p,banks=8,fault={'break_music_restore':True})
        assert r['status'] == 4 and r['PPUDATA_reads'] == 0
        counts['restore_failure_reported'] += 1
    # Every genuinely read dependency byte is literal in all three snapshots.
    assert all(len({raw[at] for _,raw in images}) == 1 for at in dependency)
    ordered = sorted(dependency)
    return dict(passed=True,source_only=True,allocated_bytes=0,
        snapshots=[dict(name=n,SHA256=H(raw),header=raw[:16].hex()) for n,raw in images],
        configurations=sizes,cases=dict(counts),maximum_CPU_cycles=maximum,
        minimum_SP=minimum,entry_SP=0xef,stack_depth_including_caller_return=0xef-minimum,
        exact_existing_dependency_bytes=len(dependency),
        existing_dependency_SHA256=H(b''.join(at.to_bytes(4,'little')+images[0][1][at:at+1] for at in ordered)),
        dependencies='Actual physical126:$809A fixed publisher bridge and $8122 return, physical62:$A03D compact publisher, physical127 ChrPhysicalMap. Real instructions, no stubs.',
        tested='Full copy and independent buffered PPUDATA readback; all six pages; A/C destinations; A/C/E/fixed origins; legacy/direct/HUD/special CHR; both initial increment modes; genuine stack and full X/Y/V/D/I/ZP03..09 restoration; all PRG/CHR maps, PPUv/t/x/w and mask restoration; every foreign WRAM bank byte.',
        limitations=M.build()['requirements']+[
            'Header remains64KiB in all inspected images.16-bank tests are an explicit hypothetical128KiB model; no candidate image or header is emitted.',
            'The bus models ordinary128KiB bank12 and64KiB bank12->4 aliasing, not an actual N8 Pro mapper. Root native and physical cartridge qualification remain.',
            'Source admission checks software mirrors. Real forced blank/NMI exclusion, coherent map/PPU entry, ROM container allocation, source-page retirement and bank12 ownership must be established by integration.',
            'No interrupt injection, frame timing, visible rendering, native emulator or delivery claim.'],
        artifact_files_created=0)


if __name__ == '__main__':
    print(json.dumps(check(),indent=2))
