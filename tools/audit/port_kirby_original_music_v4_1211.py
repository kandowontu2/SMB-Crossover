"""V4: native RAM pointer high76 with explicit canonical source06 projection.

Only source25 changes representation. Its sole publisher retains source A/P;
every typed24-indirect consumer accesses the owned source600..7FF alias directly.
No host or old-record retirement grant, DMC/mixer or native acceptance exists.
"""
from functools import lru_cache
from hashlib import sha256
import argparse
import json
from pathlib import Path

import port_kirby_original_music_v3_1211 as V3
V2=V3.V2;V1=V3.V1;ROOT=V1.ROOT;H=V1.H
NesMPU=V2.NesMPU


def publisher_proof(raw,heads):
    direct=[r for r in heads.values()if r['mode']in('zpg','zpx','zpy')and r['operand']==0x25]
    assert [(r['pc'],r['op'],r['mode'])for r in direct]==[(0x8167,'STA','zpg')]
    assert not any(r['mode']in('zpx','zpy','inx')for r in heads.values())
    consumers=[r for r in heads.values()if r['mode']=='iny'and r['operand']==0x24]
    assert all(r['op']in('LDA','STA','ADC')for r in consumers)
    table=raw[128+0x71a:128+0x724];assert table==b'\x06'*10
    assert (heads[0x8158]['op'],heads[0x8158]['operand'])==('LDX',9)
    assert heads[0x81a4]['op']=='DEX'and heads[0x81a5]['op']=='BPL'
    assert 0x81a5+2+heads[0x81a5]['operand']-256==0x815a
    xwrites=[r['pc']for r in heads.values()if 0x8249<=r['pc']<0x9000 and r['op']in('LDX','TAX','INX','DEX','TSX')]
    assert sorted(xwrites)==[0x82cd,0x82d3,0x82da]
    assert [heads[pc]['op']for pc in(0x82c9,0x82ca,0x82d9,0x82da)]==['TXA','PHA','PLA','TAX']
    assert not any(r['op']in('JSR','JMP','RTS','RTI','PLA','PHA')for r in heads.values()if 0x82cb<=r['pc']<0x82d9)
    return dict(passed=True,sole_direct_source25_publisher=0x8167,source25_direct_readers=0,
        no_indexed_ZP_alias_readers_or_writers=True,producer_LDA_table=0x871a,valid_channel_indices=[0,9],
        all_ten_table_values=6,outer_loop=[0x8158,0x81a5],callee_only_X_clobber_half_open=[0x82c9,0x82db],
        callee_X_saved_and_restored_with_no_intervening_call=True,
        numeric_pointer_consumers=[dict(PC=r['pc'],op=r['op'])for r in sorted(consumers,key=lambda x:x['pc'])],
        canonical_field='source25=06 <-> nativeE8=76; zero before first publish stayszero',
        all_other_source_numeric_state_literal=True,source_RAM_effective_address_domain=[0x600,0x800],
        source_pointer_low_plus_Y_carry_preserved=True)


@lru_cache(None)
def program():
    raw,_=V1.source();base=V3.program();proof=publisher_proof(raw,base['source_heads']);source=base['source']
    high=V1.ZP[0x25];low=V1.ZP[0x24]
    old=f'K8167:\nsta ${high:04x}'
    assert source.count(old)==1
    source=source.replace(old,f'K8167:\npha\nora #$70\nsta ${high:04x}\npla')
    for op in ('LDA','STA','ADC'):
        old='jsr KWork'+op;source=source.replace(old,f'{op.lower()} (${low:02x}),y')
    lo=source.index('\nKWorkLDA:');hi=source.index('\nKCallInit:',lo)
    source=source[:lo]+source[hi:]
    p=V1.assemble(source,{'KCORE':(0xc000,4096)})
    return dict(p,source_heads=base['source_heads'],changes=base['changes'],publisher_proof=proof,
                entry_Init=p['symbols']['KCallInit'],entry_Play=p['symbols']['KCallPlay'])


def publisher_fragment(raw,p):
    cases=0
    for index in range(10):
        for flags in range(256):
            pair=[]
            for changed in(False,True):
                m=V2.ComponentStatus(raw,p,0)if changed else V2.SourceStatus(raw,0)
                c=NesMPU(memory=m);c.pc=p['symbols']['K8164']if changed else 0x8164
                c.a=0x55;c.x=index;c.y=0x83;c.p=flags;c.sp=0xfd
                if changed:list.__setitem__(m,0x7408,255)
                stop=p['symbols']['K8169']if changed else 0x8169
                for _ in range(120):
                    if c.pc==stop:break
                    c.step()
                else:raise AssertionError('Publisher fragment bound')
                pair.append((c.a,c.x,c.y,c.p&0xcf,c.sp,m[V1.ZP[0x25]]if changed else m[0x25]))
            assert pair[0][:-1]==pair[1][:-1]and(pair[0][-1],pair[1][-1])==(6,0x76),(index,flags,pair)
            cases+=1
    return dict(passed=True,cases=cases,all10_channel_indices_and_all256_input_P=True,
        original_A_X_Y_physical_P_SP_preserved_at_source8169_join=True,sole_pointer_high_representation_change=[6,0x76])


