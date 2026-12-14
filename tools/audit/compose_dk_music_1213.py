"""Compose the compact Music Test and DK's separate audio dispatch in memory."""
from pathlib import Path
import component_compact_music_menu_1213 as Menu
import component_sound_test_append_1213 as Labels
import check_music_space_1213 as Space
from component_compact_music_menu_1213 import H,off,ROM,PARENT,ROOT,assemble

ENTRY=0xdf21
OUT=ROOT/'build/dk-route-1213'
SOURCE='''
.segment "DKHOST"
 lda $6002
 cmp #24
 beq Goku
 cmp #28
 beq Kong
 jmp $dec7
Goku:
 jmp $deb9
Kong:
 lda #$e3
 sta $5115
 lda $0777
 and #1
 beq Running
 jmp $df1c
Running:
 lda $6f37
 cmp #28
 beq HaveOwner
 jsr DkMusicInit
 lda #28
 sta $6f37
 sta $727d
 lda #1
 sta LoopMask
HaveOwner:
 lda $0101
 ora $0102
 bmi Stop
 lda $0102
 bne Event
 lda $0101
 beq Continue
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
 lda Masks,x
 cpx #13
 bne Classify
 ldy $7307
 cpy #8
 bne Cue
Classify:
 cpx #7
 bcs Once
 cpx #5
 beq Once
 sta LoopMask
 bne Cue
Once:
 ldy #0
 sty LoopMask
Cue:
 pha
 lda #15
 jsr $eceb
 pla
 jsr DkMusicCue
 jmp Tick
Continue:
 lda DkActive
 bne Tick
 lda LoopMask
 bne Cue
 beq Done
Tick:
 jsr DkMusicTick
Done:
 jmp $df0b
Stop:
 jsr DkMusicInit
 lda #0
 sta LoopMask
 jsr $eceb
 jmp Done
Masks:
'''

def compose(raw,core,bindings,masks):
    assert H(raw)==PARENT and len(masks)==14 and all(m in (1,2,4,8,16,32,64,128) for m in masks)
    rows=Menu.read_rows(raw,False)
    rows.append(rows[13]|dict(name=Labels.tiles('DONKEY KONG'),raw_id=28,variant_pointer=0,variant_value=0))
    menu=Menu.make(raw,rows)
    out=bytearray(Menu.apply_rows(raw,menu['records']))
    assert Menu.read_rows(out)==rows
    def put(bank,pc,old,new):
        pos=off(bank,pc)
        assert len(old)==len(new) and out[pos:pos+len(old)]==old,(bank,hex(pc))
        out[pos:pos+len(new)]=new
    # Drop the raw28 native SMB exception. All other fallback decisions stay in place.
    put(63,0xb56c,bytes.fromhex('c91cf0f5'),b'\xea'*4)
    # C50 gives the C47 gate every raw ID >=24. Other IDs retain the old path.
    put(50,0xc4b9,bytes.fromhex('d00ba9de48a9b8'),bytes.fromhex('900ba9df48a920'))
    declarations=''.join(f'{n}=${v:04x}\n' for n,v in bindings.items())
    code=assemble(declarations+SOURCE+'.byte '+','.join(map(str,masks))+'\n',
        {'DKHOST':(ENTRY,0xe000-ENTRY)})['images']['DKHOST']
    put(47,ENTRY,Space.FF.Joint.source_music(off(47,ENTRY),len(code)),code)
    used=set()
    for start,body in core.items():
        assert any(a<=start and start+len(body)<=z for a,z in menu['metadata']['available_extents'])
        assert not used.intersection(range(start,start+len(body)))
        used.update(range(start,start+len(body)))
        pos=off(99,start)
        put(99,start,out[pos:pos+len(body)],body)
    return bytes(out)

MASKS=(1,2,128,4,8,1,16,8,16,32,4,16,2,64)
def build(raw):
    import component_dk_music_1213 as Driver
    player=Driver.component()
    core={player['layout'][key][0]:value for key,value in player['images'].items() if value}
    exports={key:player['symbols'][key] for key in ('DkMusicInit','DkMusicTick','DkMusicCue')}
    exports.update(DkActive=0x6f49,LoopMask=0x6f55)
    return compose(raw,core,exports,MASKS),exports
