"""Versioned DW producer-closed direct instrument reads and private ZP aliases.

No ROM, native emulator, composer edit or physical lease. The frozen dual-window
component retains its generic all-flag/header readers for unproved pointers.
"""
from collections import Counter, defaultdict
from functools import lru_cache
import argparse
import json
from pathlib import Path
import traceback

import component_darkwing_dual_window_mixer_1211 as Fast

D, Joint, ROOT, H = Fast.D, Fast.Joint, Fast.ROOT, Fast.H
OUT = ROOT/'build/darkwing-proven-read-core-1211/receipt.json'
FAST_SHA = 'cf382750219c091baca24e4839fcd027212f0bead9e70fb5e78087ba371ae7a1'
EXTRA_ZP = {0xc3:0xe2,0xc4:0xe3}
ALL_ZP = Fast.POINTER_ZP | EXTRA_ZP
DIRECT_C1 = (0x802c,0x8030,0x8056)


def producer_closure(base):
    code, data = base['original_code'], base['source_payload']
    # All producers of the full instrument pointer are this one straight-line
    # unsigned 8*byte + literal8AC3 calculation, including all three carries.
    writes=[pc for pc,q in sorted(code.items()) if q['mode']=='zpg'
        and q['value'] in (0xc5,0xc6) and q['name'] in ('STA','STX','STY','INC','DEC','ASL','LSR','ROR','ROL')]
    assert writes==[0x8697,0x869e]
    assert data[0x684:0x6a1]==bytes.fromhex('88a90085c3980a26c30a26c30a26c3186d428a85c5a5c36d418a85c660')
    assert data[0xa41:0xa43]==bytes.fromhex('8ac3')
    assert not any(q['mode']in('zpx','zpy') for q in code.values())
    assert not any(q['mode']in('abs','abx','aby') and q['value']<0x100 for q in code.values())
    # The source 803A high-address path is entered only for A>=C0, then
    # subtracts20 without borrow immediately before settingC2 and reading8056.
    assert data[0x3a:0x58]==bytes.fromhex('84c1a000c9c0b00585c2b1c16038e92085c2a9078d0080a9188d0180b1c1')
    # Relocated inline dispatches publish literal virtual return addresses.
    # C1 is unchanged through both indexed reads; Y is2*valid_slot+1/+2.
    targets=sorted({q['value'] for q in code.values() if q['name']in('JMP','JSR')})
    assert 0x802c not in targets and 0x8030 not in targets
    bounds=[]
    for site,t in base['tables'].items():
        lo,hi=site+3,site+2+2*len(t['targets'])
        assert lo>=0x8044 and hi<0xbf80
        bounds.append([site,lo,hi])
    values=[0x8ac3+8*v for v in range(256)]
    assert (min(values),max(values))==(0x8ac3,0x92bb)
    return dict(passed=True,instrument_pointer_writers=writes,
        all256_instrument_pointer_values=[min(values),max(values)],
        instrument_Y_domain=[0,7],instrument_effective_range=[min(values),max(values)+7],
        dispatch_table_effective_bounds=bounds,normalized8056_high_byte=[0xa0,0xdf],
        indirect_absolute_or_indexed_ZP_aliases=False,
        input_scope='Initialized authentic source APIs and inherited source state; source data readers require valid original ROM addresses. Zero/uninitializedC5 is not an admitted ROM pointer; its only nonzero producer excludes the header.')


def inline_read(pc,ptr):
    zp=Fast.POINTER_ZP[ptr]
    return f''' lda ${zp+1:02x} ; source{pc:04X}
 eor #$80
 bmi DwHeadSlow{pc:04X}
 bne DwDirectRead{pc:04X}
DwHeadSlow{pc:04X}:
 jsr DwReadHead{ptr:02X}
 jmp DwReadDone{pc:04X}
DwDirectRead{pc:04X}:
 lda (${zp:02x}),y
DwReadDone{pc:04X}:'''


