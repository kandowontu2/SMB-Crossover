"""Isolated CPU fixture only. Never write CHR331 or install this decoder."""
from py65.devices.mpu6502 import MPU
import study_jay_lives_pending_1215 as pending


def kernel():
    labels = pending.program()[1]
    # Existing NextPage suffix checks eligibility and decrements a dead X.
    call = pending.frc(1, labels['NoYield']-8)
    text = '''
 lda $08
 pha
 lda $09
 pha
 lda #1
 sta $03
 sta $09
 lda #$d1
 sta $04
 lda #0
 sta $05
 lda #$a0
 sta $06
Token:
 lda $05
 cmp #$c0
 bne Flags
 lda $06
 cmp #$a8
 beq Finish
Flags:
 lsr $09
 bne Ready
 jsr Fetch
 bcc Failed
 ror
 sta $09
Ready:
 bcs Match
 jsr Fetch
 bcc Failed
 jsr Emit
 bcs Token
Failed:
 clc
 bcc Return
Finish:
 lda $03
 bne Failed
 lda $04
 cmp #$d8
 bne Failed
Return:
 pla
 sta $09
 pla
 sta $08
 rts
Match:
 jsr Fetch
 bcc Failed
 sta $07
 jsr Fetch
 bcc Failed
 tax
 and #15
 clc
 adc #3
 sta $c03c
 txa
 lsr
 lsr
 lsr
 lsr
 sta $08
 ora $07
 beq Failed
 lda $05
 sec
 sbc $07
 sta $07
 lda $06
 sbc $08
 cmp #$a0
 bcc Failed
 sta $08
Copy:
 ldy #0
 lda ($07),y
 jsr Emit
 bcc Failed
 inc $07
 bne Same
 inc $08
Same:
 dec $c03c
 bne Copy
 jmp Token
Fetch:
 lda $04
 cmp #$d2
 bne Limit
 lda $03
 cmp #$5e
 bne Limit
 lda #$61
 sta $03
Limit:
 lda $04
 cmp #$d8
 beq Bad
 ldy #0
 lda ($03),y
 inc $03
 bne OK
 inc $04
OK:
 sec
 rts
Bad:
 clc
 rts
Emit:
 tax
 lda $06
 cmp #$a8
 bne Write
 lda $05
 cmp #$c0
 beq Bad
Write:
 txa
 sta ($05),y
 cmp ($05),y
 bne Bad
 inc $05
 bne Check
 inc $06
Check:
 lda $05
 and #63
 bne OK
''' + call + '''
 sec
 rts'''
    return pending.Mount.assemble(text,0xd000)


def run(stream, code):
    cpu = MPU(pc=0xd000)
    m = cpu.memory
    m[0xd000:0xd800] = stream
    m[0xd000:0xd000+len(code)] = code
    m[8:10] = [37,84]
    cpu.sp = 0xbe
    spans = []
    last = 0
    while cpu.sp != 0xc0:
        assert cpu.processorCycles < 500000
        if cpu.pc == 0x15a:
            assert cpu.a == 1 and m[0x16c:0x16e] == [0xd3,0xbc]
            spans.append(cpu.processorCycles-last)
            last = cpu.processorCycles
            # Cost model only. Exclude context switch and scheduler overhead.
            m[0x15a] = 0x60
            cpu.a = cpu.x = cpu.y = 0xaa
        cpu.step()
    assert m[8:10] == [37,84]
    return (cpu.p & 1, bytes(m[0xa000:0xa8c0]), m[3:7]), spans, cpu.processorCycles


def integrated(code, expected):
    from unittest.mock import patch
    s = pending.Inputs.S
    raw = pending.Inputs.current()
    image, info = pending.prototype(raw)
    completed = []
    class Bus(s.Bus):
        overlay = False
        def __getitem__(self, addr):
            value = super().__getitem__(addr)
            if isinstance(addr,int) and 0xd000 <= addr < 0xd000+len(code) and self.rawtags[2]==2:
                if self.overlay and self.jay_active:
                    return code[addr-0xd000]
            return value
    class CPU(s.CPU):
        def step(self):
            m = self.memory
            if isinstance(m,Bus) and self.pc==0xd000 and m.rawtags[2]==2 and m.jay_active:
                m.overlay = True
            if isinstance(m,Bus) and m.overlay and self.pc==0xb8e6 and m.rawtags[1]==1:
                assert self.p&1 and bytes(m.ram[3][:2240])==expected
                completed.append(True)
                m.overlay = False
            return super().step()
    def timing(spans, slow, pages):
        assert not slow and len(spans)==337
        print('inner maximum',max(spans[pages[0]-1:pages[0]+34]),flush=True)
    with patch.object(s,'CPU',CPU), patch.object(s,'Bus',Bus):
        for name, flag in (('JAY MCCRAY',0x76e),('STEVE HERMANN',0x757)):
            pending.early(image,name,expected=info['decoded'],inner_fixture=timing)
            pending.early(image,name,{flag:1},expected=info['decoded'])
            print(name,'skip passed',flush=True)
        assert len(completed)==4


if __name__ == '__main__':
    rom = pending.Inputs.S.T.ROM.read_bytes()
    stream = rom[1387536:1387536+2048]
    code, labels = kernel()
    print('kernel',len(code),labels)
    assert len(code)<=257
    baseline,_,ticks = run(stream,stream[:257])
    trial,spans,total = run(stream,code)
    assert baseline[0] and baseline==trial and len(spans)==35
    print(ticks,total,len(spans),max(spans))
    import sys
    if '--integrated' in sys.argv:
        integrated(code, baseline[1])
