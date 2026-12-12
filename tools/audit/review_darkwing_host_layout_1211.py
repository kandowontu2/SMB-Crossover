"""Concrete split-A Darkwing layout/reader study; no central edit or lease.

Retains all16256 original payload bytes, reserves FF47/48, excludes Kirby
page8, and executes the proposed split readers in an isolated C51 fixture.
"""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import traceback

import relocate_darkwing_original_music_1211 as D
import compose_kirby_smb3_host_1211 as Joint

ROOT,H=D.ROOT,D.H
OUT=ROOT/'build/darkwing-host-layout-1211/receipt.json'
DATA_BANKS=(49,50);CORE_BANK=51


def readers(ptr):
    lo,hi=D.private(ptr),D.private(ptr+1)
    return f'''DwRead{ptr:02X}:
 php
 tya
 pha
 clc
 adc ${lo:04x}
 sta $03
 lda ${hi:04x}
 adc #0
 sta $04
 cmp #$a0
 bcs DwRead{ptr:02X}Second
 ora #$20
 sta $04
 lda #$b1
 bne DwRead{ptr:02X}Map
DwRead{ptr:02X}Second:
 lda #$b2
DwRead{ptr:02X}Map:
 sta $5115
 ldy #0
 lda ($03),y
 sta $74a0
 pla
 tay
 plp
 lda $74a0
 rts
'''


def build():
    source,raw,data,spec=D.original();base=D.build(data);body=base['source'];direct=[]
    for ptr in base['pointers']:
        old=f'''DwRead{ptr:02X}:
 php
 lda ${D.private(ptr):04x}
 sta $03
 lda ${D.private(ptr+1):04x}
 sta $04
 lda ($03),y
 sta $74a0
 plp
 lda $74a0
 rts'''
        assert body.count(old)==1;body=body.replace(old,readers(ptr).rstrip(),1)
    extra=[]
    for pc,row in sorted(base['original_code'].items()):
        value=row['value'];mode=row['mode'];name=row['name']
        if name in('JMP','JSR')or mode not in('abs','abx','aby')or not(0x8000<=value<0xbf80):continue
        if name=='STA':assert value in(0x8000,0x8001);continue
        bound=value+(255 if mode in('abx','aby')else 0)
        assert bound<0xbf80 and(value<0xa000)==(bound<0xa000),('Direct table needs typed boundary handling',hex(pc),row)
        label=f'DwRaw{pc:04X}';native=value+0x2000 if value<0xa000 else value;tag=0xb1 if value<0xa000 else 0xb2
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        before=f' {name.lower()} ${value:04x}{suffix} ; source{pc:04X}'
        assert body.count(before)==1;body=body.replace(before,f' jsr {label} ; source{pc:04X}',1)
        extra += [label+':',' php',' pha',f' lda #${tag:02x}',' sta $5115',' pla',' plp',
                  f' {name.lower()} ${native:04x}{suffix}',' rts']
        direct.append(dict(source_PC=pc,op=name,mode=mode,source_operand=value,conservative_source_max=bound,
                           A_bank=tag&127,native_operand=native))
    body+='\n'+'\n'.join(extra)+'\n'
    joint=Joint.program();where=joint['symbols']['JDispatch']
    dispatch=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    tail='.segment "DW_DISPATCH"\nDwHostDispatch:'+dispatch.replace('JCallHi','DwCallHi').replace('JCallLo','DwCallLo')
    tail+='DwCallLo:\n.byte 0,0,0,0,0,0,<(DwNativeInit-1),<(DwNativePlay-1)\n'
    tail+='DwCallHi:\n.byte 0,0,0,0,0,0,>(DwNativeInit-1),>(DwNativePlay-1)\n'
    decl=Joint.declarations({name:joint['symbols'][name]for name in('JMode','JParam')})
    p=D.assemble(decl+body+tail,{'DW_CORE':(0xc000,where-0xc000),'DW_DISPATCH':(where,128)})
    p.update(source=body,original_code=base['original_code'],pointers=base['pointers'],direct_readers=direct,
             tables=base['tables'],source_payload=data,base_bytes=len(base['images']['DW_CORE']))
    return source,raw,data,spec,base,p


