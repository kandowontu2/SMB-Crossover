"""Popo and Nana share a guest driver, with separate browser selections."""
import json
import compose_dkjr_music_1213 as JR
import component_music_menu_text_1213 as Menu
from compose_dkjr_music_1213 import FF,ROOT,ROM,H,assemble,off

PARENT='91c643aafd622570c154f84161c8e1263998c59b7ceeed9539dbde2b22f9ecdf'
OUT=ROOT/'build/ice-route-1213'
# Gameplay, title loop, preview, title intro, completion. Events 7/8/11
# use native sound queues instead of asking the music sequencer for a jingle.
MASKS=(2,8,1,4,16,1,8,0,0,16,16,0,16,4)
GATE="""
.segment "GATE"
 cmp #20
 beq Ice
 jmp $dec7
Ice:
 lda #$c2
 pha
 lda #$c0
 pha
 lda #$b0
 jmp $9a0c
"""
HOST="""
.segment "HOST"
 lda $0777
 lsr a
 bcc Run
 jmp Restore
Run:
 lda $6f37
 cmp #20
 bne Reset
 cmp $727d
 beq Ready
Reset:
 lda #20
 sta $6f37
 sta $727d
 jsr Clear
 lda #$e3
 sta $5115
 ldx #0
Copy:
 lda $ad80,x
 sta $6f60,x
 lda $adc0,x
 sta $6fa0,x
 inx
 bne Copy
Ready:
 lda #$b2
 sta $5115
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
 lsr a
 bcs Found
 inx
 bne Find
Found:
 txa
 pha
 lda #15
 jsr $eceb
 pla
 tax
 lda Masks,x
 bne Music
 jsr Clear
 lda #1
 cpx #7
 beq Death
 sta Sfx1
 bne Tick
Death:
 sta Sfx3
 bne Tick
Music:
 sta Cue
Tick:
 jsr Consume
 lda #>(TickEntry-1)
 pha
 lda #<(TickEntry-1)
 pha
 lda #$b1
 jmp $9a0c
Stop:
 jsr Clear
 jsr $eceb
 jsr Consume
Restore:
 lda #$a6
 jmp $9a0c
Clear:
 lda #0
 ldy #27
Zero:
 sta $6f3d,y
 dey
 bpl Zero
 rts
Consume:
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
 rts
Masks:
"""

def prepare(raw,entry,buffer):
    assert H(raw)==PARENT and 0xc000<=entry<0xe000
    rows=list(Menu.read_rows(raw))
    for v,name in enumerate(('POPO','NANA')):
        rows.append(rows[13]|dict(name=JR.Labels.tiles(name),raw_id=20,variant_pointer=0x5fec,variant_value=v))
    menu=Menu.make(raw,rows)
    assert menu['metadata']['data_end']<=0xad80 and len(buffer)==320
    data=bytearray(Menu.apply(raw,menu['records']))
    data[off(99,0xad80):off(99,0xaec0)]=buffer
    assert list(Menu.read_rows(bytes(data)))==rows
    _,bank=FF.Core.original()
    ff=json.loads((ROOT/'docs/qa/ff-space-1212.json').read_bytes())
    reads=FF.graph(bank,set(ff['admitted_requests']))['read']
    assert not reads.intersection(range(0x82c1,0x8385))
    at=off(48,0xc2c1)
    assert data[at:at+196]==bank[0x2c1:0x385]
    src=f'TickEntry=${entry:04x}\nCue=$6f48\nSfx1=$6f49\nSfx3=$6f4c\n'+GATE+HOST+'.byte '+','.join(map(str,MASKS))+'\n'
    p=assemble(src,{'GATE':(0xdfe8,24),'HOST':(0xc2c1,196)})
    def put(b,pc,old,new):
        pos=off(b,pc)
        assert len(old)==len(new) and data[pos:pos+len(old)]==old
        data[pos:pos+len(new)]=new
    # IDs 21-23 previously fell through to the same $9a06 path.
    put(50,0xc4b7,bytes.fromhex('c918900b'),bytes.fromhex('c914900b'))
    put(47,0xdfd5,bytes.fromhex('4cc7de'),bytes.fromhex('4ce8df'))
    gate,host=p['images']['GATE'],p['images']['HOST']
    put(47,0xdfe8,JR.D.Space.FF.Joint.source_music(off(47,0xdfe8),len(gate)),gate)
    put(48,0xc2c1,bank[0x2c1:0x2c1+len(host)],host)
    return data,p

def compose(raw,player):
    source=(ROOT/'reference/new-roster-audio/darkwing/Darkwing Duck (1993-02)(Capcom).nsf').read_bytes()
    assert H(source)=='6136afc2a537f3584a26a91d03bacd2b24124ff27bf6c2f4bd2d569d730c83da'
    score=source[128:]
    assert len(score)==16256
    used=set()
    buffer=bytearray(320)
    changes=[]
    for key,blob in player['images'].items():
        pc,limit=player['layout'][key]
        end=pc+len(blob)
        assert len(blob)<=limit and not used.intersection(range(pc,end))
        used.update(range(pc,end))
        if 0x6f60<=pc<end<=0x70a0:
            buffer[pc-0x6f60:end-0x6f60]=blob
        elif blob:
            assert any(lo<=pc<end<=hi for lo,hi in (
                (0xaaa1,0xacb0),(0xd661,0xd89f),(0xded4,0xe000)))
            bank=50 if pc<0xc000 else 49
            pos=off(bank,pc)
            start=pos-off(49,0xc000)
            assert raw[pos:pos+len(blob)]==score[start:start+len(blob)],key
            changes.append((pos,blob))
    assert player['projection'][0xfb]==0x6f48 and player['dac_address']==0x6f58
    entry=player['symbols']['IcMusicExit']
    data,p=prepare(raw,entry,buffer)
    for pos,blob in changes:
        assert data[pos:pos+len(blob)]==raw[pos:pos+len(blob)]
        data[pos:pos+len(blob)]=blob
    return bytes(data),dict(IcMusicExit=entry,Found=p['symbols']['Found'])

def build(raw):
    import component_ice_music_1213 as Ice
    return compose(raw,Ice.packed())
