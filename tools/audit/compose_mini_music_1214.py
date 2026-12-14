"""Private Mini Mario music assembly with a third cold cache tag."""
import re
import compact_samus_music_1214 as Layout
import compose_cf_music_1214 as CF
from compose_cf_music_1214 import ROOT,ROM,H,off,Menu,JR,assemble
from compact_samus_music_1214 import Audio,encode,PARENT
OUT=ROOT/'build/mini-route-1214'
NAMES=('MINI MARIO',)
TRACKS=(0,2,1,3,5,4,5,6,7,8,9,7,8,10)
SW=CF.Switch
HOOK=SW.SOURCE.replace(' cmp #PastRow',' cmp #65\n beq NeedMini\n cmp #PastRow').replace('NeedSunny:', 'NeedMini:\n lda #2\n bne Prep\nNeedSunny:').replace(' cmp #31',' cmp #41\n beq GameMini\n cmp #31').replace('GameSunny:', 'GameMini:\n lda #2\n bne GameLoad\nGameSunny:').replace('$53,$43','$53,$43,$4d').replace('jsr $a2ec','jsr Route')
HOOK+="""
Route:
 cmp #2
 beq Mini
 jmp $a2ec
Mini:
 lda #0
 sta $dff0
 sta $da26
 sta $da27
 sta $da2b
 lda #111
 sta $da2a
 lda #5
 jsr Decode
 lda #0
 sta $5113
 lda #$4d
 sta $dff0
 rts
"""
GATE=CF.GATE.split('Family:')[0]+"""
Family:
 lda $6002
 ldx #7
Match:
 cmp Owners,x
 beq Mount
 dex
 bpl Match
 jmp $c4b7
Owners:
 .byte 21,31,33,34,35,38,39,41
.segment "FRONT"
 lda $6002
 cmp #41
 bne NotMini
 jmp $a690
NotMini:
"""+CF.GATE.split('.segment "FRONT"\n lda $6002\n')[1]
HOST="""
.segment "HOST"
 lda #$ee
 sta $5117
 lda #5
 sta $5116
 lda $0777
 and #1
 beq Active
 jmp HostReturn
Active:
 ldx #2
Save:
 lda $00,x
 pha
 lda $df28,x
 sta $00,x
 dex
 bpl Save
 lda $0101
 ora $0102
 bmi Stop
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
 lda #41
 sta $727d
 lda #$ab
 sta $6f37
 lda Tracks,x
 tax
 jsr Init
Tick:
 lda $6f37
 cmp #$ab
 bne Done
 jsr Frame
 jmp Done
Stop:
 jsr Silence
 lda #0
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
 ldx #0
Pop:
 lda $00,x
 sta $df28,x
 pla
 sta $00,x
 inx
 cpx #3
 bne Pop
HostReturn:
 lda #$a6
 jmp $9a0c
Tracks:
 .byte """+','.join(map(str,TRACKS))+'\n'
def player(tracks=None,tables=None):
    if (tracks is None)!=(tables is None):
        raise ValueError('Supply both score and instrument tables')
    if tracks is not None and len(tracks)!=len(tables['PulseGain']):
        raise ValueError('Each track requires an instrument row')
    src=Audio.PLAYER.replace('$bf','$df').replace('sta $4000,y','jsr $ec14').replace('sta $4003,y','jsr $a590').replace('sta $4002,y','jsr $a595')
    src=src.replace('sta $4015','jsr $a59a')
    helpers='.segment "WRITE"\n'
    for delta in (3,2):
        helpers+=f' sta ${0x7282+delta:04x},y\n jmp Mark{delta}\n'
    helpers+="""
Status:
 sta $72e5
 sta $72e6
 sta $4015
 rts
Mark3:
 lda #1
 sta $72ad,y
 rts
Mark2:
 lda #1
 sta $72ac,y
 rts
"""
    src=src.replace('$a595','$a596').replace('$a59a','$a59c')
    for i in sorted(set(re.findall(r'sta \$40([0-9a-f]{2})',src))):
        helpers+=f'W{i}:\n sta ${0x7282+int(i,16):04x}\n inc ${0x72aa+int(i,16):04x}\n rts\n'
    obj=assemble(helpers,{'WRITE':(0xa590,128)})
    for label,pc in obj['symbols'].items():
        if re.fullmatch('W[0-9a-f]{2}',label):src=src.replace('sta $40'+label[1:],f'jsr ${pc:04x}')
    assert 'sta $40' not in src
    if tracks is not None:
        # The Mini score's instrument 9 and track 6 have custom overrides.
        src=src[:src.index(' lda Instruments,x\n and #$f0')]+src[src.index('Set:\n lda Step,x'):]
    instruments=Audio.instruments() if tables is None else Audio.instrument_tables(tables)
    code,_=Audio.S.compile_score(src+instruments,True,0xc000 if tracks is None else 0xc003,tracks)
    if len(code['images']['PLAYER'])>0x1f00:
        raise ValueError('Player overlaps private state')
    return code,obj['images']['WRITE']
def build(raw):
    code,stores=player()
    z=code['symbols']
    bank=bytes(code['images']['PLAYER']).ljust(8192,b'\0')
    payload=encode(bank)
    image,_=Layout.build(raw,payload)
    rows=list(Menu.read_rows(raw))
    assert len(rows)==65
    rows.append(rows[13]|dict(name=JR.Labels.tiles('MINI MARIO'),raw_id=41,variant_pointer=0,variant_value=0))
    data=bytearray(Menu.apply(image,Menu.make(image,rows)['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    loader=SW.S.component()
    head='FirstRow=61\nPastRow=65\nDecode=$%04x\n'%loader['symbols']['Decode']
    head+=''.join(f'{k}=${z[k]:04x}\n' for k in ('Init','Silence','Frame'))
    q=assemble(head+HOOK+GATE+HOST,{'HOOK':(0xa430,0x150),'GATE':(0xc118,61),'FRONT':(0xa610,128),'BRIDGE':(0xa580,16),'HOST':(0xa690,235)})
    def put(b,pc,blob):
        a=off(b,pc)
        data[a:a+len(blob)]=blob
    for name,pc in [('HOOK',0xa430),('FRONT',0xa610),('HOST',0xa690)]:put(14,pc,q['images'][name])
    assert q['symbols']['Family']==0xc137
    put(50,0xc118,q['images']['GATE'])
    put(14,0xa590,stores)
    for pc,label in [(0xa778,'Browser'),(0xa81b,'Game')]:
        target=q['symbols'][label]
        put(66,pc+1,bytes([target&255]))
        put(66,pc+6,bytes([target>>8]))
    assert raw[off(63,0xb572):off(63,0xb574)]==bytes.fromhex('f0f1')
    # Both keep-alive callers already compared $727d to the active owner.
    assert raw[off(102,0xbe56):off(102,0xbe60)]==bytes.fromhex('ad7d72c91ff0011860ea')
    put(102,0xbe56,bytes.fromhex('c91ff005c929f0011860'))
    put(63,0xb573,b'\x08')
    return bytes(data),dict(z,**q['symbols'])
if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
