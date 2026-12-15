"""Full current typed Prince cold worker and initialized-state comparison."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_prince_cold_bit_reader_1215 as Change
import check_prince_cold_header_compact_1130 as Cold
import study_cf_main_hot_lag_1214 as Profile
import qualify_empty_actor_music_m0_1214 as Current

T,N,W=Profile.Main.T,Cold.N,Cold.W
ROOT=Path(__file__).resolve().parents[2]


class Transport(Cold.Transport):
    def __init__(self,*args):
        super().__init__(*args);self.total_cycles=0;self.decoder_returns=[];self.post_writes={};self.post_reads=[];self.post_count=0
    def step(self,c):
        m=c.memory
        if self.active and(c.pc,c.sp)==self.active['ret']:
            self.decoder_returns.append(dict(stream=self.active['index'],AXYP_SP=[c.a,c.x,c.y,c.p,c.sp],
                private_E6_E7_E8=list(m.ram[2][0xe6:0xe9]),private_tail_SHA256=Change.H(m.ram[2][0xe0:0x100])))
        super().step(c)


class Bus(Cold.Bus,Profile.Bus64):
    def __init__(self,*args,**kwargs):self.prince_point=None;super().__init__(*args,**kwargs)
    def private_offset(self,at):
        if isinstance(at,int)and 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            if not tag&128 and tag&7==2:return at&8191
    def __getitem__(self,at):
        value=super().__getitem__(at);monitor=Cold.monitor
        if monitor and len(monitor.completed)==4:
            offset=self.private_offset(at)
            if offset in(0xe6,0xe7,0xe8)and offset not in monitor.post_writes and len(monitor.post_reads)<24:
                monitor.post_reads.append(dict(offset=offset,value=value,point=self.prince_point))
        return value
    def __setitem__(self,at,value):
        monitor=Cold.monitor
        if monitor and len(monitor.completed)==4:
            offset=self.private_offset(at)
            if offset in(0xe6,0xe7,0xe8)and offset not in monitor.post_writes:
                monitor.post_writes[offset]=dict(value=value&255,point=self.prince_point,step=monitor.steps)
        return super().__setitem__(at,value)


class CPU(Current.CurrentAuditCPU):
    def step(self):
        monitor=Cold.monitor;m=self.memory
        if monitor:monitor.step(self)
        m.prince_point=T.point(self);before=self.processorCycles
        result=super().step()
        if monitor:monitor.total_cycles+=self.processorCycles-before
        return result


class LongCold:
    def run(self,c,stop):
        for _ in range(8000000):
            if(c.pc,c.sp)==stop:return
            assert c.memory[c.pc],('Current Prince cold BRK',T.point(c),c.sp)
            c.step()
        raise AssertionError(('Current Prince complete cold bound',T.point(c),c.sp))


def cold(raw):
    old_transport=Cold.Transport;tracker=[]
    class Keep(Transport):
        def __init__(self,*args):super().__init__(*args);tracker.append(self)
    with T.context(),patch.object(Cold,'Bus',Bus),patch.object(Cold,'CPU',CPU),patch.object(Cold,'Transport',Keep),\
         patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
         patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi),patch.object(Cold.E,'Cold',LongCold),patch.object(Cold.C,'inspect',Change.inspect):
        model,receipt=Cold.cold_seed(raw)
    assert len(tracker)==1
    trace=tracker[0]
    receipt.update(total_source_CPU_cycles=trace.total_cycles,decoder_returns=trace.decoder_returns,
        post_decoder_private_first_writes=trace.post_writes,private_reads_before_first_write=trace.post_reads,
        final_private_E6_E7_E8=list(model.ram[2][0xe6:0xe9]),eight_physical_WRAM_banks=len(model.ram))
    assert len(model.ram)==8 and len(trace.completed)==4
    return model,receipt


def compare(a,b,old,new):
    original=tuple(bytes(b.ram[bank][0x1fe0:0x1ff0])for bank in(2,3))
    for bank in(2,3):b.ram[bank][0x1fe0:0x1ff0]=old['cookie']
    try:
        ranges=((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))
        diffs=[i for start,end in ranges for i in range(start,end)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        banks=[dict(bank=bank,differences=[i for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y][:32])for bank in range(8)if a.ram[bank]!=b.ram[bank]]
        assert not diffs and not banks,('Complete initialized native/WRAM state',diffs[:32],banks)
        assert a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.vram==b.vram and a.ppuctrl==b.ppuctrl
        assert a.ppu_log==b.ppu_log and a.ppu_reads==b.ppu_reads
        assert not a.blocked and not b.blocked
    finally:
        for bank,value in zip((2,3),original):b.ram[bank][0x1fe0:0x1ff0]=value
    assert all(value==new['cookie']for value in original)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Current.P.Main.T.ROM.read_bytes();image=Change.compose(raw);old,new=Change.inspect(raw),Change.inspect(image)
    assert Change.inverse(image)==raw and Change.compose(image)==image
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,source_qualified=False,
        header_bytes=len(old['header_bytes']),owned_carrier_pages=list(Change.PAGES),packed_lengths=list(map(len,old['packed'])),decoded_lengths=list(map(len,old['chunks'])),cold=[])
    outer['Prince_cold_bit_reader_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    machines=[]
    for label,code in(('parent',raw),('candidate',image)):
        model,row=cold(code);machines.append(model);row['label']=label;q['cold'].append(row);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('PRINCE_FULL_COLD '+json.dumps(row,separators=(',',':')),flush=True)
    compare(*machines,old,new);q['complete_initialized_state_equal']=True
    q['cycles_saved']=q['cold'][0]['total_source_CPU_cycles']-q['cold'][1]['total_source_CPU_cycles']
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('PRINCE_COLD_COMPARE',q['cycles_saved'],flush=True)


if __name__=='__main__':main()
