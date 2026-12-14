"""Private MMC5 Contra Force integration. One resident E110 sample set."""
import compose_music_switch_1214 as Switch
import component_cf_music_1214 as CF
import compose_karnov_music_1213 as K
from compose_karnov_music_1213 import H,ROOT,ROM,off,Menu,JR,assemble
from compact_z2_music_pages_1214 import SHA as PARENT
OUT=ROOT/'build/cf-route-1214'
NAMES=('BURNS','SMITH','IRON','BEANS')
TRACKS=(0x74,0x7c,0x80,0x84,0x88,0xa0,0x70,0x5d,0xa4,0x9c,0x9c,0xa0,0x9c,0x90)
GATE=K.GATE.split('Family:')[0]+"""
Family:
 lda $6002
 cmp #21
 beq Mount
 cmp #32
 beq Prior
 cmp #31
 bcc Prior
 cmp #36
 bcc Mount
 cmp #38
 beq Mount
 cmp #39
 beq Mount
Prior:
 jmp $c4b7
.segment "FRONT"
 lda $6002
 cmp #31
 bne Continue
 jmp $a580
Continue:
"""+K.GATE.split('.segment "FRONT"\n lda $6002\n')[1].split('.segment "THOMAS"')[0]+"""
.segment "BRIDGE"
 lda #$ee
 sta $5117
 lda #6
 sta $5116
 jmp $df00
"""
# The E110 status helper normally maps A29. Preserve the active A5 window
# by doing the direct native mask merge locally.
HOST="""
.segment "CF_HOST"
 lda #5
 sta $5115
 lda $0777
 and #1
 bne Restore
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
 lda Tracks,x
 pha
 jsr CfMusicInit
 lda #31
 sta $727d
 lda #$a7
 sta $6f37
 pla
 jsr CfMusicCue
 jmp Done
Tick:
 lda $6f37
 cmp #$a7
 bne Done
 jsr CfMusicTick
 jmp Done
Stop:
 jsr CfMusicStop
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
Restore:
 lda #$a6
 jmp $9a0c
Tracks:
.byte """+','.join(map(str,TRACKS))+"""
.segment "CF_WRITE"
 php
 cpy #16
 bcs Special
 plp
 jmp $ec14
Special:
 pha
 cpy #$15
 beq Status
 cpy #$12
 bne Physical
 txa
 pha
 tsx
 lda $0102,x
 tax
 lda SampleTable,x
 sta $4012
 pla
 tax
 jmp Return
Status:
 sta $72e5
 lda $72de
 and #8
 ora $72e5
 sta $72e6
Physical:
 sta $4000,y
Return:
 pla
 plp
 rts
SampleTable:
"""
def build(raw):
    assert H(raw)==PARENT
    p=CF.component(fields=dict(GuestNativeSTA=0xdd00))
    z=p['symbols']
    sample=bytes(p['images']['CF_DPCM'])
    table=[0]*22
    for a,end in CF.DPCM_RANGES:
        b=p['DPCM_relocation'][a]
        for sub in range(0,end-a,64):
            table[(a+sub-0xc000)//64]=(0xf940+b+sub-CF.DPCM_START-0xc000)//64
    src=''.join(f'{k}=${z[k]:04x}\n' for k in ('CfMusicInit','CfMusicCue','CfMusicTick','CfMusicStop'))
    q=assemble(src+HOST+'.byte '+','.join(map(str,table))+'\n',
               {'CF_HOST':(0xdf00,256),'CF_WRITE':(0xdd00,256)})
    banks=bytearray(16384)
    for name,v in p['images'].items():
        if name=='CF_DPCM':continue
        i=p['layout'][name][0]-0xa000
        assert i+len(v)<=0x3d00
        banks[i:i+len(v)]=v
    for name,i in [('CF_WRITE',0x3d00),('CF_HOST',0x3f00)]:
        v=q['images'][name];banks[i:i+len(v)]=v
    image,hooks=Switch.mount(raw,[bytes(banks[:8192]),bytes(banks[8192:])],61,65)
    rows=list(Menu.read_rows(raw))
    assert len(rows)==61
    rows.extend(rows[13]|dict(name=JR.Labels.tiles(n),raw_id=31,variant_pointer=0,variant_value=0) for n in NAMES)
    data=bytearray(Menu.apply(image,Menu.make(image,rows)['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    gate=assemble(GATE,{'GATE':(0xc118,61),'FRONT':(0xa610,128),'BRIDGE':(0xa580,40)})
    assert gate['symbols']['Family']==0xc137
    def put(bank,pc,blob,expected=None):
        i=off(bank,pc)
        if expected is not None:assert data[i:i+len(blob)]==expected,(bank,hex(pc))
        data[i:i+len(blob)]=blob
    put(50,0xc118,gate['images']['GATE'])
    put(14,0xa140,bytes.fromhex('4c10a6'),bytes.fromhex('ad0260'))
    put(14,0xa610,gate['images']['FRONT'])
    put(14,0xa580,gate['images']['BRIDGE'])
    put(102,0xbfbb,bytes.fromhex('4c56be'),bytes.fromhex('4c0fbd'))
    put(102,0xbe56,bytes.fromhex('ad7d72c91ff0011860'),bytes([0xea])*9)
    put(110,0xf940,sample,raw[off(127,0xf940):off(127,0xf940)+len(sample)])
    return bytes(data),dict(z,**hooks)
if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
