"""Versioned C51 Darkwing core with real mixer imports; no central mount.

Keeps the frozen split-layout component and complete original16256B payload.
State7400..<74A4 and borrowed03/04 are proposals under an exclusive F5 owner.
No lease, ROM, central edit, Mesen, or full-NMI timing acceptance.
"""
from functools import lru_cache
from collections import Counter,defaultdict
import argparse
import json
from pathlib import Path
import traceback

import review_darkwing_host_layout_1211 as Layout

D,Joint,ROOT,H=Layout.D,Layout.Joint,Layout.ROOT,Layout.H
OUT=ROOT/'build/darkwing-mixer-core-1211/receipt.json'
LAYOUT_SHA='5a4deca7ce341d796ae6facf3eb7cf29043f76f85346ab880de638ded323187d'


@lru_cache(None)
def program():
    assert H(Path(Layout.__file__).read_bytes())==LAYOUT_SHA
    source,raw,data,spec,old,split=Layout.build();body=split['source'];fields=Joint.symbols()
    # The exact NSF is unbanked. These four original MMC3 stores only bracket
    # its virtual C000->A000 pointer normalization. Preserve their logical
    # intent in the oracle; no MMC3 IO or fixture RAM reaches the MMC5 host.
    for pc,at in old['mapper_writers']:
        before=f'DwMapper{pc:04X}:\n sta ${0x7550+at-0x8000:04x}\n rts'
        assert body.count(before)==1
        body=body.replace(before,f'DwMapper{pc:04X}:\n rts',1)
    for pc,at,mode in old['APU_writers']:
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        before=f'''DwWrite{pc:04X}:
 sta ${0x7500+at-0x4000:04x}{suffix}
 php
 pha
 lda #1
 sta ${0x7520+at-0x4000:04x}{suffix}
 pla
 plp
 rts'''
        assert body.count(before)==1,(hex(pc),hex(at),mode)
        if at==0x4015:
            assert mode=='abs'and pc==0x821a
            after=f'''DwWrite{pc:04X}:
DwNoDmcStatus:
 php
 pha
 and #15
 sta GuestNativeEnable
 lda GuestMixMask
 and #8
 ora GuestNativeEnable
 sta GuestCombinedEnable
 sta $4015
 pla
 plp
 rts'''
        else:
            assert 0x4000<=at<=0x400f,(hex(pc),hex(at),mode)
            after=f'''DwWrite{pc:04X}:
 sta GuestNativeApu+{at-0x4000}{suffix}
 php
 pha
 lda #1
 sta GuestNativeDirty+{at-0x4000}{suffix}
 pla
 plp
 rts'''
        body=body.replace(before,after,1)
    assert not any(f'${at:04x}'in body for at in range(0x7500,0x7552)), 'No fixture APU/mapper RAM reference remains'
    where=Joint.program()['symbols']['JDispatch']
    dispatch=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    tail='.segment "DW_DISPATCH"\nDwHostDispatch:'+dispatch.replace('JCallHi','DwCallHi').replace('JCallLo','DwCallLo')
    tail+='DwCallLo:\n.byte 0,0,0,0,0,0,<(DwNativeInit-1),<(DwNativePlay-1)\n'
    tail+='DwCallHi:\n.byte 0,0,0,0,0,0,>(DwNativeInit-1),>(DwNativePlay-1)\n'
    imported={name:fields[name]for name in('JMode','JParam','GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')}
    p=D.assemble(Joint.declarations(imported)+body+tail,{'DW_CORE':(0xc000,where-0xc000),'DW_DISPATCH':(where,128)})
    p.update(source=body,original_code=old['original_code'],pointers=old['pointers'],tables=old['tables'],
        source_payload=data,APU_writers=old['APU_writers'],mapper_writers=old['mapper_writers'],fields=fields,source_path=source,source_NSF=raw,role_plan=spec['tracks'],
        APIs={name:p['symbols'][label]for name,label in(('Init','DwNativeInit'),('Play','DwNativePlay'),('Dispatch','DwHostDispatch'),('Status','DwNoDmcStatus'))},
        host_tracks=[spec['tracks'][name]-1 for name in('normal','water','underground','castle','bonus','intro','star','die','game_over','win','win_castle','hurry')])
    assert p['symbols']['DwHostDispatch']==where
    return p


class Memory(Layout.Split):
    def __init__(self,data,p):
        self.fields=p['fields'];self.dirty_events=[];self.status_hardware=[]
        super().__init__(data,p)
    def __setitem__(self,at,value):
        value&=255
        if at==0x5115:return super().__setitem__(at,value)
        s=self.fields;apu=s['GuestNativeApu'];dirty=s['GuestNativeDirty']
        allowed=(at in(3,4,s['GuestNativeEnable'],s['GuestCombinedEnable'],s['GuestMixMask'],0x4015)
            or 0x100<=at<0x200 or 0x7400<=at<0x74a4 or apu<=at<apu+16 or dirty<=at<dirty+16)
        assert allowed,('Unowned real DW core write',hex(self.current_pc),hex(at))
        self.writes.add(at)
        if apu<=at<apu+16:self.events.append((0x4000+at-apu,value))
        if dirty<=at<dirty+16:self.dirty_events.append((at-dirty,value))
        if at==0x4015:
            self.events.append((at,value));self.status_hardware.append(value)
        return list.__setitem__(self,at,value)


