"""Actual current C1 cold retirement/readback failures and clean retries."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_prince_cold_bit_reader_1215 as Change
import qualify_prince_cold_bit_reader_1215 as Base
import compose_shared_pair_header_1214 as Pair

T,N,W=Base.T,Base.N,Base.W


class Bus(Base.Bus):
    prince_fault=None
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.prince_fault and isinstance(at,int)and 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            if not tag&128 and(tag&7,at&8191)==self.prince_fault:
                if hasattr(self,'prince_fault_reads')and len(self.prince_fault_reads)<8:self.prince_fault_reads.append((self.prince_point,at,value))
                return value^1
        return value


class CPU(Base.CPU):
    def step(self):
        result=super().step();m=self.memory
        if getattr(m,'prince_fault',None):
            m.prince_fault_last_regs=(self.a,self.x,self.y,self.p,self.sp,self.pc)
            if hasattr(m,'prince_fault_history'):
                m.prince_fault_history.append((m.prince_point,m.prince_fault_last_regs));m.prince_fault_history=m.prince_fault_history[-12:]
        return result


def fields(m,owner=38):
    Pair.fields(m,owner);m.ppuctrl=160;m[0x2001]=0


def call(m,target):
    Pair.clear(m);before=m.ppu_reads;c,r=Pair.invoke(m,target)
    r['PPU_reads']=m.ppu_reads-before
    return c,r


def full_equal(pair,cpus,old,new,label):
    assert all((getattr(cpus[0],x)==getattr(cpus[1],x))for x in('a','x','y','p','sp')),(label,'Public AXYP/SP')
    Base.compare(*pair,old,new)


def run(raw,image,checkpoint):
    old,new=Change.inspect(raw),Change.inspect(image);pair=[];cold=[]
    result=dict(passed=False,cold=[],warm=[],faults=[],transitions=[])
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi):
        for code in(raw,image):
            m=N.fresh(dict(W.Symbols.bundle(),raw=code));fields(m);c,row=call(m,0xae00)
            assert c.p&1 and all(bytes(m.ram[b][0x1fe0:0x1ff0])==code[Change.COOKIE:Change.COOKIE+16]for b in(2,3))
            pair.append(m);cold.append((c,row))
        full_equal(pair,[c for c,r in cold],old,new,'typed initial cold')
        warm=[]
        for m in pair:
            c,row=call(m,0xae00);assert c.p&1 and not row['PPU_reads'];warm.append((c,row))
        full_equal(pair,[c for c,r in warm],old,new,'genuine warm constructor')
        result.update(cold=[r for c,r in cold],warm=[r for c,r in warm]);checkpoint(result)
        faults=[]
        for fault in('write-protection',(2,0),(2,0x100),(2,0x200),(3,0),(2,0x800)):
            machines=[N.fork(m)for m in pair];failed=[];retried=[]
            for m in machines:
                fields(m);c,_=call(m,0xae0a)
                assert all(m.ram[b][0x1fe0]==0 for b in(2,3)),'Actual public retirement'
                if fault=='write-protection':m.protection=[0,0]
                else:m.prince_fault=fault
                c,r=call(m,0xae00);assert not c.p&1 and all(m.ram[b][0x1fe0]==0 for b in(2,3)),('Fail closed',fault,r)
                a,auth=call(m,0xaee2);assert not a.p&1
                failed.append(r);m.prince_fault=None;m.protection=[2,1];fields(m)
                c,r=call(m,0xae00);assert c.p&1;retried.append((c,r))
            assert all(failed[0][x]==failed[1][x]for x in('A','X','Y','P','SP','PPU_reads')),(fault,'Same failed public result',failed)
            full_equal(machines,[c for c,r in retried],old,new,('retry',fault))
            faults.append(dict(fault=fault,parent_failure=failed[0],candidate_failure=failed[1],retry_cycles=[r['CPU']for c,r in retried],
                retry_PPU_reads=[r['PPU_reads']for c,r in retried],both_unpublished_auth_rejected_then_full_retry_exact=True))
            result['faults']=faults;checkpoint(result)
            print('PRINCE_FAULT',fault,flush=True)
        traps=[]
        for m in[N.fork(m)for m in pair]:
            fields(m);call(m,0xae0a);m.prince_fault=(1,0);m.prince_fault_reads=[];m.prince_fault_history=[]
            try:call(m,0xae00)
            except AssertionError as error:
                assert 'Pair opcode'in str(error)and m.prince_fault_last_regs[-2:]==(188,0x1904)
                assert all(m.ram[b][0x1fe0]==0 for b in(2,3))
                traps.append(dict(last_regs=m.prince_fault_last_regs,first_fault_reads=m.prince_fault_reads,last_heads=m.prince_fault_history,
                    headers_unpublished=True,legacy_error=str(error)))
            else:raise AssertionError('Expected existing private-stream persistent read-fault path')
        assert traps[0]['last_regs']==traps[1]['last_regs']and traps[0]['first_fault_reads']==traps[1]['first_fault_reads']
        result['legacy_private_stream_read_fault']=dict(parent=traps[0],candidate=traps[1],unchanged_legacy_terminal_outcome=True,
            scope='Permanent corrupted RAM1A000 reads hit the existing parent error-unwind path. This is explicitly not a fail-closed claim or a repaired failure path.')
        checkpoint(result)
        transitions=[]
        for foreign in(37,39):
            machines=[N.fork(m)for m in pair];rows=[]
            for owner in(foreign,38):
                cpus=[];out=[]
                for m in machines:
                    fields(m,owner);call(m,0xae0a);c,r=call(m,0xae00);assert c.p&1;cpus.append(c);out.append(r)
                if owner==38:full_equal(machines,cpus,old,new,('foreign reload',foreign))
                else:
                    assert all(bytes(m.ram[b][0x1fe0:0x1ff0])!=new['cookie']for m in machines for b in(2,3))
                rows.append(dict(owner=owner,CPU=[r['CPU']for r in out],PPU_reads=[r['PPU_reads']for r in out]))
            transitions.append(dict(route=[38,foreign,38],steps=rows))
            result['transitions']=transitions;checkpoint(result)
    result.update(passed=True,
        scope='Current actual C1AE00 forced-blank constructor from initialized native context, realAE0A retirement, six fail-closed hardware/readback failures, full clean retry and Ex/Bub retirement. The unchanged legacy RAM1 persistent-read-fault unwind is separately recorded. No arbitrary-corruption or savestate promise.')
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=T.ROM.read_bytes();image=Change.compose(raw)
    q=dict(parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Prince_cold_bit_reader_faults_1215']=q
    def checkpoint(stage):q.update(stage);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    checkpoint(run(raw,image,checkpoint))
    print('PRINCE_FAULTS_PASSED',q['candidate_SHA256'],flush=True)


if __name__=='__main__':main()
