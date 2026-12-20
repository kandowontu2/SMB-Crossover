"""Source-only shared roster clear within PRG10 A240..<A264."""
from hashlib import sha256
from pathlib import Path
import argparse,json
from py65.devices.mpu6502 import MPU
from study_prince_byte_group_1215 import assemble
import audit_lives_portraits_1214 as Lives

H=lambda b:sha256(b).hexdigest()
AT=16+10*8192+0x240
OLD=bytes.fromhex('a9078503a9608504a9008d0560a0009103e603d002e604a604e068d0f2a603e0d4d0ec60')

SECOND=16+10*8192+0x14af
ROSTER=bytes.fromhex('a9068503a96c8504a900a0009103e603d002e604a604e06fd0f2a603e037d0ec')

def program(roster=False):
    # $5FD4+$33=$6007. Nine Y wraps end exactly at $68D4.
    asm='''lda #212
 sta $03
 lda #95
 sta $04
 lda #0
 sta $6005
 ldy #51
Clear:
 sta ($03),y
 iny
 bne Clear
 inc $04
 ldx $04
 cpx #104
 bne Clear
 ldx $03
 cpx #212
 rts'''
    if roster:
        # $6B37+$CF=$6C06, four wraps end at $6F37.
        asm=asm.replace(' sta $6005\n','').replace('#212','#55').replace('#95','#107').replace('#51','#207').replace('#104','#111').removesuffix(' rts')
    code,_=assemble(asm,0xb4af if roster else 0xa240)
    size=len(ROSTER if roster else OLD)
    assert len(code)<=size
    return code.ljust(size,b'\xea')

def transform(raw,reverse=False):
    result=bytearray(raw)
    for at,original,flag in [(AT,OLD,False),(SECOND,ROSTER,True)]:
        new=program(flag)
        assert raw[at:at+len(original)] in (original,new)
        result[at:at+len(original)]=original if reverse else new
    return bytes(result)

def compose(raw):
    return transform(raw)

def inverse(raw):
    return transform(raw,True)

def trial(code,flags,roster=False):
    class Bus(list):
        def __setitem__(self,i,v):
            if isinstance(i,int) and i not in (3,4):writes.append((i,v))
            super().__setitem__(i,v)
    writes=[]
    m=Bus([0xa5]*65536)
    start=0xb4af if roster else 0xa240
    stop=start+len(code) if roster else 0xa214
    m[start:start+len(code)]=code
    m[0x1de:0x1e0]=[0x13,0xa2]
    c=MPU(memory=m,pc=start)
    c.sp=0xdd;c.p=flags;c.a=14;c.x=35;c.y=87
    for i in range(30000):
        if c.pc==stop:break
        assert start<=c.pc<start+len(code)
        c.step()
    else:raise AssertionError('clear timeout')
    expected=([(a,0) for a in range(0x6c06,0x6f37)] if roster else
        [(0x6005,0)]+[(a,0) for a in range(0x6007,0x68d4)])
    assert writes==expected
    return (c.a,c.x,c.y,c.p,c.sp,m[:start],m[start+len(code):]),c.processorCycles

def run(output,names):
    raw=Lives.ROM.read_bytes()
    candidate=compose(raw)
    costs=[]
    for roster,old in enumerate((OLD,ROSTER)):
        code=program(roster)
        for flags in (0,1,0x24,0x64,0xff):
            left,a=trial(old,flags,roster);right,b=trial(code,flags,roster)
            assert left==right and b<a
        print('cycles',a,b,a-b,flush=True)
        costs.append(dict(old=a,new=b,code=code.hex()))
    path=output/'receipt.json'
    ledger=json.loads(path.read_bytes())
    result=dict(parent=H(raw),candidate=H(candidate),costs=costs,source_only=True,
        native=False,rows={})
    for name in names:
        l=Lives.observe(raw,name)
        r=Lives.observe(candidate,name)
        assert l['pixels']==r['pixels'],name
        result['rows'][name]=r['pixels']['normalized_indexed_pixels_SHA256']
        print(name,'portrait equivalent',flush=True)
    ledger['shared_lives_clear_1215']=result
    path.write_text(json.dumps(ledger,separators=(',',':'))+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('names',nargs='*')
    args=p.parse_args()
    run(args.output,args.names)
