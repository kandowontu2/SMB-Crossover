"""Isolated original Chip/Dale driver, recovered from exact held v7 source.

No replay/loop truncation, actual ROM mount, native run or RAM allocation.
Two logical8KiB fixture windows demonstrate exact code/data size only; they
are NOT a claim to current physical PRG banks or linker/source padding.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import sys

from verify_native_relocation import NesMPU
from py65.devices.mpu6502 import MPU
import check_shared_callback_joint_1130 as Strict
from root_chip_native_music_probe_v1 import Bus as OriginalBus

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
H=lambda b:sha256(b).hexdigest()
HELD=ROOT/'docs/qa/checkpoints/2026-10-26/chip-native-optimization-held/component-v7/chip_native_music.s'
HELD_SHA='df1d92ff30127e458e9d7fd9060606e4572a390a1870c47e014368d467bb615c'
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'
SOURCE_SHA='6a8b3729742654a5cc59bf2a1be904086fdbbf53d51c3a1b40bf16c387298b3f'
CALLBACKS=dict(Ch23HostStatus=0xf100,Ch23HostStore00Y=0xf110,Ch23HostStore01=0xf120,Ch23HostStore05=0xf130)
GLOBALS=dict(XgLzHistory=0x7400,XgLzCopy=0x40,XgLzPosition=0x42,XgLzDistance=0x44)
LAYOUT=dict(CHIP_NATIVE_CODE=(0xd1b0,0xdf00-0xd1b0),
            CHIP_NATIVE_JUMP_SOURCE=(0xa200,43),CHIP_NATIVE_JUMP_TARGET=(0xdf00,43))
HOST_MAP={'GuestNativeStatusSTA':'Ch23HostStatus','GuestNativeStoreSTA00Y':'Ch23HostStore00Y',
          'GuestNativeStoreSTA01':'Ch23HostStore01','GuestNativeStoreSTA05':'Ch23HostStore05'}


def program():
    text=HELD.read_text();assert H(HELD.read_bytes())==HELD_SHA
    assert text.count('.incbin ')==2
    code=text.split('.segment "CHIP_NATIVE_DATA_A"',1)[0]
    code='\n'.join(l for l in code.splitlines()if not l.strip().startswith(('.assert ','.pushseg','.popseg')))
    code=code.replace('::','').replace('ChNative','Ch23')
    for old,new in HOST_MAP.items():code=code.replace(old,new)
    prefix='\n'.join(f'{n}=${v:04x}'for n,v in dict(GLOBALS,**CALLBACKS).items())+'\n'
    assembly_code=re.sub(r'(?m)^Ch23Source(?:Init|Play)=Ch23P[0-9A-F]+\s*$','',code)
    result=assemble(prefix+assembly_code,LAYOUT)
    result['symbols']['Ch23SourceInit']=result['symbols']['Ch23PAF99']
    result['symbols']['Ch23SourcePlay']=result['symbols']['Ch23P8000']
    assert len(result['images']['CHIP_NATIVE_JUMP_SOURCE'])==len(result['images']['CHIP_NATIVE_JUMP_TARGET'])==43
    assert result['symbols']['Ch23SourceInit']==result['symbols']['Ch23PAF99']
    assert result['symbols']['Ch23SourcePlay']==result['symbols']['Ch23P8000']
    # Only labels, external callback names and layout assertions changed.
    # The held executable/data addressing text stays verbatim after reversing
    # the namespace; no historic Mac publisher/graphics/route edit is imported.
    reverse=code
    for old,new in HOST_MAP.items():reverse=reverse.replace(new,old)
    reverse=reverse.replace('Ch23','ChNative')
    original=text.split('.segment "CHIP_NATIVE_DATA_A"',1)[0]
    original='\n'.join(l for l in original.splitlines()if not l.strip().startswith(('.assert ','.pushseg','.popseg'))).replace('::','')
    assert reverse==original
    return dict(result,source=code,held_executable_text_preserved_except_namespace=True)


class ComponentMemory(list):
    def __init__(self,raw,p):
        super().__init__([0]*65536);self.events=[];self.writes=[]
        # Exact contiguous +2200 translation of EVERY original data byte.
        # Original8000..80FF is pure executable and is separately compiled.
        self[0xa300:0xd1b0]=raw[128+0x100:]
        for name,code in p['images'].items():
            at=LAYOUT[name][0];list.__setitem__(self,slice(at,at+len(code)),code)
        self.ready=True
    def __setitem__(self,address,value):
        if isinstance(address,int):
            assert address<0x8000,('Component attemptedROMwrite',hex(address),value)
            self.writes.append((address,value&255))
        return super().__setitem__(address,value)


def call(cpu,pc,a=0,x=0,y=0,p=0x24,native=False):
    memory=cpu.memory;cpu.pc=pc;cpu.a=a;cpu.x=x;cpu.y=y;cpu.p=p;cpu.sp=0xfd
    list.__setitem__(memory,0x1fe,0xff);list.__setitem__(memory,0x1ff,0x7e)
    memory.events=[]
    if native:memory.writes=[]
    before=cpu.processorCycles;minimum=cpu.sp;heads=Counter()
    for _ in range(200000):
        if cpu.pc==0x7f00:break
        minimum=min(minimum,cpu.sp)
        if native and cpu.pc in CALLBACKS.values():
            callback=next(n for n,v in CALLBACKS.items()if v==cpu.pc)
            register=0x4015 if callback=='Ch23HostStatus' else 0x4000+cpu.y if callback=='Ch23HostStore00Y' else 0x4001 if callback=='Ch23HostStore01' else 0x4005
            memory.events.append((register,cpu.a))
            # Typed flag/AXY-preserving source writer bridge. This is an
            # isolated callback ABI, not the current hardware/mixer callback.
            cpu.pc=(cpu.stPopWord()+1)&65535
            continue
        op=memory[cpu.pc];mn,mode=MPU.disassemble[op]
        assert mn not in('???','BRK'),(hex(cpu.pc),op)
        heads[cpu.pc]+=1;cpu.step()
    else:raise AssertionError(('Sourcecall bound',hex(pc),hex(cpu.pc)))
    assert cpu.sp==0xff
    if not native:assert not memory.io_reads and not memory.rom_writes
    return dict(cycles=cpu.processorCycles-before,minimum_SP=minimum,
                registers=[cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp],events=list(memory.events)),heads


def state_equal(old,new):
    assert list.__getitem__(old,slice(0xc0,0xd9))==list.__getitem__(new,slice(0x7480,0x7499)),'Original numericZP state'
    assert list.__getitem__(old,slice(0x700,0x780))==list.__getitem__(new,slice(0x7400,0x7480)),'Original numericRAM state'


def track(raw,p,song,calls):
    original=OriginalBus(raw,0x8000);component=ComponentMemory(raw,p)
    cpus=[NesMPU(memory=m)for m in(original,component)]
    stats=[];stores=0;heads=set();dig=sha256();minimum=255
    allowed=set(range(0x100,0x200))|set(range(0x7400,0x74a4))|set(range(0x40,0x46))
    for tick in range(calls+1):
        endpoints=[];cost=[]
        for n,c in enumerate(cpus):
            address=(0xaf99 if tick==0 else 0x8000)if n==0 else p['symbols']['Ch23SourceInit'if tick==0 else'Ch23SourcePlay']
            got,h=call(c,address,a=song-1 if tick==0 else 0,native=n==1)
            endpoints.append(got);cost.append(got['cycles'])
            if n:heads.update(h)
        left,right=endpoints
        assert left['events']==right['events'],('Original orderedAPU',song,tick,left['events'],right['events'])
        assert left['registers'][:3]==right['registers'][:3]and left['registers'][4]==right['registers'][4],('AXYSP',song,tick,endpoints)
        assert(left['registers'][3]^right['registers'][3])&0xcf==0,('PhysicalCZIDVN',song,tick,endpoints)
        assert all(at in allowed for at,v in component.writes),('Unowned fixturewrite',song,tick,component.writes)
        assert all(not(a==0x4015 and v&16)for a,v in left['events']),'UnexpectedDMC music start'
        state_equal(original,component)
        minimum=min(minimum,right['minimum_SP']);stats.append(cost);stores+=len(left['events'])
        dig.update(bytes(left['registers']));dig.update(bytes(v for at,v in left['events']))
    return dict(passed=True,source_track=song,calls=calls+1,ordered_APU_stores=stores,
      physical_CZIDVN_AXYSP_and_original_numeric_state_exact=True,
      virtual_B_U_not_physical_flags=True,minimum_fixture_SP=minimum,
      original_mean_play_cycles=sum(x[0]for x in stats[1:])/calls,
      component_mean_play_cycles=sum(x[1]for x in stats[1:])/calls,
      original_peak_play_cycles=max(x[0]for x in stats[1:]),component_peak_play_cycles=max(x[1]for x in stats[1:]),
      trace_SHA256=dig.hexdigest(),executed_component_heads=len(heads),DMC_music_starts=0)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);ap.add_argument('--calls',type=int,default=1024);args=ap.parse_args()
    assert args.calls>0
    plan_path=ROOT/'reference/new-roster-audio/playlist-plan.json';plan=json.loads(plan_path.read_bytes())['chip']
    source=ROOT/plan['source'];raw=source.read_bytes();assert H(raw)==SOURCE_SHA
    assert (len(raw),*struct.unpack_from('<HHH',raw,8))==(12336,0x8000,0xaf99,0x8000)
    p=program();tracks=sorted(set(plan['tracks'].values()))
    old_proof=ROOT/'docs/qa/checkpoints/2026-10-26/chip-original-music-source/proof.json'
    old=json.loads(old_proof.read_bytes());assert old['source_sha256']==SOURCE_SHA
    result=dict(passed=False,component_only=True,host_integration_qualified=False,
      original_NSF_SHA256=SOURCE_SHA,identities=['CHIP','DALE'],role_tracks=plan['tracks'],
      source_role_semantics='Existing12-context cross-game playlist adaptation, eleven genuine original NSF song IDs. Chip/Dale intentionally share one original engine/data. No guessed source-game event/SFX numbers.',
      new_namespace='Ch23',original_data_bytes=len(raw)-128-256,original_data_SHA256=H(raw[384:]),
      all_original_data_preserved=True,original_data_logical_half_open=[0x8100,0xafb0],
      proposed_fixture_translation_plus=0x2200,allocated_PRG_banks=[],new_RAM_allocations=0,
      proposed_existing_exclusive_history_half_open=[0x7400,0x74a4],
      proposed_existing_borrowed_ZP=[0x40,0x41,0x42,0x43,0x44,0x45],
      fixture_addresses_not_host_RAM_grants=True,no_07EB_through07F0_allocation=True,
      code={n:dict(PC=LAYOUT[n][0],bytes=len(v),SHA256=H(v),data=v.hex())for n,v in p['images'].items()},
      source_namespace_assembly=p['source'],source_symbols=p['symbols'],
      source_preserved_except_namespace=p['held_executable_text_preserved_except_namespace'],
      inherited_finite_source_only=dict(proof_SHA256=H(old_proof.read_bytes()),calls=198011,ordered_APU_stores=904219,
        scope='Historical original-source study only; no current-parent/native inheritance.'),
      budget=dict(code_and_target_tables=sum(map(len,p['images'].values())),source_data=len(raw)-128-256,
        persistent_DMC_data_for_selected_music=0,two_logical8KiB_window_fixture=True,
        actual_current_lease_granted=False,host_adapter_and_code_alignment_additional=True),
      source_SFX_contract='Original command/inline dispatcher implementation retained. Only eleven music roots qualified here; no invented host attack/item/jump SFX ID mapping or common-mixer change.',
      historical_native_performance_negative='Oldv7/adapterv6 added28missed draws vs its historical50b parent; remains HELD. Fresh source core/space work does not waive that regression.',
      stages={},Mesen=False,ROM_files=0,
      bindings={q.relative_to(ROOT).as_posix():H(q.read_bytes())for q in(Path(__file__),HELD,source,plan_path,old_proof,ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py')})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with Strict.strict_context():
        for song in tracks:
            result['stages'][str(song)]=track(raw,p,song,args.calls)
            result['passed']=len(result['stages'])==len(tracks)
            args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
            print('CHIP_ORIGINAL_COMPONENT '+json.dumps(dict(song=song,passed=True,code_bytes=result['budget']['code_and_target_tables'],data_bytes=result['budget']['source_data'],receipt_SHA256=H(args.output.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
