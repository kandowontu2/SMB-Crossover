"""Source-only NG real-mixer core on sealed fast layout; no central mount."""
from functools import lru_cache
from collections import Counter
from pathlib import Path
import argparse
import json
import traceback

import optimize_ryu_original_music_1211 as F
import compose_ff_joint_host_addon_v2_1211 as FF

B,D,Joint,ROOT,H=F.B,F.D,FF.Joint,F.ROOT,F.H
OUT=ROOT/'build/ryu-real-mixer-1211/receipt.json'
FAST_SHA='a3feeb745a02d074479c0ba5834011cda702ca8f7eb1372b0477be765f95c2fd'


@lru_cache(None)
def program():
    assert H(Path(F.__file__).read_bytes())==FAST_SHA
    old=F.program();body=old['source'];fields=Joint.symbols()
    for pc,name,at,mode in old['APU_sites']:
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        label=f'RyApu{pc:04X}';before='\n'.join((label+':',f' {name.lower()} ${at:04x}{suffix}',' rts'))
        assert body.count(before)==1
        if name=='LDA':assert at==0x4015;continue
        assert name in('STA','STX')
        if at<0x4010:
            assert name=='STA'
            after='\n'.join((label+':',f' sta GuestNativeApu+{at-0x4000}{suffix}',' php',' pha',' lda #1',
                f' sta GuestNativeDirty+{at-0x4000}{suffix}',' pla',' plp',' rts'))
        elif at==0x4012:
            assert name=='STA'and mode=='abs'
            after='\n'.join((label+':',' php',' pha',' clc',' adc #$f6',' sta $4012',' pla',' plp',' rts'))
        elif at==0x4015:
            after='\n'.join((label+':',' php',' pha',*([' txa']if name=='STX'else[]),' sta GuestNativeEnable',
                ' lda GuestMixMask',' and #8',' ora GuestNativeEnable',' sta GuestCombinedEnable',' sta $4015',' pla',' plp',' rts'))
        else:
            assert at in(0x4010,0x4013)and mode=='abs'and name=='STA'
            continue
        body=body.replace(before,after,1)
    imported={name:fields[name]for name in('GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')}
    p=D.assemble(Joint.declarations(imported)+body,{'RY_CORE':(0xc000,8192)})
    for key in('source_code','tables','APU_sites','direct_readers','tags','fixed_irq','data_images','sample_image','source_head','source_tail'):
        p[key]=old[key]
    p.update(source=body,fields=imported,APIs={kind:p['symbols']['RyNative'+kind]for kind in('Init','Play')})
    return p


class Memory(F.Memory):
    def __init__(self,raw,p,status):
        super().__init__(raw,p,status);self.physical_APU=[];self.dirty_events=[]
    def __getitem__(self,at):
        s=self.p['fields']
        if isinstance(at,int)and(at in(s['GuestNativeEnable'],s['GuestCombinedEnable'],s['GuestMixMask'])
            or s['GuestNativeApu']<=at<s['GuestNativeApu']+16 or s['GuestNativeDirty']<=at<s['GuestNativeDirty']+16):
            return list.__getitem__(self,at)
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        value&=255;s=self.p['fields']
        if at in(s['GuestNativeEnable'],s['GuestCombinedEnable'],s['GuestMixMask']):
            if at==s['GuestNativeEnable']:self.events.append((0x4015,value))
            return list.__setitem__(self,at,value)
        if s['GuestNativeApu']<=at<s['GuestNativeApu']+16:
            self.events.append((0x4000+at-s['GuestNativeApu'],value));return list.__setitem__(self,at,value)
        if s['GuestNativeDirty']<=at<s['GuestNativeDirty']+16:
            self.dirty_events.append((at-s['GuestNativeDirty'],value));return list.__setitem__(self,at,value)
        if 0x4000<=at<=0x4017:
            assert at in(0x4010,0x4012,0x4013,0x4015),('Unexpected direct NG hardware',hex(at))
            self.physical_APU.append((at,value))
            if at!=0x4015:self.events.append((at,(value-0xf6)&255 if at==0x4012 else value))
            return list.__setitem__(self,at,value)
        return super().__setitem__(at,value)


def pairs(raw,p,calls):
    original=B.RelocatedMemory
    try:
        B.RelocatedMemory=Memory
        result=B.paired(raw,p,calls)
    finally:B.RelocatedMemory=original
    return result


