"""Scoped carry and stack proof for the bounded match-X revision."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,json,traceback
import music_source_pin_1221 as Input
import study_prince_match_stack_1221 as C
import qualify_prince_y_cursor_1221 as YQ

Base,Cold,T,H=YQ.Base,YQ.Cold,YQ.T,YQ.H
READERS={0x08,0x90,0xb0,0x69,0x65,0x75,0x6d,0x7d,0x79,0x61,0x71,
    0xe9,0xe5,0xf5,0xed,0xfd,0xf9,0xe1,0xf1,0x2a,0x26,0x36,0x2e,0x3e,0x6a,0x66,0x76,0x6e,0x7e}
WRITERS={0x18,0x38,0xc9,0xc5,0xd5,0xcd,0xdd,0xd9,0xc1,0xd1,0xe0,0xe4,0xec,0xc0,0xc4,0xcc,
    0x0a,0x06,0x16,0x0e,0x1e,0x4a,0x46,0x56,0x4e,0x5e,0x28,0x40}


def cold(image,child=False):
    labels=C.program()['labels'];counts=Counter();calls=Counter();kills=Counter();returns=[]
    proof=dict(match_fault_targets={});taints=[]
    class Bus(Base.Bus):
        def __init__(self,*args,**kwargs):
            self.match_retired=set();self.match_instruction=None;super().__init__(*args,**kwargs)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if self.match_instruction and isinstance(at,int)and at in self.match_retired:
                pc,sp=self.match_instruction
                assert at>0x100+sp,('Retired saved-X stack read before rewrite',hex(at),hex(pc),sp)
            return value
        def __setitem__(self,at,value):
            if isinstance(at,int)and at in self.match_retired:self.match_retired.remove(at);counts['retired_slots_rewritten']+=1
            return super().__setitem__(at,value)
    class Transport(C.Parent.Parent.I.Transport):
        def decoder(self,c):
            super().decoder(c)
            if self.active['index']!=2:assert c.y==c.memory[3]==self.active['dst']&255==0
        def step(self,c):
            if self.active and(c.pc,c.sp)==self.active['ret']:
                m=c.memory;tail=bytes(m.ram[2][0xe0:0x100])
                if child and self.active['index']!=2:
                    assert tail[:6]==C.program()['tail'];tail=bytes.fromhex('686868681860')+tail[6:]
                returns.append(dict(stream=self.active['index'],AXYP_SP=[c.a,c.x,c.y,c.p,c.sp],
                    live_stack=list(m[at]for at in range(0x101+c.sp,0x200)),normalized_private_tail_SHA256=H(tail)))
            return super().step(c)
    class CPU(YQ.TimedCPU):
        def step(self):
            m=self.memory;mon=Cold.monitor;pc=self.pc
            active=child and mon and mon.active and m.rawtags[2]==2
            if active and mon.active['index']==2:
                assert not 0xc26a<=pc<0xc2ba,'Retired helper reached in final state'
            if active and mon.active['index']!=2:
                a=mon.active;watch=getattr(m,'match_get',None)
                if watch and(pc,self.sp)==watch['return']:
                    assert (self.x,self.y,self.p&1)==(watch['X'],watch['Y'],watch['C']),('Temporary GetByte XY/C',watch,T.regs(self))
                    taints.append(watch['caller']);m.match_get=None;counts['GetByte_returns']+=1
                if taints:
                    op=m[pc]
                    if op in READERS:
                        assert pc==labels['SharedOffsets']+9 and op==0x90,('Changed GetByte C reached unintended reader',hex(pc),hex(op),taints)
                        assert self.p&1==m.match_entry_carry
                        for caller in taints:kills[(caller,pc,op,'intended_offset_class')]+=1
                        taints.clear()
                    elif op in WRITERS:
                        for caller in taints:kills[(caller,pc,op,'overwritten')]+=1
                        taints.clear()
                if pc==0xc0a9:
                    assert not getattr(m,'match_get',None)
                    ret=(m[0x101+self.sp]+256*m[0x102+self.sp]+1)&65535
                    caller=ret-3;assert [m[caller+i]for i in range(3)]==[0x20,0xa9,0xc0]
                    m.match_get=dict(X=self.x,Y=self.y,C=self.p&1,caller=caller,**{'return':(ret,self.sp+2)})
                    calls[caller]+=1;counts['GetByte_calls']+=1
                if pc==labels['Match']:
                    assert self.p&1;m.match_entry_carry=1;counts['short_matches']+=1
                if pc==labels['Long']:
                    assert self.p&1;m.match_entry_carry=0;counts['long_matches']+=1
                if pc==labels['SharedOffsets']:
                    assert self.p&1==m.match_entry_carry;counts['shared_entries']+=1
                if pc==labels['SaveMatchX']:
                    assert not getattr(m,'match_frame',None)
                    m.match_frame=dict(X=self.x,SP=self.sp,slot=0x100+self.sp)
                if pc==labels['SaveMatchX']+2:
                    frame=m.match_frame
                    assert self.sp==frame['SP']-1 and m[frame['slot']]==frame['X']
                    counts['genuine_saved_X_frames']+=1
                if pc==labels['Copy']:
                    left=m[labels['MatchLeft']]
                    assert m.match_frame and 1<=left<=146 and 0<=self.x<146 and left+self.x<=146
                    assert m[3]==0 and self.y==a['writes']&255 and m[4]==(a['dst']+a['writes'])>>8
                    counts['matched_bytes']+=1
                if pc==labels['InlineCompare']:
                    destination=a['dst']+a['writes']-1
                    spec=[a['index'],m.rawtags[(destination-0x8000)//8192],destination&8191]
                    targets=proof['match_fault_targets'].setdefault(str(a['index']),{})
                    targets.setdefault('first',spec);targets['last']=spec
                    if destination&255==255:targets.setdefault('page_end',spec)
                if pc==labels['RestoreMatchX']+2:
                    frame=m.match_frame
                    assert(self.x,self.sp)==(frame['X'],frame['SP'])
                    m.match_retired.add(frame['slot']);m.match_frame=None;counts['exact_X_SP_restores']+=1
                if pc==0xc0c8:counts['out_of_line_PutByte']+=1
            m.match_instruction=(pc,self.sp)if child else None
            try:return super().step()
            finally:m.match_instruction=None
    with patch.object(Base,'CPU',CPU),patch.object(Base,'Bus',Bus),patch.object(Base,'Transport',Transport),\
        patch.object(Base.Change,'inspect',C.inspect),patch.object(Cold.C,'compatibility',C.Parent.Codec.Build.compatibility):
        model,row=Base.cold(image)
    proof.update(counts=dict(counts),GetByte_callers=dict(calls),
        carry_first_uses=[dict(caller=c,PC=pc,opcode=op,kind=kind,count=n)for(c,pc,op,kind),n in sorted(kills.items())],
        decoder_returns=returns,inactive_saved_X_never_read_before_rewrite=True)
    if child:
        assert counts['GetByte_calls']==counts['GetByte_returns']==sum(kills.values())==14666 and not taints
        assert counts['genuine_saved_X_frames']==counts['exact_X_SP_restores']==counts['shared_entries']==1559
        assert counts['matched_bytes']==7596 and counts['out_of_line_PutByte']==10729
    return model,dict(cold=row,proof=proof)


def run(a):
    raw,installed=Input.read();parent=C.Parent.compose(raw);image=C.compose(parent)
    path=a.output/'receipt.json';outer=json.loads(path.read_text());q=outer.setdefault('stack_revision',{})
    q.update(source_only=True,Mesen=False,ROM_files=0,installed=False,source_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(parent),candidate_SHA256=H(image),installed_input_SHA256=installed)
    def save():path.write_text(json.dumps(outer,indent=2)+'\n')
    try:
        p=C.program();old,new=C.inspect(parent),C.inspect(image);ad,bd=map(C.P.Packet.carrier,(parent,image))
        assert old['packed']==new['packed']and old['rows']==new['rows']and old['chunks']==new['chunks']
        restore=len(old['header_bytes'])+sum(len(old['packed'][i])for i in(0,3,1))
        assert ad[restore:restore+254]==bd[restore:restore+254]
        assert C.inverse(image,parent)==parent
        q['layout']=dict(passed=True,main_bytes=169,helper_used=80,source_wrap=0xc2c0,no_new_lease=True,
            temporary_GetByte_EOR_C0B8=True,normal_adapter_bytes=11,common_failure_tail_bytes=6,
            literal_final254_decoder=True,labels=p['labels'],rejected_history_preserved=bool(outer.get('rejection')))
        save();print('PRINCE_MATCH_STACK_LAYOUT',H(image),flush=True)
        if a.stage=='whole':
            before,x=cold(parent);after,y=cold(image,True)
            Base.compare(before,after,C.inspect(parent),C.inspect(image))
            assert x['proof']['decoder_returns']==y['proof']['decoder_returns']
            q['whole']=dict(passed=True,parent=x,child=y,complete_native8WRAM_PPU_CHR_maps_equal=True,
                all_four_public_returns_live_stack_and_normalized_private_tail_exact=True,
                cycles_saved=x['cold']['total_source_CPU_cycles']-y['cold']['total_source_CPU_cycles'])
            print('PRINCE_MATCH_STACK_WHOLE',q['whole']['cycles_saved'],y['proof']['counts'],flush=True)
        q.pop('failure',None);save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--stage',choices=('layout','whole'),default='layout');run(p.parse_args())
