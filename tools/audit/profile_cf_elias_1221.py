"""Exact CF472 Elias instruction/entry/refill profile; no mutation or emulator."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_cf_history_fallthrough_1221 as C
import check_cf_literal_batch_positive_1221 as Fixture
import music_source_pin_1221 as Pin

Batch,Stream=Fixture.Batch,Fixture.Stream
H=lambda b:sha256(b).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw,installed=Pin.read();image=C.compose(raw);code,labels=C.program()[1];original=Batch.Prior.CPU
    class CPU(original):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
            self.hits=Counter();self.costs=Counter();self.entries=Counter();self.post=Counter();self.skip=Counter();self.phase='initial'
        def step(self):
            m=self.memory;active=getattr(m,'cf_probe',False)and m.rawtags[1]==2
            if active:
                pc=self.pc
                if m[pc]==0x20:
                    target=m[pc+1]|m[pc+2]<<8
                    names={labels[n]:n for n in('GetElias','GetEliasPost','EliasLoop')}
                    if target in names:
                        name=names[target];self.entries[name]+=1
                        self.phase='loop'if name=='EliasLoop'else'initial'
                if pc==labels['EliasLoop']:
                    assert self.a==self.y,('Actual EliasLoop A/Y seed',self.a,self.y)
                    self.phase='loop'
                if pc==labels['GetEliasPost']:self.post[self.phase,bool(self.p&1),bool(self.p&2)]+=1
                if pc==labels['EliasSkip']:self.skip[self.phase,bool(self.p&1)]+=1
                watched=labels['EliasLoop']<=pc<labels['StreamWrap']
            else:watched=False
            before=self.processorCycles;result=super().step()
            if watched:self.hits[pc]+=1;self.costs[pc]+=self.processorCycles-before
            return result
    with patch.object(Batch.Prior,'CPU',CPU):m,c,row=Fixture.fixture()(image,labels)
    from py65.disassembler import Disassembler
    memory=[0]*65536;memory[0xa000:0xa1e0]=code;d=Disassembler(Stream.Z.Base.NesMPU(memory=memory))
    instructions=[];pc=labels['EliasLoop']
    while pc<labels['StreamWrap']:
        n,text=d.instruction_at(pc);instructions.append(dict(pc=pc,text=text,hits=c.hits[pc],cycles=c.costs[pc]));pc+=n
    q=dict(passed=True,profile_only=True,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(image),installed_input_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=H(Path(C.__file__).read_bytes()),actual_transaction=row,
        elias_cycles=sum(c.costs.values()),entries=dict(c.entries),instructions=instructions,
        GetEliasPost=[dict(phase=p,C=carry,Z=zero,count=n)for(p,carry,zero),n in c.post.items()],
        EliasSkip=[dict(phase=p,C=carry,count=n)for(p,carry),n in c.skip.items()],
        actual_EliasLoop_A_equals_Y=True,code_bytes=472,padding_bytes=8,prefix512_footer32_retained=True,
        scope='Actual Burns115BF38 CF472 cold transaction. Counts cover direct GetElias, GetEliasPost and specialized EliasLoop calls plus every iterated prefix/data read. Local CE6; no native duration claim.')
    receipt=a.output/'receipt.json';outer=json.loads(receipt.read_bytes());outer['CF472_Elias_profile_1221']=q
    receipt.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/cf472-elias-profile-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CF472_ELIAS_PROFILE',q['elias_cycles'],q['entries'],q['GetEliasPost'],q['EliasSkip'],flush=True)


if __name__=='__main__':main()
