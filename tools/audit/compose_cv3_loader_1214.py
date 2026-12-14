"""Cold loader for the three CV3 sets plus the installed Sunny, CF and Mini archives."""
import json
import compose_mini_music_1214 as M
from compact_cv3_music_pages_1214 import archive,build,overlay,ROM,ROOT,H,CHR
from component_music_switch_1214 import RESTORE,D,SOURCE,originals
TAGS=(0x53,0x43,0x4d,0x31,0x32,0x33)
START=0xa2ec
END=0xa580
def program(parts,source_only=False):
    starts=[sum(map(len,parts[:i]))for i in (1,2,3)]
    # Rows 10-12 use raw 5 and variants 1-3. The browser is zero based.
    front=M.HOOK.split('Tags:')[0].replace(' lda $73c9',''' lda $73c9
 cmp #10
 bcc ButtonDone
 cmp #13
 bcs Other
 sec
 sbc #7
 bne Prep
Other:''').replace(' lda $6002',''' lda $6002
 cmp #5
 bne OldGame
 lda $5fe7
 beq Confirm
 cmp #4
 bcs Confirm
 adc #2
 bne GameLoad
OldGame:''')
    tables='Tags: .byte '+','.join(map(str,TAGS))+'\n'
    for name,values in [('Pages',[220+x//1024 for x in starts]),
                        ('High',[(x%1024)>>8 for x in starts]),('Low',[x%256 for x in starts])]:
        tables+=name+': .byte '+','.join(map(str,values))+'\n'
    route="""
Route:
 tax
 bne NotSunny
 jmp RestoreSunny
NotSunny:
 lda #0
 sta $dff0
 sta $da26
 sta $da27
 sta $da2b
 txa
 pha
 cmp #2
 bne Two
 lda #111
 sta $da2a
 lda #5
 jsr Decode
 jmp Loaded
Two:
 lda #1
 sta $da2b
 lda #52
 cpx #1
 beq Core
 lda #220
Core:
 sta $da2a
 lda #5
 jsr Decode
 pla
 pha
 cmp #1
 beq Score
 tax
 lda Pages-3,x
 sta $da2a
 lda #0
 sta $da26
 sta $da27
 ldy Low-3,x
 lda High-3,x
 tax
 cpy #0
 beq Check
Tail:
 jsr $d9e1
 dey
 bne Tail
Check:
 cpx #0
 beq Score
Page:
 jsr $d9e1
 iny
 bne Page
 dex
 bne Page
Score:
 lda #6
 jsr Decode
Loaded:
 pla
 tax
 lda Tags,x
 sta $dff0
 lda #0
 sta $5113
 rts
"""
    text='FirstRow=61\nPastRow=65\n'+front+tables+route+'Decode:'+SOURCE.split('Decode:')[1]+RESTORE
    if source_only:return text
    return M.assemble(text,{'HOOK':(START,END-START)})

def compose(raw):
    banks,parts=archive()
    image=bytearray(overlay(build(raw,b''.join(parts))[0]))
    obj=program(parts)
    code=obj['images']['HOOK']
    print('loader',len(code),END-START,flush=True)
    pos=M.off(14,START)
    image[pos:pos+len(code)]=code
    for pc,label in [(0xa778,'Browser'),(0xa81b,'Game')]:
        target=obj['symbols'][label]
        at=M.off(66,pc)
        assert image[at+11]==0x8e
        image[at+1]=target&255
        image[at+6]=target>>8
    return bytes(image),obj['symbols'],banks
if __name__=='__main__':print(H(compose(ROM.read_bytes())[0]))