def call(m,p,entry,a=0):
    c=D.NesMPU(memory=m,pc=entry);c.a=a;c.x=c.y=0;c.p=0x20;c.sp=253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
    m.events=[];m.mapper=[];minimum=255;domains=defaultdict(set)
    writers={p['symbols'][f'DwWrite{pc:04X}']:(at,mode)for pc,at,mode in p['APU_writers']}if isinstance(m,Memory)else{}
    mappers={p['symbols'][f'DwMapper{pc:04X}']:at for pc,at in p['mapper_writers']}if isinstance(m,Memory)else{}
    for _ in range(100000):
        if(c.pc,c.sp)==(0x7f00,255):break
        m.current_pc=c.pc
        if c.pc in mappers:m.mapper.append((mappers[c.pc],c.a))
        if c.pc in writers:
            at,mode=writers[c.pc];actual=at+(c.x if mode=='abx'else c.y if mode=='aby'else 0)
            assert actual==0x4015 and c.a==15 or 0x4000<=actual<=0x400f,('Source APU destination domain',hex(c.pc),hex(actual),c.a)
            domains[c.pc].add(actual)
        assert D.MPU.disassemble[m[c.pc]][0]not in('BRK','???')
        c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError(('Real mixer DW call bound',hex(c.pc)))
    assert c.sp==255
    return c,minimum,domains


def mapper_shim(p):
    data=p['source_payload'];cases=0;costs=[Counter(),Counter()]
    memories=(D.Memory(data),Memory(data,p))
    positions=((0xc000,0),(0xc0ff,1),(0xc000,255),(0xc0ff,255),
               (0xde80,255),(0xdf00,127),(0xdf7f,0),(0xceff,128))
    intents=[(0x8000,7),(0x8001,24),(0x8000,7),(0x8001,23)]
    labels={p['symbols'][f'DwMapper{pc:04X}']:at for pc,at in p['mapper_writers']}
    for flags in range(256):
        for virtual,y in positions:
            effective=virtual-0x2000+y;assert 0xa000<=effective<0xbf80
            endpoints=[]
            for side,m in enumerate(memories):
                for at in D.STATE:list.__setitem__(m,D.private(at)if side else at,(at*73+11)&255)
                list.__setitem__(m,D.private(0xc1)if side else 0xc1,virtual&255)
                list.__setitem__(m,D.private(0xc2)if side else 0xc2,virtual>>8)
                before=D.projection(m);m.mapper=[];m.events=[]
                c=D.NesMPU(memory=m,pc=p['symbols']['DwP8047']if side else 0x8047)
                c.a,c.x,c.y,c.p,c.sp=virtual>>8,0x59,y,flags,253
                list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
                for _ in range(200):
                    if(c.pc,c.sp)==(0x7f00,255):break
                    m.current_pc=c.pc
                    if side and c.pc in labels:m.mapper.append((labels[c.pc],c.a))
                    c.step()
                else:raise AssertionError('DW normalized-bank shim bound')
                assert c.a==data[effective-0x8000] and D.projection(m)==before
                assert m.mapper==intents and not m.events
                assert(m[0x1fe],m[0x1ff])==(255,0x7e)
                costs[side][c.processorCycles]+=1
                endpoints.append((c.a,c.x,c.y,c.p&0xcf,c.sp))
            assert endpoints[0]==endpoints[1],('DW mapper normalization AXYP/SP',flags,virtual,y,endpoints)
            cases+=1
    return dict(passed=True,cases=cases,all256P=True,positions=positions,logical_mapper_intents=intents,
        exact_source160_state_AXYP_SP_live_return=True,unbanked_NSF_header=True,
        original_mapper_writes_ignored_as_in_unbanked_NSF=True,host_MMC3_writes=False,fixture_7550_7551=False,
        original_cycles=dict(costs[0]),split_cycles=dict(costs[1]),
        helper_scope='Direct shim may borrow03/04; complete Init/Play wrappers restore them.')


