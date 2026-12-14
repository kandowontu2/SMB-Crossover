"""Use contiguous released bytes in bank 57 for the supplied bike driver."""
import component_excite_music_1213 as Bike
import music_length_bias_1213 as Bias
from compose_ice_music_1213 import JR,Menu,ROOT,ROM,assemble,off,H

PARENT=Bias.PIN
OUT=ROOT/'build/excite-route-1213'
MASKS=(1,2,4,32,128,64,4,128,32,1,4,32,2,4)
LOOPS=(1,2,4,4,2,0,4)
GATE="""
.segment "GATE"
 cmp #40
 beq Junior
 cmp #20
 beq Ice
 cmp #37
 beq Bike
 jmp $dec7
Bike:
 lda #$b9
 sta $5115
 jmp $b0a8
Junior:
 lda #$e3
 sta $5115
 lda #$dc
 pha
 lda #$d4
 bne Enter
Ice:
 lda #$c2
 pha
 lda #$c0
Enter:
 pha
 lda #$b0
 jmp $9a0c
"""

def build(raw):
    packed,roots=Bias.pack(raw)
    rows=list(Menu.read_rows(raw))
    rows.append(rows[13]|dict(name=JR.Labels.tiles('EXCITEBIKE'),raw_id=37,variant_pointer=0,variant_value=0))
    menu=Menu.make(raw,rows)
    assert menu['metadata']['data_end']<=0xad80
    data=bytearray(Menu.apply(packed,menu['records']))
    at=off(99,0xad80)
    data[at:at+320]=raw[at:at+320]
    assert list(Menu.read_rows(bytes(data)))==rows
    p=Bike.component(layout={'EB_CORE':(0xb180,768),'EB_SCORE':(0xb480,534)})
    symbols={'DkMusic'+k:p['symbols']['EbMusic'+k]for k in ('Init','Cue','Tick')}
    symbols.update(DkActive=p['projection'][0xf4],LoopMask=0x6f55)
    host=JR.D.SOURCE[JR.D.SOURCE.index(' lda $0777'):].replace('#28','#37')
    host=host.replace(' sta LoopMask\n bne Cue',' ldy Loops,x\n sty LoopMask\n bne Cue')
    assert 'ldy Loops,x' in host
    src=''.join(f'{k}=${v:04x}\n'for k,v in symbols.items())+GATE+'.segment "HOST"\n'+host+'.byte '+','.join(map(str,MASKS))+'\nLoops:\n.byte '+','.join(map(str,LOOPS))+'\n'
    parts=assemble(src,{'GATE':(0xdfd1,47),'HOST':(0xb0a8,216)})['images']
    gate=parts['GATE']
    assert len(gate)<=47
    g=off(47,0xdfd1)
    data[g:g+len(gate)]=gate
    assert max(a+len(b) for a,b,_ in roots.values() if 423260<=a<472922)==off(57,0xb0a8)
    for pc,blob in ((0xb0a8,parts['HOST']),(0xb180,p['images']['EB_CORE']),(0xb480,p['images']['EB_SCORE'])):
        assert pc+len(blob)<=0xb74a
        a=off(57,pc)
        data[a:a+len(blob)]=blob
    return bytes(data),symbols

if __name__=='__main__':
    image,symbols=build(ROM.read_bytes())
    print(H(image),symbols)
