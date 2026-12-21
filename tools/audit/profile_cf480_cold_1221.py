"""Reached Burns CF480 transaction profile; no encoder, mutation or emulator."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import compose_cf_cold_source_fast_1215 as Fast
import study_cf_overflow_1215 as Current
import music_source_pin_1221 as Pin

H=lambda b:sha256(b).hexdigest()
Batch=Fast.Frozen.Batch
Stream=Batch.Stream


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw,installed=Pin.read();compiled=[];assemble=Stream.Z.Base.Asm.assemble
    def capture(*args,**kwargs):
        result=assemble(*args,**kwargs);compiled.append((len(result[0]),H(args[0].encode())));return result
    with patch.object(Stream.Z.Base.Asm,'assemble',capture):code,labels=Current.program()
    prefix=raw[Fast.AT:Fast.AT+512]
    assert prefix[:480]==code and len(code)==480
    assert H(raw[Fast.AT+512:Fast.AT+24576])==Fast.TAIL_SHA
    assert all(raw[at:at+16]==Fast.COOKIE for at in Fast.COOKIE_SITES)
    assert raw[1048592+925*1024:1048592+926*1024]==bytes([255])*1024
    recipe=json.loads((Pin.ROOT/'docs/qa/cf-packed-tail-lag-1214.json').read_bytes())['CF_packed_tail_recipe']
    old_cpu=Batch.Prior.CPU
    class CPU(old_cpu):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
            self.hits=Counter();self.costs=Counter();self.regions=Counter();self.calls=Counter();self.inclusive=Counter();self.exclusive=Counter();self.stack=[]
            self.runs=Counter();self.ppu=Counter();self.phases=Counter()
        def step(self):
            m=self.memory
            if not getattr(m,'cf_probe',False):return super().step()
            point=Batch.T.point(self)
            while self.stack and(point,self.sp)==self.stack[-1]['return']:
                frame=self.stack.pop();self.inclusive[frame['key']]+=self.processorCycles-frame['begin']
            kernel=m.rawtags[1]==2 and 0xa000<=self.pc<0xa1e0
            stage=(m.ram[2][Stream.BANK-Stream.ORIGIN]+1,bool(m.ram[2][Stream.MODE-Stream.ORIGIN]&128))if kernel else None
            if kernel and self.pc in(labels['PutByte'],labels['HistoryRun']):
                self.runs[stage,self.pc==labels['HistoryRun'],self.y or 256]+=1
            opcode=m[self.pc]
            if opcode==0x20 and m.rawtags[1]==2:
                target=m[self.pc+1]+256*m[self.pc+2]
                names={labels[n]:n for n in('Entry','Run','GetElias','GetEliasPost','EliasSkip','PutByte','StreamWrap','HistoryAdvance')if n in labels}
                if target in names:
                    key=(names[target],stage);self.calls[key]+=1
                    self.stack.append(dict(key=key,begin=self.processorCycles,return_=(point[0],(self.pc+3)&65535),SP=self.sp))
                    frame=self.stack[-1];frame['return']=(frame.pop('return_'),frame.pop('SP'))
            if kernel:region='kernel'
            elif point[0]==0xce and 0xce93<=self.pc<0xceec:region='resident_mount_FF'
            elif point[0]==0xce and 0xcf67<=self.pc<0xcf86:region='resident_mapper'
            else:region='other_resident_caller'
            before_reads=m.ppu_reads;before=self.processorCycles;out=super().step();cost=self.processorCycles-before
            self.hits[point]+=1;self.costs[point]+=cost;self.regions[region]+=cost
            if kernel:
                phase=next(name for bound,name in(
                    (labels['Run'],'entry_header'),(labels['Literal'],'stream_setup'),
                    (labels['Copy'],'literal_control'),(labels['NewOffset'],'history_control'),
                    (labels['Success'],'offset_control'),(labels['EliasLoop'],'stream_exit'),
                    (labels['StreamWrap'],'elias_bits'),(labels['PutByte'],'source_wrap'),
                    (labels['HistoryRun'],'literal_transfer'),(labels['HistoryBad'],'history_transfer'),
                    (labels['PutExit'],'history_failure'),(Stream.DIRECTORY,'literal_finish'))if point[1]<bound)
                self.phases[phase,stage]+=cost
            if m.ppu_reads!=before_reads:self.ppu[(region,stage)]+=m.ppu_reads-before_reads
            if self.stack:self.exclusive[self.stack[-1]['key']]+=cost
            return out
    with patch.object(Batch.Prior,'CPU',CPU):memory,c,row=Batch.one(raw,labels)
    payload=bytearray(b''.join(memory.ram[1:4]));payload[8192+0x1fe0:8192+0x1ff0]=bytes(16)
    assert H(payload)==recipe['candidate_payload_SHA256']
    assert memory.ram[2][:1280]==bytes([255])*1280
    assert bytes(memory.ram[2][0x1fe0:0x1ff0])==Fast.COOKIE
    from py65.disassembler import Disassembler
    flat=[0]*65536;flat[0xa000:0xa200]=prefix;d=Disassembler(Stream.Z.Base.NesMPU(memory=flat));instructions={};pc=0xa000
    while pc<0xa1e0:
        n,text=d.instruction_at(pc);instructions[pc]=text;pc+=n
    hot=[dict(tag=tag,pc=pc,text=instructions.get(pc,''),hits=c.hits[tag,pc],cycles=n)for(tag,pc),n in c.costs.most_common(40)]
    runrows=[dict(stage=list(stage),history=history,length=length,count=n)for(stage,history,length),n in sorted(c.runs.items())]
    calls=[dict(name=name,stage=stage,calls=n,inclusive=c.inclusive[name,stage],exclusive=c.exclusive[name,stage])for(name,stage),n in c.calls.items()]
    result=dict(passed=True,profile_only=True,implementation=False,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),installed_input_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),
        CF480_source_SHA256=H(Path(Current.__file__).read_bytes()),prefix_SHA256=H(prefix),archive_SHA256=H(raw[Fast.AT:Fast.AT+15360]),
        protected_CHR=dict(body950_957=H(raw[1048592+950*1024:1048592+958*1024]),shot958=H(raw[1048592+958*1024:1048592+959*1024]),
            DK_Mini959_968=H(raw[1048592+959*1024:1048592+969*1024]),page925_allFF=True),
        called_entry=[115,0xbf38],character='BURNS',actual_transaction=row,total_cycles=c.processorCycles,
        exclusive_regions=dict(c.regions),PPU_reads_by_region_stage=[dict(region=r,stage=s,reads=n)for(r,s),n in c.ppu.items()],
        exclusive_kernel_phases=[dict(phase=p,stage=s,cycles=n)for(p,s),n in c.phases.items()],
        hot_instructions=hot,calls=calls,PutByte_runs=runrows,labels=labels,
        exact_payload_cookie_FF_restore=True,actual_final_payload_SHA256=H(payload),
        byte_budget=dict(code=[0xa000,0xa1e0,480],code_used=compiled[-1][0],code_spare=480-compiled[-1][0],assembled_source_SHA256=compiled[-1][1],prefix=512,
            directory_state_init=[0xa1e0,0xa200,32],temporary_RAM2=[0xc000,0xc500,1280],
            archive_bytes=14975,archive_capacity=15360,archive_unused_reserved=385),
        timing_correction='LocalCE=6, globalcycle table untouched.',
        scope='Actual current resident115BF38 Burns cold transaction on normalizedA146. No new kernel, source extraction, codec generation or native frame claim.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF480_cold_profile_1221']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/cf480-cold-profile-1221.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('CF480_PROFILE',c.processorCycles,dict(c.regions),row,flush=True)


if __name__=='__main__':main()
