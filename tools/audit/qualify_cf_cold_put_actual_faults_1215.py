"""Real current CF resident failures/retries around frozen be8f prefix."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import qualify_cf_cold_put_loops_1215 as Q

Change,Base,Mount,Stream,T,N,W=Q.Change,Q.Base,Q.Mount,Q.Stream,Q.T,Q.N,Q.W
H=Q.H


class Bus(Base.Profile.Bus64):
    cf_fault=None
    def physical(self,at):
        if isinstance(at,int)and 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            if not tag&128:return tag&7,at&8191
    def __getitem__(self,at):
        value=super().__getitem__(at)
        fault=self.cf_fault
        if fault and isinstance(at,int):
            kind,bank,offset=fault
            point=getattr(self,'cf_fault_point',None)
            if self.physical(at)==(bank,offset):
                active=(kind=='payload'and point and point[0]==2 and 0xa000<=point[1]<0xa1e0 and self.ram[2][Stream.MODE-Stream.ORIGIN]==128)
                active|=kind=='FF'and point==(0xce,self.cf_FF_verify)
                if active:self.cf_fault_hits+=1;return value^1
        return value


class CPU(Base.Current.CurrentAuditCPU):
    def step(self):self.memory.cf_fault_point=T.point(self);return super().step()


def normalized_failure(a,b,ca,cb,raw,image):
    original=bytes(b.ram[2][:480]);old=raw[Base.AT:Base.AT+480];new=image[Base.AT:Base.AT+480]
    if original==new:
        assert bytes(a.ram[2][:480])==old;b.ram[2][:480]=old
    else:assert original==bytes(a.ram[2][:480])
    try:Q.compare_models(a,b,ca,cb,'Actual same resident failure')
    finally:b.ram[2][:480]=original


def run(raw,image,save):
    result=dict(passed=False,rows=[]);_,resident=Mount.program();pair=[]
    with T.context(),patch.object(N,'Bus',Bus),patch.object(W,'ControllerBus',Bus),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        for source in(raw,image):
            m=N.fresh(dict(W.Symbols.bundle(),raw=source));Q.fields(m,0);m.cf_FF_verify=resident['labels']['Verify']
            c=Mount.M.invoke(m,0xbf38,115);assert c.p&1
            Mount.M.invoke(m,0xbfcb,115);assert m.ram[2][0x2e1]==1
            pair.append(m)
        specs=(('payload',1,0),('payload',2,1280),('payload',3,8191),('FF',2,0),('FF',2,1279))
        for fault in specs:
            machines=[N.fork(m)for m in pair];failed=[];cpus=[];retried=[]
            for m in machines:
                at=W.location(m.bundle,'CfRetire');target=W.address(m.bundle,'CfRetire');bank=(at-16)//8192
                Mount.M.clear(m);Mount.M.invoke(m,target,bank);assert m.ram[2][0x1fe0]==0
                Q.fields(m,0);m.cf_fault=fault;m.cf_fault_hits=0;Mount.M.clear(m);reads=m.ppu_reads
                c=Mount.M.invoke(m,0xbf38,115)
                assert m.cf_fault_hits and not c.p&1 and m.ram[2][0x1fe0]==0
                assert not any(row==(2,0x1fe0,0xa7)for row in m.ram_writes),'Failure cannot publish magic'
                failed.append(dict(AXYP_SP=T.regs(c),cycles=c.processorCycles,PPUDATA_reads=m.ppu_reads-reads,
                    actual_fault_reads=m.cf_fault_hits,magic_unpublished=True));cpus.append(c)
            assert all(failed[0][key]==failed[1][key]for key in('AXYP_SP','PPUDATA_reads','actual_fault_reads'))
            normalized_failure(*machines,*cpus,raw,image)
            for m in machines:
                m.cf_fault=None
                check_at=W.location(m.bundle,'CfOrBtCheck');check_pc=W.address(m.bundle,'CfOrBtCheck');check_bank=(check_at-16)//8192
                Mount.M.clear(m);auth=Mount.M.invoke(m,check_pc,check_bank);assert not auth.p&1,'Actual failed-cache admission rejects'
                Q.fields(m,0);Mount.M.clear(m);reads=m.ppu_reads;c=Mount.M.invoke(m,0xbf38,115)
                assert c.p&1;retried.append(c)
            Q.compare_models(*machines,*retried,('Actual full clean retry',fault))
            result['rows'].append(dict(fault=fault,parent_failure=failed[0],candidate_failure=failed[1],
                full_retry_CPU=[c.processorCycles for c in retried],actual_admission_rejected_then_complete_retry_exact=True));save(result)
            print('CF_PUT_ACTUAL_FAULT',fault,flush=True)
    result.update(passed=True,scope='Current115BF38 resident, three actual destination C maps plus both endpoints of resident1280FF readback; realCfRetire, cache-admission rejection and full clean retry. All original per-byte independent compares remain. No new checksum or arbitrary corrupted source/write-protection guarantee.')
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();raw=T.ROM.read_bytes();image,_,_=Change.program(raw)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(parent_SHA256=H(raw),prototype_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),prototype_source_SHA256=H(Path(Change.__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0);outer['CF_cold_put_actual_faults_1215']=q
    def save(stage):q.update(stage);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save(run(raw,image,save));print('CF_PUT_ACTUAL_FAULTS_PASSED',flush=True)


if __name__=='__main__':main()
