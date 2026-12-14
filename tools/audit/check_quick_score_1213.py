"""Measure the supplied MM2 stage score in two virtual mappings, no ROM output."""
from pathlib import Path
import json,re,subprocess
import compose_proto_area_music_1212 as Base
import compose_turtle_variants_1213 as Turtles
from verify_native_relocation import NesMPU

ROOT,H=Base.ROOT,Base.H
OUT=ROOT/'build/quick-score-1213'
BIN=ROOT/'tools/Windows/cc65/bin'
THEME=ROOT/'.upstream/mm2/audio/music/quickman.asm'
DRIVER=ROOT/'audio/megaman2/imported.s'

def assemble(at,split=False):
    header=DRIVER.read_text().split(';aaudio_ram')[0]
    macros=re.findall(r'^\.MACRO mm2_(\w+)',header,re.M)
    song=re.sub(r'\b('+'|'.join(macros)+r')\b',r'mm2_\1',THEME.read_text())
    config='MEMORY { M: start=$%04x, size=$2000, file=%%O; } SEGMENTS { MM2_AUDIO: load=M,type=ro; }'%at
    if split:
        assert at==0x91cc
        song=song.replace('music_quickman_pulse_2:', '.segment "REST"\nmusic_quickman_pulse_2:')
        song=song.replace('music_quickman_triangle:', '.segment "TRI"\nmusic_quickman_triangle:')
        song=song.replace('music_quickman_noise:', '.segment "REST"\nmusic_quickman_noise:')
        config='''MEMORY {
          M: start=$91cc, size=$f5, file="first.bin";
          N: start=$92cd, size=$1d1, file=%O;
          T: start=$996b, size=$fa, file="tri.bin";
        } SEGMENTS { MM2_AUDIO: load=M,type=ro; REST: load=N,type=ro; TRI: load=T,type=ro; }'''
    source='Mm2AudioRam=$7400\n'+header+song+'\n.endscope\n.popseg\n'
    (OUT/'song.s').write_text(source)
    (OUT/'song.cfg').write_text(config)
    subprocess.run([BIN/'ca65.exe','song.s','-o','song.o'],cwd=OUT,check=True)
    subprocess.run([BIN/'ld65.exe','-C','song.cfg','song.o','-o','song.bin'],cwd=OUT,check=True)
    data=(OUT/'song.bin').read_bytes()
    return {at:(OUT/'first.bin').read_bytes(),0x92cd:data,0x996b:(OUT/'tri.bin').read_bytes()} if split else {at:data}

def storage(raw,parts):
    lease=Turtles.Lease
    prior=Turtles.inverse(raw)
    Turtles.verify_ranges(prior)
    original=lease.Holes.C.Kirby.V1.source()[0][128:]
    used=set(lease.Packed.plan()[1])
    for bank,a,z in Turtles.Scores.SPANS:
        if bank==104:used.update(range(a,z))
    spans=[]
    for pc,data in parts.items():
        end=pc+len(data)
        assert used.isdisjoint(range(pc,end))
        assert all(lease.Holes.proposed(104,v) for v in range(pc,end))
        used.update(range(pc,end))
        offset=lease.off(104,pc)
        assert raw[offset:offset+len(data)]==original[pc-0x8000:end-0x8000]
        spans.append((104,pc,end))
    from unittest.mock import patch
    with patch.object(lease,'SPANS',spans):
        review=lease.keeper_review(raw)
    return review['proposed_extents']

def play(raw,at,song):
    b=Base.W.Symbols.bundle()
    addr=lambda name:Base.W.address(b,name)
    mem=bytearray(65536)
    for bank,start in ((104,0x8000),(9,0xa000),(127,0xe000)):
        pos=16+bank*8192
        mem[start:start+8192]=raw[pos:pos+8192]
    table=mem.index(bytes.fromhex('0a aa bd'),0xa003,0xa080)+3
    table=int.from_bytes(mem[table:table+2],'little')
    old=int.from_bytes(mem[table+12:table+14],'little')
    assert mem[old:old+11]==bytes([15])+bytes(10)
    for start,data in song.items():mem[start:start+len(data)]=data
    mem[table+12:table+14]=at.to_bytes(2,'little')
    apu=addr('GuestNativeApu')
    dirty=addr('GuestNativeDirty')
    cpu=NesMPU(memory=mem,pc=0xa000)
    cpu.sp=0xe0
    def call(pc,a):
        cpu.pc=pc;cpu.a=a;cpu.x=255
        cpu.stPushWord(0x5aff)
        start=cpu.processorCycles
        for _ in range(20000):
            if cpu.pc==0x5b00:
                assert cpu.sp==0xe0
                return cpu.processorCycles-start
            assert 0xa000<=cpu.pc<0xc000 or 0xe000<=cpu.pc<0xfffa,hex(cpu.pc)
            cpu.step()
        raise AssertionError('Unbounded music call')
    call(0xa000,0)
    call(0xa003,6)
    events=bytearray();cycles=[];tones=set()
    for frame in range(4096):
        mem[dirty:dirty+16]=bytes(16)
        cycles.append(call(0xa000,0))
        for i,d in enumerate(mem[dirty:dirty+16]):
            if d:
                events.extend(frame.to_bytes(2,'little')+bytes([i,d,mem[apu+i]]))
                if i in (2,6,10):tones.add(mem[apu+i])
    assert len(tones)>12,len(tones)
    return dict(table=table,old_silent_slot=old,peak_cycles=max(cycles),frames=len(cycles),
                pitch_values=len(tones),dirty_events=len(events)//5,trace=H(events))

def main():
    raw=Base.ROM.read_bytes()
    assert H(raw)=='00b68b6c6e0cf9e0796f8af43e3e61fee86077a298c702a6b32dd97f44e092dd'
    OUT.mkdir(exist_ok=True,parents=True)
    try:
        rows=[]
        for at in (0x8100,0x91f7,0x91cc):
            song=assemble(at,at==0x91cc)
            blob=b''.join(song.values())
            if at==0x8100:print([int.from_bytes(blob[i:i+2],'little')-at for i in range(1,11,2)],flush=True)
            print('Song bytes',list(map(len,song.values())),flush=True)
            rows.append(dict(address=at,size=len(blob),sha256=H(blob),player=play(raw,at,song)))
        assert len({row['player']['trace'] for row in rows})==1
        result=dict(passed=True,parent=H(raw),source=H(THEME.read_bytes()),rows=rows,storage=storage(raw,song),
                    scope='Private lower window, current MM2 driver, aggregate dirty register trace. No placement or gameplay claim.')
        (OUT/'receipt.json').write_text(json.dumps(result)+'\n')
        print(rows[0])
    finally:
        for name in ('song.s','song.o','song.cfg','song.bin','first.bin','tri.bin'):
            (OUT/name).unlink(missing_ok=True)

if __name__=='__main__':main()
