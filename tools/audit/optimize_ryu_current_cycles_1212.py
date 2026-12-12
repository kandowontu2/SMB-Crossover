"""NG-only inline writer/cache calls over the frozen current source component.

No score, source instruction, host routing, status ABI or tick is omitted.
The original callable API boundaries and full fixed core extent are retained.
"""
from contextlib import ExitStack
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import json
import re
import sys
import traceback
import compose_ryu_current_1212 as Base
import compose_parodius_events_1212 as Events
import check_ryu_readers_current_1212 as Proof
import profile_ryu_current_1212 as Profile

ROOT,H,off,T,N=Base.ROOT,Base.H,Base.off,Base.T,Base.N
OUT=ROOT/'build/ryu-current-cycles-1212/receipt.json'


@lru_cache(None)
def component():
    old=Base.program()['ry'];body=old['source'];one=Base.Host.one
    inlined=[];caches=[]
    # Keep the real instruction observer labels on the inlined source boundary.
    # Each original helper has exactly one source JSR. Its entire body remains.
    for pc,op,address,mode in old['APU_sites']:
        label='RyApu%04X'%pc
        match=re.search(r'(?ms)^'+label+r':\n(.*?)^ rts\n',body);assert match,label
        text=match.group(1)
        assert body.count(' jsr '+label+' ; source%04X'%pc)==1
        body=body[:match.start()]+body[match.end():]
        body=one(body,' jsr '+label+' ; source%04X'%pc,label+':\n'+text.rstrip()+' ; source%04X'%pc)
        inlined.append(pc)
    for pc in old['reader_optimization']['physical_cache_source_writes']:
        r=old['source_code'][pc];v=r['value'];op=r['name'].lower()
        if v not in(0xf4,0xf5,0xf7)or v==0xf4 and op in('sta','stx','sty'):continue
        native=0xde+v-0xf0;target=0xe6 if v==0xf4 else 0xe7 if v==0xf5 else 0xe9
        helper={0xf4:'RyCurrentCacheF4Low',0xf5:'RyCurrentCacheF4High',0xf7:'RyCurrentCacheF6High'}[v]
        before=' %s $%02x\n jsr %s ; source%04X'%(op,native,helper,pc)
        # All physical flags, including arbitrary incoherent input N/Z, survive.
        inline=' php\n pha\n'
        if op!='sta':inline+=' lda $%02x\n'%native
        if v!=0xf4:inline+=' eor #$20\n'
        inline+=' sta $%02x\n pla\n plp'%target
        body=one(body,before,' %s $%02x\n'%(op,native)+inline+' ; source%04X'%pc)
        caches.append(pc)
    for label in('RyCurrentCacheF4Low','RyCurrentCacheF4High','RyCurrentCacheF6High'):
        assert 'jsr '+label not in body
        body,n=re.subn(r'(?ms)^'+label+r':\n.*?^ rts\n','',body);assert n==1
    # These cache priming operations occur before the API restores its captured
    # input A/P. Their intermediate A and flags are not a public boundary.
    prime=''' lda $de
 sta $03
 lda $df
 bmi RyFastPrimeRom{kind}
 ora #$70
 bne RyFastPrimeStore{kind}
RyFastPrimeRom{kind}:
 eor #$20
RyFastPrimeStore{kind}:
 sta $04
 lda $e2
 sta $e6
 lda $e3
 eor #$20
 sta $e7
'''
    for kind in('Init','Play'):
        begin=body.index('RyNative'+kind+':');end=body.index(' jsr RyP',begin)
        before=body[begin:end]
        after=one(before,' lda $de\n sta $03\n lda $df\n jsr RyCacheHigh\n jsr RyCurrentPrimeF4\n',prime.format(kind=kind))
        body=body[:begin]+after+body[end:]
    assert 'jsr RyCurrentPrimeF4'not in body
    body,n=re.subn(r'(?ms)^RyCurrentPrimeF4:\n.*?^ rts\n','',body);assert n==1
    body,n=re.subn(r'(?m)^ \.byte \$ea(?:,\$ea)*\n(?=RyOriginalHead:)','',body);assert n==1
    names=('JMode','JParam','CurrentBankC','JZpImage','GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')
    imports={k:old['host_fields'][k]for k in names};assemble=Base.Host.Native.Old.assemble
    p=assemble(body,imports);gap=2521-len(p['images']['RY_CORE']);assert gap>=0,('Core overflow',gap)
    if gap:
        body=one(body,'RyOriginalHead:',' .byte '+','.join('$ea'for _ in range(gap))+'\nRyOriginalHead:')
        p=assemble(body,imports)
    for k,v in old.items():p.setdefault(k,v)
    s=p['symbols'];p.update(source=body,APIs=dict(Init=s['RyNativeInit'],Play=s['RyNativePlay'],LoanBridge=s['RyLoanBridge'],CoreReturn=s['JRyCoreReturn'],Dispatch=s['RyHostDispatch']),
        cycle_inline=dict(APU_source_sites=inlined,cache_source_sites=caches,API_prime_inlined=True,core_padding=gap))
    assert len(p['images']['RY_CORE'])==2521
    # Loan-section helper targets follow relocated core labels. The public
    # loan/restore instructions themselves are literal and remain at CC13.
    section='.segment "RY_LOAN"'
    assert body.split(section)[1].split('RyCyclesReadF6:')[0]==old['source'].split(section)[1].split('RyCyclesReadF6:')[0]
    assert(s['RyLoanBridge'],s['JRyCoreReturn'],s['RyHostDispatch'])==(0xcc13,old['symbols']['JRyCoreReturn'],0xcee2)
    assert p['data_images']==old['data_images']and p['sample_image']==old['sample_image']and p['extra_images']==old['extra_images']
    return p


