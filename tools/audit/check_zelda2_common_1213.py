"""Bounded actual-6502 Zelda II common-driver/score/private-state study.

No ROM writer or placement grant. One small receipt, no serialized code/data.
The paired fixture maps one hypothetical 8KiB bank simultaneously at A/C;
original source addresses9000/scoreA000 become C000/scoreB000. The unused
GreatTemple tail A936..AC0F is absent from the candidate memory image. Its
first table byte A935 stays because the authentic Star triangle reads it.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import struct
import sys

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble

NSF = next((ROOT / 'reference/new-roster-audio/zelda2').glob('*.nsf'))
ROM = Path('C:/NES/Zelda II - The Adventure of Link (USA).nes')
NSF_SHA = 'cd0fc0e30f53e23cc44f8bd0fcdd52eeb4f6cc25eba59fc665d0e3d5a5a9d01d'
ROM_SHA = '9fca03064a5113e6a92f550d9f42bac9ac1ae248a84df1f653d7cd7f76a1803d'
H = lambda value: sha256(value).hexdigest()
START, END, CODE_END = 0x9000, 0xac10, 0x9da8
GREAT_TEMPLE_START, UNUSED_START = 0xa935, 0xa936
PRIVATE, SAVE = 0x6f3d, 0x71dd
STATE = (0x707,) + tuple(range(0x7da, 0x800)) + tuple(range(0xe0, 0xf0))
TO_PRIVATE = {at: PRIVATE + index for index, at in enumerate(STATE)}
TEMP, REQUEST = PRIVATE + len(STATE), PRIVATE + len(STATE) + 1
TRACKS = (2, 4, 5, 6, 7, 12, 14, 15, 17, 24)
ROLES = dict(ground=5, water=4, underground=14, castle=12, sky_bonus=7,
             pipe_intro=2, star=15, death=24, game_over=24, victory=6,
             castle_clear=17, hurry=15)
HIGH_SITES = {0x9ba0: 0xa002, 0x9bdf: 0xa3cc, 0x9c1e: 0xa631, 0x9c5b: 0xa938}
SIZES = dict(imp=1, acc=1, imm=2, zpg=2, zpx=2, zpy=2, inx=2, iny=2,
             abs=3, abx=3, aby=3, ind=3, rel=2)


def sources():
    nsf, rom = NSF.read_bytes(), ROM.read_bytes()
    assert H(nsf) == NSF_SHA and H(rom) == ROM_SHA
    assert struct.unpack_from('<HHH', nsf, 8) == (0x8000, 0x87f9, 0x8803)
    assert list(nsf[112:120]) == list(range(8)) and nsf[123] == 0
    payload = nsf[128:]
    assert payload[0x1000:] == rom[0x19010:0x1ac20]
    assert len(payload[0x1000:]) == END - START
    return nsf, rom, payload


def cfg(payload):
    todo = [0x9010]; rows = {}
    while todo:
        pc = todo.pop()
        if pc in rows:
            continue
        assert START <= pc < CODE_END, ('CFG escaped common code', hex(pc))
        op, mode = MPU.disassemble[payload[pc - 0x8000]]
        assert op not in ('BRK', '???')
        n = SIZES[mode]
        value = (payload[pc + 1 - 0x8000] if n == 2 else
                 int.from_bytes(payload[pc + 1 - 0x8000:pc + 3 - 0x8000], 'little') if n == 3 else None)
        rows[pc] = dict(op=op, mode=mode, bytes=n, value=value)
        if mode == 'rel':
            todo.extend((pc + n, pc + 2 + (value if value < 128 else value - 256)))
        elif op == 'JSR':
            todo.extend((value, pc + n))
        elif op == 'JMP':
            assert mode == 'abs', ('Untyped indirect jump', hex(pc))
            todo.append(value)
        elif op not in ('RTS', 'RTI'):
            todo.append(pc + n)
    assert len(rows) == 1238
    return rows


def relocate(payload):
    rows = cfg(payload)
    image = bytearray(payload[0x1000:UNUSED_START - 0x8000])
    assert len(image) == 6454
    patches = []
    for pc, row in rows.items():
        mode, value = row['mode'], row['value']
        if mode not in ('abs', 'abx', 'aby'):
            continue
        dest = None
        if value in TO_PRIVATE:
            dest = TO_PRIVATE[value]
        elif START <= value < CODE_END:
            dest = value + 0x3000
        elif value == 0x9fff:
            dest = 0xafff
        elif 0xa000 <= value < END:
            dest = value + 0x1000
        elif value < 0x2000:
            raise AssertionError(('Unclassified source RAM', hex(pc), hex(value)))
        if dest is not None:
            image[pc - START + 1:pc - START + 3] = dest.to_bytes(2, 'little')
            patches.append((pc, value, dest))
    lines = ['.segment "HELPERS"']
    for site, address in HIGH_SITES.items():
        assert rows[site] == dict(op='LDA', mode='aby', bytes=3, value=address)
        lines.extend(['High%04X:' % site, ' php', ' lda $%04x,y' % (address + 0x1000),
                      ' clc', ' adc #$10', ' sta $%04x' % TEMP, ' plp',
                      ' lda $%04x' % TEMP, ' rts'])
    # Typed cold initializer implements only the ten established requests.
    # The NSF GameOver request24 only writes4017 and EC, unlike BGM starts.
    lines.extend(['Init:', ' php', ' pha', ' txa', ' pha', ' tya', ' pha',
                  ' lda #0', ' ldx #56', 'InitClear:',
                  ' sta $%04x,x' % PRIVATE, ' dex', ' bpl InitClear',
                  ' tsx', ' lda $0103,x', ' sta $%04x' % REQUEST,
                  ' lda #$80', ' sta $4017', ' ldx $%04x' % REQUEST,
                  ' cpx #9', ' beq InitRequest', ' lda #0', ' sta $4015',
                  ' ldx #19', 'InitApu:', ' sta $4000,x', ' dex', ' bpl InitApu',
                  'InitRequest:', ' ldx $%04x' % REQUEST, ' lda Eb,x',
                  ' sta $%04x' % TO_PRIVATE[0xeb], ' lda Family,x',
                  ' sta $%04x' % TO_PRIVATE[0x707], ' lda Ec,x',
                  ' sta $%04x' % TO_PRIVATE[0xec], ' jmp Return',
                  'Tick:', ' php', ' pha', ' txa', ' pha', ' tya', ' pha',
                  ' ldx #15', 'Borrow:', ' lda $e0,x', ' sta $%04x,x' % SAVE,
                  ' lda $%04x,x' % TO_PRIVATE[0xe0], ' sta $e0,x', ' dex', ' bpl Borrow',
                  ' jsr $c010', ' ldx #15', 'Release:', ' lda $e0,x',
                  ' sta $%04x,x' % TO_PRIVATE[0xe0], ' lda $%04x,x' % SAVE,
                  ' sta $e0,x', ' dex', ' bpl Release', 'Return:', ' pla', ' tay',
                  ' pla', ' tax', ' pla', ' plp', ' rts',
                  'Eb:', ' .byte 1,4,8,16,1,1,4,8,64,0',
                  'Family:', ' .byte 0,0,0,0,1,3,3,3,3,0',
                  'Ec:', ' .byte 0,0,0,0,0,0,0,0,0,1', 'HelpersEnd:'])
    helper_source = '\n'.join(lines) + '\n'
    helper = assemble(helper_source, {'HELPERS': (0xcda8, 600)})
    body = helper['images']['HELPERS']
    image[CODE_END - START:CODE_END - START + len(body)] = body
    for site in HIGH_SITES:
        target = helper['symbols']['High%04X' % site]
        image[site - START:site - START + 3] = b'\x20' + target.to_bytes(2, 'little')
    return dict(image=bytes(image), cfg=rows, helper=helper, patches=patches,
                helper_source=helper_source)


class Bus(list):
    def __init__(self, nsf, rom, candidate=None, cartridge=False):
        super().__init__([0] * 65536)
        self.candidate = candidate; self.cartridge = cartridge
        self.events = []; self.apu = [0] * 24; self.reads = set(); self.writes = set()
        self.code = set(); self.pc = 0; self.peak_stack = 255; self.dmc_enables = 0
        self.unowned_reads = set(); self.owner = False
        if candidate:
            image = candidate['image']
            list.__setitem__(self, slice(0xa000, 0xa000 + len(image)), image)
            list.__setitem__(self, slice(0xc000, 0xc000 + len(image)), image)
            for at in range(0xe0, 0xf0):
                list.__setitem__(self, at, (at * 17 + 37) & 255)
        elif cartridge:
            list.__setitem__(self, slice(0x8000, 0xc000), rom[0x18010:0x1c010])
            list.__setitem__(self, slice(0xc000, 0x10000), rom[0x1c010:0x20010])
        else:
            list.__setitem__(self, slice(0x8000, 0x8000 + len(nsf) - 128), nsf[128:])

    def __getitem__(self, at):
        assert isinstance(at, int)
        self.reads.add(at)
        if self.candidate:
            assert not (UNUSED_START + 0x1000 <= at < END + 0x1000
                        or UNUSED_START + 0x3000 <= at < END + 0x3000), ('Unused score family read', hex(self.pc), hex(at))
            if at < 0x800:
                assert 0x100 <= at < 0x200 or 0xe0 <= at < 0xf0, ('Unowned candidate RAM read', hex(self.pc), hex(at))
        elif self.owner and at < 0x800 and not 0x100 <= at < 0x200:
            assert at in STATE, ('Unclassified source RAM read', hex(self.pc), hex(at))
        assert not 0x2000 <= at < 0x6000, ('Unexpected IO read', hex(self.pc), hex(at))
        return list.__getitem__(self, at)

    def __setitem__(self, at, value):
        assert isinstance(at, int); value &= 255
        self.writes.add(at)
        if 0x4000 <= at <= 0x4017:
            self.events.append((at, value)); self.apu[at - 0x4000] = value
            if at == 0x4015 and value & 16:
                self.dmc_enables += 1
                raise AssertionError(('DMC enabled', hex(self.pc), value))
        elif self.candidate:
            assert (0x100 <= at < 0x200 or 0xe0 <= at < 0xf0
                    or PRIVATE <= at <= REQUEST or SAVE <= at < SAVE + 16), ('Unowned candidate write', hex(self.pc), hex(at))
        elif not (0x100 <= at < 0x200):
            if self.owner:
                assert at in STATE, ('Unowned source write', hex(self.pc), hex(at))
            else:
                assert at < 0x100 or 0x700 <= at < 0x800, ('Unexpected NSF initialization write', hex(self.pc), hex(at))
        assert at < 0x8000, ('ROM/mapper write', hex(self.pc), hex(at))
        list.__setitem__(self, at, value)


def call(memory, entry, a=0, public=False):
    cpu = NesMPU(memory=memory, pc=entry)
    cpu.a=a; cpu.x=0x97 if public else 0; cpu.y=0x53 if public else 0
    cpu.p=0xed if public else 0x24; cpu.sp=0xfd
    before_zp = bytes(list.__getitem__(memory, slice(0xe0, 0xf0)))
    list.__setitem__(memory, 0x1fe, 0xff); list.__setitem__(memory, 0x1ff, 0x7e)
    memory.events=[]
    for _ in range(100000):
        if cpu.pc == 0x7f00:
            break
        memory.pc=cpu.pc; memory.code.add(cpu.pc); memory.peak_stack=min(memory.peak_stack, cpu.sp)
        opcode=memory[cpu.pc]
        assert MPU.disassemble[opcode][0] not in ('BRK', '???'), ('Invalid instruction', hex(cpu.pc), opcode)
        cpu.step()
    else:
        raise AssertionError(('CPU call bound', hex(cpu.pc)))
    assert cpu.sp == 0xff
    if public:
        assert (cpu.a,cpu.x,cpu.y,cpu.p&0xcf) == (a,0x97,0x53,0xed&0xcf)
        assert bytes(list.__getitem__(memory,slice(0xe0,0xf0))) == before_zp
    return tuple(memory.events),cpu.processorCycles


def state(memory):
    if memory.candidate:
        result = bytearray(list.__getitem__(memory,at) for at in range(PRIVATE,PRIVATE+len(STATE)))
        index=STATE.index(0xe0); pointer=result[index]|result[index+1]<<8
        if 0xb000 <= pointer < 0xbc10:
            pointer -= 0x1000; result[index:index+2]=pointer.to_bytes(2,'little')
        return bytes(result)
    return bytes(list.__getitem__(memory,at) for at in STATE)


def full_state(memory):
    return (bytes(list.__getitem__(memory,slice(0,0x100)))
            +bytes(list.__getitem__(memory,slice(0x200,0x800)))
            +bytes(memory.apu))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--limit',type=int,default=32768)
    args=parser.parse_args(); assert 1024<=args.limit<=65536
    nsf,rom,payload=sources(); candidate=relocate(payload)
    rows=[]; aggregate=Counter(); all_source_reads=set(); all_port_reads=set(); all_port_writes=set()
    for index,song in enumerate(TRACKS):
        source=Bus(nsf,rom); original=Bus(nsf,rom,cartridge=True); port=Bus(nsf,rom,candidate)
        init_source,_=call(source,0x87f9,a=song-1)
        init_port,_=call(port,candidate['helper']['symbols']['Init'],a=index,public=True)
        assert init_source==init_port and state(source)==state(port), ('Typed initialization',song)
        # Original cartridge engine receives the authenticated source initializer's
        # state. It runs its own unmodified bank6 bytes, not an NSF copy.
        for at in STATE: list.__setitem__(original,at,list.__getitem__(source,at))
        original.apu=list(source.apu)
        source.owner=original.owner=True
        seen={}; frames=[]; costs=[]; trace=sha256(); first=None; tail_writes=[]
        for tick in range(args.limit+1):
            key=full_state(source)
            if key in seen:
                first=seen[key]; break
            seen[key]=tick
            a,cost=call(source,0x8803); b,_=call(original,0x9010)
            c,port_cost=call(port,candidate['helper']['symbols']['Tick'],public=True)
            assert a==b==c, ('Ordered APU',song,tick)
            assert state(source)==state(original)==state(port), ('State projection',song,tick)
            assert source.apu==original.apu==port.apu
            assert not any(UNUSED_START<=at<END for at in source.reads), ('Source used omitted GreatTemple data',song)
            assert all(address not in (0x4010,0x4011,0x4012,0x4013) for address,value in a), ('Runtime DMC register write',song,tick,a)
            assert source[0xe9]==0 and source[0x7fa]==0
            frames.append(a); costs.append((cost,port_cost)); aggregate['paired_ticks']+=1
            trace.update(bytes(v for pair in a for v in (pair[0]-0x4000,pair[1])))
        assert first is not None, ('No complete source-state/APU repeat within bound',song,args.limit)
        period=len(frames)-first
        # Replay a complete second period, including every held/silent frame.
        for offset,expected in enumerate(frames[first:]):
            a,_=call(source,0x8803); b,_=call(original,0x9010)
            c,_=call(port,candidate['helper']['symbols']['Tick'],public=True)
            assert a==b==c==expected and state(source)==state(original)==state(port), ('Second period',song,offset)
            aggregate['paired_ticks']+=1
        assert full_state(source)==key
        all_source_reads.update(source.reads); all_port_reads.update(port.reads); all_port_writes.update(port.writes)
        row=dict(track=song,roles=[role for role,track in ROLES.items() if track==song],
                 prefix_ticks=first,period_ticks=period,first_period_ticks=len(frames),
                 verified_second_period=True,ordered_APU_SHA256=trace.hexdigest(),
                 source_mean_cycles=sum(c[0] for c in costs)/len(costs),
                 projected_mean_cycles=sum(c[1] for c in costs)/len(costs),
                 source_peak_cycles=max(c[0] for c in costs),projected_peak_cycles=max(c[1] for c in costs),
                 DMC_enables=source.dmc_enables,minimum_SP=port.peak_stack)
        rows.append(row); print(json.dumps(dict(track=song,prefix=first,period=period,ticks=aggregate['paired_ticks'])),flush=True)
    receipt=dict(status='PASS_ZELDA2_COMMON_ORIGINALS_AND_PRIVATE_6502_PROJECTION_CPU_ONLY',
                 source_NSF_SHA256=NSF_SHA,source_USA_ROM_SHA256=ROM_SHA,
                 common_7184B_exact_NSF_and_USA=True,roles=ROLES,tracks=rows,
                 paired_ticks=aggregate['paired_ticks'],source_CFG_instructions=len(candidate['cfg']),
                 source_CFG_instruction_bytes=sum(r['bytes'] for r in candidate['cfg'].values()),
                 common_original_bytes=END-START,candidate_physical_extent_bytes=len(candidate['image']),
                 candidate_image_SHA256=H(candidate['image']),
                 unused_GreatTemple_tail_bytes_omitted=END-UNUSED_START,
                 GreatTemple_boundary_byte_retained_for_track15_lookahead=True,
                 GreatTemple_source_boundary_reads=sorted(at for at in all_source_reads if GREAT_TEMPLE_START<=at<UNUSED_START),
                 unused_GreatTemple_source_reads=sorted(at for at in all_source_reads if UNUSED_START<=at<END),
                 helper_bytes=len(candidate['helper']['images']['HELPERS']),helper_capacity=600,
                 private_source_state_bytes=len(STATE),private_total_bytes=REQUEST-PRIVATE+1,
                 private_source_addresses=[hex(at) for at in STATE],
                 private_16B_foreground_ZP_save=True,public_AXYP_SP_and_foreground_ZP_restored=True,
                 DMC_runtime_register_writes=0,DMC_enables=0,
                 initialization_DMC_register_clears_preserved=True,
                 source_entry='NSF87F9/8803 paired with USA bank6:9010 and relocatedC010',
                 candidate_layout='Same hypothetical8KiB bank mirrored atA000/C000. CodeC000, scoreB000, adaptersCDA8 padding.',
                 no_ROM_file_Mesen_git_or_installed_bytes_modified=True,
                 source_bindings={str(Path(__file__).relative_to(ROOT)):H(Path(__file__).read_bytes()),
                                  str(NSF.relative_to(ROOT)):NSF_SHA,
                                  'reference/new-roster-audio/playlist-plan.json':H((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())},
                 remaining=['No physical bank allocation or mapper transaction is granted.',
                            'Direct fixture APU writes still need current buffered writer/mixer adaptation.',
                            'Ownership and typed initialization are a private CPU fixture, not installed lifecycle integration.',
                            'No arbitrary requests or DMC effect requestE9; no sample residency qualification.',
                            'Underground uses authentic track14 instead of the supplied plan\'s repeated water track4.',
                            'IRQ, native cadence, real world effects, gameplay/MusicTest and delivery remain unqualified.'])
    output=args.output.resolve(); assert output.is_relative_to((ROOT/'build').resolve())
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(passed=True,paired_ticks=aggregate['paired_ticks'],bytes=len(candidate['image']),output=str(output))))


if __name__=='__main__':
    main()
