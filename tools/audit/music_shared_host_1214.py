"""Cold bank resident player adapters for three original-source components."""
import json
from py65.devices.mpu6502 import MPU
from music_chain_scores_1214 import Getsu, Steve, Shinobi, S

OUT=S.ROOT/'build/music-shared-host-1214'
# Provisional assignments by source duration and loop behavior. No SFX IDs.
TRACKS={
    'GETSU FUMA':(116,107,110,113,122,119,128,81,83,86,134,91,131,95),
    'STEVE HERMANN':(1,4,2,5,3,6,7,8,9,10,14,8,10,13),
    'SHINOBI':(1,3,2,5,4,8,9,6,7,6,8,7,6,9),
}


def component(name):
    if name=='GETSU FUMA':
        banks,meta=Getsu.component()
        entry,window=meta['entry'],6
    elif name=='STEVE HERMANN':
        banks,_=Steve.prepared()
        entry,window=Steve.GATE_ENTRY,5
    else:
        port=Shinobi.component()
        entry,window=port['entry'],5
        banks=[bytes(port['images']['SHINOBI']).ljust(8192,b'\0')]
    switch='' if len(banks)==1 else '''
 ldx #5
 stx $5114
 inx
 stx $5115'''
    restore='' if not switch else '''
 lda #$fe
 sta $5114
 lda #$8e
 sta $5115'''
    asm=f"""
.segment "HOST"
 lda $0777
 and #1
 beq Active
 jmp Return
Active:
 lda $0101
 ora $0102
 bmi Stop
 lda $0102
 bne Event
 lda $0101
 beq Tick
 ldx #0
 beq Find
Event:
 ldx #7
Find:
 lsr
 bcs Found
 inx
 bne Find
Found:
 lda #$0f
 sta $4015
 lda Songs,x
 sta $dbf0
 bne Play
Tick:
 ldx $dbf0
 beq Done
Play:
 php
 sei
 {switch}
 jsr {entry}
 {restore}
 plp
 jmp Done
Stop:
 lda #0
 sta $dbf0
 sta $4015
 sta $72e5
 sta $72e6
Done:
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
Return:
 lda #$a6
 jmp $9a0c
Songs:
 .byte {','.join(map(str,TRACKS[name]))}
"""
    code=S.M.assemble(asm,{'HOST':(0xdb00,240)})['images']['HOST']
    bank=banks[window-5]
    assert not any(bank[0x1b00:0x1c00])
    banks[window-5]=bank[:0x1b00]+code+bank[0x1b00+len(code):]
    return banks,window,entry


class Bus(list):
    def __setitem__(self,k,v):
        if isinstance(k,int):
            if 0x4000<=k<0x4014:self.writes+=1
            if self.alias and 0x8000<=k<0xc000 and k//8192==self.window-1:
                list.__setitem__(self,0xc000+(k&8191),v)
            if self.alias and 0xc000<=k<0xe000:
                list.__setitem__(self,(self.window-1)*8192+(k&8191),v)
        super().__setitem__(k,v)


def test(name):
    banks,window,entry=component(name)
    mem=Bus([0]*65536)
    mem.alias=len(banks)==2
    mem.window=window
    mem.writes=0
    mem[0xc000:0xe000]=banks[window-5]
    if mem.alias:mem[0x8000:0xc000]=b''.join(banks)
    cpu=MPU(memory=mem)
    def call(a,b,want):
        mem[0x101:0x103]=[a,b]
        mem[:256]=bytes((i+cpu.processorCycles)&255 for i in range(256))
        saved=mem[:256]
        cpu.pc=0xdb00
        seen=[]
        before=cpu.processorCycles
        while cpu.pc!=0x9a0c:
            if cpu.pc==entry:seen.append(cpu.a)
            if cpu.processorCycles-before>30000:raise ValueError((name,hex(cpu.pc)))
            cpu.step()
        assert seen==want and mem[:256]==saved and cpu.sp==255
        assert cpu.a==0xa6 and not any(mem[0x101:0x106])
        if mem.alias and want:assert mem[0x5114:0x5116]==[0xfe,0x8e]
        return cpu.processorCycles-before
    result=[]
    for i,track in enumerate(TRACKS[name]):
        start=mem.writes
        request=[0,0]
        request[i//7]=1<<(i%7)
        peak=call(*request,[track])
        for _ in range(119):peak=max(peak,call(0,0,[0]))
        assert mem.writes>start and mem[0xdbf0]==track
        call(0x80,0,[])
        call(0,0,[])
        assert not mem[0x4015] and not mem[0xdbf0]
        result.append(dict(track=track,peak=peak,stores=mem.writes-start))
    return dict(rows=result,window=window,sizes=[len(S.encode(b)) for b in banks])


if __name__=='__main__':
    rows={}
    for name in TRACKS:
        rows[name]=test(name)
        print(name,rows[name]['sizes'],flush=True)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(dict(rows=rows,
        scope='CPU host routing, 120 calls per selection plus stop and idle. No emulator or SFX mixer.'),indent=2)+'\n')
