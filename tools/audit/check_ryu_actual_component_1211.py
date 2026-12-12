"""Actual B5/B6/C55 NG component and fourteen-cell loan, no central mount."""
from collections import Counter
from pathlib import Path
import json
import traceback

import component_ryu_joint_host_1211 as C

R,B,F,ROOT,H=C.Base,C.Base.B,C.Base.F,C.ROOT,C.H
OUT=ROOT/'build/ryu-actual-component-1211/receipt.json'
PIN='a0ba35c2365054376b1d84f3354dc95d998e69db16881574183be3a666c2669e'


class Memory(R.Memory):
    def __init__(self,raw,p,status):
        super().__init__(raw,p,status)
        for name,pc in(('RY_LOAN',0xcc13),('RY_DISPATCH',0xcee2)):
            blob=p['images'][name];list.__setitem__(self,slice(pc,pc+len(blob)),blob)
    def host(self,at):
        s=self.p['host_fields']
        return at in(s['JMode'],s['JParam'],s['CurrentBankC'])or s['JZpImage']<=at<s['JZpImage']+14
    def __getitem__(self,at):
        if isinstance(at,int)and(self.host(at)or 0xcc13<=at<0xcc3f or 0xcee2<=at<0xcf14):return list.__getitem__(self,at)
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if self.host(at):return list.__setitem__(self,at,value&255)
        return super().__setitem__(at,value)


def run_loan(m,p,flags):
    c=B.NesMPU(memory=m,pc=p['APIs']['LoanBridge']);c.a,c.x,c.y,c.p,c.sp=0xa7,0x59,0x83,flags,253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];api=None;entry=None;minimum=253
    for _ in range(100000):
        if(c.pc,c.sp)==(0x7f00,255):break
        if c.pc in(p['APIs']['Init'],p['APIs']['Play']):
            assert entry is None;entry=(c.a,c.x,c.y,c.p)
        if c.pc==p['APIs']['CoreReturn']:
            assert api is None;api=(c.a,c.x,c.y,c.p&0xcf,c.sp)
        m.pc=c.pc;c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError('Actual NG loan finite bound')
    assert api is not None and entry is not None
    return c,api,minimum,entry