class Split(D.Memory):
    def __init__(self,data,p):
        super().__init__(data,p);self.bank=49;self.a_maps=[];self.raw_reads=Counter();self.reader_counts=Counter();self.costs=defaultdict(Counter)
        where=Joint.program()['symbols']['JDispatch'];blob=p['images']['DW_DISPATCH']
        list.__setitem__(self,slice(where,where+len(blob)),blob)
    def __getitem__(self,at):
        if isinstance(at,int)and 0x8000<=at<0xc000:
            assert 0xa000<=at<0xc000,('Unmapped source ROM access',hex(self.current_pc),hex(at))
            offset=(self.bank-49)*8192+at-0xa000
            assert 0<=offset<len(self.p['source_payload']),('Raw score window bound',self.bank,hex(at))
            self.raw_reads[self.bank]+=1;self.reads.add(at);return self.p['source_payload'][offset]
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if at==0x5115:
            assert value in(0xb1,0xb2);self.bank=value&127;self.a_maps.append(value);return
        return super().__setitem__(at,value)


def invoke(m,p,entry,a=0):
    c=D.NesMPU(memory=m,pc=entry);c.a=a;c.x=c.y=0;c.p=0x20;c.sp=253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[];minimum=255;pending=None
    lookup={p['symbols'][f'DwRead{ptr:02X}']:ptr for ptr in p['pointers']}if isinstance(m,Split)else{}
    for _ in range(100000):
        if c.pc==0x7f00:break
        m.current_pc=c.pc;op=m[c.pc];assert D.MPU.disassemble[op][0]not in('BRK','???')
        if isinstance(m,Split):
            if pending and(c.pc,c.sp)==pending['stop']:
                m.costs[pending['ptr']][c.processorCycles-pending['start']]+=1;pending=None
            if c.pc in lookup:
                assert pending is None
                ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
                ptr=lookup[c.pc];m.reader_counts[ptr]+=1
                pending=dict(ptr=ptr,start=c.processorCycles,stop=((ret+1)&65535,c.sp+2))
        c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError(('Split source call bound',hex(c.pc)))
    assert c.sp==255 and not m.mapper
    return c,minimum


def layout(p,data):
    q=Joint.authority();pool=[r['span']for r in q['packing']['remaining_free_fragments']]
    off=Joint.off
    reserved=[(off(47,0xc000),off(47,0xc000)+8192),(off(48,0xa000),off(48,0xa000)+8192)]
    spans=[]
    for name,blob in p['images'].items():
        pc=0xc000 if name=='DW_CORE'else Joint.program()['symbols']['JDispatch']
        spans.append(dict(role=name,bank=51,CPU=[pc,pc+len(blob)],file=[off(51,pc),off(51,pc)+len(blob)],bytes=len(blob),SHA256=H(blob)))
    for bank,start,stop in((49,0,8192),(50,8192,len(data))):
        spans.append(dict(role='literal original score/code data',bank=bank,CPU=[0xa000,0xa000+stop-start],
                          source=[0x8000+start,0x8000+stop],file=[off(bank,0xa000),off(bank,0xa000)+stop-start],bytes=stop-start,SHA256=H(data[start:stop])))
    for row in spans:
        a,z=row['file'];assert any(lo<=a<z<=hi for lo,hi in pool),('Not authenticated free pool',row)
        assert not any(a<hi and lo<z for lo,hi in reserved)
        assert row['bank']!=108
    ordered=sorted(spans,key=lambda r:r['file'][0]);assert all(a['file'][1]<=b['file'][0]for a,b in zip(ordered,ordered[1:]))
    free=sum(r['bytes']for r in q['packing']['remaining_free_fragments'])-16384
    return dict(passed=True,conditional=True,FF_whole_banks_reserved=[47,48],Kirby_page8_excluded=True,
        authenticated_free_pool_after_FF_reservation=free,proposed=spans,total_payload=sum(r['bytes']for r in spans),
        pool_spare_after_proposal=free-sum(r['bytes']for r in spans),C51_authenticated_lower_limit=0xd3ff,
        full_original_payload_retained=True,source_snapshot_before_writes_required=True)


