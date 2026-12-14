"""Inline sentinel reads in the current shared 4/8-bit decoder loop.

Layer on the separately qualified basic sentinel. The two flag readers use
an X=1 wrapper; their typed successors reset X before any use. The wrapper
restores D8E3 so the 4-bit reader and final public Carry remain exact.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_sunny_bit_reader_1214 as Basic

H=lambda b:sha256(b).hexdigest()
BASE=Basic.BASE
READ_BITS=bytes.fromhex('2094d86ee3d8cad0f7ade3d860')
INLINE=bytes.fromhex('4ee2d8d00820abd8386a8de2d86ee3d8cad0edade3d860ade3d848a2012087d80a4cf9d8')
TAIL=bytes.fromhex('688de3d860')
assert len(INLINE)==36
SOURCE='''
; D887 retains the original X=4/8 ReadBits entry.
ReadBits:
lsr $d8e2
bne HaveBit
jsr $d8ab
sec
ror a
sta $d8e2
HaveBit:
ror $d8e3
dex
bne ReadBits
lda $d8e3
rts
; D89E replaces only the two typed flag readers at D81A/D81F.
ReadFlag:
lda $d8e3
pha
ldx #1
jsr ReadBits
asl a
jmp RestoreOut
; D8F9..<D8FE is after the16-byte dictionaryD8E9..<D8F9.
RestoreOut:
pla
sta $d8e3
rts
; D8AB bytefetch entry stays literal.
'''
RECORDS=((BASE+0x1b,b'\x94',b'\x9e'),(BASE+0x20,b'\x94',b'\x9e'),
         (BASE+0x87,READ_BITS+Basic.NEW_READER,INLINE),(BASE+0xf9,bytes(5),TAIL))

def transform(raw,reverse=False):
    result=bytearray(raw)
    for at,old,new in RECORDS:
        before,after=(new,old)if reverse else(old,new)
        actual=bytes(result[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Inlinebit exact preimage',at,actual.hex(),before.hex())
        result[at:at+len(after)]=after
    return bytes(result)
def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result

def compare_memory(old,new,scope):
    allowed=set(range(0x180d,0x1812))|{0x181b,0x1820}|set(range(0x1887,0x18ab))|{0x18e1,0x18e2}|set(range(0x18f9,0x18fe))
    for bank,(left,right)in enumerate(zip(old.ram,new.ram)):
        assert all(a==b or(bank==4 and i in allowed)for i,(a,b)in enumerate(zip(left,right))),(
            scope,'WRAM',bank,[(hex(i),a,b)for i,(a,b)in enumerate(zip(left,right))if a!=b and not(bank==4 and i in allowed)][:10])
    return dict(all8banks_exact_except_owned_codec_and2private_bit_cells=True,
        RAM4_projected_offsets=sorted(allowed),
        Out_preserved='ReadFlag saves D8E3 belowitsownedreturnframe, thenrestoresitwithPLA/STA retainingCarry. D8E3 is compared exactly.')

def primitives():
    from verify_native_relocation import NesMPU
    raw=Basic.ROM.read_bytes();page=bytearray(raw[BASE:BASE+256]);page[0x94:0xab]=Basic.NEW_READER
    cases=0
    for first in range(256):
        data=bytes((first,(first*71+5)&255,first^255,0x80,0,1,255,0x55))
        bits=[(v>>i)&1 for v in data for i in range(8)]
        for width in(1,4,8):
            memories=[]
            for inline in(0,1):
                m=[0]*65536;m[0xd800:0xd900]=page;m[0x6000:0x6008]=data
                if inline:m[0xd887:0xd8ab]=INLINE;m[0xd8f9:0xd8fe]=TAIL
                m[0xd8e2]=1;m[0xd8e3]=(first*29)&255;m[0xd8ac]=0;m[0xd8ad]=0x60
                c=NesMPU(memory=m,pc=0);c.y=0x91;c.p=0x74;c.sp=0xe0
                outputs=[]
                for index in range(64//width):
                    c.pc=(0xd89e if inline else 0xd894)if width==1 else 0xd887
                    c.x=width;c.stPushWord(0x5aff)
                    for _ in range(256):
                        if(c.pc,c.sp)==(0x5b00,0xe0):break
                        c.step()
                    else:raise AssertionError('inline leaf bound')
                    assert(c.y,c.p&0x4c,c.sp)==(0x91,0x44,0xe0)
                    assert(m[0xd8ac]|m[0xd8ad]<<8)==0x6001+((index+1)*width-1)//8
                    output=(c.p&1)if width==1 else c.a>>(8-width)
                    expect=sum(bits[index*width+i]<<i for i in range(width))
                    assert output==expect,(first,width,index,inline,output,expect)
                    if width>1 or inline:assert c.x==0
                    outputs.append((output,m[0xd8e3],c.p if width>1 else c.p&1))
                memories.append(outputs)
            assert memories[0]==memories[1];cases+=1
    return dict(passed=True,cases=cases,first_bytes=256,widths=[1,4,8],
        actual_fetch_pointer_and_bit_values_exact=True,retained_Y_IVD=True,
        typed_X_clobber='Only2 flagcallers: all4 postbranch paths resetX to4/8 before its nextuse. Actual full decoder and constructor publicX must remainexact.',
        preserved_Out_and_4_8bit_AP=True,
        dictionary_tail_funding='Actual D800 loop writes16 dictionarybytes withX0..15 (CPX10); commonliteral computesX withLSRA×4, hence0..15. No dictionary read/write reachesD8F9.',
        source=SOURCE)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=Basic.ROM.read_bytes();base=Basic.compose(raw);image=compose(base)
    assert inverse(image,H(base))==base and compose(image)==image
    with patch.object(Basic,'compare_memory',compare_memory),patch.object(Basic,'bit_stream',primitives):
        proof=Basic.qualify(raw,image)
    q=dict(parent_SHA256=H(raw),basic_parent_SHA256=H(base),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),source=SOURCE,
        journal=[dict(offset=at,before=old.hex(),after=new.hex())for at,old,new in RECORDS],
        proof=proof,ROM_files=0,Mesen=False,installed=False)
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes());allq['Sunny_inline_bits_1214']=q
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
    print(json.dumps(dict(candidate=q['candidate_SHA256'],cold_saving=proof['cold']['cycle_saving'],
        constructor_saving=proof['constructor']['cycle_saving'],streamed_saving=proof['streamed_restore']['cycle_saving']),separators=(',',':')),flush=True)
if __name__=='__main__':main()
