"""Read-only temporal comparison of genuine pending constructors.

No memory values are changed for comparison. Both clocks use the real CE6
timing table privately; source elapsed quanta are not native elapsed frames.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_context_quota92_1221 as C
import study_jay_menu_deadline_1215 as D
import qualify_jay_quota_reset_1215 as Q

S=Q.S;H=lambda b:sha256(b).hexdigest()


def run(output,name):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    BaseBus,BaseCPU=S.Bus,S.Current.CPU
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw);self.clock_writes={0x34:[],0xd1:[]};self.clock_reads={};self.followup=False;self.scratch_first_access={}
        def __setitem__(self,at,value):
            if at in(0,1,3)and self.followup and at not in self.scratch_first_access:self.scratch_first_access[at]=('write',self.jay_point,value)
            if isinstance(at,int)and 0x8000<=at<0x10000 and self.rawtags[(at-0x8000)//8192]==2 and at&8191 in self.clock_writes and getattr(self,'jay_after',False):
                point=self.jay_point;pc=point[1]
                rows=self.clock_writes[at&8191]
                rows.append(dict(point=point,instruction_context=bytes(self[pc-3:pc+4]).hex(),value=value,clock=list.__getitem__(self,14)))
                del rows[:-8]
            return super().__setitem__(at,value)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if isinstance(at,int)and at in(0,1,3)and self.followup and at not in self.scratch_first_access:self.scratch_first_access[at]=('read',self.jay_point,value)
            if isinstance(at,int)and 0x8000<=at<0x10000 and self.rawtags[(at-0x8000)//8192]==2 and at&8191 in(0x34,0xd1)and getattr(self,'jay_after',False):
                point=self.jay_point;pc=point[1];key=str((at&8191,*point))
                if key not in self.clock_reads:
                    self.clock_reads[key]=dict(point=point,target_offset=at&8191,instruction_context=bytes(super().__getitem__(slice(pc-3,pc+4))).hex(),value=value,clock=list.__getitem__(self,14))
            return value
    class Clock(BaseCPU):
        cycletime=list(BaseCPU.cycletime);cycletime[0xce]=6
        def step(self):
            if isinstance(self.memory,Bus):self.memory.jay_point=S.T.point(self)
            return super().step()
    with patch.object(S.T,'ROM',Input),patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',Clock):
        a,ra=Q.source(D,name);b,rb=Q.source(C,name)
        _,_,old=D.reference();_,_,new=C.reference()
        image=C.compose(raw);assert C.inverse(image,raw)==raw
    for m,info in((a,old),(b,new)):
        assert all(bytes(m.ram[bank][0x1fe0:0x1ff0])==info['cookie']for bank in(1,2,3))
    delta=rb['result']['quanta']-ra['result']['quanta'];ca,cb=(list.__getitem__(m,14)for m in(a,b))
    assert cb==(ca+delta)&255
    wram=[(bank,at,x,y)for bank in range(8)for at,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))
        if x!=y and not(bank==1 and 0x1800<=at<0x1fe0)and not(bank in(1,2,3)and 0x1fe0<=at<0x1ff0)]
    for bank,at,x,y in wram:assert(bank,at)in((2,0x34),(2,0xd1))and(x,y)==(ca,cb),wram
    ages=[]
    if name=='JAY MCCRAY':
        for m,clock in((a,ca),(b,cb)):
            ages.append({hex(at):(clock-m.ram[2][at])&255 for at in(0x34,0xd1)})
            assert ages[-1]=={'0x34':0,'0xd1':0}
            for at,rows in m.clock_writes.items():
                assert rows and all(r['value']==r['clock']for r in rows),(at,rows)
                # Exact executed writer is LDA zp FrameCounter; STA target.
                assert all(bytes.fromhex(r['instruction_context'])[1:3]==bytes((0xa5,14))and bytes.fromhex(r['instruction_context'])[3]==0x8d for r in rows)
    else:assert not wram and all(m.ram[2][at]==0 for m in(a,b)for at in(0x34,0xd1))
    native=[(at,list.__getitem__(a,at),list.__getitem__(b,at))for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for at in range(lo,hi)if list.__getitem__(a,at)!=list.__getitem__(b,at)]
    tail=[r for r in native if r[0]!=14]
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['SMC_quota92_current_comparison_diagnostic']=dict(name=name,parent_clock=ca,child_clock=cb,
        genuine_Main_quanta_delta=delta,WRAM_differences=wram,native_differences=native,relative_ages=ages,
        queue_head_and_offset=[[m[i]for i in(0x4ae,0x4af)]for m in(a,b)],
        actual_post_ready_writers=[m.clock_writes for m in(a,b)],actual_post_ready_readers=[m.clock_reads for m in(a,b)])
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    initial_native=list(native)
    if tail:
        # Preserve real clock phase and the active palette packet. Consume it
        # through an actual next Main's preceding normal NMI, not by editing
        # state. At this reached pair only the parent is on ColorRotation's
        # native eighth-frame producer; the following update is off that phase.
        assert ca&7==0 and cb&7!=0
        assert bytes(a[0x4af:0x4b7])==bytes.fromhex('3f0c040f27170f00')and a[0x4ae]==7
        assert b[0x4ae]==b[0x4af]==0
        for m in(a,b):m.followup=True
        with patch.object(S.T,'ROM',Input),S.T.context(),patch.object(S.N,'NesMPU',Clock),patch.object(S.T.Q.P.O.UI.F,'NesMPU',Clock),patch.object(S.T.B.Profile,'normal_nmi',S.Profile.normal_nmi):
            followup=[[S.T.B.main_step(m,0,S.T.Q.P.E.Cold())for m in(a,b)]for _ in range(2)]
        assert all(m.scratch_first_access[at][0]=='write'for m in(a,b)for at in(0,1,3)),[m.scratch_first_access for m in(a,b)]
        native=[(at,list.__getitem__(a,at),list.__getitem__(b,at))for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for at in range(lo,hi)if list.__getitem__(a,at)!=list.__getitem__(b,at)]
        tail=[r for r in native if r[0]!=14]
        outer['SMC_quota92_current_comparison_diagnostic']['following_real_Main']=dict(cycles=followup,scratch_first_access=[m.scratch_first_access for m in(a,b)],native_differences=native,
            queue_head_and_offset=[[m[i]for i in(0x4ae,0x4af)]for m in(a,b)],PPU_CHR_maps_equal=(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl))
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        assert all((list.__getitem__(m,14)-m.ram[2][at])&255==0 for m in(a,b)for at in(0x34,0xd1))if name=='JAY MCCRAY'else True
        final_wram=[(bank,at,x,y)for bank in range(8)for at,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))
            if x!=y and not(bank==1 and 0x1800<=at<0x1fe0)and not(bank in(1,2,3)and 0x1fe0<=at<0x1ff0)]
        assert all((bank,at)in((2,0x34),(2,0xd1))and(x,y)==(list.__getitem__(a,14),list.__getitem__(b,14))for bank,at,x,y in final_wram),final_wram
    if tail:
        assert [a[i]for i in(0x4ae,0x4af)]==[b[i]for i in(0x4ae,0x4af)]==[0,0]
        assert all(0x4b0<=r[0]<0x503 for r in tail),tail
    assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
    assert [r['AXYP_SP'][:5]for r in ra['result']['public_return']]==[r['AXYP_SP'][:5]for r in rb['result']['public_return']]
    assert ra['result']['output_SHA256']==rb['result']['output_SHA256']==H(new['decoded'])
    row=dict(name=name,parent_result=ra['result'],child_result=rb['result'],parent_clock=ca,child_clock=cb,
        genuine_Main_quanta_delta=delta,WRAM_differences=wram,native_differences=native,relative_ages=ages,initial_native_differences=initial_native,
        actual_post_ready_writers=[m.clock_writes for m in(a,b)],actual_post_ready_readers=[m.clock_reads for m in(a,b)],continuation=outer['SMC_quota92_current_comparison_diagnostic'].get('following_real_Main'),
        initialized_8WRAM_public_AXYP_SP_PPU_CHR_maps_match_with_explicit_temporal_contract=True)
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=outer.setdefault('SMC_quota92_temporal_contract',dict(source_only=True,Mesen=False,ROM_files=0,installable=False,rows=[]))
    q.update(candidate_SHA256=H(image),component_SHA256=H(Path(C.__file__).read_bytes()),harness_SHA256=H(Path(__file__).read_bytes()),installed_SHA256=installed)
    q['rows'].append(row);q['complete']=len(q['rows'])==2
    q['scope']='Read-only comparison. Cookie headers verified separately, owned retired context excluded. Only real elapsed FrameCounter delta and exact same-clock Jay epochs may differ; inactive zero-head VRAM queue tail is conditionally allowed. No state normalization.'
    outer['SMC_context_quota92_diagnostic']['strict_comparison']='Absolute stamp comparison differs as expected under21 fewer genuine Main quanta; exact relative ages0 verified by current pending temporal-contract rows. No memory values patched.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert H(D.ROM.read_bytes())==installed
    print('QUOTA92_CLOCK',name,ca,cb,delta,wram,ages,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--name',required=True,choices=('JAY MCCRAY','STEVE HERMANN'))
    a=p.parse_args();run(a.output,a.name)