@lru_cache(None)
def program():
    p=dict(Base.program());p['ry']=component();p['symbols']=dict(p['symbols'])
    p['symbols'].update({k:v for k,v in p['ry']['symbols'].items()if k.startswith('Ry')or k=='JRyCoreReturn'})
    return p


def parent():
    raw=Base.ROM.read_bytes()
    if H(raw)==Base.PARENT:return raw
    try:return Base.Transport.inverse(raw)
    except AssertionError:pass
    try:return Base.Transport.inverse(Events.inverse(raw))
    except AssertionError:pass
    with patch.object(Base,'program',program):return Base.inverse(raw)


def records(raw):
    with patch.object(Base,'program',program):return Base.records(raw)


def compose(raw):return Base.Layout.apply(raw,records(raw))


def inverse(image):
    with patch.object(Base,'program',program):return Base.inverse(image)


def boundaries(raw,old,new):
    count=Counter();cost=Counter()
    for pc,op,address,mode in new['APU_sites']:
        # Genuine source instruction start through its next source instruction.
        nxt=pc+new['source_code'][pc]['bytes']
        indices=range(16-(address-0x4000))if mode in('abx','aby')and address<0x4010 else(0,)
        for index in indices:
            for value in(0,15,16,31,128,244,255):
                for flags in range(256):
                    pair=[];mem=[]
                    for p in(old,new):
                        m=Proof.Memory(raw,p,16);m.low_bank=54;m.bank=0xb5
                        m[p['fields']['GuestMixMask']]=(flags*37+value)&255
                        x=index if mode=='abx'else value if op=='STX'else 89;y=index if mode=='aby'else 131
                        a=167 if op=='STX'else value
                        c=Proof.fragment(m,p,p['symbols']['RyP%04X'%pc],(a,x,y,flags),(p['symbols']['RyP%04X'%nxt],253))
                        pair.append(c);mem.append(m)
                    a,z=pair;x,y=mem
                    assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp)
                    assert x.events==y.events and x.io_reads==y.io_reads and x.physical_APU==y.physical_APU and x.dirty_events==y.dirty_events
                    assert Proof.B.projection(x)==Proof.B.projection(y)
                    assert z.processorCycles==a.processorCycles-12,(pc,z.processorCycles,a.processorCycles)
                    count['APU_allP']+=1;cost[a.processorCycles-z.processorCycles]+=1
    for pc in new['cycle_inline']['cache_source_sites']:
        r=old['source_code'][pc];nxt=pc+r['bytes']
        for value in(0,6,31,127,128,159,160,191,255):
            for flags in range(256):
                pair=[];mem=[]
                for p in(old,new):
                    m=Proof.Memory(raw,p,0);m.low_bank=54;m.bank=0xb5
                    for i in range(14):m[0xde+i]=m[0x7400+i]=(i*73+11)&255
                    m[0xe6],m[0xe7],m[0xe8],m[0xe9]=m[0xe2],m[0xe3]^32,m[0xe4],m[0xe5]^32
                    pair.append(Proof.fragment(m,p,p['symbols']['RyP%04X'%pc],(value,value,value,flags),(p['symbols']['RyP%04X'%nxt],253)));mem.append(m)
                a,z=pair;x,y=mem
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp),('Cache',pc,flags)
                assert Proof.B.projection(x)==Proof.B.projection(y)and bytes(x[0xde:0xea])==bytes(y[0xde:0xea])
                assert z.processorCycles<a.processorCycles
                count['cache_allP']+=1;cost[a.processorCycles-z.processorCycles]+=1
    return dict(passed=True,cases=dict(count),cycle_savings=dict(cost),all_physical_flags_full270_state_ordered_APU_shadow_dirty_DMC_exact=True)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=0,Downloads_writes=0)
    if OUT.exists():
        prior=json.loads(OUT.read_bytes());q['prior_failures']=prior.get('prior_failures',[])
        if prior.get('failure'):q['prior_failures'].append(prior['failure'])
        if '--finish-only'in sys.argv:
            assert all(prior.get(k,{}).get('passed')for k in('boundaries','paired','outer_loan'))
            for key in('boundaries','paired','outer_loan'):q[key]=prior[key]
            q['retained_passed_stage_image']=prior['candidate_SHA256']
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=parent();old=Base.program()['ry'];p=program();new=p['ry'];_,source,_=Proof.B.source()
        image=compose(raw);before=Base.compose(raw)
        q.update(before_SHA256=H(before),candidate_SHA256=H(image),APIs=new['APIs'],inline=new['cycle_inline'],images={k:[len(v),H(v)]for k,v in new['images'].items()})
        if q.get('retained_passed_stage_image'):assert q['retained_passed_stage_image']==H(image)
        assert all(image[off(bank,0x8000):off(bank,0x8000)+8192]==before[off(bank,0x8000):off(bank,0x8000)+8192]for bank in range(128)if bank!=55)
        q['other127_PRG_banks_header_CHR_literal_vs427d']=image[:16]==before[:16]and image[1048592:]==before[1048592:]
        assert inverse(image)==raw;save();print('RYU_INLINE_LINKED '+H(image),flush=True)
        if 'boundaries'not in q:q['boundaries']=boundaries(source,old,new);save();print('RYU_INLINE_BOUNDARIES_PASS',flush=True)
        if 'paired'not in q:q['paired']=Proof.paired(source,old,new);save()
        if 'outer_loan'not in q:q['outer_loan']=Proof.outer_loan(source,new);save()
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',Base.CPU));stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',Base.CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            Base.CPU.recorder=None
            with patch.object(Base,'program',program):q['cold_lifecycle']=[Base.lifecycle(image,name)for name in('RYU HAYABUSA','THOMAS')]
        q['profiles']=[]
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',Profile.CPU));stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',Profile.CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            for name in('RYU HAYABUSA','THOMAS'):
                row=Profile.profile(image,name,p);q['profiles'].append(row);save();print(json.dumps(dict(name=name,Main=row['Main']['mean'],NMI=row['NMI']['mean'])),flush=True)
        q.update(passed=True,bindings={Path(x).relative_to(ROOT).as_posix():H(Path(x).read_bytes())for x in(__file__,Base.__file__,Base.Host.__file__,Base.Host.Native.__file__,Proof.__file__,Profile.__file__)},
            scope='NG-only identical inline writer/cache bodies and API cache priming. All registered track prefixes both4015classes, all256P exact source boundaries/public loan, cold normalNMI lifecycle and64 Main/NMI profile eachhero. No new IRQ injection or native lag qualification; frozen host427d unaffected.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:Base.CPU.recorder=None;Profile.CPU.heat=None;q['writer_stopped']=True;save();print('RYU_CURRENT_INLINE '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
