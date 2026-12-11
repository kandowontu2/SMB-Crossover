"""Versioned call-bounded A-cache optimization of the frozen Kirby V1 core.

The cache starts invalid at each real source call. CurrentBank stays literal;
the caller must restore its known foreground hardware-A view after this API.
No host allocation, ROM mount, mixer change or native acceptance is granted.
"""
from functools import lru_cache
from hashlib import sha256
import argparse
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import port_kirby_original_music_1211 as V1

ROOT=V1.ROOT;H=V1.H


@lru_cache(None)
def program():
    base=V1.program();source=base['source'];helpers=source.index('\nKR')
    head=source[:helpers]
    ptr18=V1.ZP[0x18]
    before=f'lda (${ptr18:02x}),y';count=head.count(before)
    assert count==5,count
    head=head.replace(before,'jsr KRead18')
    lines=['KHardwareA=$7408',head]
    for pc,role in base['changes']:
        if role!='fixed source ROM table helper':continue
        row=base['source_heads'][pc];read=dict(row,operand=row['operand']+0x2000)
        lines += [f'KR{pc:04X}:','php','pha','lda #$80','jsr KSetA','pla','plp',
                  row['op'].lower()+' '+V1.operand(read),'rts']
    lines += ['KMapLow:','stx KMaps+2','rts','KMapHigh:','stx KMaps+3','rts',
              'KSetA:','cmp KHardwareA','beq KSameA','sta KHardwareA','sta $5115','KSameA:','rts',
              'KRead18:','php','lda KMaps+2','lsr a','ora #$80','jsr KSetA','plp',f'lda (${ptr18:02x}),y','rts']
    for original in (0x22,0x1c):
        ptr=V1.ZP[original]
        lines += [f'KRead{original:02X}:','php',f'lda ${ptr+1:02x}','cmp #$a0',f'bcs KReadDirect{original:02X}',
            'ora #$20',f'sta ${ptr+1:02x}','lda #$80','jsr KSetA','plp',f'lda (${ptr:02x}),y',
            'php','pha',f'lda ${ptr+1:02x}','and #$df',f'sta ${ptr+1:02x}','pla','plp','rts',
            f'KReadDirect{original:02X}:','lda KMaps+2','lsr a','ora #$80','jsr KSetA',
            'plp',f'lda (${ptr:02x}),y','rts']
    ptr=V1.ZP[0x24]
    for mn in ('LDA','STA','ADC'):
        lines += ['KWork'+mn+':','php','pha',f'lda ${ptr+1:02x}','ora #$70',f'sta ${ptr+1:02x}',
            'pla','plp',f'{mn.lower()} (${ptr:02x}),y','php','pha',f'lda ${ptr+1:02x}',
            'and #$0f',f'sta ${ptr+1:02x}','pla','plp','rts']
    for name,target in (('Init','KFFEF'),('Play','KFF28')):
        lines += ['KCall'+name+':','php','pha','lda #$ff','sta KHardwareA','pla','plp','jmp '+target]
    p=V1.assemble('\n'.join(lines)+'\n',{'KCORE':(0xc000,4096)})
    return dict(p,source_heads=base['source_heads'],changes=base['changes'],original_read18_sites=count,
                entry_Init=p['symbols']['KCallInit'],entry_Play=p['symbols']['KCallPlay'])


class SourceStatus(V1.Study.TraceBus):
    def __init__(self,raw,status):super().__init__(raw);self.status=status
    def __getitem__(self,key):
        value=super().__getitem__(key)
        return self.status if key==0x4015 and self.status is not None else value


class ComponentStatus(V1.ComponentBus):
    def __init__(self,raw,p,status):super().__init__(raw,p);self.status=status;self.mapping=[]
    def __getitem__(self,key):
        value=super().__getitem__(key)
        return self.status if key==0x4015 and self.status is not None else value
    def __setitem__(self,key,value):
        if key==0x5115:self.mapping.append(value)
        return super().__setitem__(key,value)


def status_fragment(raw,p):
    count=0
    for status in range(256):
        pair=[]
        for changed in (False,True):
            m=ComponentStatus(raw,p,status)if changed else SourceStatus(raw,status)
            c=NesMPU(memory=m);c.pc=p['symbols']['K823C']if changed else 0x823c
            c.a=0x55;c.x=0x17;c.y=0x83;c.p=0x65;c.sp=0xfd
            stop=p['symbols']['K8248']if changed else 0x8248
            for _ in range(30):
                if c.pc==stop:break
                c.step()
            else:raise AssertionError('Source status-fragment bound')
            pair.append((c.a,c.x,c.y,c.p&0xcf,c.sp,list(m.events)))
        assert pair[0]==pair[1]and pair[0][0]==status&16,(status,pair)
        count+=1
    return dict(passed=True,all256_status_values=count,only_bit4_consumed=True,
        actual_source_PC_half_open=[0x823c,0x8248],bit4_branch_only_skips_five_Nops=True,
        no_sample_completion_or_DMC_fetch_simulated=True)


