"""Finite real-reader bit/value semantics, separate from PPU wrap proof.

The original ReadByte's public A/NZ and preserved X/Y/SP contract is modeled
by one PPU data read/RTS; complete installed ReadByte/MapInput code is retained
and exercised by the genuine two-pass cold stage.
"""
from pathlib import Path
import argparse,json
from py65.devices.mpu6502 import MPU
import compose_jay_steve_cold_bit_reader_1215 as Change


class Bus(list):
    def __init__(self,code):
        super().__init__([0]*65536);self[0xb9e8:0xba0c]=code;self[0xba0c:0xba10]=bytes.fromhex('ad072060')
        self.stream=b'';self.cursor=0
    def __getitem__(self,at):
        if at==0x2007:
            result=self.stream[self.cursor];self.cursor+=1;return result
        return super().__getitem__(at)


def invoke(c,pc):
    start=c.sp;c.pc=pc;c.stPushWord(0x5aff)
    for _ in range(200):
        if c.pc==0x5b00:break
        c.step()
    else:raise AssertionError(('Primitive bound',c.pc))
    assert c.sp==start


def run():
    machines=[MPU(memory=Bus(code))for code in(Change.OLD,Change.NEW)]
    cases=0
    for first in range(256):
        for offset in range(8):
            for count in(1,4,8):
                for init in(0,1):
                    results=[]
                    for which,c in enumerate(machines):
                        m=c.memory;m.stream=bytes((first,first^0xa5,0x96,0x69));m.cursor=0
                        m[0xbad1]=0;m[0xbad2]=init if which else 0;m[0xbad3]=first^0x5a
                        c.a,c.x,c.y,c.p,c.sp=0x39,16,0xa3,0x65,0xd7
                        for bit in range(offset):
                            invoke(c,0xb9ff if which else 0xb9f5)
                            assert bool(c.p&1)==bool(first&(1<<bit))
                        if count==1:
                            invoke(c,0xb9ff if which else 0xb9f5);value=int(bool(c.p&1))
                        else:
                            c.x=count;invoke(c,0xb9e8);value=c.a>>(8-count)
                        results.append((value,m.cursor,c.y,c.sp))
                    assert results[0]==results[1],('Meaningful bits/stream cursor/Y/SP',first,offset,count,init,results)
                    expected=(int.from_bytes(bytes((first,first^0xa5)),'little')>>offset)&((1<<count)-1)
                    assert results[0][0]==expected
                    cases+=1
    return dict(passed=True,cases=cases,first_byte_domain=256,bit_positions=8,groups=[1,4,8],sentinel_initializers=[0,1],
        exact='Meaningful carry/byte/nibble bits, encoded-byte consumption, Y and SP. ReadFlag private A/X/Value differ intentionally; current typed successors consume carry then reset X4/8 and discard irrelevant Value bits.',
        PPU_scope='Primitive stub preserves original ReadByte A/NZ and X/Y/SP. Actual page wrapping, buffered PPU reads and both readback passes are qualified only by the separate complete current cold arena.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--emit-only',action='store_true');a=ap.parse_args()
    q=dict(source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    q.update(run())
    if not a.emit_only:
        path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_Steve_reader_primitive_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_STEVE_PRIMITIVE '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
