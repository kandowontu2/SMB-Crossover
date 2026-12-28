"""Two-player life accounting. Source test only until both death paths are wired."""
from pathlib import Path
import json
from py65.devices.mpu6502 import MPU
from coop_mario_kernel import assemble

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

def check():
    from coop_land import LAND
    start=0xc4b9+len(assemble(LAND,0xc4b9))
    body=assemble(DEBIT,start)
    assert start+len(body)<=0xcb0b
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
    return dict(cases=count,bytes=len(body),source_only=True)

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
