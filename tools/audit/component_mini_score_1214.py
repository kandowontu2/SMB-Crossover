"""Build a byte-indexed four-channel Game Boy score and test its 6502 row reader."""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
import json
from component_direct_music_1214 import assemble
from py65.devices.mpu6502 import MPU
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/mini-music-1214'
H=lambda data:sha256(data).hexdigest()
ADDRESSES=(0x21f17,0x3aa41,0xd6875,0xb7fc7,0xd5cf9,0xf5989,0x14852,0xe1d62,0xe5ffe,0x5554,0xea535)
EMPTY=bytes((90,0,0))
def sources():
    raw=(Path.home()/'Downloads/SuperMarioBrosMini.gb').read_bytes()
    assert H(raw)=='837d39a438f85c5b3ef32c4e41c6c4403147046a7e93bdeac039a09a4a202c81'
    for address in ADDRESSES:
        start=address&~16383
        bank=raw[start:start+16384]
        def index(p):
            assert 0x4000<=p<0x8000
            return p-0x4000
        meta=unpack_from('<10H',raw,address+1)
        n=bank[index(meta[0])]
        assert n%2==0 and n>0
        patterns=[]
        for offset in range(0,n,2):
            voices=[]
            for ptr in meta[1:5]:
                p=index(unpack_from('<H',bank,index(ptr)+offset)[0])
                assert p+192<=16384
                voices.append([bank[j:j+3] for j in range(p,p+192,3)])
            patterns.append(tuple(zip(*voices)))
        yield raw[address],patterns
def intern(table,value):
    if value not in table:table.append(value)
    return table.index(value)
def pack(tracks=None):
    events=[EMPTY]
    patterns=[]
    orders=[]
    for tempo,sequence in sources() if tracks is None else tracks:
        if not 1<=tempo<=255 or not 1<=len(sequence)<=255:
            raise ValueError('Tempo and order count must be nonzero bytes')
        orders.append((tempo,[intern(patterns,p) for p in sequence]))
    if not orders or sum(2+len(seq) for _,seq in orders)>256:
        raise ValueError('Order directory must fit one indexed page')
    streams=[]
    for pattern in patterns:
        if len(pattern)!=64 or any(len(row)!=4 for row in pattern):
            raise ValueError('Each pattern must have 64 four-channel rows')
        stream=bytearray()
        skip=0
        for row in pattern:
            mask=sum(1<<i for i,v in enumerate(row) if v!=EMPTY)
            if not mask:
                skip+=1
                continue
            if skip:stream.append(128+skip)
            skip=0
            stream.append(mask)
            stream.extend(intern(events,x) for x in row if x!=EMPTY)
        if skip:stream.append(128+skip)
        streams.append(stream)
    assert len(events)<=256 and len(patterns)<=256
    return events,patterns,orders,streams
CODE="""
.segment "PLAYER"
Ptr=$00
Remaining=$02
Notes=$0300
Instruments=$0304
Parameters=$0308
Base=$030c
Length=$030d
Order=$030e
Row=$030f
Delay=$0310
Tempo=$0311
Play:
 ldy OrderOffsets,x
 lda Orders,y
 sta Tempo
 iny
 lda Orders,y
 sta Length
 iny
 sty Base
 lda #0
 sta Delay
 sta Order
Mount:
 lda #0
 sta Row
 lda Order
 clc
 adc Base
 tay
 ldx Orders,y
 jmp Start
Tick:
 lda Delay
 beq Read
 dec Delay
 clc
 rts
Read:
 jsr Next
 inc Row
 ldx #0
Control:
 lda Instruments,x
 and #15
 cmp #15
 bne Jump
 lda Parameters,x
 sta Tempo
 bne Continue
Jump:
 cmp #11
 bne Break
 lda Parameters,x
 sec
 sbc #1
 sta Order
 lda #65
 sta Row
 bne Continue
Break:
 cmp #13
 bne Continue
 lda #64
 sta Row
Continue:
 inx
 cpx #4
 bne Control
 lda Tempo
 sec
 sbc #1
 sta Delay
 lda Row
 cmp #64
 bcc Ready
 bne New
 inc Order
 lda Order
 cmp Length
 bcc New
 lda #0
 sta Order
New:
 jsr Mount
Ready:
 sec
 rts
Start:
 lda Low,x
 sta Ptr
 lda High,x
 sta Ptr+1
 lda #0
 sta Remaining
 rts
Next:
 ldx #3
Clear:
 lda #90
 sta Notes,x
 lda #0
 sta Instruments,x
 sta Parameters,x
 dex
 bpl Clear
 lda Remaining
 beq Fetch
 dec Remaining
 rts
Fetch:
 ldy #0
 lda (Ptr),y
 iny
 cmp #128
 bcc Data
 sbc #129
 sta Remaining
 jmp Advance
Data:
 ldx #0
Voice:
 lsr
 bcc Skip
 pha
 tya
 pha
 lda (Ptr),y
 tay
 lda Pitch,y
 sta Notes,x
 lda Effect,y
 sta Instruments,x
 lda Argument,y
 sta Parameters,x
 pla
 tay
 iny
 pla
Skip:
 inx
 cpx #4
 bne Voice
Advance:
 tya
 clc
 adc Ptr
 sta Ptr
 bcc Done
 inc Ptr+1
Done:
 rts
"""
def compile_score(extension="",private=False,origin=0xa000,tracks=None):
    events,patterns,orders,streams=pack(tracks)
    def table(name,values):
        return name+': .byte '+','.join(map(str,values))+'\n'
    labels=['P'+str(i) for i in range(len(streams))]
    src=CODE+table('Low',['<'+x for x in labels])+table('High',['>'+x for x in labels])
    for k,name in enumerate(('Pitch','Effect','Argument')):
        src+=table(name,[x[k] for x in events])
    src+=table('OrderOffsets',[sum(2+len(seq)for _,seq in orders[:i]) for i in range(len(orders))])
    src+=table('Orders',[v for tempo,seq in orders for v in [tempo,len(seq),*seq]])
    src+=''.join(table(name,stream) for name,stream in zip(labels,streams))
    if private:src=src.replace("$03",f"${(origin>>8)+31:02x}")
    return assemble(src+extension,{'PLAYER':(origin,8192)}),streams
