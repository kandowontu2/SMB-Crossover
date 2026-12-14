"""Compare final Silius CPU component with original note/register sequencing."""
from pathlib import Path
from hashlib import sha256
import json
from py65.devices.mpu6502 import MPU
import silius_music_1214 as Original
import silius_events_1214 as Events

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/silius-note-audit-1214/proof.json'
RECEIPT = ROOT / 'docs/qa/silius-note-audit-1214.json'
H = lambda b:sha256(b).hexdigest()


class TraceCPU(MPU):
    sites = set()

    def step(self):
        op = self.memory[self.pc]
        if op in (0x8d,0x9d,0x99):
            address = self.memory[(self.pc+1)&65535] | self.memory[(self.pc+2)&65535]<<8
            if 0x4000 <= address < 0x4010:
                self.sites.add((self.pc,op,address))
        return super().step()


class Memory(list):
    def __init__(self, data):
        super().__init__(data)
        self.events = []
        self.writes = set()

    def __setitem__(self, a, v):
        if isinstance(a, int):
            self.writes.add(a)
            if 0x4000 <= a <= 0x4017:
                self.events.append((a,v))
        super().__setitem__(a,v)


class ShadowMemory(Memory):
    def __setitem__(self,a,v):
        super().__setitem__(a,v)
        if isinstance(a,int) and 0x7282 <= a < 0x7292:
            self.events.append((0x4000+a-0x7282,v))


def call(cpu, pc, value=0, *, clear_at=None):
    cpu.pc, cpu.a = pc,value
    cpu.stPushWord(0x5fff)
    start = cpu.processorCycles
    for _ in range(30000):
        if cpu.pc == 0x6000:
            return cpu.processorCycles-start
        if cpu.pc == clear_at:
            cpu.memory.events.clear()
        cpu.step()
    raise AssertionError(('runaway',hex(cpu.pc)))


def strip_dmc(events):
    return [(a,v) for a,v in events if a not in (0x4010,0x4011,0x4012,0x4013)]


def run(frames=1200, *, adapter=False):
    raw = Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    assert H(raw) == Original.SOURCE
    recipe = json.loads((ROOT/'docs/qa/silius-events-1214.json').read_bytes())
    banks = Events.component(raw,recipe)
    assert list(map(H,banks)) == recipe['hashes']
    adaptation = None
    cartridge = None
    if adapter:
        import silius_shadow_adapter_1214 as Adapter
        cartridge = Adapter.ROM.read_bytes()
        banks,adaptation = Adapter.adapt(banks,cartridge=cartridge)
    source_body = raw[16+10*8192:16+12*8192]
    fixed = raw[16+14*8192:16+16*8192]
    rows, mismatches = [], []
    final_writes = set()
    TraceCPU.sites = set()
    for chosen in sorted(set(Events.TRACKS)):
        original = 0 if chosen == 4 else chosen
        a = Memory([0]*65536)
        b = (ShadowMemory if adapter else Memory)([0]*65536)
        a[0x8000:] = source_body+fixed
        b[0x8000:0xc000] = b''.join(banks)
        if adapter:b[0xe000:] = cartridge[16+110*8192:16+111*8192]
        c,d = TraceCPU(memory=a),MPU(memory=b)
        call(c,0x8006)
        call(c,0x8003,original)
        source_digest,final_digest = sha256(),sha256()
        bad = None
        peak = initial = 0
        for frame in range(frames):
            a.events.clear();b.events.clear()
            game = bytes((frame*13+j*31+chosen)&255 for j in range(16))
            b[0xe0:0xf0] = game
            call(c,0x8000)
            cycles = call(d,0xbc00,chosen if not frame else 0,clear_at=0x8000)
            if frame:peak=max(peak,cycles)
            else:initial=cycles
            left,right = strip_dmc(a.events),strip_dmc(b.events)
            source_digest.update(bytes(v for pair in left for v in (pair[0]&255,pair[1]))+b'\xff')
            final_digest.update(bytes(v for pair in right for v in (pair[0]&255,pair[1]))+b'\xff')
            if left != right or a[0x700:0x800] != b[0xbd00:0xbe00]:
                states = [(i,a[0x700+i],b[0xbd00+i]) for i in range(256)
                          if a[0x700+i] != b[0xbd00+i]]
                bad = dict(song=chosen,source_song=original,frame=frame,
                           source_events=left,final_events=right,state_diffs=states[:24])
                break
        final_writes.update(b.writes)
        row = dict(song=chosen,source_song=original,frames=frame+1,
                   source_hash=source_digest.hexdigest(),final_hash=final_digest.hexdigest(),
                   matched=bad is None,initial_cycles=initial,steady_peak_cycles=peak)
        if bad:mismatches.append(bad)
        rows.append(row)
        print(json.dumps(row),flush=True)
    return dict(passed=not mismatches,source=H(raw),bank_hashes=list(map(H,banks)),
        rows=rows,mismatches=mismatches,
        writes_EF=0xef in final_writes,
        driver_ZP_writes=[hex(a) for a in sorted(final_writes) if a<256],
        source_APU_store_sites=[list(x) for x in sorted(TraceCPU.sites)],
        shadow_adaptation=adaptation,
        source_recipe_SHA256=H(Path(__file__).read_bytes()),
        scope=('Original versus shadow-adapted14-slot CPU register intents and relocated state. '
               if adapter else 'Original and final14-slot CPU driver register writes and relocated state. ')
              +'DMC4-register adaptation excluded. No emulator, DMA or installed dispatch test.')


if __name__ == '__main__':
    result = run()
    OUT.parent.mkdir(exist_ok=True,parents=True)
    OUT.write_text(json.dumps(result,indent=2)+'\n')
    RECEIPT.write_bytes(OUT.read_bytes())
