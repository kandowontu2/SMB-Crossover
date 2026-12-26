"""One-shot checked-header read faults, then fresh API request; no repair."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse,inspect,json,time,traceback
import observe_music_c108_pair_speed_periodic_1225 as Gate
import qualify_music_c108_pair_speed_1225 as Speed
import qualify_music_shared_fetch_context_1221 as Previous

V,R,T=Speed.V,Speed.R,Speed.T;H=Gate.H;KEY='Music_3172_header_read_refusal_retry_1225'


def recipe(new):
    text=inspect.getsource(V.execute)
    text=text.replace('def execute(raw,obj,target,warm,new,packet):','def invoke(raw,obj,target,warm,new,packet,model):',1)
    start=text.index("    z=obj['symbols'];m=Bus(");end=text.index('    initial_split=',start)
    text=text[:start]+"    z=obj['symbols'];m=model\n"+text[end:]
    # A faulted guard never reaches any mounted EXT; this is an observed
    # expected-load distinction, not a fabricated warm cache or game write.
    old='loaded=not warm and target!=0';assert text.count(old)==1
    text=text.replace(old,old+' and not m.call_fault_consumed')
    if new:
        old="""        restores=[r['pc']for r in obj['instructions']if r['op']=='STA'and r.get('operand')==0x5115
            and z['OldDecode']<r['pc']<0xdbfe]
        assert len(restores)==2 and output_site in restores
        restore_sites=set(restores)-{output_site};assert len(restore_sites)==1"""
        assert text.count(old)==1;text=text.replace(old,"        restores=[z['Loaded']+5]\n        restore_sites=set(restores)")
        old="if pc==z['Loaded']and new:assert m.rawtags[1]==m[0x145]==0x8e"
        assert text.count(old)==1;text=text.replace(old,"if pc==z['Loaded']+8 and new:assert m.rawtags[1]==m[0x145]==0x8e")
        old='assert outputs and len(restores)==(len(outputs)if new else 0)';assert text.count(old)==1
        text=text.replace(old,'assert outputs and len(restores)==1')
    scope=dict(vars(V));exec(compile(text,__file__+('::fast'if new else'::AEC2')+'-existing-model-API','exec'),scope)
    return scope['invoke'],H(text.encode())


def run(a):
    began=time.monotonic();raw,image,p,facade,binding=Gate.reviewed(SimpleNamespace(output=Gate.O.ROOT/'build/music-page-wait-1215',root_reviewed_sha=Gate.CHILD))
    path=a.output/'receipt.json';initial=json.loads(path.read_bytes());assert KEY not in initial
    expected={(r['tag'],r['bank']):r['output_SHA256']for r in Gate.S.zero_low_data(raw,p)['rows']}
    active={};BaseBus,CPU=Speed.observers(p,active,expected)
    class Bus(BaseBus):
        def __init__(self,*args,**kw):
            self.fault_address=None;self.fault_armed=False;self.call_fault_consumed=False;self.faults=[];self.header_writers=[];self.request=0
            super().__init__(*args,**kw)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if self.observe and self.fault_armed and at==self.fault_address:
                assert self.rawtags[2]==4 and self.point[0]==0x8e
                assert value==(0x59 if at==0xdff1 else 11)
                self.faults.append(dict(request=self.request,point=self.point,address=at,original=value,returned=value^1,
                    underlying_header=bytes(self.ram[4][0x1ff0:0x1ff4]).hex(),method='One actual CPU LDA read XOR1; underlying physicalRAM unchanged; metadata disarms fault automatically.'))
                self.fault_armed=False;self.call_fault_consumed=True;return value^1
            return value
        def __setitem__(self,at,value):
            if getattr(self,'observe',False)and isinstance(at,int)and 0xdff0<=at<0xdff4 and self.rawtags[2]==4:
                self.header_writers.append(dict(request=self.request,point=self.point,address=at,value=value&255))
            return super().__setitem__(at,value)
    old_invoke,old_SHA=recipe(False);new_invoke,new_SHA=recipe(True)
    def fixture(code):
        m=Bus(dict(T.W.Symbols.bundle(),raw=code))
        m[0x5115]=0x8e;m[0x145]=0x8e;m[0x5116]=4;m[0x7da1]=4;m[0x5113]=0
        m[0x779]=0xa8;m[0x77a]=30;m[0x146]=0
        for at,value in enumerate(V.ZP):m[at]=value
        # Deliberately keep constructor's natural completeSunny header. It
        # mismatches99/100 and naturally causes a clean cold new request.
        assert bytes(m.ram[4][0x1ff0:0x1ff4])==bytes.fromhex('53590b03')
        return m
    def invoke(fn,code,obj,target,new,packet,m,request):
        m.request=request;m.call_fault_consumed=False
        return fn(code,obj,target,False,new,packet,m)
    q=dict(binding,source_only=True,passed=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),NMI_executions=0,rows=[],recipes=dict(AEC2=old_SHA,fast=new_SHA),
        prior_guard_test_source_SHA256=H(Path(Previous.__file__).read_bytes()),
        scope='Detached complete actualLoadIfNeeded API calls on standard mapper/8ZP fixture, not fabricatedMaincontinuation or automaticretry promise. Natural53590B03 header never seeded/repaired. One-shot readfault self-disarms, then same memory receives cleannew API request.',
        no_invented_recovery='Only actualDFF1/DFF2 checks beforeCold. No compressedpayload/readback checksum or unsupported raw-mount fault guarantee.',
        setup_history=[dict(source_SHA256='67cbdb10806f719d9c2b76167ec4a593222a1d198a9fe94ccf0288f635b5675d',
            issue='CLI passedPath ratherthanNamespace; stoppedbeforefixture/APIexecution. Entrypointcorrected only.')])
    models=set()
    for cls in R.CPU.__mro__:
        if cls is object:continue
        try:f=Path(inspect.getfile(cls)).resolve()
        except TypeError:continue
        if f.is_file():models.add(str(f))
    models.add(str(Gate.O.ROOT/'tools/audit/arthur_cache_host_controls_v1.py'));before={f:H(Path(f).read_bytes())for f in sorted(models)};q['models_before']=before
    def save():
        with patch.object(Speed.F,'KEY',KEY):Speed.F.save(path,q)
    try:
        # Exact two checked boundaries; target is immaterial before either
        # version branch. Cover both actors without expanding the matrix.
        for target,address in((10,0xdff1),(11,0xdff2)):
            variants=[]
            with T.context(),patch.object(R,'CPU',CPU):
                for kind,code,obj,new,fn,packet in(
                    ('AEC2',raw,p['parent']['before'],False,old_invoke,p['parent']['record'][1]),
                    ('paired',image,p['obj'],True,new_invoke,Gate.S.B.local_records(raw,p)[0][-1][2])):
                    active.update(kind=kind,target=target,warm=False)
                    m=fixture(code);header=bytes(m.ram[4][0x1ff0:0x1ff4]);banks=[H(bytes(b))for b in m.ram]
                    m.fault_address=address;m.fault_armed=True
                    refused,refrow=invoke(fn,code,obj,target,new,packet,m,1)
                    assert m.call_fault_consumed and not m.fault_armed and len(m.faults)==1
                    assert bytes(m.ram[4][0x1ff0:0x1ff4])==header
                    assert [H(bytes(b))for b in m.ram]==banks and not m.header_writers
                    assert refrow['total_PPU_reads']==0 and refrow['private_head_contexts']==0
                    assert refused['regs']==[target,0x39,0x67,0x71,0xd7,0x5b00]
                    retried,retryrow=invoke(fn,code,obj,target,new,packet,m,2)
                    assert not m.call_fault_consumed and len(m.faults)==1
                    # Clean independent same-image reference, with identical
                    # initialnaturalheader and no previous corruptedread.
                    clean=fixture(code);reference,cleanrow=invoke(fn,code,obj,target,new,packet,clean,1)
                    diff=[k for k in reference if reference[k]!=retried[k]]
                    assert not diff,('Cleannewrequest differs',target,address,kind,diff)
                    assert all(r['request']==2 and r['address']==0xdff0 for r in m.header_writers)
                    assert m.ram[4][0x1ff0]in(99,100)and bytes(m.ram[4][0x1ff1:0x1ff4])==header[1:]
                    variants.append(dict(kind=kind,refused=refused,refusal=refrow,retry=retried,retry_summary=retryrow,
                        clean_summary=cleanrow,fault=m.faults[0],native_publication_writes=m.header_writers,header_before=header.hex(),
                        header_after=bytes(m.ram[4][0x1ff0:0x1ff4]).hex()))
            for field in('refused','retry'):
                diff=[k for k in variants[0][field]if variants[0][field][k]!=variants[1][field][k]]
                assert not diff,('AEC2/3172 faultorcleanrequest',target,address,field,diff)
            # Do not retain long IO/read lists; comparisons above were exact.
            for v in variants:
                for field in('refused','retry'):v[field]={k:x for k,x in v[field].items()if k not in('IO','remaining_PPU_reads')}
            q['rows'].append(dict(target=target,checked_read_address=address,passed=True,variants=variants))
            save();print('HEADER_READ_REFUSAL_RETRY_PASS',target,hex(address),flush=True)
        q['passed']=True
    except BaseException as e:q.update(failure=repr(e),traceback=traceback.format_exc()[-9000:]);raise
    finally:
        q['models_after']={f:H(Path(f).read_bytes())for f in sorted(models)};assert q['models_after']==before
        q['seconds']=round(time.monotonic()-began,3);save()
    print('HEADER_READ_REFUSAL_RETRY_COMPLETE',q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args())