def loans(raw,p):
    count=0;minimum=255;costs=Counter();s=p['host_fields']
    for status in(0,16):
        active=B.SourceMemory(raw,status);B.invoke(active,p,0xbfe0,8)
        for _ in range(8):B.invoke(active,p,0x8000)
        template=B.projection(active);apu=list(active.apu)
        for mode in(6,7):
            seed=bytes(270)if mode==6 else template
            for flags in range(256):
                old=B.SourceMemory(raw,status);new=Memory(raw,p,status)
                for at,value in zip(B.STATE,seed):
                    list.__setitem__(old,at,value);list.__setitem__(new,B.private(at),value)
                old.apu=list(apu)if mode==7 else[0]*24
                host_zp=bytes((flags*37+i*29+11)&255 for i in range(14))
                for i,value in enumerate(host_zp):
                    new[0xde+i]=value;new[s['JZpImage']+i]=value^255
                prior_c=(0xf0,0xbe,0xe5,0x8d)[flags&3]
                new[s['CurrentBankC']]=prior_c;new[s['JMode']]=mode;new[s['JParam']]=8 if mode==6 else 0
                new[p['fields']['GuestMixMask']]=(flags*37)&255
                new[3],new[4]=0xa7,0x59
                c,api,low,entry=run_loan(new,p,flags)
                assert entry[:3]==(8 if mode==6 else 0,0,0)and entry[3]&0xcf==flags&4,('Exact normalizedphysicalAPIentry',flags,entry)
                a,_,_,_=B.invoke(old,p,0xbfe0 if mode==6 else 0x8000,entry[0],entry[3])
                assert api==(a.a,a.x,a.y,a.p&0xcf,238),('Actual-tag API AXYP',status,mode,flags,api,(a.a,a.x,a.y,a.p&0xcf))
                assert B.projection(old)==B.projection(new)and old.events==new.events
                assert old.io_reads==new.io_reads
                assert bytes(new[0xde+i]for i in range(14))==host_zp
                assert bytes(new[s['JZpImage']+i]for i in range(14))==B.projection(old)[:14]
                assert(new[3],new[4])==(0xa7,0x59)
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(prior_c,14,a.y,(a.p&0x4c)|1,255)
                assert new[s['CurrentBankC']]==0xb7
                assert new.low_maps==[0xb5,0xfe]and new.a_maps==[0xb6]
                costs[c.processorCycles]+=1;minimum=min(minimum,low);count+=1
    return dict(passed=True,cases=count,all256P=True,Init_and_initialized_Play=True,actual4015_classes=[0,16],
        exact270_source_state_ordered_logical_APU_status_reads=True,source_API_AXYP_SP_at_CC2C_exact=True,
        exact_JDispatch_source_entry_AXYP='A=JParam X=Y=0 physicalP=callerP&4; actualB/Uobserved, allCZIDVNcompared againstthisactualentry',
        borrowed14_plus03_04_restored=True,JZpImage14_source_state_published=True,
        exact_lower_maps=[0xb5,0xfe],exact_A_maps=[0xb6],logical_C_stays_B7_until_E_restore=True,
        returned_old_C_A_X14_Y_and_physical_flags_exact=True,minimum_SP=minimum,whole_loan_peak=max(costs),
        scope='Conditional14-cell bridge and actual raw tags, original track9 Init/Play seed; no IRQ/NMI/Eentry/host lifetime theorem.')


def main():
    previous=json.loads(OUT.read_bytes())if OUT.exists()else{}
    negatives=previous.get('negative_attempts',[])
    if previous.get('failure'):negatives.append(dict(failure=previous['failure'],disposition='Harness fed unnormalizedcallerP intooracle; actualJDispatch explicitlypublishesP=(callerP&4)|20. Corrected by capturing exactAPIentry, no binary change orphysicalflagmask.'))
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,negative_attempts=negatives)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        assert H(Path(C.__file__).read_bytes())==PIN
        p=C.program();old=R.program();_,raw,_=B.source()
        a,b=old['images']['RY_CORE'],p['images']['RY_CORE'];assert len(a)==len(b)==2946
        differences=[]
        for i,(x,y)in enumerate(zip(a,b)):
            if x==y:continue
            assert(x,y)in((0x80,0xb5),(0x81,0xb6))and a[i-1]==b[i-1]==0xa9
            assert a[i+1:i+4]==b[i+1:i+4]in(bytes.fromhex('8d1451'),bytes.fromhex('8d1551'))
            differences.append(dict(CPU=0xc000+i,before=x,after=y))
        assert len(differences)==4
        assert p['data_images']==old['data_images']and p['sample_image']==old['sample_image']
        assert p['APIs']['Init']==old['APIs']['Init']and p['APIs']['Play']==old['APIs']['Play']
        status=p['symbols']['RyApu852A'];assert b[status-0xc000:status-0xc000+4]==bytes.fromhex('ad154060')
        q['binding']=dict(passed=True,source_component_SHA256=PIN,actual_raw_tags=[0xb5,0xb6],actual_core_tag=0xb7,
            core_bytes=2946,only_four_raw_tag_immediates_changed=differences,all_other_core_bytes_literal=True,
            complete_raw_payload_and1024_sample_literal=True,APIs=p['APIs'],physical4015_read_helper=status,
            actual_status_A_observation_head=status+3,physical4015_read_is_direct=True)
        save();q['loans']=loans(raw,p)
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(C.__file__),Path(R.__file__),Path(F.__file__),Path(B.__file__))}
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('RYU_ACTUAL_COMPONENT_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
