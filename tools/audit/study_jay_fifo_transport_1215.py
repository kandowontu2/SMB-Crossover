"""Unlinked synthetic Jay FIFO protocol; no ROM allocation or installation."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from py65.devices.mpu6502 import MPU
from study_prince_byte_group_1215 import assemble
import study_jay_pending_current_1215 as current

H=lambda b:sha256(b).hexdigest()
COUNT,CURSOR,VALUE=0xbfc0,0xbfc1,0xbfc2
LOW,HIGH,PAGE,LEFT_LO,LEFT_HI,LIMIT=range(0xbfc4,0xbfca)
FIFO,CHR,ORIGIN,YIELD=0xbd00,1048592,0xb800,0x4000


def program(header,quantum=64):
    assert quantum in (16,32,64)
    source=f'''
ReadFifo:
Wait:
 lda ${COUNT:04x}
 bne Ready
 jsr ${YIELD:04x}
 jmp Wait
Ready:
Read:
 lda ${FIFO:04x}
 dec Read+1
 dec ${COUNT:04x}
 ora #0
 rts
Pump:
 txa
 pha
 tya
 pha
 lda ${COUNT:04x}
 beq Empty
Done:
 pla
 tay
 pla
 tax
 rts
Empty:
 ldx ${PAGE:04x}
 dex
 cpx #9
 bcs Done
 ldx #{quantum}
 lda ${PAGE:04x}
 cmp #9
 bne Chosen
 lda ${HIGH:04x}
 cmp #3
 bne Chosen
 lda #251
 sec
 sbc ${LOW:04x}
 beq Done
 cmp #{quantum}
 bcs Chosen
 tax
Chosen:
 stx ${LIMIT:04x}
 ldx ${PAGE:04x}
 lda MapHi,x
 sta $5130
 lda MapLo,x
 sta $5123
 lda #0
 sta $5130
 bit $2002
 lda ${HIGH:04x}
 ora #12
 sta $2006
 lda ${LOW:04x}
 sta $2006
 lda $2007
 ldx ${LIMIT:04x}
 dex
Copy:
 lda $2007
 sta ${FIFO:04x},x
 dex
 bpl Copy
 lda ${LOW:04x}
 clc
 adc ${LIMIT:04x}
 sta ${LOW:04x}
 bcc SamePage
 inc ${HIGH:04x}
 lda ${HIGH:04x}
 cmp #4
 bne SamePage
 lda #0
 sta ${HIGH:04x}
 inc ${PAGE:04x}
 lda ${PAGE:04x}
 cmp #9
 bne SamePage
 lda #192
 sta ${LOW:04x}
SamePage:
 lda ${LIMIT:04x}
 sec
 sbc #1
 sta Read+1
 lda ${LIMIT:04x}
 sta ${COUNT:04x}
 jmp Done
'''
    code,labels=assemble(source,ORIGIN,dict(MapLo=0xb000,MapHi=0xb010))
    labels.update(MapLo=ORIGIN+len(code),MapHi=ORIGIN+len(code)+16)
    code,labels=assemble(source,ORIGIN,labels)
    assert labels['MapLo']==ORIGIN+len(code)
    return code+header[0x317:0x337],labels


class Bus(list):
    def __init__(self,raw):
        super().__init__([0]*65536)
        self.raw=raw
        self.upper=self.bank=self.address=self.buffer=self.latch=0
        self.in_nmi=False
        self.source_reads=[]
        self[3:11]=range(17,25)

    def __getitem__(self,at):
        if isinstance(at,int) and at==0x2002:
            self.latch=0
            return 128
        if isinstance(at,int) and at==0x2007:
            assert self.in_nmi,'Consumer PPU read'
            result=self.buffer
            physical=CHR+self.bank*1024+(self.address&1023)
            self.buffer=self.raw[physical]
            self.source_reads.append(physical)
            self.address=(self.address+1)&0x3fff
            return result
        return super().__getitem__(at)

    def __setitem__(self,at,value):
        if isinstance(at,int) and at in (0x5130,0x5123,0x2006):
            assert self.in_nmi,'Consumer PPU/mapper write'
            if at==0x5130:self.upper=value&3
            elif at==0x5123:self.bank=self.upper*256+value
            else:
                self.address=((value&63)*256 if not self.latch else (self.address&0x3f00)+value)
                self.latch^=1
        return super().__setitem__(at,value)


def invoke(cpu,target,in_nmi=False):
    bus=cpu.memory
    before=(cpu.pc,cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp)
    stack=bytes(bus[0x101+cpu.sp:0x200])
    assert cpu.sp>0x82
    bus[0x4100:0x4103]=[0x20,target&255,target>>8]
    cpu.pc=0x4100
    start=cpu.processorCycles
    bus.in_nmi=in_nmi
    while cpu.pc!=0x4103:
        cpu.step()
        assert cpu.processorCycles-start<8000
    bus.in_nmi=False
    assert cpu.sp==before[5] and bytes(bus[0x101+cpu.sp:0x200])==stack
    assert (cpu.x,cpu.y)==before[2:4]
    cycles=cpu.processorCycles-start
    if in_nmi:
        # Only outer hardware-NMI-owned CPU registers are restored here.
        cpu.pc,cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=before
    return cycles


def verify(raw,header,encoded,quantum,schedule):
    code,labels=program(header,quantum)
    bus=Bus(raw)
    bus[ORIGIN:ORIGIN+len(code)]=code
    cpu=MPU(memory=bus)
    cpu.sp=0xbe
    cpu.x,cpu.y,cpu.p=137,93,0x35
    bus[LOW],bus[HIGH],bus[PAGE]=0,1,1
    result,cycles,cuts=bytearray(),[],set()
    def pump():cycles.append(invoke(cpu,labels['Pump'],True))
    for index in range(len(encoded)):
        cpu.x,cpu.y=index&255,(index*3)&255
        cpu.p=(cpu.p&~1)|(index&1)
        carry,x,y,sp=cpu.p&1,cpu.x,cpu.y,cpu.sp
        bus[0x4200:0x4203]=[0x20,labels['ReadFifo']&255,labels['ReadFifo']>>8]
        cpu.pc=0x4200
        instructions=0
        while cpu.pc!=0x4203:
            if ((schedule=='interleaved' and (index+instructions)%5==0)
                    or cpu.pc==YIELD or cpu.pc==labels['Ready']-3):
                cuts.add(cpu.pc)
                pump()
            if cpu.pc==YIELD:
                # Genuine scheduler frames have a separate full-core proof.
                cpu.pc=(cpu.stPopWord()+1)&65535
            else:cpu.step()
            instructions+=1
            assert instructions<1000
        assert (cpu.x,cpu.y,cpu.sp,cpu.p&1)==(x,y,sp,carry)
        assert (cpu.p&0x82)==((cpu.a&0x80)|(2 if cpu.a==0 else 0))
        result.append(cpu.a)
    assert result==encoded,'FIFO source differs from bound stream'
    assert bytes(bus[3:11])==bytes(range(17,25))
    assert bus[COUNT]==0
    before=len(bus.source_reads)
    pump()
    assert len(bus.source_reads)==before
    assert (bus[PAGE],bus[HIGH],bus[LOW])==(9,3,251)
    for blocked in (0,*range(10,256)):
        bus[PAGE]=blocked
        pump()
        assert len(bus.source_reads)==before
    bus[PAGE]=9
    allowed={CHR+p*1024+j for p in current.packet.P.PAGES for j in range(1024)}
    allowed|={CHR+current.packet.P.WAVE*1024+j for j in range(192,1024)}
    assert set(bus.source_reads)<=allowed
    return dict(quantum=quantum,schedule=schedule,emitted=len(result),SHA256=H(result),
                max_producer_CPU=max(cycles),source_reads_including_dummy=len(bus.source_reads),
                reached_consumer_cuts=sorted(cuts),code_and_mapping_bytes=len(code),
                consumer_bytes=labels['Pump']-ORIGIN,producer_bytes=labels['MapLo']-labels['Pump'],
                map_bytes=32,final_cursor=[bus[PAGE],bus[HIGH],bus[LOW]],
                consumer_C_X_Y_SP_and_native_ZP_preserved=True,return_N_Z_match_byte=True,
                no_reads_outside_owned_packet=True,invalid_source_page_cases=247)


def main(output):
    raw=current.pending.Inputs.S.T.ROM.read_bytes()
    assert H(raw)==current.PARENT
    _,_,info=current.reference()
    image=current.compose(raw)
    cases=[verify(image,info['header'],info['encoded'],q,s)
           for q in (16,32,64) for s in ('interleaved','only_after_yield')]
    result=dict(passed=True,source_only=True,installable=False,Mesen=False,
        parent_SHA256=H(raw),input_image_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),cases=cases,
        missing=['fit existing executable mount','native NMI/lifecycle gates',
                 'native CHR/PPU t/v/latch/scroll restore','visible raster/audio/NMI budget',
                 'complete constructor/fault/interrupt/native tests'],
        scope='Unlinked synthetic JSR/RTS fixture. Outer NMI CPU register restore modeled. No ROM produced.')
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    main(p.parse_args().output)
