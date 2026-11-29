"""Portable private Prince grounded-contact phase gate.

Actual native contact captures run1 or original wall bumps30/32. Landing20,
falls and recovery are not captured. The floor test accepts the real source
sole within three pixels of an exposed native surface, including stance bob.
No source pose/action, foot/Y, HP or native position is written by this gate.
"""

from functools import lru_cache
from pathlib import Path
from collections import Counter
import json
from py65.devices.mpu6502 import MPU
import compose_prince_used_ledge_grab_1126 as Grab


SOURCE = r'''
StableContactPhase:
 php
 txa
 pha
 tya
 pha
 lda $c6cf
 jeq ClearHold
 lda $c616
 cmp #1
 beq Eligible
 cmp #30
 beq Eligible
 cmp #32
 jne ClearHold
Eligible:
 lda SavedJoypad1Bits
 cmp #1
 beq FacingRight
 cmp #2
 jne ClearHold
 lda $c615
 jne ClearHold
 beq DirectionReady
FacingRight:
 lda $c615
 cmp #255
 jne ClearHold
DirectionReady:
 lda $c08d
 beq NewContact
 cmp SavedJoypad1Bits
 jne ClearHold
 beq CheckFloor
NewContact:
 lda $0782
 jeq NormalPhase
 lda SavedJoypad1Bits
 cmp $6eba
 jne NormalPhase
CheckFloor:
 jsr GroundedFloor
 bcc ClearHold
 lda SavedJoypad1Bits
 sta $c08d
 pla
 tay
 pla
 tax
 plp
 lda #1
 rts
ClearHold:
 lda #0
 sta $c08d
NormalPhase:
 pla
 tay
 pla
 tax
 plp
 lda $c0a6
 rts

GroundedFloor:
 lda Player_Y_HighPos
 cmp #1
 bne NotFloor
 lda $c085
 bne NotFloor
 lda $c084
 cmp #32
 bcc NotFloor
 cmp #236
 bcs NotFloor
 ; The three-pixel window follows the native animation's real stance bob.
 clc
 adc #3
 pha
 and #15
 cmp #7
 pla
 bcs NotFloor
 and #$f0
 sec
 sbc #32
 sta $c093
 lda Player_X_Position
 clc
 adc #8
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage
 jsr ColumnAddress
 ldy $c093
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 bcc NotFloor
 tya
 sec
 sbc #16
 bcc NotFloor
 tay
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 bcs NotFloor
 sec
 rts
NotFloor:
 clc
 rts
'''


def relaxed(text):
    lines=[]
    inverse={'jeq':'bne','jne':'beq','jcs':'bcc','jcc':'bcs','jpl':'bmi','jmi':'bpl'}
    for index,line in enumerate(text.splitlines()):
        words=line.strip().split()
        if words and words[0]in inverse:
            lines.extend((f' {inverse[words[0]]} LongSkip{index}',
                          f' jmp {words[1]}',f'LongSkip{index}:'))
        else:lines.append(line)
    return '\n'.join(lines)


@lru_cache(maxsize=8)
def worker(raw,origin):
    _,labels,_,bundle,_,_=Grab.worker(raw)
    fields={name:Grab.Pipe.Cold.W.address(bundle,name)for name in Grab.Play.CONTROL_SYMBOLS}
    fields.update({name:labels[name]for name in('ColumnAddress','ReadTile','CapColumn')})
    fields['CapPage']=labels['CapColumn']+1
    code,new_labels=Grab.Pipe.Cold.Lift.assemble(relaxed(SOURCE),fields,origin)
    return code,new_labels,fields,bundle


@lru_cache(maxsize=4)
def private_part(raw):
    return Grab.Pipe.extract(raw)[0][3]


def primitive(raw,**changes):
    private=private_part(raw);origin=0xA000+len(private)
    code,labels,fields,_=worker(raw,origin)
    memory=bytearray(65536)
    memory[0xA000:0xA000+len(private)+len(code)]=private+code
    fixed=16+127*8192
    memory[0xE000:]=raw[fixed:fixed+8192]
    memory[0x95D8:0x95DA]=bytes((0,208))
    values={0xC6CF:5,0xC616:1,0xC618:1,0xC615:255,0xDC:1,0x6EBA:1,
            0x0782:15,0xC08D:0,0xC0A6:3,0xA4:1,0xC084:208,0xC085:0,
            0x75:129,0x5C:3,0xBD:176}
    values.update(changes.pop('memory',{}));values.update({int(k,16):v for k,v in changes.items()})
    for at,value in values.items():memory[at]=value
    floor=0x300+208+176+8
    memory[floor]=0x54
    for at,value in values.items():memory[at]=value
    cpu=MPU(memory=memory,pc=labels['StableContactPhase'])
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=81,71,109,0x61,224
    cpu.stPushWord(0x5AFF)
    for _ in range(600):
        if cpu.pc==0x5B00:break
        assert memory[cpu.pc],hex(cpu.pc)
        cpu.step()
    else:raise AssertionError(('Phase private bound',hex(cpu.pc)))
    assert(cpu.x,cpu.y,cpu.sp)==(71,109,224)
    assert cpu.p&0x4D==0x61&0x4D
    return dict(phase=cpu.a,latch=memory[0xC08D],health=memory[0xC6CF],
                rawcode_bytes=len(code),entry=labels['StableContactPhase'])


def check(raw):
    counts=Counter()
    for action in(0,1,7,17,20,30,32,49,74,85,91):
     for pad in(0,1,2,8,9,10,64,128,129):
      for latch in(0,1):
       for timer in(0,15):
        for foot in(204,205,206,208,209,210,211,212):
            q=primitive(raw,memory={0xC616:action,0xDC:pad,0xC08D:latch,
                                   0x0782:timer,0xC084:foot})
            hold=action in(1,30,32)and pad==1 and(latch or timer)and 205<=foot<=211
            assert q['phase']==(1 if hold else 3),(action,pad,latch,timer,foot,q)
            assert q['latch']==(1 if hold else 0),(action,pad,latch,timer,foot,q)
            assert q['health']==5
            counts['grounded_state_and_release_cases']+=1
    for changes in({0xC6CF:0},{0xC085:1},{0xA4:2},{0x300+208+176+8:0},
                    {0x300+208+160+8:0x54}):
        q=primitive(raw,memory=changes)
        assert q['phase']==3 and q['latch']==0,q
        counts['health_air_gap_and_covered_rejections']+=1
    return dict(passed=True,counts=dict(counts),scope='Private phase CPU primitives with original tile reader and attributes; no native gameplay claim')


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print(json.dumps(check(raw)),flush=True)
