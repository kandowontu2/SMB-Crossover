"""Reached early-mount fault cuts of the frozen quota-reset child."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,inspect,json
import study_jay_quota_reset_1215 as C
import check_jay_joined_failures_1215 as J

F=J.F;S=F.S;H=lambda b:sha256(b).hexdigest()

def run(out,spec,no_retry=False):
    raw=F.ROM.read_bytes();image=C.compose(raw);_,_,info=C.reference();labels=info['labels']
    path=out/'receipt.json';outer=json.loads(path.read_bytes())
    q=outer.setdefault('BG64_quota_reset_mount_cuts',dict(source_only=True,Mesen=False,ROM_files=0,rows=[]))
    for old in q['rows']:old.setdefault('harness_SHA256',q['source_SHA256'])
    q.update(source_SHA256=H(Path(__file__).read_bytes()),component_SHA256=H(Path(C.__file__).read_bytes()),candidate_SHA256=H(image))
    original_bus=F.Bus;original_cpu_type=J.cpu_type
    class Bus(original_bus):
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if getattr(self,'mount_spec',None)=='initial'and isinstance(at,int)and 0x8000<=at<0x10000:
                if self.rawtags[(at-0x8000)//8192]==3 and at&8191==0 and self.access_point==(251,0xafa8):
                    self.mount_spec=None;self.mount_consumed=dict(kind='initial_RAM3_header_readback',point=self.access_point,address=at,value=value)
                    return value^1
            return value
    def cpu_type(info):
        Base=original_cpu_type(info)
        class CPU(Base):
            def step(self):
                m=self.memory
                if isinstance(m,Bus):
                    tag,pc=S.T.point(self)
                    if tag==1 and 0xbc00<=pc<0xbd00:
                        m.mount_extra_executed=True
                        if len(m.mount_extra_points)<16:m.mount_extra_points.append((tag,pc))
                    if tag==1 and pc==labels['DirectCompare'] and getattr(m,'mount_spec',None)in('fifth-store','fifth-reread'):
                        wanted=0 if m.mount_spec=='fifth-store'else 1
                        phase=m.ram[1][labels['ComparePass']&8191]
                        if m.ram[1][labels['DirectIndex']&8191]==0 and phase==wanted and (m[3],m[4])==(0,0xdc):
                            self.a^=1;m.consumed=True;m.mount_consumed=dict(kind=m.mount_spec,point=(tag,pc),phase=phase,target=0xdc00,job=m.ram[1][0x1fcb]);m.mount_spec=None
                    if getattr(m,'mount_consumed',None) and(tag,pc)==(193,0xa6ab)and not self.p&1:
                        m.mount_native_return=dict(point=(tag,pc),AXYP_SP=S.T.regs(self),job=m.ram[1][0x1fcb])
                return super().step()
        return CPU
    seed_source=inspect.getsource(F.menu_start)
    seed_source=seed_source.split('    m.frame = 0',1)[0]+'    m.frame = 0\n    return m\n'
    scope=dict(F.menu_start.__globals__);exec(compile(seed_source,__file__+'::seed','exec'),scope)
    with patch.object(F,'Bus',Bus),patch.object(J,'cpu_type',cpu_type),J.fixture(info):
        m=scope['menu_start'](image,'JAY MCCRAY');m.mount_spec=spec;m.mount_consumed=None;m.mount_native_return=None;m.mount_extra_executed=False;m.mount_extra_points=[]
        for updates in range(1600):
            F.step(m)
            if m.failure or m.mount_native_return:break
        else:raise AssertionError(('Mount cut not reached',spec,m.mount_consumed))
        assert m.mount_consumed
        row=dict(spec=spec,updates=updates+1,cut=m.mount_consumed,common_failure=m.failure,native_return=m.mount_native_return,
            job_after_failed_Main=m.ram[1][0x1fcb],headers=F.headers(m),extra_page_code_executed=m.mount_extra_executed,
            harness_SHA256=H(Path(__file__).read_bytes()))
        if m.failure:
            stale=F.N.fork(m)
            trap=None
            try:
                for _ in range(16):F.step(stale)
            except F.StopStale:pass
            except AssertionError as error:
                assert error.args and error.args[0][0]=='CF current normalNMI BRK'
                trap=repr(error)
            row['after_16_Main_updates']=dict(job=stale.ram[1][0x1fcb],stale_Resume=stale.stale,
                unverified_extra_page_heads=stale.mount_extra_points,normal_NMI_trap=trap)
        print('QUOTA_MOUNT_REJECT',row,flush=True)
        if not no_retry:
            m.failure=None;m.consumed=False;m.stale=None;m.mount_native_return=None
            before=m.frame;F.N.invoke(m,'NativeRareContinueGame');F.ready(m,info['cookie'])
            assert m.joined_success_SHA256==H(info['decoded'])
            row['clean_retry']=dict(Main_updates=m.frame-before,job=m.ram[1][0x1fcb],headers=F.headers(m),
                both_decoded_passes_exact_SHA256=m.joined_success_SHA256,genuine_ContinueGame_then_Main=True)
        q['rows'].append(row);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('QUOTA_MOUNT_CUT',row,flush=True)
    assert F.ROM.read_bytes()==raw

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--spec',choices=('initial','fifth-store','fifth-reread'),required=True)
    p.add_argument('--no-retry',action='store_true');a=p.parse_args();run(a.output,a.spec,a.no_retry)
