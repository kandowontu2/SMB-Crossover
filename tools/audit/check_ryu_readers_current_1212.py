"""Original-NSF and frozen-component reader/cycle proof; one aggregate."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import sys
import json
import traceback

import optimize_ryu_readers_1212 as C
import check_ryu_music_cycles_1212 as Prior

ROOT,H,B,Old=C.ROOT,C.H,Prior.Unit.B,C.Old
OUT=ROOT/'build/ryu-reader-current-1212/receipt.json'


class Memory(Prior.Memory):
    def __init__(self,raw,p,status):
        super().__init__(raw,p,status)
        self.protected_reads=0
        if 'RY_DISPLACED_271'in p.get('extra_images',{}):
            blob=p['extra_images']['RY_DISPLACED_271'];list.__setitem__(self,slice(0xc9d9,0xc9d9+len(blob)),blob)
        if 'RY_DISPLACED_HIGH_68'in p.get('extra_images',{}):
            list.__setitem__(self,slice(0xcae8,0xcb2c),p['extra_images']['RY_DISPLACED_HIGH_68'])
    def __getitem__(self,at):
        if isinstance(at,int)and 0xc9d9<=at<0xcb2c:return list.__getitem__(self,at)
        if isinstance(at,int)and self.p.get('reader_optimization',{}).get('swapped_windows'):
            if 0x8000<=at<0xa000 and self.low_bank!=126:
                return self.p['fixed_irq'][at-0x8000]if at<0x8044 else self.p['data_images'][1][at-0x8000]
            if 0xa000<=at<0xc000:
                if at<0xa153:self.protected_reads+=1;return(at*29)&255
                return self.p['data_images'][0][at-0xa000]
        return super().__getitem__(at)


def fragment(m,p,entry,registers,stop=None):
    return B.fragment_execute(m,p,entry,registers,stop or(0x7f00,255))


def fragments(raw,a,z):
    old=Memory(raw,a,0);new=Memory(raw,z,0);cache=0;f6=0;generic=0;cost=Counter()
    for m,p in((old,a),(new,z)):
        m.low_bank=p['tags'][0]&127;m.bank=p['tags'][1]
    def seed(m):
        for at in B.STATE:list.__setitem__(m,B.private(at),(at*73+11)&255)
        for i in C.Old.BORROWED:list.__setitem__(m,0xde+i,list.__getitem__(m,0x7400+i))
        m[3],m[4]=0xa7,0x59
    for pc in z['reader_optimization']['constant_06_cache_source_sites']:
        nxt=pc+a['source_code'][pc]['bytes']
        producer=max(k for k in a['source_code']if k<pc)
        for flags in range(256):
            pair=[]
            for m,p in((old,a),(new,z)):
                seed(m);pair.append(fragment(m,p,p['symbols']['RyP%04X'%producer],(0xa7,0x59,0x83,flags),(p['symbols']['RyP%04X'%nxt],253)))
            x,y=pair
            assert(x.a,x.x,x.y,x.p&0xcf,x.sp)==(y.a,y.x,y.y,y.p&0xcf,y.sp)
            assert B.projection(old)==B.projection(new)and(old[3],old[4])==(new[3],new[4])
            assert y.processorCycles<x.processorCycles;cache+=1
    pointers=(0,0x85df,0x862b,0x87ef)
    for pc in z['reader_optimization']['inlined_F6_source_sites']:
        nxt=pc+a['source_code'][pc]['bytes']
        for ptr in pointers:
            for index in(0,1,15,239,240,255):
                for flags in range(256):
                    pair=[]
                    for m,p in((old,a),(new,z)):
                        seed(m);m[0xe4],m[0xe5]=ptr&255,ptr>>8
                        if p.get('reader_optimization',{}).get('swapped_windows'):
                            m[0xe8],m[0xe9]=ptr&255,(ptr>>8)^0x20
                        pair.append(fragment(m,p,p['symbols']['RyP%04X'%pc],(0xa7,0x59,index,flags),(p['symbols']['RyP%04X'%nxt],253)))
                    x,y=pair
                    assert(x.a,x.x,x.y,x.p&0xcf,x.sp)==(y.a,y.x,y.y,y.p&0xcf,y.sp),('F6flags',pc,ptr,index,flags)
                    assert B.projection(old)==B.projection(new)and(old[3],old[4])==(new[3],new[4])
                    cost[y.processorCycles-x.processorCycles]+=1;f6+=1
    positions=((0,0),(0xef,0),(0xf0,0),(0xfd,0),(0xfe,0),(0x600,0),(0x6fe,1),
        (0x8000,0),(0x8000,67),(0x8043,1),(0x80ff,1),(0x8152,0),(0x8152,1),(0x9fff,1),(0xbfff,1),(0xc03f,0))
    for ptr in(0xf0,0xf4,0xf6):
        for virtual,index in positions:
            for flags in range(256):
                pair=[]
                for m,p in((old,a),(new,z)):
                    seed(m);native=0xde+ptr-0xf0;m[native],m[native+1]=virtual&255,virtual>>8
                    pair.append(fragment(m,p,p['symbols']['RyRead%02X'%ptr],(0xa7,0x59,index,flags)))
                x,y=pair
                assert(x.a,x.x,x.y,x.p&0xcf,x.sp)==(y.a,y.x,y.y,y.p&0xcf,y.sp),('Generic',ptr,virtual,index,flags)
                assert B.projection(old)==B.projection(new)and(old[3],old[4])==(new[3],new[4]);generic+=1
    return dict(passed=True,all256_P_cache_cases=cache,all256_P_inline_F6_cases=f6,
        all256_P_generic_boundary_cases=generic,inline_F6_cycle_deltas=dict(cost),
        full270_state_AXYP_SP_03_04_exact=True,no_reader_mapper_writes=True)


def paired(raw,a,z,calls=256):
    plan=B.source()[2];tracks=sorted({r['track']for r in plan['types'].values()if r['track']is not None})
    total=0;events=0;rows=[]
    for status in(0,16):
        for track in tracks:
            source=B.SourceMemory(raw,status);before=Memory(raw,a,status);after=Memory(raw,z,status)
            costs=[];profile=Counter()
            for tick in range(calls+1):
                seed=bytes((i*37+tick*3)&255 for i in range(14))
                for m in(before,after):
                    for i,value in enumerate(seed):m[0xde+i]=value
                    m[3],m[4]=0xa7,0x59
                src,_,_,_=B.invoke(source,z,0xbfe0 if not tick else 0x8000,track-1 if not tick else 0)
                pair=[]
                for m,p in((before,a),(after,z)):
                    c,_,_,_=B.invoke(m,p,p['APIs']['Init'if not tick else'Play'],track-1 if not tick else 0)
                    pair.append(c)
                x,y=pair
                assert(src.a,src.x,src.y,src.p&0xcf,src.sp)==(x.a,x.x,x.y,x.p&0xcf,x.sp)==(y.a,y.x,y.y,y.p&0xcf,y.sp)
                assert B.projection(source)==B.projection(before)==B.projection(after),('State',status,track,tick)
                assert source.events==before.events==after.events and source.io_reads==before.io_reads==after.io_reads
                assert before.physical_APU==after.physical_APU and before.dirty_events==after.dirty_events
                for m in(before,after):
                    assert(m[3],m[4])==(0xa7,0x59)
                    assert all(m[0xde+i]==seed[i]for i in C.Old.DIRECT if 0xde+i not in p.get('borrowed_native_ZP',()))
                    assert all(m[0xde+i]==m[0x7400+i]for i in C.Old.BORROWED)
                assert after.protected_reads==0,'Protected physical53 prefix read'
                costs.append((x.processorCycles,y.processorCycles));events+=len(source.events);total+=1
            rows.append(dict(status=status,track=track,calls=calls+1,baseline_peak=max(x for x,y in costs),
                optimized_peak=max(y for x,y in costs),minimum_saved=min(x-y for x,y in costs),
                mean_saved=sum(x-y for x,y in costs)/len(costs),maximum_saved=max(x-y for x,y in costs)))
            print(json.dumps(dict(track=track,status=status,saved=rows[-1]['mean_saved'])),flush=True)
    return dict(passed=True,API_pairs=total,original_ordered_APU_intents=events,rows=rows,
        original270_RAM_AXYP_SP_status_reads_03_04_and_caller14_ZP_exact=True,
        voice_shadow_dirty_and_physical_DMC_writes_exact=True,
        sampled_cycle_regressions=sum(r['minimum_saved']<0 for r in rows),
        no_skipped_ticks=True)


def outer_loan(raw,p):
    count=0;minimum=255;costs=Counter();s=p['host_fields']
    for status in(0,16):
        active=B.SourceMemory(raw,status);B.invoke(active,p,0xbfe0,8)
        for _ in range(8):B.invoke(active,p,0x8000)
        template=B.projection(active);apu=list(active.apu)
        for mode in(6,7):
            for flags in range(256):
                source=B.SourceMemory(raw,status);m=Memory(raw,p,status)
                for at,value in zip(B.STATE,bytes(270)if mode==6 else template):
                    list.__setitem__(source,at,value);list.__setitem__(m,B.private(at),value)
                source.apu=list(apu)if mode==7 else[0]*24
                seed=bytes((flags*37+i*29+11)&255 for i in range(14))
                for i,value in enumerate(seed):m[0xde+i]=value;m[s['JZpImage']+i]=value^255
                prior_c=(0xf0,0xbe,0xe5,0x8d)[flags&3]
                m[s['CurrentBankC']]=prior_c;m[s['JMode']]=mode;m[s['JParam']]=8 if mode==6 else 0
                m[p['fields']['GuestMixMask']]=(flags*37)&255;m[3],m[4]=0xa7,0x59
                c,api,low,entry=Prior.Unit.run_loan(m,p,flags)
                assert entry[:3]==(8 if mode==6 else 0,0,0)and entry[3]&0xcf==flags&4
                ref,_,_,_=B.invoke(source,p,0xbfe0 if mode==6 else 0x8000,entry[0],entry[3])
                assert api==(ref.a,ref.x,ref.y,ref.p&0xcf,242),('Public source return',api,ref.p)
                assert B.projection(source)==B.projection(m)and source.events==m.events and source.io_reads==m.io_reads
                assert bytes(m[0xde+i]for i in range(14))==seed and(m[3],m[4])==(0xa7,0x59)
                assert bytes(m[s['JZpImage']+i]for i in range(14))==B.projection(source)[:14]
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(prior_c,14,ref.y,(ref.p&0x4c)|1,255)
                assert m.low_maps==[0xb6,0xfe]and m.a_maps==[0xb5]and m[s['CurrentBankC']]==0xb7
                assert not m.protected_reads
                minimum=min(minimum,low);costs[c.processorCycles]+=1;count+=1
    return dict(passed=True,all256_P_Init_Play_cases=count,physical_statuses=[0,16],minimum_SP=minimum,
        ten_loan_plus_all14_caller_ZP_03_04_source270_APU_and_status_reads_exact=True,
        canonical_JZpImage14_and_public_AXYP_SP_C_return_exact=True,protected53_prefix_reads=0,
        hardware_lower=[0xb6,0xfe],hardware_A=[0xb5],modeled_loan_cycle_histogram=dict(costs))


def physical_fragments(raw,a,z):
    """All physical flags at the genuine cached-reader/write boundaries."""
    old=Memory(raw,a,0);new=Memory(raw,z,0);reads=0;writes=0;costs=Counter();outside=0
    for m,p in((old,a),(new,z)):m.low_bank=p['tags'][0]&127;m.bank=p['tags'][1]
    def seed(m):
        for at in B.STATE:list.__setitem__(m,B.private(at),(at*73+11)&255)
        for i in C.Old.BORROWED:m[0xde+i]=m[0x7400+i]
        m[3],m[4]=0xa7,0x59
    for pc in z['reader_optimization']['F4_guarded_source_sites']:
        nxt=pc+a['source_code'][pc]['bytes']
        for ptr in(0x81e0,0x85df,0x9eff,0x9fff,0xa000,0xa043,0xa044,0xa0ff,0xbef0,0xbfff):
            for y in(0,1,63,64,127,255):
                if ptr+y>0xc03f:continue
                for flags in range(256):
                    pair=[]
                    for m,p in((old,a),(new,z)):
                        seed(m);m[0xe2],m[0xe3]=ptr&255,ptr>>8
                        if m is new:m[0xe6],m[0xe7]=ptr&255,(ptr>>8)^0x20
                        pair.append(fragment(m,p,p['symbols']['RyP%04X'%pc],(0xa7,0x59,y,flags),(p['symbols']['RyP%04X'%nxt],253)))
                    x,t=pair
                    value=B.source_byte(raw,ptr+y)
                    expected=(value,0x59,y,(flags&0x4d)|(value&128)|(2 if value==0 else 0),253)
                    assert(t.a,t.x,t.y,t.p&0xcf,t.sp)==expected,('Physical F4 original NSF',hex(pc),hex(ptr),y,flags)
                    if ptr+y<0xc000:
                        assert(x.a,x.x,x.y,x.p&0xcf,x.sp)==expected
                    else:outside+=1
                    assert B.projection(old)==B.projection(new)and(old[3],old[4])==(new[3],new[4])
                    assert not new.protected_reads
                    costs[t.processorCycles-x.processorCycles]+=1;reads+=1
    for pc in z['reader_optimization']['physical_cache_source_writes']:
        r=a['source_code'][pc];nxt=pc+r['bytes'];v=r['value']
        for value in(0,6,31,127,128,159,160,191,255):
            for flags in range(256):
                pair=[]
                for m,p in((old,a),(new,z)):
                    seed(m);m[0xe6],m[0xe7],m[0xe8],m[0xe9]=m[0xe2],m[0xe3]^32,m[0xe4],m[0xe5]^32
                    pair.append(fragment(m,p,p['symbols']['RyP%04X'%pc],(value,value,value,flags),(p['symbols']['RyP%04X'%nxt],253)))
                x,t=pair
                assert(x.a,x.x,x.y,x.p&0xcf,x.sp)==(t.a,t.x,t.y,t.p&0xcf,t.sp),('Cache write flags',pc,flags)
                assert B.projection(old)==B.projection(new)
                assert all(old[0xde+i]==new[0xde+i]for i in C.Old.BORROWED)
                if v in(0xf4,0xf6):assert new[0xe6 if v==0xf4 else 0xe8]==new[0xde+v-0xf0]
                else:assert new[0xe7 if v==0xf5 else 0xe9]==new[0xde+v-0xf0]^32
                writes+=1
    # Both instrument reads are on the same straight-line path, dominated
    # by the 807C/8081 pointer load. No source branch/table enters midway.
    forbidden=set(range(0x807e,0x8099))
    edges=[]
    for pc,r in a['source_code'].items():
        if r['name']in B.BRANCH or r['name']in('JMP','JSR')and r['mode']=='abs':
            if r['value']in forbidden:edges.append((pc,r['value']))
    assert not edges,edges
    assert not {v for row in a['tables'].values()for v in row['targets']}&forbidden
    return dict(passed=True,all256P_physical_F4_reads=reads,all256P_physical_cache_writes=writes,
        F4_cycle_delta_histogram=dict(costs),F6_reload_pair_dominates_both_reads=True,
        original_NSF_byte_and_all_physical_LDA_flags_checked=True,
        old_direct_F4_domain_excluded_virtual_C_tail_cases=outside,
        full270_virtual_state_AXYP_SP_03_04_exact=True,protected53_prefix_reads=0,
        all_Y_boundary_classes=[0,1,63,64,127,255],IRQ_prefix_and_8K_carry_guarded=True)


def main():
    if '--tail-only'in sys.argv:
        q=json.loads(OUT.read_bytes());assert q['passed']
        prior_receipt=H(OUT.read_bytes());old_checker=q['bindings'][Path(__file__).relative_to(ROOT).as_posix()]
        assert all(Path(name).name==Path(__file__).name or H((ROOT/name).read_bytes())==value for name,value in q['bindings'].items())
        p=C.component();assert {k:[len(v),H(v)]for k,v in p['images'].items()}==q['images']
        _,raw,_=B.source();src=B.SourceMemory(raw,0);new=Memory(raw,p,0)
        src.test_stub=(0x7e00,0x7e03);list.__setitem__(src,slice(0x7e00,0x7e03),bytes.fromhex('b1f460'))
        new.low_bank=0x36;new.bank=0xb5;new[3],new[4]=0xa7,0x59;cases=0
        for pc in p['reader_optimization']['F4_guarded_source_sites']:
            nxt=pc+p['source_code'][pc]['bytes']
            for y in(1,63,64):
                for flags in range(256):
                    src[0xf4],src[0xf5]=255,191
                    new[0xe2],new[0xe3],new[0xe6],new[0xe7]=255,191,255,159
                    new[0x7404],new[0x7405]=255,191
                    a=fragment(src,p,0x7e00,(0xa7,0x59,y,flags))
                    z=fragment(new,p,p['symbols']['RyP%04X'%pc],(0xa7,0x59,y,flags),(p['symbols']['RyP%04X'%nxt],253))
                    assert(a.a,a.x,a.y,a.p&0xcf)==(z.a,z.x,z.y,z.p&0xcf)and(a.sp,z.sp)==(255,253)
                    assert B.projection(src)==B.projection(new)and(new[3],new[4])==(0xa7,0x59)
                    assert a.a==B.source_byte(raw,0xbfff+y)and not new.protected_reads
                    cases+=1
        q['actual_original_tail_LDA']=dict(passed=True,cases=cases,all256P=True,source_pointer=0xbfff,
            Y=[1,63,64],actual_original_opcode='B1 F4; RTS',source_NSF_mapper_literal=True,
            all15_F4_source_sites=True,original270_state_AXYP_03_04_exact=True,
            old_direct_fast_F4_tail_outside_its_admitted_stream_domain=True)
        q['checker_label_extension']=dict(prior_receipt=prior_receipt,previous_checker=old_checker,
            unchanged_component_images=True,all_previous_stages_retained=True)
        q['bindings'][Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('RYU_READER_ORIGINAL_TAIL '+H(OUT.read_bytes()),flush=True);return
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=0,Downloads_writes=0)
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_failures']=old.get('prior_failures',[])
        if old.get('failure'):q['prior_failures'].append(old['failure'])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        a=Old.component();z=C.component();path,raw,_=B.source()
        q.update(APIs=z['APIs'],baseline_APIs=a['APIs'],optimization=z['reader_optimization'],
            images={k:[len(v),H(v)]for k,v in z['images'].items()},
            original_scores_and_samples_literal=z['data_images']==a['data_images']and z['sample_image']==a['sample_image'])
        save();print(json.dumps(dict(APIs=q['APIs'],sizes={k:len(v)for k,v in z['images'].items()})),flush=True)
        q['fragments']=fragments(raw,a,z);save()
        q['paired']=paired(raw,a,z);save()
        if z['reader_optimization'].get('swapped_windows'):
            q['outer_loan']=outer_loan(raw,z);save()
            q['physical_fragments']=physical_fragments(raw,a,z)
        else:
            with patch.object(Prior,'Memory',Memory):q['outer_loan']=Prior.loans(raw,z)
        q['bindings']={Path(p).relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in(__file__,C.__file__,Old.__file__,Prior.Unit.__file__,B.__file__,path)}
        q.update(passed=True,scope='Original source API prefixes for all registered non-null roles at both physical4015 classes; all256P reader/cache fragments. No score changes, arbitrary malformed-state admission, new A102 host, normal-NMI/IRQ or native cadence qualification.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('RYU_READER_CURRENT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