def pairs(data,spec,base,p,calls):
    result=[]
    for song in sorted(set(spec['tracks'].values())):
        old=D.Memory(data);new=Split(data,p);new[3],new[4]=0xa7,0x59;costs=[[],[]];minimum=255
        for tick in range(calls+1):
            a,_=invoke(old,base,0x8003 if not tick else 0x8000,song-1 if not tick else 0)
            before=len(new.a_maps);b,low=invoke(new,p,p['symbols']['DwNativeInit'if not tick else'DwNativePlay'],song-1 if not tick else 0)
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('Exact source AXYP/SP',song,tick)
            assert D.projection(old)==D.projection(new)and old.events==new.events,('Exact160 sourceRAM and orderedAPU',song,tick)
            assert(new[3],new[4])==(0xa7,0x59)
            if tick:costs[0].append(a.processorCycles);costs[1].append(b.processorCycles)
            minimum=min(minimum,low)
        row=dict(song=song,play_calls=calls,source_mean=sum(costs[0])/calls,source_peak=max(costs[0]),
            split_mean=sum(costs[1])/calls,split_peak=max(costs[1]),minimum_SP=minimum,
            indirect_read_calls=dict(new.reader_counts),indirect_reader_cycle_histograms={str(k):dict(v)for k,v in new.costs.items()},
            A_maps=len(new.a_maps),A_map_values=sorted(set(new.a_maps)),raw_reads=dict(new.raw_reads),
            source_RAM_AXYP_SP_ordered_APU_exact=True,borrowed03_04_restored=True)
        result.append(row);print('DW_SPLIT_TRACK '+json.dumps(row,separators=(',',':')),flush=True)
    return result


