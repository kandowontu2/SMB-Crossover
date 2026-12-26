"""CPU burst scheduler prototype. Inputs are contiguous single-page runs."""
import json
from pathlib import Path

import study_bgm_burst_1226 as base
from py65.devices.mpu6502 import MPU

# 00/01 PPU location, 02/03 high and low CHR selectors
# 04/05 destination, 06/07 residual. Carry set rejects zero length.
# Restore sequence is a placeholder for the caller's mapped menu state.
ASM = """
.segment "TEST"
 lda $06
 ora $07
 bne Next
 sec
 rts
Next:
 ldx #96
 lda $07
 bne Ready
 cpx $06
 bcc Ready
 ldx $06
Ready:
 ldy #0
 bit $2002
Wait:
 bit $2002
 bpl Wait
 lda $02
 sta $5130
 lda $03
 sta $5127
 sta $512b
 lda $01
 sta $2006
 lda $00
 sta $2006
 lda $2007
Copy:
 lda $2007
Operation:
 sta ($04),y
Branch:
 bne Restore
Match:
 iny
 dex
 bne Copy
Restore:
""" + base.SOURCE[base.SOURCE.index('UpperA:'):base.SOURCE.index(' rts')] + """
 cpx #0
 beq Advance
 sec
 rts
Advance:
 tya
 clc
 adc $00
 sta $00
 bcc Target
 inc $01
Target:
 tya
 clc
 adc $04
 sta $04
 bcc Remaining
 inc $05
Remaining:
 tya
 eor #255
 sec
 adc $06
 sta $06
 lda $07
 sbc #0
 sta $07
 ora $06
 beq Done
 jmp Next
Done:
 clc
 rts
"""


class Bus(base.Bus):
    def __getitem__(self,k):
        if k==0x2002:
            self.toggle=0
            self.pending=not self.pending
            if self.pending:
                return 0
            self.start=self.cpu.processorCycles
            return 128
        return super().__getitem__(k)

    def __setitem__(self,k,v):
        if k<8:
            list.__setitem__(self,k,v)
            return
        super().__setitem__(k,v)
        if k==0x2005 and not self.toggle:
            assert self.scroll==[19,27] and self.last==self.expected
            assert self.pages=={0x5127:521,0x512b:298} and self.upper==3
            self.scroll.clear()
            self.samples.append(self.cpu.processorCycles+4-self.start)


def run():
    obj=base.assemble(ASM,{'TEST':(0x9000,200)})
    z=obj['symbols']
    def intervals(seq):
        start=0
        for i,a in enumerate(seq):
            if i and (a%1024==0 or a!=seq[i-1]+1):
                yield seq[start],i-start
                start=i
        yield seq[start],len(seq)-start

    samples=[]
    def transfer(bus,source,dest,n,last,verify=False,fault=None):

        code=bytearray(obj['images']['TEST'])
        args=dict(UpperA=2,LowA=9,UpperB=1,LowB=42,OldUpper=3,OldControl=32,ScrollX=19,ScrollY=27)
        for name,v in args.items():
            code[z[name]-0x9000+1]=v
        op=z["Operation"]-0x9000
        branch=z["Branch"]-0x9000
        assert code[op]==0x91 and code[branch]==0xd0
        if verify:
            code[op]=0xd1  # CMP (zp),Y
        else:
            code[branch+1]=0  # never skip the loop increment during copy
        if last==0x5127:
            a,b=z['UpperA']-0x9000,z['UpperB']-0x9000
            code[a:b],code[b:b+10]=code[b:b+10],code[a:b]
        list.__setitem__(bus,slice(0x9000,0x9000+len(code)),code)
        bus.last=bus.expected=last
        bus.samples=samples
        bus.pending=False
        bus.reads.clear()
        bus.writes.clear()
        addr=0x1c00+(source&1023)
        bus.cpu=cpu=MPU(memory=bus,pc=0x9000)
        cpu.sp=0xfd
        list.__setitem__(bus,0x1fe,0xff)
        list.__setitem__(bus,0x1ff,0x8f)
        list.__setitem__(bus,slice(0,8),[*addr.to_bytes(2,'little'),source>>18,(source>>10)&255,
                                       *dest.to_bytes(2,'little'),*n.to_bytes(2,'little')])
        if fault is not None:
            assert verify
            list.__setitem__(bus,dest+fault,bus[dest+fault]^1)
        for _ in range(12000):
            cpu.step()
            if cpu.pc==0x9000:break
        assert cpu.pc==0x9000 and cpu.sp==255
        if fault is not None:
            assert cpu.p&1 and not bus.writes and not bus.toggle
            assert bus.upper==3 and bus.last==last and not bus.scroll
            list.__setitem__(bus,dest+fault,bus[dest+fault]^1)
            return
        assert not cpu.p&1
        assert bus[6:8]==[0,0] and int.from_bytes(bus[4:6],'little')==dest+n
        assert int.from_bytes(bus[:2],'little')==addr+n
        assert bus.writes==([] if verify else list(range(dest,dest+n)))
    faults=[]
    def execute(_,bus,source,dest,n,last):
        transfer(bus,source,dest,n,last)
        for offset in sorted({0,n//2,n-1}):
            transfer(bus,source,dest,n,last,True,offset)
            faults.append(offset)
        transfer(bus,source,dest,n,last,True)
        return max(samples)
    runs,_=base.exercise(obj,Bus,intervals,execute)
    assert len(runs)==508
    assert max(samples)+128<2273
    result=dict(bytes=len(obj['images']['TEST']),cycles_to_scroll_restore=max(samples),samples_including_faults=len(samples),rejected_faults=len(faults),
                scope='6502 single-page copy and independent reread scheduler, synthetic vblank. Caller supplies contiguous runs and menu shadows. No native test.')
    print(result)
    Path('docs/qa/bgm-verified-scheduler-1226.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    run()
