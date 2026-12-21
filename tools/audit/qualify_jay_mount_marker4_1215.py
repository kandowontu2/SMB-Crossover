"""Source qualification for the frozen zero-growth pre-mount marker child.

One aggregate receipt, genuine Menu/Start/Main/NMI/ContinueGame frames, no
emulator, ROM files, fabricated return stacks or logical producer callback.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,inspect,json,traceback
import study_jay_mount_marker4_1215 as C
import qualify_jay_quota_reset_1215 as Q
import check_jay_joined_failures_1215 as J

H=lambda b:sha256(b).hexdigest()
PIN='43089e8e17599dbb716024c63b0a60898a17172dc229d16c1d0bf79e368559f5'
F=J.F;S=F.S


def constructors(image,info,name,variant):
    """Track every initialized quota read and actual state/entry admission."""
    BaseBus,BaseCPU=S.Bus,S.Current.CPU
    labels=info['labels']
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.marker4=dict(states=[],quota_before_reload_reads=[],initial_quota_writes=[],
                reloads=0,first_suspend=None,unverified_entries=[],pump_jobs=Counter(),resume_jobs=Counter())
            self.marker4_pc=None;self.marker4_armed=False;self.marker4_reloaded=False;self.marker4_verified=False
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if isinstance(at,int)and at>=0x8000 and self.rawtags[(at-0x8000)//8192]==1 and at&8191==0x1fc3:
                if self.marker4_armed and not self.marker4_reloaded:
                    self.marker4['quota_before_reload_reads'].append([self.marker4_pc,value])
            return value
        def __setitem__(self,at,value):
            if hasattr(self,'marker4')and isinstance(at,int)and at>=0x8000 and self.rawtags[(at-0x8000)//8192]==1:
                offset=at&8191
                if offset==0x1fcb:
                    self.marker4['states'].append([self.marker4_pc,value])
                    if value==4:self.marker4_armed=True;self.marker4_reloaded=False
                if offset==0x1fc3:
                    if self.marker4_pc==(1,labels['ReloadQuota']+2):
                        self.marker4['reloads']+=1;self.marker4_reloaded=True
                    elif self.marker4_armed and not self.marker4_reloaded:
                        self.marker4['initial_quota_writes'].append([self.marker4_pc,value])
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                point=S.T.point(self);m.marker4_pc=point
                if point==(1,labels['BootOrContinue']):
                    assert bytes(m.ram[1][0x1c00:0x1d00])==info['header'][1024:1280]
                    m.marker4_verified=True
                if point[0]==1 and 0xbc00<=point[1]<0xbd00:
                    assert m.marker4_verified,('Unverified code execution',point)
                if point==(1,labels['ColdSuspend']) and m.marker4['first_suspend']is None:
                    m.marker4['first_suspend']=dict(job=m.ram[1][0x1fcb],verified=m.marker4_verified)
                if point==(1,labels['Pump']):m.marker4['pump_jobs'][m.ram[1][0x1fcb]]+=1
                if point==(1,labels['Resume']):m.marker4['resume_jobs'][m.ram[1][0x1fcb]]+=1
            return super().step()
    with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU):
        m,row=Q.source(C,name,variant)
    p=m.marker4
    assert not p['quota_before_reload_reads'],p
    assert all(bytes(m.ram[b][0x1fe0:0x1ff0])==info['cookie']for b in(1,2,3))
    states=[value for _,value in p['states']]
    if variant is None:
        assert states==[0,4,2,1,128],states
        assert p['first_suspend']==dict(job=4,verified=True)
        assert p['initial_quota_writes'] and [v for _,v in p['initial_quota_writes']]==[4]
        assert set(p['pump_jobs'])==set(p['resume_jobs'])=={1}
    else:
        assert states==[0,128],states
        assert not p['first_suspend'] and not p['reloads']
        assert set(p['pump_jobs'])=={0} and not p['resume_jobs']
    p['pump_jobs']=dict(p['pump_jobs']);p['resume_jobs']=dict(p['resume_jobs'])
    row.update(name=name,variant=variant,marker4=p,all_three_candidate_headers_exact=True)
    return m,row


def mount_fault(image,info,name,spec,retry):
    labels=info['labels'];original_bus=F.Bus;original_cpu=J.cpu_type
    class Bus(original_bus):
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if getattr(self,'marker4_spec',None)=='initial'and isinstance(at,int)and 0x8000<=at<0x10000:
                if self.rawtags[(at-0x8000)//8192]==3 and at&8191==0 and self.access_point==(251,0xafa8):
                    self.marker4_spec=None;self.marker4_fault=dict(kind=spec,point=self.access_point,address=at,value=value)
                    self.consumed=True
                    return value^1
            return value
    def cpu_type(info):
        Base=original_cpu(info)
        class CPU(Base):
            def step(self):
                m=self.memory
                if isinstance(m,Bus)and hasattr(m,'marker4_spec'):
                    point=S.T.point(self);tag,pc=point
                    if tag==1 and pc==labels['DirectCompare'] and m.marker4_spec in('fifth-store','fifth-reread'):
                        wanted=0 if m.marker4_spec=='fifth-store'else 1
                        phase=m.ram[1][labels['ComparePass']&8191]
                        if m.ram[1][labels['DirectIndex']&8191]==0 and phase==wanted and(m[3],m[4])==(0,0xdc):
                            self.a^=1;m.consumed=True;m.marker4_fault=dict(kind=spec,point=point,phase=phase,target=0xdc00,job=m.ram[1][0x1fcb]);m.marker4_spec=None
                    if m.marker4_fault and not m.marker4_retry:
                        assert not(tag==1 and 0xbc00<=pc<0xbd00),('Incomplete fifth-page executed',point)
                        if point==(1,labels['Pump']):m.marker4_pump_after_failure+=1
                        if point==(1,labels['Resume']):m.marker4_resume_after_failure+=1
                        assert point not in((1,labels['Pump']),(1,labels['Resume'])),('Inactive mount was admitted',point,m.ram[1][0x1fcb])
                    if m.marker4_fault and point==(193,0xa6ab)and not self.p&1:
                        m.marker4_native_return=dict(point=point,AXYP_SP=S.T.regs(self),job=m.ram[1][0x1fcb])
                return super().step()
        return CPU
    text=inspect.getsource(F.menu_start)
    text=text.split('    m.frame = 0',1)[0]+'    m.frame = 0\n    return m\n'
    scope=dict(F.menu_start.__globals__);exec(compile(text,__file__+'::seed','exec'),scope)
    with patch.object(F,'Bus',Bus),patch.object(J,'cpu_type',cpu_type),J.fixture(info):
        m=scope['menu_start'](image,name)
        m.marker4_spec=spec;m.marker4_fault=None;m.marker4_native_return=None;m.marker4_retry=False
        m.marker4_pump_after_failure=0;m.marker4_resume_after_failure=0
        for updates in range(1600):
            F.step(m)
            if m.marker4_native_return:break
        else:raise AssertionError(('Mount cut not reached',name,spec,m.marker4_fault))
        assert m.marker4_fault and m.consumed
        expected=4 if spec=='initial'else 2
        assert m.ram[1][0x1fcb]==expected,(spec,m.ram[1][0x1fcb])
        assert all(m.ram[b][0x1fe0]==0 for b in(1,2,3)),F.headers(m)
        initial_headers=F.headers(m)
        initial_return=m.marker4_native_return
        if spec=='initial':assert m.failure is None
        else:assert m.failure and m.failure['job_before']==4
        for _ in range(16):F.step(m)
        assert not m.stale and m.marker4_pump_after_failure==m.marker4_resume_after_failure==0
        assert m.ram[1][0x1fcb]==expected
        row=dict(name=name,spec=spec,cut=m.marker4_fault,failed_Main_updates=updates+1,
            native_C0_return=initial_return,common_failure=m.failure,inactive_job=expected,
            all_three_headers_invalid=initial_headers,after_16_actual_Main_NMI_updates=dict(job=expected,
                Pump_calls=0,Resume_calls=0,unverified_page_execution=False,normal_NMI_returned=True))
        if retry:
            m.failure=None;m.consumed=False;m.stale=None;m.marker4_native_return=None;m.marker4_retry=True
            before=m.frame;F.N.invoke(m,'NativeRareContinueGame');F.ready(m,info['cookie'])
            assert m.joined_success_SHA256==H(info['decoded'])
            row['clean_retry']=dict(Main_updates=m.frame-before,job=m.ram[1][0x1fcb],headers=F.headers(m),
                both_decoded_passes_exact_SHA256=m.joined_success_SHA256,bytes_per_pass=len(info['decoded']),
                genuine_public_ContinueGame_then_Main=True)
        return row


def run(output,stage,name,spec,no_retry):
    assert H(Path(C.__file__).read_bytes())==PIN
    path=output/'receipt.json'
    if not path.exists():
        output.mkdir(parents=True,exist_ok=True);path.write_text('{}\n')
    raw=S.T.ROM.read_bytes();image=C.compose(raw);_,_,info=C.reference()
    assert C.inverse(image,raw)==raw
    outer=json.loads(path.read_bytes())
    q=outer.setdefault('mount_marker4_qualification',dict(source_only=True,Mesen=False,ROM_files=0,installable=False,constructors=[],mount_faults=[]))
    q.update(candidate_SHA256=H(image),component_SHA256=PIN,source_SHA256=H(Path(__file__).read_bytes()),
        parent_SHA256=H(raw),cookie=info['cookie'].hex(),header_used=len(info['header']),packet_used=10043,
        inverse_exact=True,genuine_native_stacks=True,logical_producer_callback=False)
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    try:
        if stage=='layout':C.layout(output);outer=json.loads(path.read_bytes());q=outer['mount_marker4_qualification']
        elif stage in('pending','skip'):
            variant=None if stage=='pending'else({0x76e:1}if name=='JAY MCCRAY'else{0x757:1})
            m,row=constructors(image,info,name,variant)
            _,_,parent_info=C.Parent.reference()
            parent,parent_row=Q.source(C.Parent,name,variant)
            row['parent_comparison']=Q.compare_sync((parent,parent_row),(m,row),parent_info,info)
            q['constructors'].append(row)
            print('MARKER4_CONSTRUCTOR',name,stage,row['marker4'],row['proof']['Main_summary'],flush=True)
        else:
            row=mount_fault(image,info,name,spec,not no_retry);q['mount_faults'].append(row)
            print('MARKER4_MOUNT_FAULT',row,flush=True)
        q['all_four_constructors']=len(q['constructors'])==4
        q['all_six_mount_fault_retries']=len(q['mount_faults'])==6 and all('clean_retry'in r for r in q['mount_faults'])
        q['complete']=q['all_four_constructors']and q['all_six_mount_fault_retries'];q.pop('failure',None);save()
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise
    finally:assert S.T.ROM.read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--stage',required=True,choices=('layout','pending','skip','fault'))
    p.add_argument('--name',choices=('JAY MCCRAY','STEVE HERMANN'),default='JAY MCCRAY')
    p.add_argument('--spec',choices=('initial','fifth-store','fifth-reread'),default='fifth-store')
    p.add_argument('--no-retry',action='store_true');a=p.parse_args();run(a.output,a.stage,a.name,a.spec,a.no_retry)
