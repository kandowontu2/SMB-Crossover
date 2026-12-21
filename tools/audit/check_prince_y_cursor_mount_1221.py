"""Current254B remount faults and full16-byte validator closure."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,traceback
import study_prince_y_cursor_1221 as C
import check_prince_y_cursor_faults_1221 as F
import qualify_prince_byte_mount_faults_1215 as M
import music_source_pin_1221 as Input
T,N,W,Base=F.T,F.N,F.W,F.Base
H=lambda b:sha256(b).hexdigest()

class Bus(F.Bus):
    mount_case=None
    def context(self):
        return(self.rawtags[2]==2 and getattr(self,'cursor_entries',0)==3
            and self.ram[2][M.CONFIG_INDEX&8191]==32)
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if(self.mount_case and self.mount_case[0]=='readback'and self.context()
            and at==0xc000+self.mount_case[1]and self.ram[2][M.DATA_OP&8191]==0xc9
            and self.prince_point and self.prince_point[0]==2 and 0xc100<=self.prince_point[1]<0xc215):
            self.mount_consumed=dict(kind='readback',offset=self.mount_case[1],point=self.prince_point)
            self.mount_case=None;return value^1
        return value
    def __setitem__(self,at,value):
        if(self.mount_case and self.mount_case[0]=='partial-copy'and self.context()
            and at==0xc000+self.mount_case[1]and self.prince_point==(2,M.DATA_OP)
            and self.ram[2][M.DATA_OP&8191]==0x91):
            self.mount_consumed=dict(kind='partial-copy',offset=self.mount_case[1],point=self.prince_point)
            self.mount_case=None;value^=1
        return super().__setitem__(at,value)

class CPU(F.CPU):
    def step(self):
        m=self.memory;point=T.point(self)
        if getattr(m,'mount_active',False):
            if point==(2,M.FAILED):m.mount_failed_entries+=1
            if m.mount_consumed and point[0]==2 and 0xc000<=point[1]<0xc100:
                m.mount_unverified.append(point)
        return super().step()

def watch(m,spec=None):
    F.watch(m);m.mount_case=spec;m.mount_consumed=None;m.mount_active=True
    m.mount_failed_entries=0;m.mount_unverified=[]

def run(a):
    raw,installed=Input.read();image=C.compose(raw);old,new=C.inspect(raw),C.inspect(image)
    at=16+65*8192+(0xaf2f&8191)
    assert raw[at:at+2]==image[at:at+2]==bytes.fromhex('a003'),'Exact current runtime prefix length'
    path=a.output/'receipt.json';outer=json.loads(path.read_text())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),rows=[])
    outer['mount_and_validator']=q
    def save():path.write_text(json.dumps(outer,indent=2)+'\n')
    save()
    try:
        with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
             patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi):
            seeds=[]
            for code in(raw,image):
                m=N.fresh(dict(W.Symbols.bundle(),raw=code));F.Old.fields(m);watch(m)
                c,row=F.Old.call(m,0xae00);assert c.p&1 and m.cursor_entries==4;seeds.append(m)
            validator=0;rejections=0
            for bank in(2,3):
                for byte in range(16):
                    results=[]
                    for seed in seeds:
                        m=N.fork(seed);m.ram[bank][0x1fe0+byte]^=1
                        c,row=F.Old.call(m,0xaee2);results.append(row)
                        assert bool(c.p&1)==(byte>=4),(bank,byte,'Current AF23 four-byte predicate',row)
                        validator+=1;rejections+=not bool(c.p&1)
                    assert all(results[0][v]==results[1][v]for v in('A','X','Y','P','SP'))
            q['runtime_validator']=dict(paired_cases=validator//2,executions=validator,rejections=rejections,
                current_runtime_compares_first4_only=True,late12_bytes_accepted_by_both=True,
                exact_parent_child_public_results=True,full16_publication_retained=True,
                scoped_entry='Actual C1AF23 uses LDY#3; AEE2 calls it. No full16 runtime-rejection claim.')
            save()
            for spec in(('partial-copy',0),('partial-copy',253),('readback',0),('readback',170),('readback',236),('readback',253)):
                pair=[N.fork(m)for m in seeds];failed=[];retry=[];cpus=[]
                for m in pair:
                    F.Old.fields(m);F.Old.call(m,0xae0a);watch(m,spec)
                    c,row=F.Old.call(m,0xae00)
                    assert not c.p&1 and m.mount_consumed and m.cursor_entries==3
                    assert m.mount_failed_entries==1 and not m.mount_unverified
                    assert all(m.ram[b][0x1fe0]==0 for b in(2,3))
                    row.update(events=m.mount_consumed,no_unverified_decoder_execution=True);failed.append(row)
                    auth,_=F.Old.call(m,0xaee2);assert not auth.p&1
                    F.Old.fields(m);watch(m);c,row=F.Old.call(m,0xae00);assert c.p&1 and m.cursor_entries==4
                    retry.append(row);cpus.append(c)
                assert all(failed[0][v]==failed[1][v]for v in('A','X','Y','P','SP')),(spec,'Original remount failure ABI')
                assert all(getattr(cpus[0],v)==getattr(cpus[1],v)for v in('a','x','y','p','sp'))
                Base.compare(*pair,old,new)
                q['rows'].append(dict(spec=spec,parent=failed[0],child=failed[1],retry=retry,
                    same_public_failure_and_full_initialized_retry=True));save()
                print('PRINCE_Y_MOUNT',spec,'passed',flush=True)
            q.update(passed=True,scope='All32 cookie-byte positions per image retain the actual four-byte runtime predicate and exact ABI; full16 publication remains. Actual fifth-row254B stores/C9 reread faults reject before final-state execution; six parent/child retries/public ABIs and full initialized state match. No old D1-phase or full16-runtime-rejection assumption; no extra allocation.')
            save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
