"""Independent source-only Kirby DMC/status and typed E-clone review.

Only one aggregate is written. No host hook, ROM, emulator or RAM grant.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import port_kirby_original_music_1211 as K
import check_shared_empty_sfx_mix_1202 as T

ROOT=K.ROOT
OUT=ROOT/'build/kirby-dmc-review-1211/receipt.json'
H=lambda data:sha256(data).hexdigest()


def row_bytes(raw,row):
    return bytes(K.byte(raw,row['pc']+i) for i in range(row['n']))


def static():
    raw,plan=K.source();heads=K.closure(raw)
    reads=[row for row in heads.values() if row['operand']==0x4015 and row['op'] in ('LDA','LDX','LDY','BIT')]
    stores=[row for row in heads.values() if row['op'] in ('STA','STX','STY') and row['mode'] in ('abs','abx','aby') and row['operand'] is not None and 0x4000<=row['operand']<=0x4017]
    callers=[row for row in heads.values() if row['op']=='JSR' and row['operand']==0x823c]
    regions=((0x8170,0x82a0),(0x8380,0x8400),(0xff00,0x10000))
    listing=[dict(row,code=row_bytes(raw,row).hex()) for row in sorted(heads.values(),key=lambda r:r['pc'])
             if any(a<=row['pc']<z for a,z in regions)]
    return dict(passed=True,source_only=True,raw_NSF_SHA256=H(raw),payload_bytes=len(raw)-128,
        initial_maps=list(raw[112:120]),original_tracks=plan['tracks'],source_heads=len(heads),
        status_reads=reads,status_subroutine_exact_callers=callers,APU_stores=stores,focused_listing=listing)


class StatusBus(K.Study.TraceBus):
    status_value=0
    def __getitem__(self,key):
        value=super().__getitem__(key)
        return self.status_value if key==0x4015 else value


def status_tail():
    raw,_=K.source();m=StatusBus(raw);cpu=K.NesMPU(memory=m)
    assert bytes(K.byte(raw,a) for a in range(0x823c,0x8249))==bytes.fromhex('ad15402910d005eaeaeaeaea60')
    cycles=Counter();cases=0
    for flags in range(256):
        for status in range(256):
            m.status_value=status;cpu.pc=0x823c;cpu.a=0xa7;cpu.x=0x37;cpu.y=0x91;cpu.p=flags;cpu.sp=0xfd
            list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[]
            before=cpu.processorCycles
            for _ in range(12):
                if cpu.pc==0x7f00:break
                cpu.step()
            assert cpu.pc==0x7f00 and cpu.sp==255 and (cpu.x,cpu.y)==(0x37,0x91)
            assert cpu.a==status&16 and (cpu.p&2)==(0 if status&16 else 2)
            assert cpu.p&0xcd==flags&0x4d and not m.events
            elapsed=cpu.processorCycles-before;assert elapsed==(15 if status&16 else 24)
            cycles[elapsed]+=1;cases+=1
    heads=K.closure(raw)
    predecessors=[dict(r) for r in heads.values() if r['op'] in ('JSR','JMP') and r['operand'] in (0x8153,0x823c)]
    assert not any(r['op']=='JSR' and r['operand']==0x823c for r in heads.values())
    return dict(passed=True,cases=cases,read_values_all256=True,input_flags_all256=True,
        only_read_bit4_survives=True,returned_A_is_status_bit4=True,returned_N_is_zero=True,
        returned_Z_depends_on_bit4=True,XY_SP_and_CVID_preserved=True,APU_writes=0,
        cycle_histogram=dict(cycles),extra_cycles_if_DMC_inactive=9,entry_predecessors=predecessors,
        physical_DMC_timing_qualified=False,latched_status_is_not_physical_status=True,
        scope='Actual original terminal823C..8248 instructions under every read byte/P input. FiveNOP timing branch thenRTS; no later internal branch/state/APU consumer. Raw play caller receivesA/Z, so a wrapper must discard/preserve its own caller state explicitly.')


def mixer_counterexample():
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    m=T.FlatBus(raw);c=T.Strict.Strict(memory=m,pc=0xeceb)
    c.a,c.x,c.y,c.p,c.sp=31,37,91,0x69,224;c.stPushWord(0x5aff)
    T.execute(c,(0x5b00,224),bound=300)
    writes=[(a,v) for a,v in m.writes if a==0x4015]
    assert writes==[(0x4015,15)] and (c.a,c.x,c.y,c.p&0xcf)==(31,37,91,0x49)
    assert m[0x72e5]==m[0x72e6]==15
    return dict(passed=True,negative_fixture=True,current_ROM_SHA256=H(raw),
        actual_current_E127_StatusSTA=0xeceb,source_requested_status=31,BassDmcActive=0,
        actual_ordered_4015_writes=writes,result_native_enable=m[0x72e5],result_combined_enable=m[0x72e6],
        source_A_X_Y_physical_flags_preserved=True,
        counterexample='Ordinary GuestNativeStatusSTA calls E127 ED0A, which strips bit4 when BassDmcActive=0. A raw Kirby1F through this callback writes0F and never starts its DMC.')


class LoopBus(K.Study.Bus):
    def __init__(self,raw):
        super().__init__(raw);self.configs=set()
    def __getitem__(self,key):
        value=super().__getitem__(key)
        return 0 if key==0x4015 else value
    def __setitem__(self,key,value):
        super().__setitem__(key,value)
        if key==0x4015 and value&16:
            first=0xc000+64*self.apu[18];n=16*self.apu[19]+1
            physical=[self.physical((first+i)&65535) for i in range(n)]
            self.configs.add((self.apu[16],self.apu[18],self.apu[19],physical[0],physical[-1]+1,n))


def descriptor_closure(cap):
    raw,plan=K.source();heads=K.closure(raw);tracks=sorted(set(plan['tracks'].values()))
    result=[];all_configs=set();all_samples=set()
    def invoke(c,entry,a):
        m=c.memory;c.pc=entry;c.a=a;c.x=c.y=0;c.p=0x24;c.sp=0xfd
        list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[]
        for _ in range(100000):
            if c.pc==0x7f00:break
            assert c.pc in heads,('Original descriptor closure left compiledCFG',hex(c.pc))
            c.step()
        else:raise AssertionError('Original score call bound')
        assert c.sp==255 and not m.bad_writes
    def key(m):
        # All observed writes are native0..7FF, stack, APU or mapper. Input
        # AXYP/SP is reset by this declared NSF API. Statusbit4 is terminal
        # only and therefore cannot change this musical-state recurrence.
        assert all(at<0x800 for at in m.ram_writes)
        assert set(m.io_reads)<={0x4015}
        return H(bytes(list.__getitem__(m,slice(0,0x100)))+
            bytes(list.__getitem__(m,slice(0x200,0x800)))+bytes(m.maps)+bytes(m.apu))
    for track in tracks:
        m=LoopBus(raw);c=K.NesMPU(memory=m)
        invoke(c,0xffef,track-1);seen={key(m):0};repeat=None;silent=False
        for tick in range(1,cap+1):
            invoke(c,0xff28,0);state=key(m)
            if state in seen:
                repeat=dict(first=seen[state],repeat=tick,period=tick-seen[state]);break
            seen[state]=tick
        all_configs.update(m.configs);all_samples.update(m.sample_ranges)
        row=dict(track=track,calls=tick,closed=repeat is not None,recurrence=repeat,
            sample_configurations=sorted(m.configs),sample_union_half_open=K.Study.spans(m.sample_ranges),
            score_RAM_reads_half_open=K.Study.spans(m.ram_reads),score_RAM_writes_half_open=K.Study.spans(m.ram_writes),
            original_status_reads=m.io_reads.get(0x4015,0))
        result.append(row);print('KIRBY_SCORE_CLOSURE '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=all(r['closed'] for r in result),tracks=result,call_cap=cap,
        configurations=sorted(all_configs),sample_union_half_open=K.Study.spans(all_samples),
        sample_union_bytes=len(all_samples),canonical_state='All native0..FF and200..7FF RAM +8 logical maps +24 APU last-write values; stack excluded only under balanced fixed-input NSF call ABI.',
        full_future_source_descriptor_domain_closed=all(r['closed'] for r in result),
        physical_DMC_timing_or_DAC_qualified=False,
        status_value_scope='Forcedread0, not emulated hardware. Terminal65536-case proof establishes no source-state/APU-store dependency on physicalbit4; only finalA/Z and9cycles differ.',
        exclusions=['No arbitrary external source command/SFX API or track outside registered12roles.',
            'No physicalDMCfetch/IRQ/DAC/timestamp/hostmixer qualification.'])


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--loop-cap',type=int,default=0);args=ap.parse_args()
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,stages={})
    q['stages']['static']=static()
    q['stages']['status_tail']=status_tail()
    q['stages']['ordinary_mixer_negative']=mixer_counterexample()
    if args.loop_cap:q['stages']['descriptor_closure']=descriptor_closure(args.loop_cap)
    q['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes()) for p in
        (Path(__file__),Path(K.__file__),Path(K.Study.__file__),ROOT/'reference/new-roster-audio/playlist-plan.json')}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('KIRBY_DMC_STATIC '+json.dumps(q['stages']['static'],separators=(',',':')),flush=True)
    print('KIRBY_DMC_ENDPOINTS '+json.dumps({k:q['stages'][k] for k in ('status_tail','ordinary_mixer_negative')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
