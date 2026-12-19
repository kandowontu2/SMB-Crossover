"""Genuine-frame yield arena after the independently verified fifth page.

Private forced-blank CPU experiment, no visible-loading or frontend hook.
All continuations are made by assembled JSRs in the actual cold transaction.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import study_jay_lives_coroutine_1215 as Mount

H=lambda b:sha256(b).hexdigest()

SCHEDULE='''
BootOrContinue:
 cpx #48
 beq AllMounted
 pla
 pla
 cpx #8
 beq StartSchedule
 jmp $b859
AllMounted:
 rts
StartSchedule:
 jsr ColdStart
Loop:
 php
 bit $bfca
 bmi Done
 plp
 lda #64
 sta $bfc3
 jsr Resume
 jmp Loop
Done:
 plp
 rts
ColdStart:
 php
 pha
 txa
 pha
 tya
 pha
 ldy #96
 jsr Save
 pla
 tay
 pla
 tax
 pla
 plp
 jmp $b859
Complete:
 php
 ror $bfca
 plp
 lda #2
 jsr $b9e1
CompleteReturn:
 rts
Quota:
 php
 dec $bfc3
 bne QuotaReady
 jsr Yield
QuotaReady:
 plp
 jmp $babf
'''


def program():
    context,labels=Mount.assemble(Mount.CONTEXT,Mount.CORE)
    schedule,more=Mount.assemble(SCHEDULE,Mount.CORE+len(context),labels)
    code=context+schedule
    assert Mount.CORE+len(code)<=0xbd00,(len(code),0xbd00-Mount.CORE)
    return code,labels|more,dict(context=len(context),schedule=len(schedule),total=len(code),
        available=0xbd00-Mount.CORE,spare=0xbd00-Mount.CORE-len(code))


def prototype(raw):
    image,info=Mount.prototype(raw);head=bytearray(info['header']);code,labels,fit=program()
    head[1024+8:]=code.ljust(248,b'\xea')
    head[0xbf:0xc3]=bytes((0x20,labels['BootOrContinue']&255,labels['BootOrContinue']>>8,0xea))
    # The raw loop's existing X is always0..40. Both state bytes get a
    # known producer before any context/yield instruction can execute.
    init,_=Mount.assemble('''stx $bfca
 stx $bfc3
 stx $bacd
 rts
''',0xb836)
    assert len(init)==10;head[0x36:0x40]=init
    head[0x59:0x5c]=bytes.fromhex('2036b8')
    assert head[0x28e:0x291]==bytes.fromhex('20bfba')
    head[0x28f:0x291]=labels['Quota'].to_bytes(2,'little')
    assert head[0x1db:0x1e1]==bytes.fromhex('a90220e1b960')
    head[0x1db:0x1e1]=bytes((0x4c,labels['Complete']&255,labels['Complete']>>8,0xea,0xea,0xea))
    provisional=bytes.fromhex('aa102014')+sha256(b'Jay genuine context-yield study1215\0'+bytes(head)+info['encoded']).digest()[:12]
    head[0x3a5:0x3b5]=provisional
    import compose_jay_steve_byte_group_1215 as P
    carrier=(bytes(head)+info['encoded']).ljust(P.P.CAPACITY,b'\xff');result=bytearray(raw)
    for index,page in enumerate(P.P.PAGES):
        at=P.P.CHR+page*1024;result[at:at+1024]=carrier[index*1024:(index+1)*1024]
    at=P.P.CHR+P.P.WAVE*1024+192;result[at:at+832]=carrier[9216:]
    for at in P.P.COOKIE_SITES[:2]:result[at:at+16]=provisional
    return bytes(result),dict(info,header=bytes(head),cookie=provisional,labels=labels,fit=fit)


def whole(output):
    import study_jay_steve_cold_bit_reader_1215 as S
    import study_jay_constructor_inputs_1215 as Inputs
    raw=Inputs.current()
    image,info=prototype(raw);labels=info['labels'];counts=Counter();minimum=255;saves=[];quanta=[];outputs=0
    Base=S.CPU
    class CPU(Base):
        def step(self):
            nonlocal minimum,outputs
            m=self.memory
            if m.rawtags[1]==1:
                pc=self.pc
                if Mount.CORE<=pc<0xbd00:
                    minimum=min(minimum,self.sp)
                    assert self.sp>=0x7f,('Actual context stack capacity',hex(pc),self.sp)
                for label in ('StartSchedule','ColdStart','Yield','Resume','Done','CompleteReturn'):
                    if pc==labels[label]:counts[label]+=1
                if pc==labels['Quota']:outputs+=1
                if pc==labels['Yield']:quanta.append(outputs);outputs=0
                if pc==labels['BootOrContinue']:
                    got=bytes(m.ram[1][0x1c00:0x1d00]);assert got==info['header'][1024:1280]
                if pc==labels['Save']:
                    saves.append(dict(role=self.y,SP=self.sp+2,caller=bytes(m[0x101+self.sp:0x103+self.sp]).hex()))
                if pc==labels['CompleteReturn']:
                    m.jay_returns.append(dict(AXYP_SP=S.T.regs(self),private=list(m.ram[1][0x1ad1:0x1ad4])))
                    m.jay_active=False;m.jay_after=True
            return super().step()
    a,old=S.cold(raw,'JAY MCCRAY')
    with patch.object(S,'CPU',CPU):b,new=S.cold(image,'JAY MCCRAY')
    assert counts['Yield']==counts['Resume']>300 and counts['ColdStart']==counts['Done']==counts['CompleteReturn']==1,counts
    assert counts['StartSchedule']==1
    assert {row['role']for row in saves}=={0,96}
    assert max(quanta)<=64 and sum(quanta)+outputs==21710,(quanta[:8],outputs)
    for bank in (1,2,3):
        assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie'];b.ram[bank][0x1fe0:0x1ff0]=info['original_cookie']
    differences=[(bank,i)for bank in range(8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
    assert all(bank==1 and 0x1800<=i<0x1fe0 for bank,i in differences),differences[:32]
    native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native,native[:32]
    assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
    # Added scheduler frames are private; their final full caller return,
    # after actual constructor+first4Main, is checked by the native-state gate.
    assert old['returns'][0]['AXYP_SP'][:4]==new['returns'][0]['AXYP_SP'][:4],(old['returns'],new['returns'])
    q=dict(passed=True,source_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        mount_source_SHA256=H(Path(Mount.__file__).read_bytes()),fit=info['fit'],counts=dict(counts),
        actual_context_saves=saves,minimum_SP=minimum,parent=old,candidate=new,
        productive_output_quanta=dict(count=len(quanta),maximum=max(quanta),first=quanta[0],total=sum(quanta)+outputs,final_tail=outputs),
        genuine_JSR_created_frames=True,no_CPU_frame_or_register_injection=True,
        initialized_8WRAM_native_PPU_CHR_maps_exact_except_retired_kernel_and_context=True,
        scope='Actual current9e7 Jay menu/Select/Start cold, real assembled scheduler/yield/Resume frames and first4Main. Forcedblank source reads remain synchronous. No visible loading, native task defer, input loan, FIFO or interrupt qualification claim.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_lives_coroutine_yield_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_COROUTINE_YIELD',H(image),dict(counts),minimum,info['fit'],flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--layout',action='store_true');a=p.parse_args()
    if a.layout:print('JAY_YIELD_FIT',program()[2],flush=True)
    else:whole(a.output)
