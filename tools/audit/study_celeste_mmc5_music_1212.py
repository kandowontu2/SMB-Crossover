"""Inspect the supplied NSF and execute short source prefixes in memory."""
from pathlib import Path
from collections import Counter
import hashlib
import json
from verify_native_relocation import NesMPU

ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path('C:/Users/kando/Downloads/Celeste Mario.nsf')
PIN='4b588e2dbd3682b1028a1145a78fab290541401a00660c16fbbbe62884170220'
OUT=ROOT/'build/celeste-mmc5-source-1212/receipt.json'
H=lambda b:hashlib.sha256(b).hexdigest()


class Bus:
    def __init__(self,raw):
        self.header=raw[:128]
        load=int.from_bytes(raw[8:10],'little')
        self.payload=bytes(load&4095)+raw[128:]
        self.payload+=bytes((-len(self.payload))%4096)
        self.pages=len(self.payload)//4096
        self.banks=list(raw[112:120])
        assert any(self.banks)
        self.ram=bytearray(32768)
        self.events=[]
        self.reads=Counter()
        self.writes=Counter()
        self.code=set()
        self.pc=0
    def __getitem__(self,at):
        if not isinstance(at,int):raise TypeError(at)
        at&=65535
        if at>=0x8000:
            bank=self.banks[(at-0x8000)//4096]
            assert bank<self.pages,('Absent NSF bank actually read',hex(self.pc),hex(at),bank,self.pages)
            return self.payload[bank*4096+(at&4095)]
        if at in (0x4015,0x5015):
            self.reads[at]+=1
            return 0
        if at in(0x5205,0x5206):
            return ((self.ram[0x5205]*self.ram[0x5206])>>(8*(at&1)))&255
        if 0x2000<=at<0x6000 and not(0x5c00<=at<=0x5fff):
            raise AssertionError(('Undeclared source IO read',hex(self.pc),hex(at)))
        return self.ram[at]
    def __setitem__(self,at,v):
        v&=255
        if 0x5ff8<=at<=0x5fff:
            self.banks[at-0x5ff8]=v
            return
        if 0x4000<=at<=0x4017 or 0x5000<=at<=0x5015:
            self.events.append((at,v))
            self.writes[at]+=1
            return
        assert at<0x2000 or 0x5c00<=at<0x8000 or at in(0x5205,0x5206),('Undeclared source write',hex(self.pc),hex(at))
        self.ram[at]=v


def invoke(memory,entry,a=0):
    cpu=NesMPU(memory=memory,pc=entry)
    cpu.a=a
    cpu.x=cpu.y=0
    cpu.p=0x24
    cpu.sp=0xfd
    memory.ram[0x1fe]=0xff
    memory.ram[0x1ff]=0x7e
    memory.events=[]
    for steps in range(200000):
        if cpu.pc==0x7f00:break
        memory.pc=cpu.pc
        if cpu.pc>=0x8000:memory.code.add((memory.banks[(cpu.pc-0x8000)//4096],cpu.pc&4095))
        assert memory[cpu.pc]not in(0,2,0x12,0x22,0x32,0x42,0x52,0x62,0x72,0x92,0xb2,0xd2,0xf2),('Bad source opcode',hex(cpu.pc),memory[cpu.pc])
        cpu.step()
    else:raise AssertionError(('Source call budget',hex(cpu.pc),cpu.processorCycles))
    assert cpu.sp==255,('Source unbalanced return',cpu.sp)
    return cpu.processorCycles


def main():
    raw=SOURCE.read_bytes()
    assert H(raw)==PIN and raw[:5]==b'NESM\x1a'
    q=dict(passed=False,source_only=True,source=str(SOURCE),SHA256=PIN,bytes=len(raw),song_count=raw[6],
           expansion_flags=raw[123],title=raw[14:46].split(b'\0')[0].decode('ascii','replace'),rows=[],
           scope='Original NSF,64updates per song, NTSC X=0. APU status reads return0. Source signal/CPU census only; no complete song, ROM integration or audible comparison.')
    assert raw[123]==8 and raw[6]==64
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        init,play=[int.from_bytes(raw[a:a+2],'little')for a in(10,12)]
        for song in range(raw[6]):
            m=Bus(raw)
            init_cost=invoke(m,init,song)
            m.writes.clear()
            costs=[]
            for _ in range(64):costs.append(invoke(m,play))
            pulse={at:n for at,n in m.writes.items()if 0x5000<=at<=0x5007}
            pcm={at:n for at,n in m.writes.items()if at in(0x5010,0x5011)}
            row=dict(song_one_based=song+1,init_cycles=init_cost,play_peak_cycles=max(costs),
                     play_mean_cycles=sum(costs)/len(costs),MMC5_pulse_writes=pulse,MMC5_PCM_writes=pcm,
                     APU_writes=sum(n for at,n in m.writes.items()if at<0x5000),
                     source_IO_reads=dict(m.reads),reached_ROM_code_bytes=len(m.code))
            q['rows'].append(row)
            print('Celeste source',song+1,'MMC5 pulse',sum(pulse.values()),'PCM',sum(pcm.values()),flush=True)
            save()
        q.update(passed=True,MMC5_pulse_songs=sum(bool(r['MMC5_pulse_writes'])for r in q['rows']),
                 MMC5_PCM_songs=sum(bool(r['MMC5_PCM_writes'])for r in q['rows']))
    except BaseException as e:
        q['failure']=repr(e)[:450]
        raise
    finally:save()


if __name__=='__main__':main()
