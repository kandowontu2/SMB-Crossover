"""Private Arthur audio and eighth cold selection."""
import component_arthur_music_1214 as G
import component_split_music_1214 as S
import compact_cd_music_1214 as CD
from component_split_music_1214 import M,H,ROM,ROOT,CHR,encode
OUT=ROOT/'build/arthur-core-1214'
TRACKS=(2,4,3,5,13,1,11,10,12,9,8,12,6,14)
def extend(src):
    src=src.replace(' beq RestoreSunny',' bne More\n jmp RestoreSunny\nMore:')
    src=src.replace(' cmp #66',' cmp #67\n bne Older\n lda #7\n bne Prep\nOlder:\n cmp #66',1)
    src=src.replace('OtherOwner:', '''OtherOwner:
 cmp #32
 bne PriorGame
 lda #7
 bne GameLoad
PriorGame:''')
    src=src.replace('50,51,90','50,51,90,71')
    return src.replace('NewTag:\n jmp Extended','''NewTag:
 cmp #7
 beq Goblins
 jmp Extended
Goblins:
 pha
 lda #0
 sta $da26
 sta $da27
 lda #165
 sta $da2a
 lda #1
 sta $da2b
 ldy #0
Skip256:
 jsr $d9e1
 dey
 bne Skip256
 ldy #160
Skip160:
 jsr $d9e1
 dey
 bne Skip160
 lda #5
 jsr OldDecode
 jmp Loaded
ArthurEntry:
 lda $6002
 cmp #32
 beq Arthur
 jmp $a610
Arthur:
 lda #$ee
 sta $5117
 lda #5
 sta $5116
 jmp $c000''')
ZP=list(range(34,39))+list(range(52,56))+list(range(71,76))+list(range(240,255))
HOST="""
.segment "HOST"
 lda $0777
 and #1
 beq Active
 jmp Return
Active:
 ldx #28
Save:
 ldy Addresses,x
 lda $0000,y
 sta $df20,x
 dex
 bpl Save
 lda $0101
 ora $0102
 bpl Check
 jmp Stop
Check:
 lda $0102
 bne Event
 lda $0101
 beq Tick
 ldx #0
 beq Find
Event:
 ldx #7
Find:
 lsr
 bcs Found
 inx
 bne Find
Found:
 lda #0
 sta $df41
 cpx #5
 bcs Special
 stx $df40
Special:
 cpx #13
 bne SelectSong
 lda #90
 sta $df41
SelectSong:
 lda Tracks,x
 pha
 jsr Clear
 lda #32
 sta $727d
 lda #$ac
 sta $6f37
 lda #15
 sta $72e5
 sta $72e6
 sta $4015
 pla
 jsr $c383
Tick:
 lda $6f37
 cmp #$ac
 bne Done
 lda $df41
 beq Advance
 dec $df41
 bne Advance
 ldx $df40
 jmp Found
Advance:
 lda #$ff
 sta $df03
 sta $df07
 sta $df0b
 jsr $c380
 ldx #11
Copy:
 lda $df00,x
 cmp #$ff
 bne Write
 txa
 and #3
 cmp #3
 beq Next
 lda #$ff
Write:
 sta $7282,x
 txa
 and #3
 cmp #3
 bne Next
 inc $72aa,x
Next:
 dex
 bpl Copy
 jmp Done
Stop:
 jsr Clear
 sta $df40
 sta $df41
 sta $6f37
 sta $72e5
 sta $72e6
 sta $4015
Done:
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
 ldx #28
Pop:
 ldy Addresses,x
 lda $df20,x
 sta $0000,y
 dex
 bpl Pop
Return:
 lda #$a6
 jmp $9a0c
Clear:
 lda #0
 ldy #79
Zero:
 sta $df80,y
 dey
 bpl Zero
 ldy #11
Mute:
 sta $df00,y
 dey
 bpl Mute
 rts
Addresses:
 .byte """+','.join(map(str,ZP))+'\nTracks:\n .byte '+','.join(map(str,TRACKS))+'\n'
def audio():
    code=bytearray(G.relocate())
    assert code[0x438]==0x40
    code[0x438]=0xdf
    host=M.assemble(HOST,{'HOST':(0xc000,0x380)})
    v=host['images']['HOST']
    code[:len(v)]=v
    return bytes(code),host['symbols']
def build(raw):
    core,z=audio()
    blob=encode(core)
    img,_=CD.build(raw,blob)
    obj=S.assemble(extend=extend)
    sy=obj['symbols']
    print('packed',len(blob),'loader',len(obj['images']['HOOK']),flush=True)
    rows=list(M.Menu.read_rows(raw))
    assert len(rows)==67
    rows.append(rows[13]|dict(name=M.JR.Labels.tiles('ARTHUR'),raw_id=32,variant_pointer=0,variant_value=0))
    data=bytearray(M.Menu.apply(img,M.Menu.make(img,rows)['records']))
    assert list(M.Menu.read_rows(data))==rows
    def put(bank,pc,part,expected=None):
        i=M.off(bank,pc)
        if expected:assert data[i:i+len(part)]==bytes.fromhex(expected),(bank,hex(pc))
        data[i:i+len(part)]=part
    put(14,S.START,obj['images']['HOOK'])
    data[S.EXT:S.EXT+512]=obj['images']['EXT'].ljust(512,b'\0')
    for pc,label in [(0xa778,'Browser'),(0xa81b,'Game')]:
        pos=M.off(66,pc)
        data[pos+1]=sy[label]&255
        data[pos+6]=sy[label]>>8
    put(14,0xa140,b'\x4c'+sy['ArthurEntry'].to_bytes(2,'little'),'4c10a6')
    put(50,0xc13b,b'\x08','07')
    put(50,0xc14f,b'\x20','27')
    # For owners below 41 the first CMP cleared carry. SBC 32 therefore
    # maps 31 and 32 to FE and FF. Keep 41 via the first equality.
    put(102,0xbe56,bytes.fromhex('c929f005e920c9feea60'),'c91ff005c929f0011860')
    return bytes(data),z|sy
if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