def invoke(cpu,entry,a,p,observation):
    m=cpu.memory;cpu.pc=entry;cpu.a=a;cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];before=cpu.processorCycles
    native=isinstance(m,V2.ComponentStatus)
    publisher=p['symbols']['K8167'];consumer_pcs={p['symbols'][f'K{r["PC"]:04X}']for r in p['publisher_proof']['numeric_pointer_consumers']}
    for _ in range(200000):
        if cpu.pc==0x7f00:break
        if native and cpu.pc==publisher:
            assert cpu.a==6 and 0<=cpu.x<=9
            observation['indices'].add(cpu.x);observation['publishers']+=1
        if native and cpu.pc in consumer_pcs:
            base=m[V1.ZP[0x24]]|(m[V1.ZP[0x25]]<<8);effective=base+cpu.y
            assert base>>8==0x76 and 0x7600<=effective<0x7800,('Actual native RAM pointer domain',hex(base),cpu.y)
            observation['consumers']+=1
        assert V2.MPU.disassemble[m[cpu.pc]][0]not in('BRK','???'),hex(cpu.pc)
        cpu.step()
    else:raise AssertionError('V4 source call bound')
    assert cpu.sp==255
    return cpu.processorCycles-before


def qualify(calls=1024):
    raw,plan=V1.source();p=program();rows=[];digest=sha256();observation=dict(indices=set(),publishers=0,consumers=0)
    status_proof=V2.status_fragment(raw,p);publish_proof=publisher_fragment(raw,p)
    for status in(0,16):
        for track in sorted(set(plan['tracks'].values())):
            old=V2.SourceStatus(raw,status);new=V2.ComponentStatus(raw,p,status);cpus=[NesMPU(memory=m)for m in(old,new)]
            list.__setitem__(new,0x145,0xa7);costs=[];stores=maps=0
            for tick in range(calls+1):
                entries=(0xffef if not tick else 0xff28,p['entry_Init'if not tick else'entry_Play']);prior=len(new.mapping)
                pair=[invoke(c,entry,track-1 if not tick else 0,p,observation)for c,entry in zip(cpus,entries)]
                assert old.events==new.events,('APU',status,track,tick)
                regs=[(c.a,c.x,c.y,c.p&0xcf,c.sp)for c in cpus];assert regs[0]==regs[1],('AXYP',status,track,tick,regs)
                for original,alias in V1.ZP.items():
                    a=list.__getitem__(old,original);b=list.__getitem__(new,alias)
                    if original==0x25:assert a in(0,6)and b==(0x76 if a else 0),('Canonical source25',status,track,tick,a,b)
                    else:assert a==b,('Unrelated ZP',status,track,tick,original,a,b)
                assert list.__getitem__(old,slice(0x600,0x800))==list.__getitem__(new,slice(0x7600,0x7800)),('RAM',status,track,tick)
                assert tuple(old.maps)==tuple(list.__getitem__(new,slice(V1.MAPS,V1.MAPS+8)))
                assert list.__getitem__(new,0x145)==0xa7
                if tick:costs.append(pair);maps+=len(new.mapping)-prior
                stores+=len(old.events)
                for address,value in old.events:digest.update(bytes((address&255,address>>8,value)))
            rows.append(dict(status_input_bit4=status,track=track,play_calls=calls,ordered_APU_stores=stores,
                original_mean_cycles=sum(a for a,b in costs)/calls,translated_mean_cycles=sum(b for a,b in costs)/calls,
                original_peak_cycles=max(a for a,b in costs),translated_peak_cycles=max(b for a,b in costs),mean_5115_stores=maps/calls))
            print('KIRBY_V4 '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,source_6502_core_prototype_only=True,host_integration_qualified=False,version='V4 native RAM pointer',
        source_NSF_SHA256=H(raw),payload_bytes_preserved=len(raw)-128,assembled_core_bytes=len(p['images']['KCORE']),
        assembled_core_SHA256=H(p['images']['KCORE']),source=p['source'],source_heads=len(p['source_heads']),
        canonical_source25_publisher_consumer_proof=p['publisher_proof'],publisher_join_CPU=publish_proof,
        observed_publisher_indices=sorted(observation['indices']),publisher_executions=observation['publishers'],direct_RAM_consumer_executions=observation['consumers'],
        proposed_source_ZP_aliases=V1.ZP,proposed_source_RAM_alias=dict(original=[0x600,0x800],native=[0x7600,0x7800]),
        private_A_cache=dict(address=0x7408,invalid=255,initialized_each_call=True,CurrentBank_literal=True,caller_restores_known_hardware_A=True),
        source_status_fragment=status_proof,tracks=rows,trace_SHA256=digest.hexdigest(),no_host_RAM_or_ROM_grant=True,
        real_physical_DMC_IRQ_mixer_or_native_unqualified=True,ROM_files=0,Mesen=False,
        bindings={str(x.relative_to(ROOT)).replace('\\','/'):H(x.read_bytes())for x in(Path(__file__),Path(V3.__file__),Path(V2.__file__),Path(V1.__file__),Path(V1.Study.__file__))})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=1024);ap.add_argument('--output',type=Path)
    args=ap.parse_args();result=qualify(args.calls)
    if args.output:
        old=json.loads(args.output.read_bytes());assert old['Kirby_core_optimized_v3']['passed']
        old['Kirby_core_native_pointer_v4']=result;args.output.write_text(json.dumps(old,separators=(',',':'))+'\n')
    print('KIRBY_V4_RESULT '+json.dumps({k:result[k]for k in('passed','assembled_core_bytes','source_heads','trace_SHA256','ROM_files','Mesen')},separators=(',',':')),flush=True)
