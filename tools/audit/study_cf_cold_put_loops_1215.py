"""Current v7 CF four-loop source-only prototype, no delivery composer.

All compressed/art bytes and fixed directory/state/init addresses stay exact.
The original Elias/source-byte reader and PPU wrap remain byte-identical;
literal/history fast paths and store/compare mode are selected once per run.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json,re
import profile_current_cf_cold_1215 as Base

Stream,Mount,T,N,W=Base.Stream,Base.Mount,Base.T,Base.N,Base.W
H=Base.H
LOOPS='''
PutByte:
 txa
 bpl HistoryRun
 bit Mode
 bmi LiteralCompare
LiteralStore:
 lda $2007
 inc $85
 bne LiteralStoreGot
 jsr StreamWrap
LiteralStoreGot:
 ldx #254
 sta ($85,x)
 inc $83
 bne LiteralStoreNext
 inc $84
LiteralStoreNext:
 dey
 bne LiteralStore
 jmp PutExit
LiteralCompare:
 lda $2007
 inc $85
 bne LiteralCompareGot
 jsr StreamWrap
LiteralCompareGot:
 ldx #254
 cmp ($85,x)
 bne VerifyFailure
 inc $83
 bne LiteralCompareNext
 inc $84
LiteralCompareNext:
 dey
 bne LiteralCompare
 jmp PutExit
HistoryRun:
 bit Mode
 bmi HistoryCompare
HistoryStore:
 ldx #0
 lda ($87,x)
 inc $87
 bne HistoryStoreGot
 inc $88
HistoryStoreGot:
 ldx #254
 sta ($85,x)
 inc $83
 bne HistoryStoreNext
 inc $84
HistoryStoreNext:
 dey
 bne HistoryStore
 jmp PutExit
HistoryCompare:
 ldx #0
 lda ($87,x)
 inc $87
 bne HistoryCompareGot
 inc $88
HistoryCompareGot:
 ldx #254
 cmp ($85,x)
 bne VerifyFailure
 inc $83
 bne HistoryCompareNext
 inc $84
HistoryCompareNext:
 dey
 bne HistoryCompare
PutExit:
 clv
 asl $82
 rts
VerifyFailure:
 clv
 pla
 pla
 clc
 rts
'''


def program(raw):
    archive,old_labels,binding=Base.bind(raw)
    source=Stream.SOURCE.split('PutByte:\n',1)[0]+LOOPS
    assert source.count(' inc $86\n pha\n')==1
    source=source.replace(' inc $86\n pha\n','StreamWrap:\n inc $86\n pha\n')
    symbols=dict(Directory=Stream.DIRECTORY,Mode=Stream.MODE,SavedC=Stream.SAVED_C,BankIndex=Stream.BANK,
        Page=Stream.PAGE,Result=Stream.RESULT,Init=Stream.INIT)
    text=re.sub(r'\b(Init|Directory)\+(\d+)',lambda m:'$%04x'%(symbols[m[1]]+int(m[2])),source)
    code,labels=Stream.Z.Base.Asm.assemble(text,Stream.ORIGIN,symbols)
    assert len(code)<=Stream.DIRECTORY-Stream.ORIGIN,(len(code),480)
    assert labels['PutByte']==old_labels['PutByte']
    keep=old_labels['PutByte']-Stream.ORIGIN
    assert code[:keep]==archive[:keep],'Elias/GetByte/PPU-wrap bytes remain literal'
    prefix=bytearray(archive[:512]);prefix[:480]=code.ljust(480,b'\xff')
    assert prefix[480:]==archive[480:512]
    image=bytearray(raw);image[Base.AT:Base.AT+512]=prefix
    assert image[Base.AT+512:]==raw[Base.AT+512:]and image[:Base.AT]==raw[:Base.AT]
    return bytes(image),labels,dict(code_bytes=len(code),old_code_bytes=351,added_code_bytes=len(code)-351,
        immutable_prefix_before_PutByte=keep,original_GetByte_wrap_and_Elias_literal=True,
        directory_state_init_half_open=[Stream.DIRECTORY,Stream.ORIGIN+512],new_source=source,
        new_prefix_SHA256=H(prefix),old_archive_SHA256=binding['archive_SHA256'])


class Bus(Base.Profile.Bus64):
    cf_probe=False
    def __setitem__(self,at,value):
        if self.cf_probe and isinstance(at,int):
            tag=self.rawtags[(at-0x8000)//8192]if 0x8000<=at<=0xffff else 128
            if tag in(1,2,3):
                offset=at&8191
                if self.cf_point==self.cf_mount_store:
                    assert tag==2 and offset<512 and value&255==self.cf_prefix[offset]
                    self.cf_ordered_RAM.append((tag,offset,'authenticated mounted code'))
                else:self.cf_ordered_RAM.append((tag,offset,value&255))
        return super().__setitem__(at,value)


class CPU(Base.Current.CurrentAuditCPU):
    def step(self):
        m=self.memory
        if not getattr(m,'cf_probe',False):return super().step()
        point=T.point(self);m.cf_point=point
        if point[0]==2 and 0xa000<=self.pc<0xa1e0:
            if self.pc in m.cf_store_labels:
                m.cf_stores[m.ram[2][Stream.BANK-Stream.ORIGIN]+1]+=1
            if self.pc in m.cf_compare_labels:
                m.cf_compares[m.ram[2][Stream.BANK-Stream.ORIGIN]+1]+=1
        return super().step()


def one(raw,labels):
    with T.context(),patch.object(N,'Bus',Bus),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        m=N.fresh(dict(W.Symbols.bundle(),raw=raw));Mount.M.fields(m)
        N.put(m,SelectedCharacter=31,FmGroups=0,CurrentPlayer=0,PlayerStatus=0,PlayerSize=1,PlayerFacingDir=1,GamePauseStatus=0)
        m.cf_ordered_RAM=[];m.cf_stores=Counter();m.cf_compares=Counter()
        _,resident=Mount.program();m.cf_mount_store=(0xce,resident['labels']['Copy']+3)
        m.cf_prefix=raw[Base.AT:Base.AT+512];m.cf_point=None
        # Count the actual store/compare opcode heads, rather than estimates.
        prefix=raw[Base.AT:Base.AT+512]
        from py65.disassembler import Disassembler
        memory=[0]*65536;memory[0xa000:0xa200]=prefix;d=Disassembler(Stream.Z.Base.NesMPU(memory=memory));p=labels['PutByte']
        stores=set();compares=set()
        end=labels['VerifyFailure']+5
        while p<end:
            size,text=d.instruction_at(p)
            if text=='STA ($85,X)':stores.add(p)
            if text=='CMP ($85,X)':compares.add(p)
            p+=size
        assert stores and compares
        m.cf_store_labels=stores;m.cf_compare_labels=compares
        Mount.M.clear(m);m.cf_probe=True;c=Mount.M.invoke(m,0xbf38,115);m.cf_probe=False
        assert c.p&1 and len(m.ram)==8 and not m.blocked
        assert m.cf_stores==m.cf_compares=={1:8192,2:6912,3:8192}
        return m,c,dict(cycles=c.processorCycles,PPUDATA_reads=m.ppu_reads,AXYP_SP=T.regs(c),
            exact_stores_by_bank=dict(m.cf_stores),exact_readbacks_by_bank=dict(m.cf_compares))


def run(raw):
    _,old_labels,binding=Base.bind(raw);image,new_labels,code=program(raw)
    a,ca,left=one(raw,old_labels);b,cb,right=one(image,new_labels)
    assert T.regs(ca)==T.regs(cb),'Full actual115BF38 public return'
    native_differences=[i for lo,hi in((0,0x17b),(0x101+ca.sp,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native_differences,('Full persistent native/SMC/live stack',native_differences[:32])
    assert a.ram==b.ram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.low_bank==b.low_bank
    assert a.vram==b.vram and a.ppuctrl==b.ppuctrl and a.toggle==b.toggle and a.buffer==b.buffer and a.ppu_addr==b.ppu_addr
    assert a.ppu_log==b.ppu_log and a.ppu_reads==b.ppu_reads
    assert a.joint_io_writes==b.joint_io_writes,'Complete ordered PPU/APU/mapper writes'
    assert a.cf_ordered_RAM==b.cf_ordered_RAM,'Every private write including mount positions, FF and full header must match; only authenticated mounted code values differ'
    return dict(passed=True,parent_SHA256=H(raw),prototype_SHA256=H(image),binding=binding,program=code,
        parent=left,candidate=right,saved_cycles=left['cycles']-right['cycles'],
        complete_native_SMC_live_stack_and_ordered_hardware_equal=True,
        source_only=True,production_composer=False,source_qualified=False,Mesen=False,ROM_files=0,
        unchanged='All compressed/art/PRG/cookie bytes; fixed directory/state/init; original GetByte/PPU-wrap and Elias code; all write/readback passes.',
        scope='Positive actual resident cold worker only. Broader failure/retirement/interrupt and genuine four-owner initialized states remain pending.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();raw=T.ROM.read_bytes()
    q=run(raw);q['source_SHA256']=H(Path(__file__).read_bytes());path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_cold_put_loops_prototype_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CF_PUT_LOOPS_PROTOTYPE '+json.dumps({k:q[k]for k in('prototype_SHA256','saved_cycles','parent','candidate')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
