"""C97 lookup plus the A62 helper repack and A63 Rogue sky selection."""
from functools import lru_cache
import compose_rogue_fast_music_1212 as Fast

Sky=Fast.Sky
H,ROOT,ROM,PARENT,WORLDS=Sky.H,Sky.ROOT,Sky.ROM,Sky.PARENT,Sky.WORLDS
FAST='d305d95f7d19ece1271cb61c12c2e4e39dadc0ed94e4605bdf8c91e9e19cd119'
off=lambda pc:Fast.off(97,pc)
# These are also the public raw diagnostic and indirect reader dependencies.
# The $c438 read site, including external joins from the page fixups,
# must not move. Neither do the upper reader, RNG, or alternate bank handler.
BASE='''
.setcpu "6502"
.segment "READER"
RdaReadRomValue:
 lda $e9
 cmp #$a0
 bcs Upper
@INDEX@
 tax
 lda $bc67,x
 sta $e9
 lda $bba7,x
@GAP@
BankTest:
 bpl Alternate
MapRead:
 sta $0145
 sta $5115
 ldy #0
 lda ($e8),y
RawRead:
 sta $7051
 lda #$be
 sta $0145
 sta $5115
 rts
Upper:
 sbc #$a0
 tax
 lda $be5f,x
 sta $e9
 lda $be3f,x
 bcs BankTest
RdaOriginalRng:
@RNG@
Alternate:
'''
# The CMP has just proved no carry on the lower path. The table gives the
# exact result of five shifts on all six permitted song indices. Keep the
# original ADC/SBC sequence so even the private C and V flags are identical.
CHANGES={
    '@INDEX@':(' lda $23\n'+' asl a\n'*5+' clc\n adc $e9\n sec\n sbc #$80',
               ' ldx $23\n adc Offsets,x\n sec\n sbc #$80'),
    '@GAP@':('', ' bmi MapRead\n bpl Alternate\n .byte $ea'),
}


@lru_cache(None)
def program():
    rng=(ROOT/'src/rogue_dawn_audio_rng_v4.inc').read_text(encoding='utf-8')
    # TXA/PHA early and PLA/TXA late are dead: LDA $2f overwrites the
    # first TXA, no one changes X and the final LDA overwrites the second.
    # STA after EOR leaves A and N/Z as they would be after LDA $2e.
    # Omitting that redundant read yields six lookup bytes within the RNG.
    tiny=rng
    for ins,count in [(' TXA',2),(' PHA',1),(' PLA',1),(' LDA $2e',1)]:
        assert tiny.count(ins+'\n')==count
        tiny=tiny.replace(ins+'\n','')
    tiny+='\nOffsets: .byte 0,$20,$40,$60,$80,$a0\n'
    def build(index):
        src=BASE.replace('@RNG@',(rng,tiny)[index])
        for k,values in CHANGES.items():src=src.replace(k,values[index])
        # Raw lower path has five spare bytes. Keep all shared continuations.
        obj=Sky.Old.assemble(src,{'READER':(0xc410,0x59)})
        for label,pc in (('RdaReadRomValue',0xc410),('MapRead',0xc42e),('RawRead',0xc438),
                         ('Upper',0xc444),('RdaOriginalRng',0xc451),('Alternate',0xc469)):
            assert obj['symbols'][label]==pc,(label,obj['symbols'][label])
        data=obj['images']['READER']
        assert len(data)==89
        if index:assert obj['symbols']['Offsets']==0xc463
        return data
    return build(0),build(1)


def reader(raw,reverse=False):
    old,new=program()
    if reverse:old,new=new,old
    assert raw[off(0xc410):off(0xc469)]==old,[(hex(0xc410+i),x,y) for i,(x,y) in enumerate(zip(raw[off(0xc410):],old)) if x!=y]
    return raw[:off(0xc410)]+new+raw[off(0xc469):]


def compose(raw):
    assert H(raw)==PARENT
    a=Sky.compose(raw)
    image=Fast.compose(a)
    assert H(image)==FAST
    return reader(image)


def inverse(image):
    fast=reader(image,True)
    assert H(fast)==FAST
    # Reconstruct only the two known replacements without using Downloads.
    p=Fast.program()
    cut=Fast.off(62,Fast.START)
    assert fast[cut:cut+len(p['new'])]==p['new']
    data=bytearray(fast)
    data[cut:cut+len(p['new'])]=p['old']
    for bank,pc,old,new in CALLERS:
        at=Fast.off(bank,pc)
        assert data[at] in (0x20,0x4c) and data[at+1:at+3]==new.to_bytes(2,'little')
        data[at+1:at+3]=old.to_bytes(2,'little')
    raw=Sky.inverse(bytes(data))
    assert compose(raw)==image
    return raw


def parent():
    data=ROM.read_bytes()
    return data if H(data)==PARENT else inverse(data)


CALLERS=((62,48683,48639,48645),(62,48695,48610,48620),(62,48698,48610,48620),(62,48953,48523,48538),
         (97,55900,48563,48579),(97,55905,48567,48583),(97,56107,48571,48587),(97,57132,48575,48591))


if __name__=='__main__':
    data=ROM.read_bytes()
    print('RETARGET',Fast.plan(Sky.compose(data))[1],flush=True)
    print('TRIAL',H(compose(data)),flush=True)
