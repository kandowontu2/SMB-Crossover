"""Two-player life accounting and protected reentry in the private build."""
from pathlib import Path
import json
from py65.devices.mpu6502 import MPU

# X selects the victim, Y selects the survivor. Lives use SMB's reserve
# count (zero means currently on the last life, FF means out). $766 is
# the retired menu status after commit. Never debit a partner's last life.
DEBIT="""
lda $075f,x
beq @borrow
bmi @out
dec $075f,x
bpl @rejoin
borrow:
lda $075f,y
beq @empty
bmi @empty
sec
sbc #$01
sta $075f,y
rejoin:
lda #$5a
rts
empty:
dec $075f,x
out:
lda #$ff
rts
"""

def worker():
    from coop_mario_kernel import assemble
    return assemble("""
lda $0f
cmp #$06
bne @partner
jsr @lead
partner:
lda $0766
bmi @absent
lda $5d9e
cmp #$e0
bcs @lost
jmp $c4b9
lost:
cmp #$ff
beq @waiting
; Match the donor's first 88 updates before debiting reserves.
lda #$58
sta $5da8
lda #$00
ldx #$1d
clear:
sta $5d9f,x
dex
cpx #$09
bne @clear
absent:
lda #$ff
sta $5d9e
sta $5d9d
sec
rts
waiting:
dec $5da8
bne @absent
lda $5db9
bne @restore
ldx #$07
ldy #$00
jsr @debit
sta $5da8
inc $5db9
bne @absent
restore:
lda $0f
cmp #$0b
beq @retry
lda $a4
cmp #$01
bne @retry
lda $0571
jsr @beside
sta $5d9d
lda $bd
cmp #$d0
bcs @retry
adc #$10
sta $5d9e
lda #$00
ldx #$1d
clearMotion:
sta $5d9f,x
dex
bpl @clearMotion
lda $071f
sta $5da1
sta $5db7
lda #$f0
sta $5da8
jmp $c4b9
retry:
inc $5da8
bne @absent
debit:
"""+DEBIT+"""
lead:
; Timeouts are shared. Do not rescue onto a dead or absent player.
lda $075e
bne @wipe
lda $5d9c
cmp #$c2
bne @wipe
lda $5d9e
cmp #$e0
bcc @checkReserve
; A second loss can precede the partner's normal debit. Charge once
; before the native team restart clears the partner's animation state.
lda $5db9
bne @wipe
lda $0766
bmi @wipe
dec $0766
inc $5db9
rts
checkReserve:
lda $0766
bmi @wipe
ldx #$00
ldy #$07
jsr @debit
bmi @wipe
lda $5d9d
jsr @beside
adc $071f
sta $75
lda $071d
adc #$00
sta $5c
lda $5d9e
sec
sbc #$10
sta $bd
lda #$01
sta $a4
sta $0759
lda #$00
sta $46
sta $8e
sta $1e
sta $074a
sta $0715
sta $0726
sta $075b
lda #$0c
sta $079b
lda #$08
sta $0f
wipe:
rts
beside:
cmp #$e7
bcs @mirror
adc #$0a
rts
mirror:
sbc #$0a
clc
rts
""",0xca29)

def route(text):
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    return (text[:a]+"""
 local px=r(0x75)+256*r(0x5c)
 local jump=false
 for i=0,5 do
  if r(16+i)==1 and r(23+i)==6 and r(31+i)<2 then
   local gap=r(0x76+i)+256*r(0x5d+i)-px
   if gap>0 and gap<28 then jump=true end
  end
 end
 emu.setInput({right=n>14 and px<130,a=jump},0,0)
 emu.setInput({right=n>=80 and n<340},1,1)
 local y=r(0x5d9e)
 if n>30 and (n%50==0 or qm.oldLife~=r(0x766) or qm.oldY~=y or qm.oldMode~=r(15)) then
  qm.loss=qm.loss or {}
  if #qm.loss<100 then
   table.insert(qm.loss,{n,r(0xf),r(0x75f),r(0x766),r(0x571),r(0x5d9d),y,r(0x5da8),r(0x5daa),r(0x5db9),r(0xbd),r(0xa4),r(0x74a),r(0x715),r(0x79b)})
  end
  qm.oldLife=r(0x766)
  qm.oldMode=r(15)
  qm.oldY=y
 end
"""+text[b:]).replace('>=186','>=610').replace('#audio.frames<=192','#audio.frames<=690')

def verify(result,receipt,lead=False):
    for row in result['rows'].values():
        s=row['receipt']['qm']['loss']
        assert s[0][2:4]==[2,2]
        if lead:
            death=next(v for v in s if v[1]==11)
            back=next(v for v in s if v[2]==1)
            assert back[0]>death[0] and back[1]==8 and back[14]==12
            assert all(v[3]==2 and v[1] in (8,11) for v in s)
            stable=next(v for v in s if v[0]>back[0])
            assert stable[4]-stable[5]==10 and stable[10]+16==stable[6]
            continue
        start=next(v for v in s if v[6]==255)
        debit=next(v for v in s if v[3]==1)
        back=next(v for v in s if v[0]>debit[0] and v[6]<224)
        assert debit[0]-start[0]==88 and back[0]-debit[0]==90
        assert back[5]-back[4]==10 and back[7]>0
        assert all(v[1:3]==[8,2] and v[8]==0 for v in s)
    result['scope']=('P1' if lead else 'P2')+' side contact, reserve debit and protected rejoin with either brother leading.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

