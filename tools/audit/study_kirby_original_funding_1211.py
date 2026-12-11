"""Bounded original Kirby/Meta driver feasibility and exact data-funding census.

Only the unchanged NSF executable runs. No candidate/relocation, ROM file,
host allocation, source claim of an unreached byte, or native audio acceptance.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import argparse
import json
from pathlib import Path
import struct

from mike_parodius_music_probe import Bus
from verify_native_relocation import NesMPU
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[2]
H = lambda data: sha256(data).hexdigest()
SIZES = dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)


def spans(values):
    out = []
    for value in sorted(values):
        if out and out[-1][1] == value: out[-1][1] += 1
        else: out.append([value, value+1])
    return out


class TraceBus(Bus):
    def __init__(self, raw):
        super().__init__(raw)
        self.fetch = set(); self.data_reads = set(); self.cold_reads = set(); self.written = set()
        self.pc = 0; self.rom_sites = defaultdict(set); self.io_sites = set(); self.sample_configs = set()
    def __getitem__(self, address):
        if address >= 0x8000:
            if address not in self.fetch:
                self.data_reads.add(self.physical(address)); self.rom_sites[self.pc].add(address)
        elif address < 0x2000 or 0x6000 <= address < 0x8000:
            at = address & 2047 if address < 0x2000 else address
            if not 0x100 <= at < 0x200 and at not in self.written: self.cold_reads.add(at)
        if 0x2000 <= address < 0x4000 or address in (0x4015,0x4016,0x4017): self.io_sites.add((self.pc,address))
        return super().__getitem__(address)
    def __setitem__(self, address, value):
        if address < 0x2000 or 0x6000 <= address < 0x8000:
            at = address & 2047 if address < 0x2000 else address
            if not 0x100 <= at < 0x200: self.written.add(at)
        result = super().__setitem__(address, value)
        if address == 0x4015 and value & 16: self.record_sample()
        return result
    def record_sample(self):
        start = 0xc000 + 64*self.apu[18]; n = 16*self.apu[19]+1
        physical = tuple(self.physical((start+i)&65535)for i in range(n))
        self.sample_configs.add((self.apu[16],self.apu[17],self.apu[18],self.apu[19],physical[0],physical[-1],n))


def call(cpu, entry, a, heads, code_bytes, modes, apu_sites, map_sites):
    m = cpu.memory; cpu.pc = entry; cpu.a = a; cpu.x = cpu.y = 0; cpu.p = 0x24; cpu.sp = 0xfd
    list.__setitem__(m,0x1fe,0xff); list.__setitem__(m,0x1ff,0x7e)
    m.events = []; m.mapper = []; start = cpu.processorCycles; minimum = 255
    for _ in range(200000):
        if cpu.pc == 0x7f00: break
        pc = cpu.pc; op = m.peek(pc); mnemonic, mode = MPU.disassemble[op]
        m.pc = pc
        assert mnemonic not in ('???','BRK') and pc >= 0x8000, (hex(pc),mnemonic)
        size = SIZES[mode]; m.fetch = set(range(pc,pc+size))
        physical = m.physical(pc); heads.add((pc,physical))
        code_bytes.update(m.physical(at) for at in m.fetch)
        operand = int.from_bytes(bytes(m.peek(pc+i) for i in range(1,size)), 'little') if size > 1 else None
        modes.add((pc,physical,mnemonic,mode,operand))
        if mnemonic in ('STA','STX','STY') and mode in ('abs','abx','aby'):
            if 0x4000 <= operand <= 0x4017: apu_sites.add((pc,physical,mnemonic,mode,operand))
            if 0x5ff8 <= operand <= 0x5fff: map_sites.add((pc,physical,mnemonic,mode,operand))
        cpu.step(); minimum = min(minimum,cpu.sp)
    else: raise AssertionError('Source call bound')
    m.fetch = set(); assert cpu.sp == 255 and not m.bad_writes
    return cpu.processorCycles-start,minimum


def qualify(calls):
    plan_path = ROOT/'reference/new-roster-audio/playlist-plan.json'
    plan = json.loads(plan_path.read_bytes())['kirby']; source = ROOT/plan['source']; raw = source.read_bytes()
    assert H(raw) == plan['source_sha256'] == 'eecc93d7b56379d399896c3608ef83a304a0cc54bef4f715fac585054c8eda17'
    assert len(raw) == 36992 and raw[123] == 0
    load,init,play = struct.unpack_from('<HHH',raw,8)
    tracks = sorted(set(plan['tracks'].values()) | {13})
    heads = set(); code_bytes = set(); modes = set(); apu_sites = set(); map_sites = set()
    all_ram = set(); all_reads = set(); all_writes = set(); all_data = set(); io = Counter(); rows = []
    rom_sites = defaultdict(set); io_sites = set(); samples = set(); sample_configs = set()
    source_hash = sha256()
    for track in tracks:
        memory = TraceBus(raw); cpu = NesMPU(memory=memory); costs = []; minimum = 255; stores = dmc = 0; maps = set()
        for tick in range(calls+1):
            cost,low = call(cpu, init if tick == 0 else play, track-1 if tick == 0 else 0,
                            heads,code_bytes,modes,apu_sites,map_sites)
            if tick: costs.append(cost)
            minimum = min(minimum,low); stores += len(memory.events)
            for at,value in memory.events:
                source_hash.update(bytes((at&255,at>>8,value)))
                dmc += at == 0x4015 and bool(value&16)
            maps.add(tuple(memory.maps))
        reads = {a for a in memory.ram_reads if not 0x100 <= a < 0x200}
        writes = {a for a in memory.ram_writes if not 0x100 <= a < 0x200}
        all_reads.update(reads); all_writes.update(writes); all_ram.update(reads|writes); all_data.update(memory.data_reads); io.update(memory.io_reads)
        for pc,addresses in memory.rom_sites.items(): rom_sites[pc].update(addresses)
        io_sites.update(memory.io_sites); samples.update(memory.sample_ranges); sample_configs.update(memory.sample_configs)
        rows.append(dict(track=track,play_calls=calls,mean_cycles=sum(costs)/len(costs),peak_cycles=max(costs),
            min_SP=minimum,APU_stores=stores,DMC_enable_stores=dmc,source_maps=sorted(maps),
            RAM_read_write_bytes=len(reads|writes),cold_read_half_open=spans(memory.cold_reads),
            io_reads={hex(k):v for k,v in memory.io_reads.items()}))
        print('KIRBY_SOURCE ' + json.dumps(rows[-1],separators=(',',':')),flush=True)
    old=json.loads((ROOT/'docs/qa/music-storage-repack-proposal-1203.json').read_bytes())
    new=json.loads((ROOT/'docs/qa/music-storage-capacity-next-v2-1204.json').read_bytes())
    funded=[]
    for a,b in zip(old['records'],new['records']):
        owners=sorted(set(use['family'] for use in a['uses']))
        if owners and set(owners) <= {13,14}:
            funded.append(dict(id=a['id'],bytes=b['new_bytes'],old_owner_families=owners,
                               required_replacement_identities=['KIRBY','META KNIGHT']))
    return dict(passed=True,feasibility_only=True,current_driver_replaced=False,ROM_files=0,Mesen=False,
        source_NSF_SHA256=H(raw),source_API=dict(load=load,init=init,play=play,initial_maps=list(raw[112:120])),
        full_payload_bytes=len(raw)-128,source_tracks=tracks,Kirby_roles=plan['tracks'],Meta_overrides=dict(normal=13,hurry=13),
        original_driver_prefix_rows=rows,ordered_APU_prefix_SHA256=source_hash.hexdigest(),
        source_bus_status_contract='Unmodeled latched4015, not real DMC completion. Footprint and capacity observations only; no source playback acceptance.',
        actual_DMC_timing_or_source_frame_golden_qualified=False,
        dynamic_code_physical_bytes=len(code_bytes),dynamic_code_physical_half_open=spans(code_bytes),
        dynamic_data_physical_bytes=len(all_data),dynamic_data_physical_half_open=spans(all_data),
        dynamic_RAM_bytes=len(all_ram),dynamic_RAM_half_open=spans(all_ram),
        read_half_open=spans(all_reads),write_half_open=spans(all_writes),
        instruction_heads=len(heads),instructions=[dict(PC=a,physical=b,op=c,mode=d,operand=e) for a,b,c,d,e in sorted(modes)],
        APU_store_sites=sorted(apu_sites),mapper_store_sites=sorted(map_sites),io_reads={hex(k):v for k,v in io.items()},
        IO_read_sites=sorted(io_sites),ROM_read_sites=[dict(PC=pc,logical_half_open=spans(addresses))for pc,addresses in sorted(rom_sites.items())],
        observed_source_sample_union_bytes=len(samples),observed_source_sample_physical_half_open=spans(samples),
        observed_sample_configurations=sorted(sample_configs),
        potential_source_owned_records=funded,current_field0_record_bytes=sum(r['bytes']for r in funded),
        gross_bytes_minus_complete_NSF_payload=sum(r['bytes']for r in funded)-(len(raw)-128),
        all_payload_bytes_required=True,dynamic_prefix_not_global_closure=True,
        no_current_ROM_or_RAM_or_CHR_lease_granted=True,
        next_gates=['Reassemble original code with complete data/logical-bank readers and real host RAM aliases.',
            'Execute full playlist source/translated pairs, including Meta13, source4017/DMC/mapper behavior.',
            'Source-owned old-record consumer closure before any retirement; current old streams stay immutable.',
            'Mixer/cue/lifecycle/IRQ/native qualification and actual Downloads verification.'],
        bindings={str(p.relative_to(ROOT)).replace('\\','/'):H(p.read_bytes())for p in
            (Path(__file__),source,plan_path,ROOT/'tools/audit/mike_parodius_music_probe.py',
             ROOT/'docs/qa/music-storage-repack-proposal-1203.json',ROOT/'docs/qa/music-storage-capacity-next-v2-1204.json')})


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--calls',type=int,default=256);ap.add_argument('--output',type=Path)
    ap.add_argument('--with-smb3-capacity',action='store_true')
    args=ap.parse_args();assert 1<=args.calls<=18000
    result=qualify(args.calls)
    if args.with_smb3_capacity:
        import study_smb3_music_capacity_1211 as Smb3
        result['SMB3_capacity']=Smb3.qualify()
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('KIRBY_FUNDING ' + json.dumps({k:result[k]for k in ('passed','feasibility_only','full_payload_bytes',
        'current_field0_record_bytes','gross_bytes_minus_complete_NSF_payload','dynamic_RAM_bytes',
        'dynamic_RAM_half_open','dynamic_code_physical_bytes','dynamic_code_physical_half_open','instruction_heads','io_reads')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
