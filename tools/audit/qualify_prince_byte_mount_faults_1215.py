"""Actual fifth Stage partial-copy/readback rejection and clean typed retries."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_prince_byte_restore_1215 as Change
import qualify_prince_cold_bit_reader_faults_1215 as Old

T,N,W,Base=Old.T,Old.N,Old.W,Old.Base
H=lambda b:sha256(b).hexdigest()
CODE,MOVE,_=Change.Build.worker()
DATA_OP=0xc100+CODE.index(bytes.fromhex('9103d103'))
FAILED=0xc100+CODE.index(bytes.fromhex('68681860'))
CONFIG_INDEX=MOVE(0xc210)


class Bus(Base.Bus):
    def mount_context(self):
        return self.rawtags[2]==2 and self.ram[2][CONFIG_INDEX&8191]==32
    def __getitem__(self,at):
        value=super().__getitem__(at);fault=getattr(self,'mount_fault',None)
        if fault and isinstance(at,int)and fault[0]=='readback'and at==0xc000+fault[1]and self.mount_context():
            if self.prince_point in((2,DATA_OP),(2,DATA_OP+2))and self.ram[2][DATA_OP&8191]==0xd1:
                self.mount_fault_reads+=1;return value^1
        return value
    def __setitem__(self,at,value):
        fault=getattr(self,'mount_fault',None)
        if fault and isinstance(at,int)and fault[0]=='partial-copy'and at==0xc000+fault[1]and self.mount_context():
            if self.prince_point==(2,DATA_OP)and self.ram[2][DATA_OP&8191]==0x91:
                self.mount_fault_writes+=1;value^=1
        return super().__setitem__(at,value)


class CPU(Base.CPU):
    def step(self):
        m=self.memory;point=T.point(self)
        if getattr(m,'mount_watch',False):
            if point==(2,0xc000):m.mount_decoder_entries+=1
            if point==(2,FAILED):m.mount_failure_entries+=1
            if(m.mount_fault_reads or m.mount_fault_writes)and point[0]==2 and 0xc000<=point[1]<0xc100:
                m.mount_decoder_after_fault.append(point)
        return super().step()


def watch(m,fault):
    m.mount_fault=fault;m.mount_fault_reads=0;m.mount_fault_writes=0;m.mount_decoder_entries=0
    m.mount_failure_entries=0;m.mount_decoder_after_fault=[];m.mount_watch=True


def compare_actor(a,b,label):
    differences=[(bank,i)for bank in range(1,8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
    assert not differences,(label,'All7 actor/music WRAM',differences[:24])
    assert(a.rawtags,a.chr_latches,a.vram,a.ppuctrl)==(b.rawtags,b.chr_latches,b.vram,b.ppuctrl),label


def run(output):
    raw=Base.T.ROM.read_bytes();assert H(raw)==Change.Build.C.INSTALLED
    image=Change.compose(raw);info=Change.inspect(image)
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(Change.__file__).read_bytes()),
        fifth_stage=dict(DataOp=DATA_OP,StageFailed=FAILED,ConfigIndex=CONFIG_INDEX,row=32),rows=[])
    outer['Prince_byte_mount_faults_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi):
        model=N.fresh(dict(W.Symbols.bundle(),raw=image));Old.fields(model);watch(model,None)
        c,initial=Old.call(model,0xae00)
        assert c.p&1 and model.mount_decoder_entries==4
        assert all(bytes(model.ram[b][0x1fe0:0x1ff0])==info['cookie']for b in(2,3))
        q['initial_typed_cold']=initial;save()
        control=N.fork(model);Old.fields(control);Old.call(control,0xae0a);watch(control,None)
        c,clean=Old.call(control,0xae00);assert c.p&1
        for kind,offset in(('partial-copy',0),('partial-copy',0xfd),('readback',0),('readback',0xaa),('readback',0xec),('readback',0xfd)):
            m=N.fork(model);Old.fields(m);Old.call(m,0xae0a)
            assert all(m.ram[b][0x1fe0]==0 for b in(2,3))
            watch(m,(kind,offset));c,failure=Old.call(m,0xae00)
            assert not c.p&1 and all(m.ram[b][0x1fe0]==0 for b in(2,3)),('Fifth mount fails closed',kind,offset)
            assert m.mount_failure_entries==1 and m.mount_decoder_entries==3
            assert not m.mount_decoder_after_fault,('No partially mounted decoder executes',kind,offset,m.mount_decoder_after_fault)
            assert m.mount_fault_reads+m.mount_fault_writes>0
            events=dict(reads=m.mount_fault_reads,writes=m.mount_fault_writes,StageFailed=m.mount_failure_entries,
                successful_decoders_before_failure=m.mount_decoder_entries,no_decoder_execution_after_fault=True)
            a,auth=Old.call(m,0xaee2);assert not a.p&1
            m.mount_fault=None;Old.fields(m);watch(m,None)
            c,retry=Old.call(m,0xae00);assert c.p&1
            assert all(bytes(m.ram[b][0x1fe0:0x1ff0])==info['cookie']for b in(2,3))
            compare_actor(control,m,(kind,offset,'clean retry'))
            q['rows'].append(dict(kind=kind,offset=offset,passed=True,events=events,failure=failure,
                auth_rejected=True,headers_unpublished_on_failure=True,clean_retry=retry,
                clean_retry_actor_music_PPU_maps_exact=True));save()
            print('PRINCE_BYTE_MOUNT_FAULT',kind,hex(offset),'passed',flush=True)
    q.update(passed=True,scope='Actual C1AE00 constructor and AE0A retirement on current initialized typed context. Fifth row partial writes and both fresh-PPU compare reads fail through original PLA/PLA/CLC/RTS StageFailed directly to resident caller; no BCC assumption. All254B must verify before the fourth/final state decoder executes. Six clean retries preserve actor/music/PPU/maps. Other fault/IRQ/NMI gates separate.')
    save();print('PRINCE_BYTE_MOUNT_FAULTS_PASSED',len(q['rows']),flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args();run(args.output)
