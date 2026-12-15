"""Current five-stage Prince: actual retirement, readback failures and retries."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_prince_byte_restore_1215 as Change
import qualify_prince_cold_bit_reader_faults_1215 as Old

T,N,W,Base=Old.T,Old.N,Old.W,Old.Base


def equal(machines,cpus,old,new,label):
    assert all(getattr(cpus[0],v)==getattr(cpus[1],v)for v in('a','x','y','p','sp')),(label,'Public AXYP/SP')
    a,b=machines;saved=[bytes(b.ram[k][0x1fe0:0x1ff0])for k in(2,3)]
    assert all(v==new['cookie']for v in saved)
    for k in(2,3):b.ram[k][0x1fe0:0x1ff0]=old['cookie']
    try:
        diffs=[(k,i)for k in range(8)for i,(x,y)in enumerate(zip(a.ram[k],b.ram[k]))if x!=y]
        native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not diffs and not native,(label,'Initialized native/all8WRAM',diffs[:24],native[:24])
        assert(a.rawtags,a.chr_latches,a.vram,a.ppuctrl)==(b.rawtags,b.chr_latches,b.vram,b.ppuctrl)
    finally:
        for k,v in zip((2,3),saved):b.ram[k][0x1fe0:0x1ff0]=v


def run(output):
    raw=T.ROM.read_bytes();assert Change.H(raw)==Change.Build.C.INSTALLED
    image=Change.compose(raw);old,new=Change.inspect(raw),Change.inspect(image)
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),
        cold=[],warm=[],faults=[],transitions=[])
    outer['Prince_byte_restore_faults_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    with T.context(),patch.object(W,'ControllerBus',Old.Bus),patch.object(N,'Bus',Old.Bus),patch.object(N,'NesMPU',Old.CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',Old.CPU),patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi):
        machines=[];cpus=[]
        for code,info in((raw,old),(image,new)):
            m=N.fresh(dict(W.Symbols.bundle(),raw=code));Old.fields(m);c,r=Old.call(m,0xae00)
            assert c.p&1 and all(bytes(m.ram[k][0x1fe0:0x1ff0])==info['cookie']for k in(2,3))
            machines.append(m);cpus.append(c);q['cold'].append(r)
        equal(machines,cpus,old,new,'Initial typed cold')
        cpus=[]
        for m in machines:
            c,r=Old.call(m,0xae00);assert c.p&1 and not r['PPU_reads'];cpus.append(c);q['warm'].append(r)
        equal(machines,cpus,old,new,'Actual warm constructor');save()
        print('PRINCE_BYTE_FAULTS_COLD_WARM_PASSED',flush=True)
        for fault in('write-protection',(2,0),(2,0x100),(2,0x200),(3,0),(2,0x800)):
            pair=[N.fork(m)for m in machines];failed=[];retried=[]
            for m in pair:
                Old.fields(m);Old.call(m,0xae0a);assert all(m.ram[k][0x1fe0]==0 for k in(2,3))
                if fault=='write-protection':m.protection=[0,0]
                else:m.prince_fault=fault
                c,r=Old.call(m,0xae00)
                assert not c.p&1 and all(m.ram[k][0x1fe0]==0 for k in(2,3)),('Fail closed',fault,r)
                c,_=Old.call(m,0xaee2);assert not c.p&1
                failed.append(r);m.prince_fault=None;m.protection=[2,1];Old.fields(m)
                c,r=Old.call(m,0xae00);assert c.p&1;retried.append((c,r))
            assert all(failed[0][v]==failed[1][v]for v in('A','X','Y','P','SP')),(fault,'Public failure result',failed)
            equal(pair,[c for c,r in retried],old,new,('Clean retry',fault))
            q['faults'].append(dict(fault=fault,parent_failure=failed[0],candidate_failure=failed[1],
                retry=[r for c,r in retried],headers_unpublished_auth_rejected=True,clean_retry_initialized_state_exact=True))
            save();print('PRINCE_BYTE_FAULT',fault,'passed',flush=True)
        traps=[]
        for m in[N.fork(m)for m in machines]:
            Old.fields(m);Old.call(m,0xae0a);m.prince_fault=(1,0);m.prince_fault_reads=[];m.prince_fault_history=[]
            try:Old.call(m,0xae00)
            except AssertionError as error:
                assert 'Pair opcode'in str(error)and m.prince_fault_last_regs[-2:]==(188,0x1904)
                assert all(m.ram[k][0x1fe0]==0 for k in(2,3))
                traps.append(dict(last_regs=m.prince_fault_last_regs,first_fault_reads=m.prince_fault_reads,
                    headers_unpublished=True,legacy_error=str(error)))
            else:raise AssertionError('Existing permanent RAM1A000 read-fault terminal outcome changed')
        assert traps[0]['last_regs']==traps[1]['last_regs']and traps[0]['first_fault_reads']==traps[1]['first_fault_reads']
        q['legacy_private_stream_read_fault']=dict(parent=traps[0],candidate=traps[1],unchanged=True,
            scope='Existing persistent RAM1A000 fault reaches the same parent terminal unwind; not a newly repaired fail-closed path.')
        save()
        for foreign in(37,39):
            pair=[N.fork(m)for m in machines];rows=[]
            for owner in(foreign,38):
                cpus=[];out=[]
                for m in pair:
                    Old.fields(m,owner);Old.call(m,0xae0a);c,r=Old.call(m,0xae00);assert c.p&1;cpus.append(c);out.append(r)
                if owner==38:equal(pair,cpus,old,new,('Foreign retirement/reload',foreign))
                else:assert all(bytes(m.ram[k][0x1fe0:0x1ff0])!=new['cookie']for m in pair for k in(2,3))
                rows.append(dict(owner=owner,results=out))
            q['transitions'].append(dict(route=[38,foreign,38],steps=rows));save()
            print('PRINCE_BYTE_TRANSITION',foreign,'passed',flush=True)
    q.update(passed=True,scope='Actual initialized C1AE00 constructor, warm reuse, AE0A retirement, six hardware/readback failures, independent source reread failure rejection, AEE2 rejection, clean retries and genuine Excite/Bub overwrite/return. Public AXYP/SP and final initialized native/all8WRAM/PPU/CHR/maps exact modulo own16B digest. Source byte counts and CPU costs change with the encoded format and are recorded separately; no arbitrary corrupted-state promise.')
    save();print('PRINCE_BYTE_RESTORE_FAULTS_PASSED',flush=True);return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
