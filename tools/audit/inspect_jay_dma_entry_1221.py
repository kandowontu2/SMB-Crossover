"""Inspect the existing DMA function/caller; never patch E000 or game state."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import music_source_pin_1221 as Pin
import study_jay_context_smc16_1221 as C
import qualify_jay_quota_reset_1215 as Q
S=Q.S;H=lambda b:sha256(b).hexdigest()

def run(output):
    raw,installed=Pin.read();off=lambda bank,pc:16+bank*8192+(pc&8191)
    m0=[0]*65536;m0[0xe000:]=raw[off(127,0xe000):off(127,0xe000)+8192]
    dis=Disassembler(MPU(memory=m0));pc=0xe000;body=[]
    while pc<0xe100:
        n,t=dis.instruction_at(pc);body.append(dict(PC=pc,bytes=bytes(m0[pc:pc+n]).hex(),instruction=t));pc+=n
        if t=='RTS':break
    assert body[0]['bytes']=='a902'and body[1]['bytes']=='8d1440'and body[-1]['instruction']=='RTS'
    call_candidates=[]
    for bank in range(128):
        p=raw[16+bank*8192:16+(bank+1)*8192]
        for at in range(8190):
            if p[at:at+3]==bytes.fromhex('2000e0'):call_candidates.append((bank,at|0xe000))
    samples=[];groups=Counter();watch=None
    class Input:
        @staticmethod
        def read_bytes():return raw
    class CPU(S.Current.CPU):
        cycletime=list(S.Current.CPU.cycletime);cycletime[0xce]=6
        def step(self):
            nonlocal watch
            m=self.memory
            if self.pc==0xe000 and S.T.point(self)[0]==255:
                state=(m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775])
                if state==(1,7,1,0):
                    ret=(m[0x101+self.sp]+256*m[0x102+self.sp]+1)&65535
                    watch=dict(caller_return=ret,entry_SP=self.sp,entry_AXYP=[self.a,self.x,self.y,self.p],rawtags=list(m.rawtags),A_shadow=m[0x145],C_shadow=m[0x7da1],
                        Nmi_ZP=list(m[0:3]),first_C_writer=None,first_C_reader=None,last_C_writer=None,steps=0,start_cycles=self.processorCycles)
            if watch:
                point=S.T.point(self)
                if self.pc==watch['caller_return']and self.sp==watch['entry_SP']+2:
                    watch['cycles_without_hardware_DMA']=self.processorCycles-watch.pop('start_cycles')
                    groups[(tuple(watch['rawtags']),watch['A_shadow'],watch['C_shadow'],watch['caller_return'])]+=1
                    if len(samples)<3:samples.append(watch)
                    watch=None
                else:
                    _,instruction=Disassembler(self).instruction_at(self.pc);op=instruction.split()[0]
                    if op in('ADC','SBC','ROL','ROR','BCC','BCS')and watch['first_C_reader']is None:
                        watch['first_C_reader']=dict(point=point,instruction=instruction,dominating_writer=watch['last_C_writer'])
                    if op in('ADC','SBC','ASL','LSR','ROL','ROR','CMP','CPX','CPY','CLC','SEC','PLP','RTI'):
                        write=dict(point=point,instruction=instruction)
                        if watch['first_C_writer']is None:watch['first_C_writer']=write
                        watch['last_C_writer']=write
                    watch['steps']+=1
            return super().step()
    with patch.object(S.T,'ROM',Input),patch.object(S.Current,'CPU',CPU):memory,result=Q.source(C,'JAY MCCRAY')
    assert watch is None and samples and sum(groups.values())==300
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['SMC16_DMA_entry_inspection']=dict(source_only=True,Mesen=False,ROM_files=0,no_E000_patch=True,no_new_grant=True,
        installed_input_SHA256=installed,harness_SHA256=H(Path(__file__).read_bytes()),candidate_SHA256=outer['SMC16_layout']['candidate_SHA256'],
        physical_PRG=127,entry=0xe000,function_end=pc,function_bytes=pc-0xe000,body=body,body_SHA256=H(bytes(m0[0xe000:pc])),
        raw_JSR_candidates=call_candidates,raw_candidate_census_not_an_executed_reader_claim=True,
        actual_partial_entries=sum(groups.values()),actual_mapping_groups=[dict(rawtags=k[0],A_shadow=k[1],C_shadow=k[2],caller_return=k[3],count=v)for k,v in groups.items()],samples=samples,
        funding='The5B LDA#2/STA4014 site is E127:E000..<E005, outside existing C116/A62/C108 grants. Existing C116 envelope has only4spare bytes. No conditional DMA implementation or new scratch lease is claimed.',
        parity='Original DMA fixes controller GET/PUT alignment; omitting it still needs explicit DMC/native timing qualification.')
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');assert Pin.read()[0]==raw
    print('DMA_ENTRY',pc-0xe000,call_candidates,groups,samples[:1],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
