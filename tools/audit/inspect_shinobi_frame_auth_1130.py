"""Read-only actual Shinobi Main/header/stamp trace on a07d; zero outputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import profile_roster_empty_draw_1123 as Roster

B,N,W=Roster.B,Roster.N,Roster.W
BASE=Path('build/shared-header-proposal-1130/candidate.nes')
PIN='a07d0213cc1c489468e78d669a7068f3cde66ebf16dcffd72eda366a07344e3e'


class Trace:
    def __init__(self):self.headers=[];self.stores=[];self.cost=0;self.counts=Counter()
    def run(self,c,stop):
        m=c.memory
        for _ in range(300000):
            if(c.pc,c.sp)==stop:self.cost=c.processorCycles;return
            tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
            pc=c.pc
            if(tag,pc)==(193,0xA800):self.counts['ShCheckCode']+=1
            if(tag,pc)==(193,0xAF23):
                self.counts['full_shared_header']+=1
                self.headers.append(dict(FrameCounter=m[14],FarTarget=m[0x16C]+256*m[0x16D],
                    service_offset=m[0x16C],LastEpoch=m.ram[2][0x802],HaveEpoch=m.ram[2][0x803],
                    Ready=m.ram[2][0x800],FamilyMainCommit=m[0x5FFF],NmiDisable=m[0x139],
                    root_return=m[0x1F9]+256*m[0x1FA],engine=m[15],pause=m[0x777],timer=m[0x74A],SP=c.sp))
            before=bytes(m.ram[2][0x802:0x804])
            assert m[pc],('Actual Shinobi source BRK',hex(pc),m.rawtags)
            c.step()
            after=bytes(m.ram[2][0x802:0x804])
            if before!=after:self.stores.append(dict(tag=tag,PC=pc,old=before.hex(),new=after.hex(),FrameCounter=m[14]))
        raise AssertionError(('Shinobi Main bound',hex(c.pc)))


def inspect(raw):
    assert sha256(raw).hexdigest()==PIN
    with patch.dict(Roster.ROSTER,{'SHINOBI':(10,1)}):m=Roster.start(raw,W.Symbols.bundle(),'SHINOBI')
    assert N.get(m,'SelectedCharacter')==36
    code=bytes(m.ram[3]);signature=bytes.fromhex('a50e8d02c8a9018d03c8')
    stores=[0xA000+i for i in range(len(code))if code.startswith(signature,i)]
    assert len(stores)==1,stores
    rows=[]
    for phase,pad in(('idle',0),('Right',1),('release',0)):
        for i in range(3):
            t=Trace();before=(m[14],m.ram[2][0x802],m.ram[2][0x803])
            cycles,_=B.main_step(m,pad,t)
            assert not any(B.flags(m))and N.get(m,'NumberofLives')==2
            assert m.ram[2][0x802]==m[14]and m.ram[2][0x803]==1
            rows.append(dict(phase=phase,index=i,before=before,after=(m[14],m.ram[2][0x802],m.ram[2][0x803]),
                cycles=cycles,counts=dict(t.counts),headers=t.headers,stamp_stores=t.stores))
    return dict(passed=True,ROM_SHA256=PIN,selected_raw=36,actual_menu=dict(slot=10,Select=1),
        stamp=dict(ready=0xC800,last=0xC802,have=0xC803,
            actual_A3_publication_PC=stores[0],actual_publication_bytes=signature.hex()),
        traces=rows,outputs_written=0,Mesen=False)


if __name__=='__main__':print('SHINOBI_AUTH_TRACE '+json.dumps(inspect(BASE.read_bytes()),separators=(',',':')),flush=True)
