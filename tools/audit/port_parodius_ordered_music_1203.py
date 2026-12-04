"""Original Parodius ordered-APU component; no host/ROM/mapping mutation.

The compiler runs the authenticated source driver in memory until its ENTIRE
nonstack source RAM,24APU registers and source maps repeat. It compiles exact
ordered writes, including DMC/4015/4017, into the existing2KiB LZ format.
It retains one compact aggregate; no per-call forest or captured media.
"""
import argparse
from collections import Counter
from hashlib import sha256
import ctypes
import json
import os
from pathlib import Path
import struct
import sys

from py65.devices.mpu6502 import MPU
from mike_parodius_rom_probe import RomBus,SOURCE,EXPECTED
from verify_native_relocation import NesMPU
import check_shared_callback_joint_1130 as Strict

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from build_playlist_audio import lz
H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'
HEROES=(('OCTOPUS',1,0x52),('TWINBEE',2,0x56),('PENTAROU',3,0x5a))


def call(cpu,entry,a=0):
    m=cpu.memory;cpu.pc=entry;cpu.a=a;cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e)
    m.events=[];m.mapper=[];before=cpu.processorCycles;heads=Counter()
    for _ in range(200000):
        if cpu.pc==0x7f00:break
        assert cpu.pc>=0x8000,(hex(cpu.pc),entry)
        op=m.peek(cpu.pc);assert MPU.disassemble[op][0]not in('???','BRK'),(hex(cpu.pc),op)
        heads[cpu.pc]+=1;cpu.step()
    else:raise AssertionError(('Original source call bound',hex(entry)))
    assert cpu.sp==0xff and not m.bad_writes and not m.io_reads
    assert all(0x4000<=a<=0x4017 for a,v in m.events)
    return tuple(m.events),cpu.processorCycles-before,heads


def state(memory):
    # Complete initialized original RAM except stack history; next callable
    # entry fixes all registers/SP. IncludeAPU/maps so a silent-note tail
    # cannot be mistaken for a complete deterministic loop.
    ram=bytes(list.__getitem__(memory,slice(0,0x100)))
    ram+=bytes(list.__getitem__(memory,slice(0x200,0x800)))
    ram+=bytes(list.__getitem__(memory,slice(0x6000,0x8000)))
    return ram+bytes(memory.apu)+bytes(memory.maps)


def encode(frames,tail):
    result=bytearray();i=0
    while i<len(frames):
        if not frames[i]:
            n=1
            while n<128 and i+n<len(frames)and not frames[i+n]:n+=1
            result.append(0x80+n-1);i+=n;continue
        for register,value in frames[i]:
            assert 0x4000<=register<=0x4017
            result.extend((register-0x4000,value))
        result.append(0x18);i+=1
    result.append(tail)
    return bytes(result)


def decode(data):
    frames=[];row=[];i=0
    while i<len(data):
        tag=data[i];i+=1
        if tag<0x18:
            row.append((0x4000+tag,data[i]));i+=1
        elif tag==0x18:frames.append(tuple(row));row=[]
        elif tag in(0x19,0x1a):
            assert not row and i==len(data)
            return frames,tag
        else:
            assert tag>=0x80 and not row
            frames.extend([()]*(1+(tag&127)))
    raise AssertionError('Missing stream terminator')


def unlz(data,count):
    out=bytearray();i=0
    while len(out)<count:
        flags=data[i];i+=1
        for bit in range(8):
            if len(out)==count:break
            if flags>>bit&1:
                lo,hi=data[i:i+2];i+=2;distance=(lo|((hi&7)<<8))+1
                for _ in range((hi>>3)+3):out.append(out[-distance])
            else:out.append(data[i]);i+=1
    assert len(out)==count and i==len(data)
    return bytes(out)


