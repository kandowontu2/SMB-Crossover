"""Page-oriented InitializeMemory in the existing E127 routine."""
from py65.devices.mpu6502 import MPU
from study_prince_byte_group_1215 import assemble
import study_lives_clear_1215 as C
import json
from pathlib import Path

AT=16+127*8192+0x410
OLD=bytes.fromhex('a207a9008509860ae002f016e001d004c037b00ee000d008c0de9004c0ec9002910988c0ffd0e1ca10dca90060')

def program():
    code,_=assemble('''ldx #7
 lda #0
 sta $09
Page:
 stx $0a
Byte:
 sta ($09),y
 dey
 cpy #255
 bne Byte
 dex
 bmi Done
 beq Zero
 cpx #2
 bne Page
 dex
 ldy #54
 bne Page
Zero:
 stx $0a
High:
 sta ($09),y
 dey
 cpy #235
 bne High
 ldy #221
 bne Byte
Done:
 lda #0
 rts''',0xe410)
    assert len(code)<=45,len(code)
    return code.ljust(45,b'\xea')

def compose(raw):
    code=program()
    assert raw[AT:AT+45] in (OLD,code)
    return raw[:AT]+code+raw[AT+45:]

def inverse(raw):
    assert raw[AT:AT+45] in (OLD,program())
    return raw[:AT]+OLD+raw[AT+45:]

def test(code,y):
    writes=[]
    class Bus(list):
        def __setitem__(self,i,v):
            if isinstance(i,int):
                assert i<2048
                if i not in (9,10):writes.append((i,v))
            super().__setitem__(i,v)
    m=Bus([165]*65536)
    m[0xe410:0xe43d]=code
    m[0x1de:0x1e0]=[0xc6,0x87]
    c=MPU(memory=m,pc=0xe410)
    c.sp=0xdd;c.p=y;c.y=y
    while c.pc!=0x87c7:
        assert 0xe410<=c.pc<0xe43d and c.processorCycles<60000
        c.step()
    assert writes==[(i,0) for i in range(1792+y,-1,-1)
                    if not (0x137<=i<0x300 or 0xde<=i<0xec or i in (9,10))]
    return (c.a,c.x,c.y,c.sp,c.p,m[:2048]),c.processorCycles

def run():
    raw=C.Lives.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw and image!=raw
    costs=[]
    for y in range(256):
        a,l=test(OLD,y);b,r=test(program(),y)
        assert a==b and l>r
        costs.append(l-r)
    result=dict(parent=C.H(raw),candidate=C.H(image),all_256=True,
        minimum_saved=min(costs),maximum_saved=max(costs),code=program().hex())
    print(result)
    path=Path('build/global-lag-1214/dispatch.json')
    d=json.loads(path.read_bytes())
    d['shared_reset_cpu_1215']=result
    path.write_text(json.dumps(d))

if __name__=='__main__':run()