@lru_cache(None)
def program():
    assert H(Path(Fast.__file__).read_bytes())==FAST_SHA
    base=Fast.program()
    closure=producer_closure(base)
    body=base['source']
    direct=[]
    for pc,q in sorted(base['original_code'].items()):
        if q['mode']!='iny' or not (q['value']==0xc5 or pc in DIRECT_C1):continue
        ptr=q['value'];zp=Fast.POINTER_ZP[ptr]
        before=inline_read(pc,ptr) if q['name']=='LDA' else f' jsr DwIndirect{pc:04X} ; source{pc:04X}'
        body=Fast.one(body,before,f' {q["name"].lower()} (${zp:02x}),y ; source{pc:04X}')
        direct.append(pc)
    # Only C3/C4 exceed the14-cycle copy cost in all eight targeted active
    # prefixes. Other remaining loan slots stay unused rather than adding tax.
    for virtual,native in EXTRA_ZP.items():body=body.replace(f'${D.private(virtual):04x}',f'${native:02x}')
    for kind in ('Init','Play'):
        start=body.index(f'DwNative{kind}:')
        stop=body.index('\n rts',start)+len('\n rts')
        old=body[start:stop]
        load=[];publish=[]
        for virtual,native in EXTRA_ZP.items():
            load += [f' lda ${D.private(virtual):04x}',f' sta ${native:02x}']
            publish += [f' lda ${native:02x}',f' sta ${D.private(virtual):04x}']
        new=Fast.one(old,' lda #$b1','\n'.join(load)+'\n lda #$b1')
        new=Fast.one(new,' lda #$fe','\n'.join(publish)+'\n lda #$fe')
        body=Fast.one(body,old,new)
    where=base['APIs']['Dispatch']
    dispatch=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    tail='.segment "DW_DISPATCH"\nDwHostDispatch:'+dispatch.replace('JCallHi','DwCallHi').replace('JCallLo','DwCallLo')
    tail+='DwCallLo:\n.byte 0,0,0,0,0,0,<(DwNativeInit-1),<(DwNativePlay-1)\n'
    tail+='DwCallHi:\n.byte 0,0,0,0,0,0,>(DwNativeInit-1),>(DwNativePlay-1)\n'
    imported={name:base['fields'][name]for name in('JMode','JParam','GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')}
    p=D.assemble(Joint.declarations(imported)+body+tail,{'DW_CORE':(0xc000,where-0xc000),'DW_DISPATCH':(where,128)})
    for key in ('original_code','pointers','tables','source_payload','APU_writers','mapper_writers','fields','source_path','source_NSF','role_plan','host_tracks','fixed_irq','raw49','raw50'):
        p[key]=base[key]
    p.update(source=body,pointer_ZP=Fast.POINTER_ZP,state_ZP=ALL_ZP,producer_closure=closure,direct_read_heads=direct,
        APIs={name:p['symbols'][label]for name,label in(('Init','DwNativeInit'),('Play','DwNativePlay'),('Dispatch','DwHostDispatch'),('Status','DwNoDmcStatus'))})
    at=p['symbols']['DwOriginalHead']-0xc000
    assert p['images']['DW_CORE'][at:at+68]==p['source_payload'][:68]
    assert len(p['images']['DW_CORE'])<0xd3ff-0xc000
    return p


class Memory(Fast.Memory):
    def __getitem__(self,at):
        if isinstance(at,int) and at in EXTRA_ZP.values():return list.__getitem__(self,at)
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if at in EXTRA_ZP.values():self.writes.add(at);return list.__setitem__(self,at,value&255)
        return super().__setitem__(at,value)


def pairs(p,calls):
    data=p['source_payload'];rows=[];count=0;stores=0
    for song in sorted(set(p['role_plan'].values())):
        old=D.Memory(data);prior=Fast.Memory(data,Fast.program());new=Memory(data,p)
        prior[3],prior[4]=new[3],new[4]=0xa7,0x59
        costs=[];minimum=255
        for tick in range(calls+1):
            for m in (prior,new):list.__setitem__(m,p['fields']['GuestMixMask'],(0,8,15,255)[tick&3])
            a,_=Fast.call(old,p,0x8003 if not tick else 0x8000,song-1 if not tick else 0)
            b,_=Fast.call(prior,Fast.program(),Fast.program()['APIs']['Init'if not tick else'Play'],song-1 if not tick else 0)
            c,low=Fast.call(new,p,p['APIs']['Init'if not tick else'Play'],song-1 if not tick else 0)
            assert (a.a,a.x,a.y,a.p&0xcf,a.sp)==(c.a,c.x,c.y,c.p&0xcf,c.sp),('Proven-read AXYP',song,tick)
            assert D.projection(old)==D.projection(prior)==D.projection(new),('Proven-read all160 state',song,tick)
            assert old.events==prior.events==new.events and old.mapper==prior.mapper==new.mapper,('Proven-read ordered intents',song,tick)
            assert (new[3],new[4])==(0xa7,0x59)
            assert new.low_bank==126 and new.bank==50
            for virtual,native in ALL_ZP.items():assert new[native]==new[D.private(virtual)]
            minimum=min(minimum,low);stores+=len(old.events);count+=1
            if tick:costs.append((a.processorCycles,b.processorCycles,c.processorCycles))
        row=dict(song=song,play_calls=calls,source_mean=sum(a for a,b,c in costs)/calls,
            prior_mean=sum(b for a,b,c in costs)/calls,proven_mean=sum(c for a,b,c in costs)/calls,
            saved_mean=sum(b-c for a,b,c in costs)/calls,source_peak=max(a for a,b,c in costs),
            prior_peak=max(b for a,b,c in costs),proven_peak=max(c for a,b,c in costs),
            worst_individual_regression=max(c-b for a,b,c in costs),minimum_SP=minimum)
        rows.append(row);print('DW_PROVEN_TRACK '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,paired_calls=count,ordered_APU_intents=stores,tracks=rows,
        original160_state_AXYP_SP_ordered_APU_mapper_exact=True,
        state_published_at_API_return=True,borrowed03_04_restored=True,fixed126_restored=True)


