"""Compact FF1 Init/Play plus typed mixer intents; no host route or lease.

The frozen isolated component remains unchanged. This version packs the
literal original primer/tables beside the core, maps virtual table readers,
and emits the existing GuestNativeApu/Dirty writer contract. The conditional
F4/Rg22 proposal is descriptive; no current owner predicate is patched here.
"""
import argparse
import json
from pathlib import Path
import re

import component_final_fantasy_music_1211 as Core

ROOT,H=Core.ROOT,Core.H
FROZEN=ROOT/'docs/qa/final-fantasy-music-component-1211.json'
FROZEN_SHA='e6cfc24716efaa0800e8eed899ac4b9534e177a41d2f0047bcd39e32f9364dd7'
CORE_SHA='fed62091cf265ea23739f07a19d42e3343461410dcf59cdf2d3b0f3a6b23a9fc'
CURRENT='75bf7fbc2786326bdb2a944aab3945360503dae6e470d57bdd6a7aa4eb583632'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
# Exact current fixed-writer fields. The mounting composer must rebind these.
HOST_APU,HOST_DIRTY,HOST_STATUS=0x7282,0x72aa,0xeceb


def authority():
    assert H(FROZEN.read_bytes())==FROZEN_SHA and H(Path(Core.__file__).read_bytes())==CORE_SHA
    q=json.loads(FROZEN.read_bytes());assert q['passed'] and q['bindings_unchanged_at_end']
    assert all(H(Path(p).read_bytes())==digest for p,digest in q['bindings'].items())
    return q


def program(bank,*,base=0xa000,apu=HOST_APU,dirty=HOST_DIRTY,status=HOST_STATUS,zp=3):
    """Return a <=2 KiB core/data payload and the literal 7584-byte score.

    Init(A=request) clears only101 source bytes, including the isolated null
    envelope dependency; the shared owner adapter resets mixer state. Play
    is FfPB000. Request(A=request) changes the original $4B contract. All
    original virtual pointer values stay unchanged in persistent source RAM.
    """
    assert base in (0xa000,0xa800,0xb000,0xb800) and 0<=zp<=254
    old=Core.program(bank);body=old['source'].split('FfRead10:',1)[0]
    # All direct original table loads are reassembled against packed labels.
    def direct(match):
        text,source=match.group(1),int(match.group(2),16);q=old['code'][source]
        value=q['value']
        if q['mode'] in ('abs','abx','aby') and q['name'] not in ('JMP','JSR'):
            target=None
            if 0xb091<=value<0xb099:target=f'FfPrimer+{value-0xb091}'
            if 0xb2f3<=value<Core.DATA_STOP:target=f'FfTables+{value-0xb2f3}'
            if target:text=re.sub(r'\$[0-9a-fA-F]{4}',target,text,count=1)
        return text+f' ; source{source:04X}'
    body=re.sub(r'([^\n]+) ; source([0-9A-F]{4})',direct,body)
    lines=[body]
    for ptr in (0x10,0x18):
        lo,hi=Core.private(ptr),Core.private(ptr+1)
        lines.extend([f'FfRead{ptr:02X}:',' php',f' lda ${zp:02x}',' pha',f' lda ${zp+1:02x}',' pha',
            f' lda ${lo:04x}',f' sta ${zp:02x}',f' lda ${hi:04x}',f' bne FfReadROM{ptr:02X}',
            f' lda ${zp:02x}',' clc',' adc #$44',f' sta ${zp:02x}',' lda #$74',f' jmp FfMapped{ptr:02X}',
            f'FfReadROM{ptr:02X}:',' cmp #$a0',f' bcc FfScore{ptr:02X}',
            f' lda ${zp:02x}',' clc',' adc #<(FfTables-$b2f3)',f' sta ${zp:02x}',
            f' lda ${hi:04x}',' adc #>(FfTables-$b2f3)',f' jmp FfMapped{ptr:02X}',
            f'FfScore{ptr:02X}:',' clc',' adc #$40',f'FfMapped{ptr:02X}:',f' sta ${zp+1:02x}',
            f' lda (${zp:02x}),y',' sta $7464',' pla',f' sta ${zp+1:02x}',' pla',f' sta ${zp:02x}',
            ' plp',' lda $7464',' rts'])
    for at in old['APU_store_targets']:
        lines.append(f'FfWrite{at:04X}:')
        if at==0x4015:lines.append(f' jmp ${status:04x}')
        else:
            index=at-0x4000;assert 0<=index<16
            lines.extend([f' sta ${apu+index:04x}',' php',f' inc ${dirty+index:04x}',' plp',' rts'])
    lines.extend(['FfNativeInit:',' pha',' lda #0',' ldx #100','FfNativeClear:',
        ' sta $7400,x',' dex',' bpl FfNativeClear',' pla','FfNativeRequest:',' sta $7440',' rts',
        'FfPrimer:','.byte '+','.join(f'${b:02x}'for b in bank[0x3091:0x3099]),
        'FfTables:','.byte '+','.join(f'${b:02x}'for b in bank[0x32f3:Core.DATA_STOP-0x8000])])
    source='\n'.join(lines)+'\n'
    p=Core.assemble(source,{'FF_CORE':(base,2048)})
    p.update(source=source,code=old['code'],APU_store_targets=old['APU_store_targets'],
        score=bank[:Core.SCORE_STOP-0x8000],imports=dict(GuestNativeApu=apu,GuestNativeDirty=dirty,GuestNativeStatusSTA=status,borrowed_ZP=[zp,zp+1]))
    assert p['images']['FF_CORE'][p['symbols']['FfTables']-base:]==bank[0x32f3:Core.DATA_STOP-0x8000]
    return p


