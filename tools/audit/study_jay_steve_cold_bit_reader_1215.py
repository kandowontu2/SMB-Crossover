"""Current Jay/Steve cold-reader timing arena; no delivery qualification.

The first experiment deliberately retains the old cookie and changes only
the existing kernel bytes in memory. A coherent packet composer and full
failure/interrupt/residue lifetime proof are separate work.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import qualify_prince_cold_bit_reader_1215 as Current
from compose_quick_empty_work_1214 import assemble

T,N,W,Profile=Current.T,Current.N,Current.W,Current.Profile
H=Current.Change.H
CHR=1048592
PAGE=371
PAGE_SHA='8dc3d9d5551ea806fbc047b3ed1805383979719f9328fb03470231a8d4f0fa8c'
ORIGIN=0xb800
OLD=bytes.fromhex('20f5b96ed3bacad0f7add3ba60add1bad00b200cba8dd2baa9088dd1baced1ba4ed2ba60')


def candidate(raw):
    row=raw[CHR+PAGE*1024:CHR+(PAGE+1)*1024]
    assert H(row)==PAGE_SHA
    assert row[0x1e8:0x20c]==OLD
    assert row[0xf4:0xf7]==bytes.fromhex('8dd1ba')
    assert row[0x132:0x135]==row[0x137:0x13a]==bytes.fromhex('20f5b9')
    code,labels=assemble('''
ReadBits:
    lsr $bad2
    bne HaveBit
    jsr $ba0c
    sec
    ror
    sta $bad2
HaveBit:
    ror $bad3
    dex
    bne ReadBits
    lda $bad3
    rts
ReadFlag:
    ldx #1
    jsr ReadBits
    asl
    rts
''',0xb9e8)
    assert len(code)==30 and labels['ReadFlag']==0xb9ff
    changed=bytearray(row);changed[0x1e8:0x20c]=code.ljust(36,b'\xea')
    changed[0xf5]=0xd2;changed[0x133]=changed[0x138]=0xff
    result=bytearray(raw);result[CHR+PAGE*1024:CHR+(PAGE+1)*1024]=changed
    return bytes(result)


class Bus(Profile.Bus64):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.jay_cycles=0;self.jay_steps=0;self.jay_passes=[];self.jay_returns=[]
        self.jay_active=False;self.jay_after=False;self.jay_after_private=[]
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if self.jay_after and isinstance(at,int)and 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            if tag==1 and 0x1ad1<=at&8191<=0x1ad3 and len(self.jay_after_private)<32:
                self.jay_after_private.append(('read',self.jay_point,at,value))
        return value
    def __setitem__(self,at,value):
        if getattr(self,'jay_after',False)and isinstance(at,int)and 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            if tag==1 and 0x1ad1<=at&8191<=0x1ad3 and len(self.jay_after_private)<32:
                self.jay_after_private.append(('write',self.jay_point,at,value&255))
        return super().__setitem__(at,value)


class CPU(Current.CPU):
    def step(self):
        m=self.memory
        if isinstance(m,Bus):
            m.jay_point=T.point(self)
            if m.rawtags[1]==1 and 0xb850<=self.pc<0xbbad:
                if self.pc==0xb850:m.jay_active=True
                if self.pc==0xb8f0:m.jay_passes.append(dict(compare=m.ram[1][0x1ace],AXYP_SP=T.regs(self)))
                if self.pc==0xb9e0:
                    m.jay_returns.append(dict(AXYP_SP=T.regs(self),private=list(m.ram[1][0x1ad1:0x1ad4])))
                    m.jay_active=False;m.jay_after=True
            before=self.processorCycles;out=super().step();m.jay_cycles+=self.processorCycles-before;m.jay_steps+=1;return out
        return super().step()


def cold(raw,name):
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
         patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi),patch.object(T.Q.P.E,'Cold',Current.LongCold):
        m=T.Q.P.start(raw,name)
    assert len(m.ram)==8 and len(m.jay_passes)==2 and len(m.jay_returns)==1
    return m,dict(name=name,total_CPU=m.jay_cycles,instructions=m.jay_steps,passes=m.jay_passes,returns=m.jay_returns,
        PPU_reads=m.ppu_reads,post_cold_private_access=m.jay_after_private)


def compare(a,b,raw,image):
    changes=[i for i,(x,y)in enumerate(zip(raw[CHR+PAGE*1024:CHR+(PAGE+1)*1024],image[CHR+PAGE*1024:CHR+(PAGE+1)*1024],strict=True))if x!=y]
    expected=set(0x1800+i for i in changes)|{0x1ad1,0x1ad2}
    diffs=[(bank,i,x,y)for bank in range(8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank],strict=True))if x!=y]
    assert all(bank==1 and i in expected for bank,i,x,y in diffs),('Unexpected resident difference',diffs[:64])
    native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native,('Native initialized state',native[:32])
    assert a.vram==b.vram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.ppuctrl==b.ppuctrl
    assert not a.jay_after_private and not b.jay_after_private
    assert a.jay_returns[0]['AXYP_SP']==b.jay_returns[0]['AXYP_SP']
    assert not a.blocked and not b.blocked
    return dict(exact_except_owned_retired_kernel_and_private_bit_residue=True,
        retired_RAM1_differences=[dict(offset=i,parent=x,candidate=y)for bank,i,x,y in diffs],
        no_post_cold_private_reads_or_writes=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=T.ROM.read_bytes();image=candidate(raw)
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,coherent_cookie=False,delivery_qualified=False,
        parent_SHA256=H(raw),experiment_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),rows=[])
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_Steve_cold_bit_reader_study_1215']=q
    for name in('JAY MCCRAY','STEVE HERMANN'):
        old,x=cold(raw,name);new,y=cold(image,name);equal=compare(old,new,raw,image)
        q['rows'].append(dict(name=name,parent=x,candidate=y,saved_CPU=x['total_CPU']-y['total_CPU'],**equal))
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('JAY_STEVE_COLD_STUDY',name,x['total_CPU']-y['total_CPU'],flush=True)
    q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