def all_producers(p):
    """Execute the complete sole instrument producer for every input byte/P."""
    data=p['source_payload'];old=D.Memory(data);new=Memory(data,p);new.low_bank=49;count=0
    for y in range(256):
        for bits in range(64):
            flags=0x20|sum(((bits>>bit)&1)<<place for bit,place in enumerate((0,1,2,3,6,7)))
            endpoints=[]
            for side,m in enumerate((old,new)):
                c=D.NesMPU(memory=m,pc=p['symbols']['DwP8684'] if side else 0x8684)
                c.a,c.x,c.y,c.p,c.sp=0xa7,0x59,y,flags,253
                list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e)
                for _ in range(40):
                    if (c.pc,c.sp)==(0x7f00,255):break
                    m.current_pc=c.pc;c.step()
                else:raise AssertionError('Instrument producer bound')
                pointer=(new[Fast.POINTER_ZP[0xc5]]|new[Fast.POINTER_ZP[0xc6]]<<8)if side else old[0xc5]|old[0xc6]<<8
                assert pointer==0x8ac3+8*((y-1)&255)
                endpoints.append((c.a,c.x,c.y,c.p&0xcf,c.sp))
            assert endpoints[0]==endpoints[1]
            count+=1
    return dict(passed=True,cases=count,all256_Y_times_all64_physical_P=True,
        exact_source_formula='8AC3+8*((Y-1)&FF)',pointer_range=[0x8ac3,0x92bb],
        exact_AXYP_SP=True,producer_is_the_only_C5_C6_write_pair=True)


def profile(calls):
    _, _, data, spec = D.original()
    code, _ = D.cfg(data)
    rows = []
    for song in sorted(set(spec['tracks'].values())):
        m = D.Memory(data)
        counts = Counter()
        costs = []
        for tick in range(calls+1):
            c = D.NesMPU(memory=m, pc=0x8003 if not tick else 0x8000)
            c.a, c.x, c.y, c.p, c.sp = song-1 if not tick else 0, 0, 0, 0x20, 253
            list.__setitem__(m,0x1fe,255)
            list.__setitem__(m,0x1ff,0x7e)
            for _ in range(100000):
                if (c.pc,c.sp)==(0x7f00,255): break
                m.current_pc=c.pc
                q=code[c.pc]
                if tick and q['mode']=='zpg':counts[q['value']]+=1
                c.step()
            else:raise AssertionError('Original targeted profile bound')
            if tick:costs.append(c.processorCycles)
        row=dict(song=song,calls=calls,source_mean=sum(costs)/calls,
            ZP_accesses_per_call={f'{a:02X}':n/calls for a,n in counts.most_common()})
        rows.append(row)
        print('DW_TARGET_PROFILE '+json.dumps(row,separators=(',',':')),flush=True)
    return rows


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--calls',type=int,default=512)
    ap.add_argument('--profile-only',action='store_true')
    args=ap.parse_args()
    assert 1<=args.calls<=1024
    OUT.parent.mkdir(parents=True,exist_ok=True)
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,
        bindings={str(Path(__file__).resolve()):H(Path(__file__).read_bytes()),
            str(Path(Fast.__file__).resolve()):H(Path(Fast.__file__).read_bytes())})
    try:
        if args.profile_only:q['targeted_profile']=profile(args.calls)
        else:
            p=program()
            q.update(APIs=p['APIs'],pointer_ZP=p['pointer_ZP'],state_ZP=p['state_ZP'],
                direct_read_heads=p['direct_read_heads'],producer_closure=p['producer_closure'],
                assembled={name:dict(bytes=len(blob),SHA256=H(blob))for name,blob in p['images'].items()},
                generic_reader_scope='Retained fullY/header fallback; all6144 seam/allP fixtures rerun unchanged.')
            for path in (Fast.Base.__file__,Fast.Base.Layout.__file__,D.__file__,Joint.__file__,p['source_path'],D.PLAN):
                q['bindings'][str(Path(path).resolve())]=H(Path(path).read_bytes())
            q['readers']=Fast.reader_flags(p)
            q['status']=Fast.Base.status_flags(p)
            q['all_producers']=all_producers(p)
            q['paired']=pairs(p,args.calls)
        q['profile_only']=args.profile_only
        for path,digest in q['bindings'].items():assert H(Path(path).read_bytes())==digest
        q['passed']=True
        q['writer_stopped']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        raise
    finally:
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