def qualify(calls=1024):
    raw,plan=V1.source();p=program();tracks=sorted(set(plan['tracks'].values()));rows=[];digest=sha256();stored=0
    status_proof=status_fragment(raw,p)
    # Two explicit physical-status input classes exercise both actual source
    # branches. This is paired I/O algebra, not a physical DMC timing model.
    for status in (0,16):
        for track in tracks:
            old=SourceStatus(raw,status);new=ComponentStatus(raw,p,status)
            cpus=[NesMPU(memory=m)for m in(old,new)];costs=[];stores=maps=0
            list.__setitem__(new,0x145,0xa7)
            for tick in range(calls+1):
                entries=(0xffef if not tick else 0xff28,p['entry_Init'if not tick else'entry_Play'])
                prior_maps=len(new.mapping)
                pair=[V1.invoke(c,entry,track-1 if not tick else 0)for c,entry in zip(cpus,entries)]
                assert old.events==new.events,('APU',status,track,tick,old.events,new.events)
                assert[(c.a,c.x,c.y,c.p&0xcf,c.sp)for c in cpus][0]==[(c.a,c.x,c.y,c.p&0xcf,c.sp)for c in cpus][1],('AXYP',status,track,tick)
                for original,alias in V1.ZP.items():assert list.__getitem__(old,original)==list.__getitem__(new,alias),('ZP',status,track,tick,original)
                assert list.__getitem__(old,slice(0x600,0x800))==list.__getitem__(new,slice(0x7600,0x7800)),('RAM',status,track,tick)
                assert tuple(old.maps)==tuple(list.__getitem__(new,slice(V1.MAPS,V1.MAPS+8))),('maps',status,track,tick)
                assert list.__getitem__(new,0x145)==0xa7,'CurrentBank must remain literal'
                if tick:costs.append(pair);maps+=len(new.mapping)-prior_maps
                stores+=len(old.events)
                for address,value in old.events:digest.update(bytes((address&255,address>>8,value)))
            stored+=stores
            rows.append(dict(status_input_bit4=status,track=track,play_calls=calls,ordered_APU_stores=stores,
                original_mean_cycles=sum(a for a,b in costs)/calls,translated_mean_cycles=sum(b for a,b in costs)/calls,
                original_peak_cycles=max(a for a,b in costs),translated_peak_cycles=max(b for a,b in costs),
                mean_5115_stores=maps/calls))
            print('KIRBY_V2 '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,source_6502_core_prototype_only=True,host_integration_qualified=False,
        source_NSF_SHA256=H(raw),payload_bytes_preserved=len(raw)-128,assembled_core_bytes=len(p['images']['KCORE']),
        assembled_core_SHA256=H(p['images']['KCORE']),source=p['source'],source_heads=len(p['source_heads']),
        proposed_source_ZP_aliases=V1.ZP,proposed_source_RAM_alias=dict(original=[0x600,0x800],native=[0x7600,0x7800]),
        private_A_cache=dict(address=0x7408,invalid=255,initialized_each_Init_and_Play=True,CurrentBank_literal=True,
            caller_restores_its_known_hardware_A=True,only_C_code_and_C_returns_during_API=True),
        no_host_RAM_or_ROM_grant=True,real_physical_4015_DMC_or_IRQ_unqualified=True,
        exact_same_status_input_classes=[0,16],source_status_fragment=status_proof,
        raw_APU_callbacks_not_current_mixer_qualified=True,ordered_APU_stores=stored,
        tracks=rows,trace_SHA256=digest.hexdigest(),ROM_files=0,Mesen=False,
        bindings={str(x.relative_to(ROOT)).replace('\\','/'):H(x.read_bytes())for x in
            (Path(__file__),Path(V1.__file__),Path(V1.Study.__file__),ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py')})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=1024);ap.add_argument('--output',type=Path)
    args=ap.parse_args();result=qualify(args.calls)
    if args.output:
        previous=args.output.read_bytes();old=json.loads(previous)
        assert old['Kirby_core_prototype']['passed']
        prior=old.get('Kirby_core_optimized_v2')
        old['Kirby_core_optimized_v2']=result
        if prior is None:old['pre_V2_aggregate_SHA256']=H(previous)
        args.output.write_text(json.dumps(old,separators=(',',':'))+'\n')
    print('KIRBY_V2_RESULT '+json.dumps({k:result[k]for k in ('passed','assembled_core_bytes','source_heads','trace_SHA256','ROM_files','Mesen')},separators=(',',':')),flush=True)
