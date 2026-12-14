"""Give four Contra Force members different rotations of their five area loops."""
import json,sys
import run_cf_music_1214 as R
import component_split_music_1214 as S
from compact_z2_music_pages_1214 import START,END
C=R.C
OUT=S.ROOT/'build/cf-sets-1214'
PIN='810e3b39422327ae0e3ba8eb483d99d54775379833746fcdfc735e59c5806802'
SETS=tuple(C.TRACKS[i:5]+C.TRACKS[:i]+C.TRACKS[5:] for i in range(4))
Z=dict(CfMusicInit=0xd87e,CfMusicCue=0xd8ab,CfMusicTick=0xd8d3,CfMusicStop=0xd8ee)
def host(change):
    src=''.join(f'{k}=${v:04x}\n' for k,v in Z.items())+C.HOST.split('.segment "CF_WRITE"')[0]
    if change:
        src=src.replace(' lda Tracks,x',' jsr Pick')+'''Pick:
 cpx #5
 bcs Default
 lda $7307
 cmp #8
 bne Game
 lda $73c9
 sec
 sbc #61
 cmp #4
 bcs Default
 jmp Offset
Game:
 lda $5fe8
 and #$18
 lsr
 lsr
 lsr
Offset:
 tay
 beq Default
Next:
 inx
 cpx #5
 bcc NoWrap
 ldx #0
NoWrap:
 dey
 bne Next
Default:
 lda Tracks,x
 rts
'''
    return bytes(C.assemble(src,{'CF_HOST':(0xdf00,240)})['images']['CF_HOST'])
def build(raw,reverse=False):
    a,b=S.decode(raw,308,2)
    old=host(reverse)
    new=host(not reverse)
    assert b[0x1f00:]==old.ljust(256,b'\0')
    def pack(bank):
        p=S.encode(a)+S.encode(bank)
        print(len(p),END-START,flush=True)
        assert len(p)<=END-START
        return p.ljust(END-START,b'\0')
    assert raw[START:END]==pack(b)
    bank=b[:0x1f00]+new.ljust(256,b'\0')
    image=raw[:START]+pack(bank)+raw[END:]
    assert S.decode(image,308,2)==[a,bank]
    return image
if __name__=='__main__':
    raw=S.ROM.read_bytes()
    assert S.H(raw)==PIN
    image=build(raw)
    assert build(image,True)==raw
    result=R.run(image,Z,brief='--brief' in sys.argv,sets=SETS)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(result)+'\n')
