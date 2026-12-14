"""Stream additional two-bank scores from split CHR runs with the installed CV3 archive."""
from compose_cv3_loader_1214 import START,END,CHR,ROM,ROOT,H,M,D,RESTORE,program,TAGS
from audit_celeste_tails_1214 import PIN,PAGES,STARTS
from test_cv3_loader_1214 import decode,originals
from component_fast_music_1214 import encode
import json

# The preceding CV3 bytes end 19 bytes before this half page. Sunny can restore
# directly. Other cold loads copy the extension before selecting the decoder.
EXT=CHR+493*1024+512
PARTS=(5801,4474,3607,4019)
BOOT="""
Route:
 cmp #0
 beq RestoreSunny
 pha
 lda #0
 sta $dff0
 lda #1
 sta $5130
 lda #237
 sta $5127
 sta $512b
 bit $2002
 lda #$1e
 sta $2006
 ldx #0
 stx $2006
 lda $2007
PageOne:
 lda $2007
 sta $dc00,x
 inx
 bne PageOne
PageTwo:
 lda $2007
 sta $dd00,x
 inx
 bne PageTwo
 pla
 cmp #6
 bcs NewTag
 jmp LegacyRoute
NewTag:
 jmp Extended
"""
READ="""
.segment "EXT"
Extended:
 pha
 lda #0
 sta Index
 sta $da26
 sta $da27
 lda #5
 jsr Decode
 lda #6
 jsr Decode
 jmp Loaded
Fetch:
 lda $da26
 ora $da27
 bne Read
 txa
 pha
 ldx Index
 lda Upper,x
 sta $5130
 lda Lower,x
 sta $5127
 sta $512b
 bit $2002
 lda #$1c
 sta $2006
 lda Offset,x
 sta $2006
 lda $2007
 inc Index
 lda #0
 sec
 sbc Offset,x
 sta $da26
 lda #3
 sta $da27
 pla
 tax
Read:
 lda $2007
 pha
 lda $da26
 bne Skip
 dec $da27
Skip:
 dec $da26
 pla
 rts
Index: .byte 0
"""
def assemble(pages=PAGES,extend=None):
    parts=[bytes(n)for n in PARTS]
    old=program(parts,True)
    assert old.count(RESTORE)==1
    old=old.replace(RESTORE,'')
    front,decode_text=old.split('\nDecode:')
    # Keep the existing decoder for the prior tags in the extension as
    # well. The only shared fetch for them is Sunny's installed D9E1.
    start,legacy=front.split('\nRoute:')
    # Vanilla effects share AAAC with music. A cold SFX audition also
    # needs the resident player, even when no track was queued.
    start=start.replace(' lda $73ca\n bne ButtonDone\n lda $73c9',''' lda $73c9
 cmp #66
 bne EarlierRow
 lda #6
 bne Prep
EarlierRow:
 lda $73ca
 bne ButtonDone
 lda $73c9''').replace(' lda $6002',''' lda $6002
 bne OtherOwner
 lda $730a
 cmp #4
 bne Confirm
 lda #6
 bne GameLoad
OtherOwner:''')
    start=start.replace('Tags: .byte 83,67,77,49,50,51','Tags: .byte 83,67,77,49,50,51,90')
    assert '51,90' in start and 'EarlierRow:' in start
    src=start+BOOT+RESTORE
    src+=READ
    for name,values in [('Offset',[STARTS[x] for x in pages]),('Upper',[x>>8 for x in pages]),('Lower',[x&255 for x in pages])]:
        src+=name+': .byte '+','.join(map(str,values))+'\n'
    src+='LegacyRoute:'+legacy.replace('jsr Decode','jsr OldDecode')
    src+='\nOldDecode:'+decode_text+'\n'
    src+='Decode:'+decode_text.replace('$d9e1','Fetch').replace('Next','ExtNext').replace('Match','ExtMatch').replace('Lit','ExtLit').replace('Advance','ExtAdvance').replace('Short','ExtShort').replace('Copy','ExtCopy')
    if extend:src=extend(src)
    return M.assemble(src,{'HOOK':(START,END-START),'EXT':(0xdc00,512)})

def candidate(raw,banks,pages=PAGES):
    assert H(raw)==PIN and len(banks)==2
    packed=b''.join(encode(bytes(b)) for b in banks)
    assert len(packed)<=sum(1024-STARTS[p] for p in pages) and len(set(pages))==len(pages)
    image=bytearray(raw)
    obj=assemble(pages)
    main=obj['images']['HOOK']
    ext=obj['images']['EXT']
    print('loader',len(main),len(ext),'payload',len(packed),flush=True)
    at=M.off(14,START)
    image[at:at+len(main)]=main
    assert not any(image[EXT:EXT+512])
    image[EXT:EXT+len(ext)]=ext
    for page in pages:
        a=CHR+page*1024+STARTS[page]
        n=min(len(packed),1024-STARTS[page])
        assert not any(image[a:a+n])
        image[a:a+n],packed=packed[:n],packed[n:]
    assert not packed
    for pc,label in [(0xa778,'Browser'),(0xa81b,'Game')]:
        target=obj['symbols'][label]
        a=M.off(66,pc)
        image[a+1]=target&255
        image[a+6]=target>>8
    rows=list(M.Menu.read_rows(raw))
    assert len(rows)==66 and rows[0]['variant_pointer']==0x730a and rows[0]['raw_id']==0
    rows.append(rows[0]|dict(name=M.JR.Labels.tiles('CELESTE MARIO'),variant_value=4))
    image=M.Menu.apply(bytes(image),M.Menu.make(bytes(image),rows)['records'])
    assert list(M.Menu.read_rows(bytes(image)))==rows
    return bytes(image),obj['symbols']
if __name__=='__main__':
    candidate(ROM.read_bytes(),[bytes(8192)]*2)