def status_flags(p):
    m=Memory(p['source_payload'],p);s=p['fields'];cases=0
    for a in range(256):
        for flags in range(256):
            mask=a^flags;list.__setitem__(m,s['GuestMixMask'],mask)
            m.bank=49+(a&1);prior=m.bank;before=len(m.a_maps)
            c=D.NesMPU(memory=m,pc=p['APIs']['Status']);c.a,c.x,c.y,c.p,c.sp=a,0x59,0x83,flags,253
            list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
            for _ in range(32):
                if(c.pc,c.sp)==(0x7f00,255):break
                m.current_pc=c.pc;c.step()
            else:raise AssertionError('Real DW status bound')
            assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(a,0x59,0x83,flags&0xcf,255)
            assert m.bank==prior and len(m.a_maps)==before
            expected=(a&15)|(mask&8)
            assert m[s['GuestNativeEnable']]==a&15 and m[s['GuestCombinedEnable']]==expected and list.__getitem__(m,0x4015)==expected
            assert not expected&16;cases+=1
    return dict(passed=True,cases=cases,all256_A_times_all256_P=True,all256_noise_masks=True,
        physical_flags='CZIDVN; onlyvirtualB/U excluded',AXYP_SP_exact=True,score_A49_50_preserved=True,no_DMC_bit4=True)


def qualify(p,calls):
    data=p['source_payload'];rows=[];all_domains=defaultdict(set);dirty=0;stores=0
    for song in sorted(set(p['role_plan'].values())):
        old=D.Memory(data);new=Memory(data,p);new[3],new[4]=0xa7,0x59;costs=[[],[]];minimum=255
        for tick in range(calls+1):
            # Existing world noise is independent; the real mixer borrows it
            # after this source API. Source status15 already contains noise.
            list.__setitem__(new,p['fields']['GuestMixMask'],(0,8,15,255)[tick&3])
            a,_,_=call(old,p,0x8003 if not tick else 0x8000,song-1 if not tick else 0)
            b,low,domains=call(new,p,p['APIs']['Init'if not tick else'Play'],song-1 if not tick else 0)
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('Real mixer source physical AXYP/SP',song,tick)
            assert D.projection(old)==D.projection(new)and old.events==new.events,('Real mixer source160RAM/APU intents',song,tick)
            assert old.mapper==new.mapper,('Real mixer original logical mapper intents',song,tick)
            assert(new[3],new[4])==(0xa7,0x59)
            assert all(value==1 for at,value in new.dirty_events)
            for pc,values in domains.items():all_domains[pc].update(values)
            stores+=len(new.events);minimum=min(minimum,low)
            if tick:costs[0].append(a.processorCycles);costs[1].append(b.processorCycles)
        dirty+=len(new.dirty_events)
        row=dict(song=song,play_calls=calls,source_peak=max(costs[0]),real_mixer_core_peak=max(costs[1]),
            real_mixer_core_mean=sum(costs[1])/calls,minimum_SP=minimum,A_maps=len(new.a_maps),A_banks=sorted(set(new.a_maps)),
            exact_source160_RAM_AXYP_SP_ordered_intents=True,borrowed03_04_restored=True)
        rows.append(row);print('DW_REAL_MIXER '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,tracks=rows,original_calls=len(rows)*(calls+1),ordered_source_APU_intents=stores,
        dirty_writes=dirty,all_dirty_values_one=True,source_APU_destination_domains={str(pc):sorted(values)for pc,values in all_domains.items()},
        source_no_DMC_status_always15=True,fixture_7500_7551_never_accessed=True,
        scope='Real shared image/dirty/status callbacks in isolated C51; no shared Finish/host NMI or physical waveform/timing claim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=512);args=ap.parse_args();assert 1<=args.calls<=1024
    p=program();paths=[__file__,Layout.__file__,D.__file__,Joint.__file__,p['source_path'],D.PLAN]
    bindings={Path(x).resolve().relative_to(ROOT).as_posix():H(Path(x).read_bytes())for x in paths}
    data=p['source_payload'];q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,central_edited=False,lease_granted=False,
        source_NSF_SHA256=H(p['source_NSF']),raw_payload_bytes=len(data),raw_payload_SHA256=H(data),APIs=p['APIs'],
        host_tracks=p['host_tracks'],state=[0x7400,0x74a4],borrowed_ZP=[3,4],imports=p['fields'],
        layout=Layout.layout(p,data),assembled={name:dict(bytes=len(blob),SHA256=H(blob))for name,blob in p['images'].items()},bindings=bindings)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        q['mapper_shim']=mapper_shim(p);save();print('DW_REAL_MAPPER_SHIM_PASS',flush=True)
        q['status_flags']=status_flags(p);save();print('DW_REAL_STATUS_PASS',flush=True)
        q['paired_source']=qualify(p,args.calls)
        q['I_ops']=[dict(source_PC=pc,op=r['name'])for pc,r in p['original_code'].items()if r['name']in('SEI','CLI')]
        assert not q['I_ops'],'Source driver interrupt control requires explicit host qualification'
        for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest,('Frozen input changed',name)
        q['passed']=True;q['writer_stopped']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('DW_REAL_CORE '+H(OUT.read_bytes())+' APIs='+json.dumps(p['APIs'],separators=(',',':')),flush=True)


if __name__=='__main__':main()