def test():
    obj,streams=compile_score()
    data=obj['images']['PLAYER']
    labels=obj['symbols']
    cpu=MPU()
    m=cpu.memory
    m[0xa000:0xa000+len(data)]=data
    def call(label):
        cpu.pc=labels[label]
        cpu.sp=255
        cpu.stPushWord(0x5fff)
        start=cpu.processorCycles
        while cpu.pc!=0x6000:
            assert 0xa000<=cpu.pc<labels['Low'] and cpu.processorCycles-start<1000
            cpu.step()
        assert cpu.sp==255
        return cpu.processorCycles-start
    peak=rows=total=0
    for track,(tempo,sequence) in enumerate(sources()):
        address=labels['Orders']+m[labels['OrderOffsets']+track]
        assert m[address:address+2]==[tempo,len(sequence)]
        for k,pattern in enumerate(sequence):
            idx=cpu.x=m[address+2+k]
            call('Start')
            for row in pattern:
                cost=call('Next')
                peak=max(peak,cost)
                total+=cost
                rows+=1
                assert tuple(bytes(m[j:j+12:4])for j in range(768,772))==row
            assert m[2]==0 and m[0]+256*m[1]==labels['P'+str(idx)]+len(streams[idx])
    assert rows==4544
    coverage=[]
    tick_peak=0
    for track,(tempo,sequence) in enumerate(sources()):
        cpu.x=track
        call('Play')
        order=line=ticks=0
        seen=set()
        loops=0
        while loops<2:
            if (order,line) in seen:
                loops+=1
                seen.clear()
            seen.add((order,line))
            row=sequence[order][line]
            assert m[0x30e:0x310]==[order,line]
            line+=1
            for note,effect,value in row:
                if effect%16==15:
                    assert value
                    tempo=value
                if effect%16==13:
                    assert value==1
                    line=64
                if effect%16==11:
                    order=value-1
                    line=0
            if line==64:order,line=(order+1)%len(sequence),0
            for t in range(tempo):
                tick_peak=max(tick_peak,call('Tick'))
                assert cpu.p&1==int(t==0)
                assert tuple(bytes(m[j:j+12:4])for j in range(768,772))==row
                ticks+=1
                assert ticks<20000
        coverage.append(ticks)
    return dict(passed=True,control_ticks=coverage,tick_peak=tick_peak,rows=rows,channels=4,tracks=len(ADDRESSES),patterns=len(streams),
      bytes=len(data),SHA256=H(data),maximum_cycles=peak,mean_cycles=round(total/rows,2),
      scope='Every stored row in source order including unused tails. Sequencer tested against a Python model through two loop boundaries. No GB timing oracle, instrument rendering or installed change.')
if __name__=='__main__':
    result=test()
    print(result)
    OUT.mkdir(exist_ok=True)
    (OUT/'reader.json').write_text(json.dumps(result,indent=2)+'\n')