def reader_flags(data,base,p):
    cases=0;costs=[Counter(),Counter()]
    memories=[D.Memory(data,base),Split(data,p)]
    positions=((0x8000,0),(0x80ff,1),(0x9e01,255),(0x9fff,0),(0x9fff,1),
               (0x9f80,255),(0xa000,0),(0xaeff,1),(0xbe80,255),(0xbf7f,0),(0x7fff,1))
    for ptr in p['pointers']:
        for flags in range(256):
            for virtual,y in positions:
                effective=virtual+y;assert 0x8000<=effective<0xbf80;value=data[effective-0x8000]
                endpoints=[]
                for side,m in enumerate(memories):
                    m[D.private(ptr)]=virtual&255;m[D.private(ptr+1)]=virtual>>8
                    before=D.projection(m);c=D.NesMPU(memory=m,pc=(base if not side else p)['symbols'][f'DwRead{ptr:02X}'])
                    c.a,c.x,c.y,c.p,c.sp=0xa7,0x59,y,flags,0xfd
                    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
                    for _ in range(100):
                        if(c.pc,c.sp)==(0x7f00,255):break
                        m.current_pc=c.pc;c.step()
                    else:raise AssertionError('Split reader fragment bound')
                    expected=(flags&0x4d)|(value&128)|(2 if value==0 else 0)
                    assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(value,0x59,y,expected,255),('Exact indirectLDA result/physicalP',ptr,flags,virtual,y)
                    assert D.projection(m)==before and (m[0x1fe],m[0x1ff])==(255,0x7e)
                    costs[side][c.processorCycles]+=1;endpoints.append((c.a,c.x,c.y,c.p&0xcf,c.sp))
                assert endpoints[0]==endpoints[1];cases+=1
    return dict(passed=True,cases=cases,all256P=True,physical_flags='CZIDVN; onlyvirtualB/U excluded',
        source_virtual_base_Y_positions=[list(v)for v in positions],complete160_state_untouched=True,
        X_Y_live_return_stack_exact=True,original_fragment_cycles=dict(costs[0]),split_fragment_cycles=dict(costs[1]),
        correct9FFF_to_A000_bank_crossing=True,source_BF7F_last_byte=True,
        scratch_scope='03/04 and74A0 are declared helper temporaries; completeAPI tests verify03/04 restoration.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=256);args=ap.parse_args();assert 1<=args.calls<=1024
    paths=[__file__,D.__file__,Joint.__file__,ROOT/'docs/qa/darkwing-original-music-component-1211.json',ROOT/'docs/qa/kirby-bank-lease-review-1211.json']
    source,raw,data,spec,base,p=build();paths+=[source,D.PLAN]
    bindings={Path(x).resolve().relative_to(ROOT).as_posix():H(Path(x).read_bytes())for x in paths}
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,host_or_RAM_lease=False,retirement=False,
        source_NSF_SHA256=H(raw),payload_bytes=len(data),payload_SHA256=H(data),base_core_bytes=p['base_bytes'],
        split_core_bytes=len(p['images']['DW_CORE']),split_dispatch_bytes=len(p['images']['DW_DISPATCH']),bindings=bindings,
        direct_readers=p['direct_readers'],split_layout=layout(p,data),role_tracks=spec['tracks'])
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        q['reader_flags']=reader_flags(data,base,p)
        q['tracks']=pairs(data,spec,base,p,args.calls)
        q['source_reader_contract']='Full effective virtual pointer+Y computed first, then virtual8000..9FFF maps A49:A000..BFFF; virtualA000..BF7F maps A50:A000..BF7F. Correct9FFF→A000 crossing; Y restored, CVID preserved, resultNZ supplied by finalLDA. No cache; every ROM read explicitly publishes its A bank.'
        q['host_plan']=dict(selected=12,variant='DarkwingVariant=1; Scrooge0 retains oldDuckTales',owner='F5 proposed only',secondary_owner=12,modes=[6,7],
            state=[0x7400,0x74a4],borrowed_ZP=[3,4],fixture_APU_shadow_not_a_RAM_grant=[0x7500,0x7538],
            entry='Propose unused originalKirby descriptor cells C11A/C15C/C19E, conditional on actual no-reader funding; extend existing FF gate and first C856 typed host route.',
            E='No new E bank. Versioned mode selector can extend existing109/110 bridge to C51, with shared private dispatcher at the currentJDispatch CPU. Must fund/qualify exact bridge bytes; all993Kirby samplebytes remain untouched.',
            lifecycle='F5 requires raw12+variant1+Rg12; menu hold additionallymenu8/Playing1/Kind0/Reserved12+variant1. StaleScrooge0/SFX/Stop/foreign release. Clear164B on acquire; preserve source I; retire oldDMC before newC mapping.',
            mixer='Replace fixture writers with real shared image/dirty and own no-DMC status that preserves score A49/50. Original sole4015 is15; no blind bit4 extension.',
            IRQ='Existing fixedIRQ onlyreads03 viaBIT and neverwrites03/04; display result doesnotconsumeBIT flags. Actual changed-head/resume and fullNMI/VRAM timing remain required.')
        q['remaining']=['Actual central mode/type/menu/cue bridge and C38 funding not implemented or granted.',
            'Real mixer callbacks/owner/pause/revoke/SFX/IRQ/native and all future source request domains still need actual host qualification.',
            'Measured source prefixes only; driver/rawpayload retained for future score behavior. No complete whole-song global timing claim.']
        for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest,('Source changed during layout study',name)
        q['passed']=True;q['writer_stopped']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('DW_HOST_LAYOUT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