def verify_wipe(result,receipt):
    for row in result['rows'].values():
        s=row['receipt']['qm']['loss']
        assert s[0][2:4]==[2,2]
        fallen=next(v for v in s if v[6]==255)
        both=next(v for v in s if v[1]==11 and v[6]==255)
        retry=next(v for v in s if v[1]==0 and v[0]>both[0])
        assert fallen[0]<both[0]<retry[0]
        assert retry[2:4]==[1,1] and s[-1][1:4]==[8,1,1]
        assert s[-1][6]==192
    result['scope']='P2 falls first, then P1. One stage restart and one reserve spent per player.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')

def check(image=None):
    from coop_mario_kernel import assemble
    from coop_land import LAND
    start=0xc4b9+len(assemble(LAND,0xc4b9))
    body=assemble(DEBIT,start)
    assert start+len(body)<=0xcb0b
    if image is not None:
        page=image[16+78*8192:16+79*8192]
        assert page[0xa29:0xa29+len(worker())]==worker()
        assert page.count(body)==1
        start=0xc000+page.index(body)
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    m[start:start+len(body)]=body
    count=0
    for x,y in ((0,7),(7,0)):
        for own in (*range(128),255):
            for other in (*range(128),255):
                m[0x75f+x],m[0x75f+y]=own,other
                cpu.x,cpu.y,cpu.pc,cpu.sp=x,y,start,255
                cpu.stPushWord(0x7fff)
                for _ in range(20):
                    if cpu.pc==0x8000:break
                    cpu.step()
                assert cpu.pc==0x8000 and cpu.sp==255 and (cpu.x,cpu.y)==(x,y)
                take=own==0 and 0<other<128
                remaining=own-1 if 0<own<128 else 0 if take else 255
                assert (m[0x75f+x],m[0x75f+y])==(remaining,other-take)
                assert cpu.a==(255 if remaining==255 else 90)
                count+=1
    return dict(cases=count,bytes=len(body),source_only=image is None)

def check_worker(image):
    """Enter the mounted lifecycle prologue through both paths, before movement."""
    from itertools import product
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    m[0xc000:0xe000]=image[16+78*8192:16+79*8192]
    def tick():
        cpu.pc,cpu.sp=0xca29,255
        cpu.stPushWord(0x7fff)
        for _ in range(400):
            if cpu.pc==0xc4b9:return True
            if cpu.pc==0x8000:return False
            cpu.step()
        raise AssertionError(hex(cpu.pc))
    count=0
    for owner,reserve,spare,x,scroll in product((0,7),(0,1,2),(1,2), (1,125,230,231,240), (0,123,255)):
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x5d9c]=194
        m[0x75f+owner],m[0x766-owner]=reserve,spare
        m[0x71f],m[0x71d]=scroll,3
        m[0x571],m[0xbd],m[0xa4]=x,176,1
        m[0x5d9d],m[0x5d9e]=x,192
        target=x+10 if x<=230 else x-10
        if owner==7:
            m[15],m[0x5d9e]=8,224
            assert not tick()
            for i in range(178):
                assert tick()==(i==177)
                if i<177:assert m[0x5d9d]==255
            assert m[0x5d9d]==target and m[0x5da8]==240
        else:
            m[15]=6
            assert tick() and m[15]==8 and m[0x79b]==12
            assert m[0x75]+256*m[0x5c]==768+scroll+target
        assert m[0x75f+owner]==max(0,reserve-1)
        assert m[0x766-owner]==spare-int(reserve==0)
        count+=1
    return count

def reference():
    import run_stdout_mesen_1110 as runner
    import benj_mario_donor_trace_1030_v1 as donor
    result=dict(reference=donor.EXPECTED,columns='poll,mode,task,subroutine,reserves,x,y,scroll,protection',
                accounting=check(),scope='v44 controller traces. Active player contexts alternate. No co-op ROM installation.')
    for variant,key in enumerate(('wipe','rescue')):
        run=runner.run(Path('tools/audit/coop_benj_death.lua'),donor.DONOR,
                       Path('build/madeline-1226/capture'),donor.EXPECTED,90,variant=variant)
        assert run['passed']
        result[key]=run['receipt']['samples']
    rescue={s[0]:s for s in result['rescue']}
    wipe={s[0]:s for s in result['wipe']}
    assert rescue[500][3:5]==[11,2] and rescue[588][3:5]==[13,1]
    assert rescue[679][3:]==[8,1,131,176,121,12]
    assert rescue[700][3:7]==[8,2,121,176]
    assert wipe[971][2:5]==[0,0,1] and wipe[1130][2:5]==wipe[1131][2:5]==[3,8,1]
    Path('docs/qa/coop-benj-death.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(result['accounting'])
