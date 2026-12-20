"""Private two-pass decoder. Switch the output instruction once per pass."""
from hashlib import sha256
import study_jay_countdown_1215 as parent

pages = parent.pages
test = parent.test
OLD = bytes.fromhex('aa10201461abfcb61137c95f0e99e5db')


def patches():
    def asm(addr, text):
        return bytes(pages.tail.Build.B.Assemble.assemble(text, addr)[0])
    core = asm(0xba61, '''
 sta ($03),y
 cmp ($03),y
 beq Match
 jmp $b9b4
Match:
 sta $a800
 inc $ba6b
 bne Next
 inc $ba6c
 lda $ba6c
 cmp #$b8
 bne Next
 lda #$a8
 sta $ba6c
Next:
 inc $03
 bne Count
 inc $04
Count:
 dec $05
 bne Done
 jmp $bac2
Done:
 rts''')
    assert len(core) == 46
    return [
        (0xb8f0, 'a90085078d3ab88d38b88d70baa9a88d71baa900850aa9008d37b8',
         asm(0xb8f0, '''
 lda #0
 sta $07
 sta $b83a
 sta $b838
 sta $ba6b
 sta $0a
 sta $b837
 lda #$a8
 sta $ba6c
 nop
 nop
 nop
 nop''')),
        (0xb8eb, 'a9008d36b8', bytes.fromhex('a9918d61ba')),
        (0xb92f, '4cf0b8', bytes.fromhex('4cccba')),
        (0xb976, '70ba', bytes.fromhex('6bba')),
        (0xb980, '71ba', bytes.fromhex('6cba')),
        (0xba61, 'ae36b8d0029103d103f0034cb4b98d'+
         '00a8ee70bad00fee71baad71bac9b8d005a9a88d71bae603d002e6044cc2ba', core),
        # On verification, replace STA ($03),Y with CMP #$03. The following
        # real comparison overwrites N/Z/C before any branch observes them.
        (0xbac2, 'c605d007c606d0034c91ba60eaeaea', asm(0xbac2, '''
 ldx #1
 dec $06
 beq Advance
 rts
Advance:
 jmp $ba91
 lda #$c9
 jmp $b8ed'''))]


def transform(raw, reverse):
    data = bytearray(pages.P.P.carrier(raw))
    edits = patches()
    cookie = OLD[:4]+sha256(OLD+b''.join(v for _,_,v in edits)).digest()[:12]
    assert all(raw[i:i+16] == (cookie if reverse else OLD) for i in pages.P.P.COOKIE_SITES)
    for addr, before, after in edits+[(0xbb9d, OLD.hex(), cookie)]:
        before = bytes.fromhex(before)
        if reverse:
            before, after = after, before
        i = addr-0xb800
        assert len(before)==len(after) and data.startswith(before,i)
        data[i:i+len(after)] = after
    return pages.P.mount(raw,data,OLD if reverse else cookie)


def compose(raw):
    return transform(raw,False)


def inverse(image):
    return transform(image,True)


if __name__ == '__main__':
    raw = test.S.T.ROM.read_bytes()
    image = compose(raw)
    assert inverse(image)==raw
    cookie = pages.P.P.carrier(image)[0x39d:0x3ad]
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        a,x = test.S.cold(raw,name)
        b,y = test.S.cold(image,name)
        assert x['returns']==y['returns'] and a.ppu_reads==b.ppu_reads
        test.Q.equal(a,b,OLD,cookie)
        print(name,x['total_CPU']-y['total_CPU'])
