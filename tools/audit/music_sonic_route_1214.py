"""Share the cold archive tail between the two Sonic soundtracks."""
import music_four_1214 as F
import music_wrestler_space_1214 as W
import sonic_music_shared_1214 as Sonic
S=F.S


def store(image,raw):
    banks,entry,meta,_=Sonic.compile_shared()
    spans=W.spans(raw)
    pages={}
    def append(key,tail=None):
        directory,parts=F.Chain.store(image,spans,[banks[key]],shared_tail=tail)
        pages[key]=parts
        del spans[:len(parts)]
        p,s,n=parts[-1]
        start=(s+n+35)//32*32
        if start<1024:
            spans.insert(0,(p,start,1024))
        return directory
    common=append('common')
    dirs={name:append(k,common) for name,k in [('SONIC','sonic'),('SUPER SONIC','super')]}
    W.bind(raw,image)
    return dirs,{name:[banks[k],banks['common']] for name,k in zip(dirs,('sonic','super'))},pages


def route(src):
    s=F.gb_route(src).split('GbEntry:')[0]
    # Adjacent form numbers and adjacent cache indices permit a single range check.
    head,tail=s.split(' lda $5ffe\n')
    _,tail=tail.split('Skip43:')
    start=13 if 'IndexByOwner: .byte 0,1,2,7,8,9,12' in tail else 12
    s=head+f''' lda $5ffe
 sec
 sbc #3
 cmp #2
 bcs Confirm
 adc #{start}
 bne GameLoad
Skip43:'''+tail
    s=s.replace('bne Accepted\nGetsu:\n lda #8\nAccepted:\n jmp GameLoad',
                'bne GameLoad\nGetsu:\n lda #8\n bne GameLoad')
    s=s.replace(' sec\n sbc #7',' sbc #6')
    s=s.replace(' cmp #PastRow\n bcs ButtonDone',' bcs ButtonDone')
    s=s.replace(' cmp #0\n bne More',' tax\n bne More')
    s=s.replace('RestoreSunny:\n lda #0','RestoreSunny:')
    # Keep the WRAM switch itself in bank 14. Bank 50 supplies validated tag and bank.
    s=s+'''
GbEntry:
 jsr $dd93
 beq GbOld
 stx $5116
 cmp $dff0
 bne GbOld
 lda #$ee
 sta $5117
 sty $5116
 jmp $c000
GbOld:
 lda #$a6
 jmp $9a06
'''
    if start==13:
        s=s.replace('Bypass:\n jmp Confirm','').replace('Bypass','Confirm')
        s=s.replace(' bne GbOld\n lda #$ee',' bne GbOld\n cmp #$65\n beq $a580\n lda #$ee')
    return s


def mount(image,z,full=False):
    data=bytearray(F.mount(image,z,True,full))
    # Raw 43 was explicitly sent to the SMB fallback before the guest table.
    at=S.M.off(63,0xb574)
    assert data[at:at+4]==bytes.fromhex('c92bf0ed')
    data[at+3]=4
    at=S.M.off(50,0xc154)
    assert data[at]==0xc4 and data[at-1]==6
    data[at]=43
    data[S.M.off(50,0xc13b)]=13
    # TnNativeInit is pinned at DDC5. Its preceding NOP alignment gap is 50 bytes.
    src="""
.segment "ALT"
 lda $0771
 cmp #1
 bne Reject
 lda $7307
 cmp #8
 bne Ready
 lda $73ca
 bne Reject
Ready:
 cpx #13
 ldx #4
 bcs Hedgehog
 ldy #5
 lda $5fe0
 cmp #1
 bne Reject
 lda #$67
 rts
Hedgehog:
 ldy #6
 lda $5ffe
 clc
 adc #$62
 rts
Reject:
 lda #0
 rts
"""
    if full:
        at=S.M.off(50,0xc4b4)
        assert data[at:at+3]==bytes.fromhex('4c37c1')
        data[at]=0x20
        at=S.M.off(50,0xc13b)
        ids=data[at+12:at+26]+bytes([26])
        assert len(ids)==15 and ids[-3:]==bytes([6,43,26])
        data[at:at+26]=bytes.fromhex('0e dd 45 c1 f0 ee ca 10 f8 60')+ids+b'\xea'
        assert data[S.M.off(14,0xa580):S.M.off(14,0xa58d)]==bytes.fromhex('a9ee8d1751a9068d16514c00df')
        src=src.split('Ready:')[0].replace('lda $0771\n cmp #1','ldy $0771\n dey')+'''Ready:
 ldy #6
 lda #$65
 cpx #14
 beq Hedgehog
 bcs Return
 dey
 ldx $5fe0
 dex
 bne Reject
 lda #$68
 bne Return
Hedgehog:
 lda $5ffe
 adc #$62
Return:
 ldx #4
 rts
Reject:
 lda #0
 rts
'''
    at=S.M.off(50,0xdd93)
    assert data[at:at+50]==b'\xea'*50
    code=S.M.assemble(src,{'ALT':(0xdd93,50)})['images']['ALT']
    data[at:at+len(code)]=code
    return bytes(data)