def source_theme(raw,name,variant,request):
    m=RomBus(raw);cpu=NesMPU(memory=m)
    original_selector=RomBus(raw)
    assert original_selector.peek(0xeada+variant)==request
    assert bytes(original_selector.peek(x)for x in range(0xe276,0xe27e))==bytes.fromhex('a48fb9daea2020fe')
    initial=[];heads=Counter()
    for entry,a in((0xc542,0),(0xc58d,request)):
        writes,_,h=call(cpu,entry,a);initial.extend(writes);heads.update(h)
    seen={};frames=[];costs=[];first=None
    for frame in range(18001):
        key=state(m)
        if key in seen:first=seen[key];break
        seen[key]=frame
        writes,cost,h=call(cpu,0x80a2);frames.append(writes);costs.append(cost);heads.update(h)
    assert first is not None and frames and len(frames)>first
    # A fresh repeat in full source state is backed by one more exact period.
    loop=frames[first:];second=[]
    for expected in loop:
        writes,_,h=call(cpu,0x80a2);assert writes==expected;second.append(writes);heads.update(h)
    assert state(m)==key
    # Init/reset and firstPlay are one source-host acquisition update. If the
    # loop begins at0, retain a copy of its first frame in the intro so reset
    # writes do not replay each loop.
    intro=list(frames[:first])
    if not intro:
        intro=[frames[0]];loop=frames[1:]+frames[:1]
    intro[0]=tuple(initial)+intro[0]
    encoded_intro=encode(intro,0x19);encoded_loop=encode(loop,0x19)
    packed=[lz(encoded_intro),lz(encoded_loop)]
    for old,z in zip((encoded_intro,encoded_loop),packed):assert unlz(z,len(old))==old
    assert decode(encoded_intro)==(intro,0x19)and decode(encoded_loop)==(loop,0x19)
    # Host-visible exact ordered APUs survive across three loop transitions.
    actual=intro+loop*3
    expected=[tuple(initial)+frames[0]]+frames[1:first]+frames[first:]*3
    if first==0:expected=[tuple(initial)+frames[0]]+(frames[1:]+frames[:1])*3
    assert actual==expected
    configs=set();image=[0]*24
    for writes in frames:
        for address,value in writes:
            image[address-0x4000]=value
            if address==0x4015 and value&16:
                pc=0xc000+image[18]*64;n=image[19]*16+1
                physical=[m.physical((pc+i)&65535)for i in range(n)]
                assert physical==list(range(physical[0],physical[0]+n))
                sample=m.image[physical[0]:physical[0]+n]
                configs.add((image[16],image[17],image[18],image[19],pc,n,physical[0],H(sample)))
    return dict(name=name,variant=variant,source_request=request,source_first_repeat_frame=first,
      period=len(frames)-first,verified_second_period=True,complete_source_state_repeat=True,
      source_state_SHA256=H(key),initial_ordered_APU_writes=initial,
      source_play_calls=len(costs)+len(second),source_play_mean_cycles=sum(costs)/len(costs),
      source_play_peak_cycles=max(costs),source_APU_writes=sum(map(len,frames)),
      samples=[dict(rate=q[0],DAC=q[1],source4012=q[2],source4013=q[3],source_CPU=q[4],bytes=q[5],physical=q[6],SHA256=q[7])for q in sorted(configs)],
      compiled_streams=[dict(kind=kind,raw_bytes=len(data),packed_bytes=len(z),SHA256=H(z),data=z.hex(),
        decoded_ordered_write_frame_roundtrip=True)for kind,data,z in zip(('intro','loop'),(encoded_intro,encoded_loop),packed)],
      declared_read_callback='Existing exclusive2KiB LZ byte backend; reset history at intro/loop selection. No mask codec or voice/status truncation.',
      repeated_timer_and_DMC_status_writes_retained=True),heads,m.sample_ranges


def qualify(names=None):
    raw=SOURCE.read_bytes();assert H(raw)==EXPECTED
    assert raw[16+15*8192+0x1e36:16+15*8192+0x1e41]==bytes.fromhex('ad008048a9062001fb6860')
    wanted=set(names or[n for n,v,r in HEROES]);rows=[];heads=Counter();samples=set()
    with Strict.strict_context():
        for name,variant,request in HEROES:
            if name not in wanted:continue
            row,h,s=source_theme(raw,name,variant,request);rows.append(row);heads.update(h);samples.update(s)
            print('PARODIUS_THEME '+json.dumps({k:row[k]for k in('name','period','source_play_calls','source_play_mean_cycles')},separators=(',',':')),flush=True)
    assert len(rows)==len(wanted)
    sample_rows=[]
    for address in sorted(samples):
        if sample_rows and address==sample_rows[-1]['end']:sample_rows[-1]['end']+=1
        else:sample_rows.append(dict(start=address,end=address+1))
    for q in sample_rows:
        q['SHA256']=H(raw[16+q['start']:16+q['end']]);q['data']=raw[16+q['start']:16+q['end']].hex()
    paths=[Path(__file__),ROOT/'src/parodius_music_ordered_1203.s',ROOT/'tools/reference/build_playlist_audio.py',
      ROOT/'tools/audit/mike_parodius_rom_probe.py',ROOT/'tools/audit/mike_parodius_music_probe.py',ROOT/'tools/audit/verify_native_relocation.py',Path(Strict.__file__)]
    return dict(passed=True,component_only=True,host_integration_qualified=False,ROM_files=0,Mesen=False,
      original_ROM_SHA256=EXPECTED,source_path=str(SOURCE),new_RAM_allocations=0,
      shared_history_requires_exclusive_owner=True,allocated_07EB_through_07F0=False,
      themes=rows,sample_data=sample_rows,total_packed_music_bytes=sum(s['packed_bytes']for r in rows for s in r['compiled_streams']),
      original_driver_official_instruction_heads=len(heads),raw_register_commands_preserved='All4000..4017 in source order, includingduplicate writes/4015 fullbits/4017/DMC. Hostcallback translation/mixer/hardware timing remains a separate gate.',
      current_mapping_or_global_edits=False,source_frame_rate='One original NTSC playcall per admitted hostaudio update; no source cadence or audio wave rendering claimed.',
      area_and_event_tracks='Pending original scene/callsite request binding; no invented titles or reuse of guessed Gradius indices.',
      open=['Actual current-route inventory beyond the firstfive confirmedplaceholders.','Source-bound area/event role mapping.','Owned PRG/data/sample placement and persistent DMC map.','Host callbacks/owner acquire,pause,stop,release and interrupts.','Root native waveform/song controls afterintegration.'],
      bindings={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths})


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--names',nargs='+');p.add_argument('--output',type=Path,default=OUT);args=p.parse_args()
    q=qualify(args.names);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PARODIUS_COMPONENT '+json.dumps(dict(passed=True,receipt_SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,music_bytes=q['total_packed_music_bytes'],themes=len(q['themes'])),separators=(',',':')),flush=True)
