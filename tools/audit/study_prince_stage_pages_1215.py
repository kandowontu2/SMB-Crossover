"""Private Prince transfer experiment using the installed five-stage packet."""
from unittest.mock import patch
import compose_prince_byte_restore_1215 as codec
import qualify_prince_byte_restore_isr_1215 as isr

P=codec.P
H=codec.H
BASE='17dba74b9fa9d1b72c462c46812e4132aff1ba610b18dd24ab9a3a5f5b89afd2'
OLD_COOKIE=bytes.fromhex('a726021456ad4091a3961c65baf1b5d8')
STEPS=(
    (0xc174,'20eec120d0c1','jsr $c1e8\nlda $2007'),
    (0xc194,'ad18c2d003ce19c2ce18c2ad18c20d19c2d0d0','''
 inc $c21e
 bne Count
 jsr $c1d0
Count:
 dec $c218
 bne $c177
 dec $c219
 bne $c177
 nop
'''),
    (0xc1d0,'ad1fc2c910d00bee1dc2a90c8d1fc220eec1ad0720ee1ec2d003ee1fc260','''
 inc $c21f
 lda $c21f
 cmp #$10
 bne Return
 inc $c21d
 lda #$0c
 sta $c21f
 jmp $c1ee
Return:
 rts
 nop
 nop
 inc $c219
 jmp $c1ee
'''))

def rewrite(raw,reverse):
    buf=bytearray(P.Packet.carrier(raw))
    for pc,pre,asm in STEPS:
        a=bytes.fromhex(pre)
        b=codec.Build.G.assemble(asm,pc)[0]
        assert len(a)==len(b),(pc,len(a),len(b))
        if reverse:a,b=b,a
        at=P.Packet.WORKER+pc-0xc100
        assert buf[at:at+len(a)]==a
        buf[at:at+len(a)]=b
    return bytes(buf)

def compose(raw):
    assert H(P.Packet.carrier(raw))==BASE
    info=codec.Build.inspect_packet(raw)
    assert info['cookie']==OLD_COOKIE
    # No stage starts or ends on a 1 KiB transition. Each count has
    # a partial low page, so the high countdown always starts one higher.
    cursor=0x79
    for size in [info['rows'][i][2] for i in (0,3,1)]+[254,info['rows'][2][2]]:
        assert size%256 and cursor%1024
        cursor+=size
    assert cursor%1024
    data=rewrite(raw,False)
    cookie=P.Packet.Packet.cookie(info['chunks'],data[:info['used']])
    assert cookie[:3]==OLD_COOKIE[:3]
    return codec.mount(raw,data,cookie)

def inverse(image):
    raw=codec.mount(image,rewrite(image,True),OLD_COOKIE)
    assert compose(raw)==image
    return raw

def inspect(raw):
    parent=raw if H(P.Packet.carrier(raw))==BASE else inverse(raw)
    q=codec.Build.inspect_packet(parent)
    data=P.Packet.carrier(raw)
    q.update(carrier=data,header_bytes=data[:len(q['header_bytes'])],cookie=raw[P.COOKIE:P.COOKIE+16],byte_restore=True)
    return q

def cold(raw):
    with patch.object(isr.Base,'Transport',isr.Transport),patch.object(isr.Base.Change,'inspect',inspect),patch.object(isr.Cold.C,'compatibility',codec.Build.compatibility):
        return isr.Base.cold(raw)

if __name__=='__main__':
    raw=isr.T.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    print(H(image),flush=True)
    a,x=cold(raw)
    b,y=cold(image)
    isr.Base.compare(a,b,inspect(raw),inspect(image))
    print(x['total_source_CPU_cycles']-y['total_source_CPU_cycles'],flush=True)