class Memory(Core.Memory):
    def __init__(self,bank,p):
        super().__init__(bank,p)
        # Poison the retired literal locations to expose any unmapped reader.
        list.__setitem__(self,slice(0xb091,0xb099),b'\xcc'*8)
        list.__setitem__(self,slice(0xb2f3,Core.DATA_STOP),b'\xcc'*(Core.DATA_STOP-0xb2f3))
        # Typed $4015 fixture proxy; the real import is existing fixed ECEB.
        list.__setitem__(self,slice(0xbff0,0xbffd),bytes.fromhex('8d15750848a9018d3575682860'))
        self.packed=p


def call(m,entry,flags=0x24):
    cpu=Core.NesMPU(memory=m,pc=entry);cpu.a=cpu.x=cpu.y=0;cpu.p=flags;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e);m.events=[]
    for _ in range(50000):
        if cpu.pc==0x7f00:break
        m.current_pc=cpu.pc
        if m[cpu.pc]==0xb1:
            z=m[cpu.pc+1];pointer=m[z]|m[(z+1)&255]<<8;at=(pointer+cpu.y)&65535
            p=m.packed;t=p['symbols']['FfTables']
            assert 0xc000<=at<0xc000+len(p['score']) or t<=at<t+726 or 0x7444<=at<0x7464,('Packed read domain',hex(at))
        cpu.step()
    else:raise AssertionError(('Packed call bound',hex(cpu.pc)))
    assert cpu.sp==0xff and not m.io_reads
    return cpu


def check(bank,p):
    digest=Core.sha256();stores=0
    for request in sorted(set(Core.ROLES.values())):
        original,port=Core.Memory(bank),Memory(bank,p)
        original[0x4b]=request;port[Core.private(0x4b)]=request;port[3],port[4]=0xa7,0x59
        for frame in range(64):
            a,_,_=Core.call(original,Core.START)
            b=call(port,p['symbols']['FfPB000'])
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp)
            assert Core.projected(original,False)==Core.projected(port,True)
            assert original.events==port.events and(port[3],port[4])==(0xa7,0x59)
            for at,value in port.events:digest.update(bytes((at-0x4000,value)))
            stores+=len(port.events)
    # The new low-byte carry translation is checked over the full table span.
    m=Memory(bank,p);reader_checks=0
    for ptr in (0x10,0x18):
        for address in range(0xb2f3,Core.DATA_STOP):
            m[Core.private(ptr)]=address&255;m[Core.private(ptr+1)]=address>>8
            m[3],m[4]=0xa7,0x59;b=call(m,p['symbols'][f'FfRead{ptr:02X}'],flags=0xff)
            value=bank[address-0x8000]
            assert b.a==value and (b.p&0x4d)==0x4d and b.x==b.y==0
            assert bool(b.p&0x80)==bool(value&0x80) and bool(b.p&2)==(value==0)
            assert(m[3],m[4])==(0xa7,0x59);reader_checks+=1
    return dict(passed=True,paired_ticks=64*len(set(Core.ROLES.values())),ordered_APU_stores=stores,
        trace_SHA256=digest.hexdigest(),all100_source_state_and_physical_AXYP_SP_exact=True,
        exhaustive_translated_table_readers=reader_checks,retired_literal_table_locations_poisoned=True,
        qualifier='Targeted compact-reader/writer check; frozen45,056-tick component remains separate. No host owner/queue/mixer/NMI qualification.')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    assert args.output.resolve().is_relative_to((ROOT/'build/ff-original-music-1211').resolve())
    authority();raw,bank=Core.original();fixture=program(bank,apu=0x7500,dirty=0x7520,status=0xbff0)
    actual=program(bank)
    proof=check(bank,fixture);image=actual['images']['FF_CORE']
    current=ROM.read_bytes();assert H(current)==CURRENT
    result=dict(passed=proof['passed'],source_only=True,ROM_files=0,Mesen=False,host_route_qualified=False,
        parent_SHA256=CURRENT,conditional_owner=dict(tag=0xf4,secondary_raw=22,granted=False),
        payload_bytes=len(image)+len(actual['score']),core_tables_primer_Init_bytes=len(image),score_bytes=len(actual['score']),
        fixture_RAM=101,host_APU_and_dirty_reused=True,physical_PRG_and_RAM_lease_granted=False,
        APIs={k:actual['symbols'][v] for k,v in dict(Init='FfNativeInit',Request='FfNativeRequest',Play='FfPB000').items()},
        imports=actual['imports'],layout={k:actual['symbols'][k] for k in ('FfPrimer','FfTables')},
        proof=proof,assembly=actual['source'],core=dict(bytes=len(image),data=image.hex(),SHA256=H(image)),
        score_SHA256=H(actual['score']),original_source_SHA256=H(raw),
        bindings={str(p.resolve()):H(p.read_bytes()) for p in (Path(__file__),Path(Core.__file__),FROZEN,Core.SOURCE)},
        mounting_requirements=['Extend joint JType/JPre/JUniversal/JStatus ingress, never add a competing C38 journal.',
            'Root grants physical core/score/host views and exclusive101B state after Kirby funder qualification.',
            'Real callback imports plus owner acquisition/revocation,12cues,24SFXbits,pause/Silence/title and foreign reentry require current NMI/native proof.'])
    assert ROM.read_bytes()==current
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('FF_COMPACT_HOST '+json.dumps({k:result[k]for k in ('passed','payload_bytes','core_tables_primer_Init_bytes','score_bytes','APIs','proof')},separators=(',',':')),flush=True)
    print('FF_COMPACT_RECEIPT '+H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
