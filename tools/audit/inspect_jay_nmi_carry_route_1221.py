"""Trace the frozen complete screen-update return, without replacement code."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
from py65.disassembler import Disassembler
import music_source_pin_1221 as Pin
import study_jay_context_smc16_1221 as C
import qualify_jay_quota_reset_1215 as Q

S=Q.S;H=lambda b:sha256(b).hexdigest()


def run(output):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(S.T,'ROM',Input):image=C.compose(raw);_,_,info=C.reference()
    Base=S.Current.CPU;active=None;counts=Counter();samples={}
    class CPU(Base):
        cycletime=list(Base.cycletime);cycletime[0xce]=6
        def step(self):
            nonlocal active
            m=self.memory;point=S.T.point(self)
            if point[1]==0xe3b8 and point[0]in(0xab,0xed,0xee,0xf7,0xf8,0xfd,0xff):
                assert active is None
                key=(m[0x771],m[0x73f],m.ram[1][0x1fcb],m[0x775],m[0x774])
                active=dict(key=key,entry_C=self.p&1,return_PC=0xe3bb,return_SP=self.sp,
                    steps=0,key_route=[],C_operations=[],first_occurrence=key not in samples)
            if active is not None:
                if (self.pc,self.sp)==(active['return_PC'],active['return_SP']):
                    active['exit_C']=self.p&1;counts[active['key']]+=1
                    if active['first_occurrence']:samples[active['key']]=active
                    active=None
                else:
                    active['steps']+=1
                    if active['first_occurrence']:
                        n,text=Disassembler(self).instruction_at(self.pc);op=text.split()[0]
                        row=dict(point=point,bytes=bytes(m[self.pc:self.pc+n]).hex(),instruction=text,C_before=self.p&1)
                        if op in('ADC','SBC','ASL','LSR','ROL','ROR','CMP','CPX','CPY','CLC','SEC','PHP','PLP','RTI','BCC','BCS'):
                            active['C_operations'].append(row)
                        if op in('JSR','JMP','RTS') or point in((0xf4,0xcd28),(0xf4,0xcd51),(0xf4,0xcd52)):
                            active['key_route'].append(row)
                        # Retain only the first80/last40 operations on large VRAM paths.
                        if len(active['C_operations'])>120:del active['C_operations'][80]
                        if len(active['key_route'])>80:del active['key_route'][40]
            return super().step()
    with patch.object(S.T,'ROM',Input),patch.object(S.Current,'CPU',CPU):m,result=Q.source(C,'JAY MCCRAY')
    assert active is None and sum(counts.values())>300
    partial=[(key,row)for key,row in samples.items()if key[:4]==(1,7,1,0)]
    assert partial and all(row['exit_C']==0 for _,row in partial)
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['DMA_funding_complete_NMI_carry_route_1221']=dict(source_only=True,no_patch=True,ROM_files=0,Mesen=False,
        candidate_SHA256=H(image),harness_SHA256=H(Path(__file__).read_bytes()),installed_SHA256=installed,
        constructor='JAY MCCRAY',normal_screen_update_calls=sum(counts.values()),
        groups=[dict(key=key,count=count,sample=samples[key])for key,count in counts.items()],result=result,
        scope='Frozen complete actual E3B8 JSRSamusFreezeUpdateScreen through true E3BB return, matched SP. One first reached trace per native mode/task/job/screen/control tuple; no changed carry/register/code execution.')
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');assert Pin.read()[0]==raw
    print('COMPLETE_NMI_CARRY',sum(counts.values()),'groups',len(counts),'partial',[(k,r['entry_C'],r['exit_C'],r['C_operations'][-5:])for k,r in partial],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
