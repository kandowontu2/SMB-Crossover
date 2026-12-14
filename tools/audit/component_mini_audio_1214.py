"""Standalone NES instrument adapter for the supplied GB score. WRAM model only."""
import json
from py65.devices.mpu6502 import MPU
import component_mini_score_1214 as S
from component_fast_music_1214 import encode

PLAYER="""
Track=$bf12
Age=$bf13
Gain=$bf17
Countdown=$bf1b
Step=$bf1f
Duty=$bf23
RowTick=$bf27
Init:
 stx Track
 lda #15
 sta $4015
 lda #8
 sta $4001
 sta $4005
 jsr Silence
 ldx Track
 jmp Play
Silence:
 lda #$30
 sta $4000
 sta $4004
 sta $400c
 lda #$80
 sta $4008
 lda #0
 ldy #3
Zero:
 sta Gain,y
 sta Countdown,y
 sta Age,y
 sta Duty,y
 dey
 bpl Zero
 rts
Frame:
 jsr Tick
 bcc Later
 lda #0
 sta RowTick
 beq Begin
Later:
 inc RowTick
Begin:
 ldx #3
Channel:
 lda Instruments,x
 and #15
 cmp #14
 bne NotCut
 lda Parameters,x
 cmp RowTick
 bne Normal
 lda #0
 sta Gain,x
 cpx #2
 bne Send
 lda #$80
 sta $4008
 jmp Finish
NotCut:
 cmp #7
 bne Normal
 lda Parameters,x
 jmp Trigger
Normal:
 lda #0
Trigger:
 cmp RowTick
 bne Sustain
 lda Notes,x
 cmp #90
 bcs Sustain
 jsr Strike
 jmp Finish
Sustain:
 lda Gain,x
 beq Finish
 inc Age,x
 cpx #2
 bne Envelope
 lda Step,x
 beq Finish
 cmp Age,x
 bne Finish
 lda #$80
 sta $4008
 lda #0
 sta Gain,x
 jmp Finish
Envelope:
 dec Countdown,x
 bne DutyTest
 lda Step,x
 sta Countdown,x
 dec Gain,x
 jmp Send
DutyTest:
 lda Age,x
 cmp #1
 bne Finish
 ldy Track
 lda PulseMod,y
 beq Finish
 cpx #2
 bcs Finish
 lda #$80
 sta Duty,x
Send:
 jsr Volume
Finish:
 dex
 bmi Return
 jmp Channel
Return:
 rts
Volume:
 ldy Offsets,x
 lda Gain,x
 ora Duty,x
 ora #$30
 sta $4000,y
 rts
Strike:
 lda #0
 sta Age,x
 cpx #3
 bne Pitched
 lda #12
 sta Gain,x
 lda #1
 sta Step,x
 sta Countdown,x
 lda Notes,x
 cmp #50
 lda #4
 bcs Short
 lda #9
Short:
 sta $400e
 lda #$f8
 sta $400f
 jmp Volume
Pitched:
 cpx #2
 bne Pulse
 ldy Track
 lda WaveLength,y
 sta Step,x
 lda #1
 sta Gain,x
 lda #$ff
 sta $4008
 ldy Notes,x
 lda TriangleLo,y
 sta $400a
 lda TriangleHi,y
 ora #$f8
 sta $400b
 rts
Pulse:
 ldy Track
 lda PulseDuty,y
 sta Duty,x
 lda PulseLength,y
 sta Step,x
 lda PulseGain,y
 sta Gain,x
 lda Instruments,x
 and #$f0
 cmp #$90
 bne Death
 lda #3
 sta Step,x
Death:
 cpy #6
 bne Set
 lda Instruments,x
 and #$f0
 cmp #$30
 bne Set
 lda #0
 sta Duty,x
Set:
 lda Step,x
 sta Countdown,x
 jsr Volume
 ldy Notes,x
 lda PulseLo,y
 pha
 lda PulseHi,y
 ora #$f8
 ldy Offsets,x
 sta $4003,y
 pla
 sta $4002,y
 rts
Offsets: .byte 0,4,8,12
"""
def instruments():
    raw=(S.Path.home()/'Downloads/SuperMarioBrosMini.gb').read_bytes()
    tables={key:[] for key in ('PulseGain','PulseLength','PulseDuty','PulseMod','WaveLength')}
    for addr in S.ADDRESSES:
        bank=(addr//16384-1)*16384
        pulse,wave,noise,_,shape=S.unpack_from('<5H',raw,addr+11)
        assert raw[bank+shape:bank+shape+16]==bytes.fromhex('0123456789abcdeffedcba9876543210')
        _,duty,env,lo,hi,ctrl=raw[bank+pulse:bank+pulse+6]
        assert not env&8 and raw[bank+wave+1]==32
        tables['PulseGain'].append(env>>4)
        tables['PulseLength'].append((env&7) or 255)
        tables['PulseDuty'].append(0 if lo|hi and addr!=0x14852 else duty&192)
        tables['PulseMod'].append(int(bool(lo|hi) and addr!=0x14852))
        length=raw[bank+wave]
        tables['WaveLength'].append(max(1,round((256-length)*60/256)) if raw[bank+wave+5]&64 else 0)
    return instrument_tables(tables)

def instrument_tables(tables):
    tables=dict(tables)
    if set(tables)!={'PulseGain','PulseLength','PulseDuty','PulseMod','WaveLength'}:
        raise ValueError('Missing or unknown instrument column')
    if not tables['PulseGain'] or len({len(col) for col in tables.values()})!=1:
        raise ValueError('Inconsistent instrument column lengths')
    for prefix,divider in [('Triangle',32),('Pulse',16)]:
        values=[round(1789773/(divider*440*2**((n-33)/12)))-1 for n in range(90)]
        assert min(values)>=0 and max(values)<2048
        tables[prefix+'Lo']=[v&255 for v in values]
        tables[prefix+'Hi']=[v>>8 for v in values]
    return ''.join(k+': .byte '+','.join(map(str,v))+'\n' for k,v in tables.items())
def component():
    obj,_=S.compile_score(PLAYER+instruments(),True)
    assert len(obj['images']['PLAYER'])<=0x1f00
    return obj

class Bus(list):
    def __setitem__(self,key,value):
        if isinstance(key,int) and key>=0x4000:
            assert 0xbf00<=key<0xbf28 or key in (0x4000,0x4001,0x4002,0x4003,0x4004,0x4005,0x4006,0x4007,0x4008,0x400a,0x400b,0x400c,0x400e,0x400f,0x4015),hex(key)
            if key<0x5000:self.writes.append((key,value))
        super().__setitem__(key,value)

def test():
    obj=component()
    data=bytes(obj['images']['PLAYER'])
    bus=Bus([0]*65536)
    bus[0xa000:0xa000+len(data)]=data
    cpu=MPU(memory=bus)
    def call(name):
        bus.writes=[]
        cpu.pc=obj['symbols'][name]
        cpu.sp=255
        cpu.stPushWord(0x5fff)
        start=cpu.processorCycles
        while cpu.pc!=0x6000:
            assert 0xa000<=cpu.pc<0xbf00 and cpu.processorCycles-start<3000
            cpu.step()
        assert cpu.sp==255
        return cpu.processorCycles-start
    results=[]
    for track,(tempo,seq) in enumerate(S.sources()):
        cpu.x=track
        call('Init')
        peak=ticks=0
        actual=[0]*4
        expected=[0]*4
        trace=bytearray()
        order=row=0
        seen=set()
        for cycle in range(2):
            seen.clear()
            while (order,row) not in seen:
                seen.add((order,row))
                events=seq[order][row]
                row+=1
                for ch,(note,fx,arg) in enumerate(events):
                    fx&=15
                    if note<90 and not (fx==14 and arg==0):expected[ch]+=1
                    if fx==15:tempo=arg
                    if fx==11:order,row=arg-1,0
                    if fx==13:row=64
                if row==64:order,row=(order+1)%len(seq),0
                for t in range(tempo):
                    peak=max(peak,call('Frame'))
                    trace.append(255)
                    for addr,v in bus.writes:
                        trace.extend((addr&255,v))
                    for ch,(note,fx,arg) in enumerate(events):
                        trigger=note<90 and not (fx&15==14 and arg==0) and t==(arg if fx&15==7 else 0)
                        register=0x4003+4*ch
                        hits=sum(addr==register for addr,v in bus.writes)
                        assert hits==int(trigger),(track,ticks,ch,hits,events)
                        if hits and ch<3:
                            period=bus[register-1]+256*(bus[register]&7)
                            frequency=1789773/((32 if ch==2 else 16)*(1+period))
                            assert abs(frequency/(440*2**((note-33)/12))-1)<.015
                        actual[ch]+=hits
                    ticks+=1
                    assert ticks<20000
        assert actual==expected
        call('Silence')
        assert [bus[v] for v in (0x4000,0x4004,0x4008,0x400c)]==[48,48,128,48]
        results.append(dict(track=track,ticks=ticks,onsets=actual,peak=peak,trace=S.H(trace)))
    return dict(passed=True,bytes=len(data),compressed=len(encode(data.ljust(8192,b'\0'))),rows=results,
        scope='Standalone 6502 audio. Two traversals per cue. Pitch and onset checks use the tracker model. NES percussion and envelopes approximate GB timbre. No ROM install or SFX mixing.')
if __name__=='__main__':
    result=test()
    print(result['bytes'],result['compressed'],max(x['peak']for x in result['rows']))
    S.OUT.mkdir(exist_ok=True)
    (S.OUT/'audio.json').write_text(json.dumps(result,indent=2)+'\n')