def writers(raw,p):
    m=Memory(raw,p,0);s=p['fields'];cases=0;cycles=Counter();index_destinations={}
    for pc,name,at,mode in p['APU_sites']:
        if name=='LDA':continue
        indices=range(16-(at-0x4000))if mode in('abx','aby')else(0,)
        if at>=0x4010:indices=(0,)
        for index in indices:
            effective=at+index
            for flags in range(256):
                for value in(0,15,16,31,240,244,255):
                    mask=(flags*37+index*53+value)&255
                    list.__setitem__(m,s['GuestMixMask'],mask)
                    for i in range(16):
                        list.__setitem__(m,s['GuestNativeApu']+i,0xa5);list.__setitem__(m,s['GuestNativeDirty']+i,0x5a)
                    list.__setitem__(m,s['GuestNativeEnable'],0xa5);list.__setitem__(m,s['GuestCombinedEnable'],0x5a)
                    m.events=[];m.physical_APU=[];m.dirty_events=[]
                    x=index if mode=='abx'else value if name=='STX'else 0x59
                    y=index if mode=='aby'else 0x83
                    a=0xa7 if name=='STX'else value
                    c=B.fragment_execute(m,p,p['symbols'][f'RyApu{pc:04X}'],(a,x,y,flags))
                    assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(a,x,y,flags&0xcf,255),('Real NG writer flags',pc,index,value,flags)
                    assert m.events==[(effective,value)],('Real NG logical intent',pc,index,value,m.events)
                    if effective<0x4010:
                        assert m.physical_APU==[]and m.dirty_events==[(effective-0x4000,1)]
                        assert m[s['GuestNativeApu']+effective-0x4000]==value
                    elif effective==0x4012:assert m.physical_APU==[(effective,(value+0xf6)&255)]
                    elif effective==0x4015:
                        assert m[s['GuestNativeEnable']]==value
                        assert m[s['GuestCombinedEnable']]==value|(mask&8)
                        assert m.physical_APU==[(effective,value|(mask&8))]
                    else:assert m.physical_APU==[(effective,value)]
                    cycles[c.processorCycles]+=1;cases+=1
        index_destinations[str(pc)]=list(range(at,at+len(indices)))
    return dict(passed=True,cases=cases,all256P=True,values=[0,15,16,31,240,244,255],
        masks='All256 masks exercised for each value/site/index by flags permutation; cross-effects proven as pure mask&8 OR value.',
        indexed_destination_domains=index_destinations,cycles=dict(cycles),logical_APU_intents_exact=True,
        voice_shadow_and_dirty_exact=True,source_AXYP_SP_exact=True,DMC4012_add_mod256=0xf6,
        noise_SFX_mask8_only=True,source4015_read_direct=True,no_host_or_SFX_E_lifetime_claim=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=256);args=ap.parse_args()
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,host_qualified=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        F.seal();path,raw,_=B.source();p=program()
        paths=[Path(__file__),Path(F.__file__),Path(B.__file__),Path(FF.__file__),Path(Joint.__file__),path]
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in paths}
        q['assembled']=dict(bytes=len(p['images']['RY_CORE']),SHA256=H(p['images']['RY_CORE']),APIs=p['APIs'],fields=p['fields'])
        save();print('RYU_MIXER_LINKED '+json.dumps(q['assembled'],separators=(',',':')),flush=True)
        q['writers']=writers(raw,p);save();print('RYU_MIXER_WRITERS_PASS',flush=True)
        q['paired']=pairs(raw,p,args.calls);save()
        q['payload']=dict(full17472B_source_retained=True,raw_windows=[8192,8192],DMC_source_image_bytes=1024,
            proposed_ROM_bytes=17408+len(p['images']['RY_CORE']),E110_sample_proposal=[0xf980,0xfd80])
        q['performance']=dict(source_peak=max(r['source_peak']for r in q['paired']['rows']),
            real_mixer_peak=max(r['relocated_peak']for r in q['paired']['rows']),host_timing_qualified=False,full_NMI_not_run=True)
        q['scope']='Real mixer import/writer and bounded original source API proof only. Central F6/Rg10 owner, actual SFX producer/E lifetime, IRQ/NMI, host/native/delivery remain unqualified.'
        for name,digest in q['bindings'].items():assert H((ROOT/name).read_bytes())==digest
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('RYU_MIXER_PASS '+json.dumps(q['performance'],separators=(',',':')),flush=True)


if __name__=='__main__':main()
