"""Consolidate the two remaining large shared-song spans for Kung Fu."""
import json
import component_thomas_music_1213 as Kung
import component_music_menu_packed_1213 as Menu
import music_length_bias_1213 as Bias
from compose_ice_music_1213 import ROOT,ROM,H,off,JR,assemble

PARENT='826a467f0a5020c0fe042ab17189c3aa529bec69b72bb43d895ffcee98bc5425'
OUT=ROOT/'build/thomas-route-1213'
GROUPS=((319504,345865,off(42,0xa324)),(917520,941884,off(114,0xdb9d)))
MASKS=(1,4,8,16,32,64,2,4,8,32,16,8,32,2)
LOOPS=(1,1,1,1,1,0,2)
GATE="""
.segment "GATE"
 cmp #15
 bne Others
 jmp $c4e8
Others:
 cmp #10
 beq Ninja
 jmp $c4ca
Ninja:
 lda $5fe5
 and #$44
 cmp #$40
 beq Thomas
 lda #10
 jmp $c4ca
Thomas:
 lda #$aa
 sta $5115
 jmp $a642
.segment "HOST"
 lda #$f2
 sta $5116
"""

def spans():
    doc=json.loads((ROOT/'docs/qa/music-bias-1213.json').read_bytes())
    for a,z,limit in GROUPS:
        cursor=original=a
        for r in sorted(doc['rows'],key=lambda r:r['start']):
            if not a<=r['start']<z:continue
            assert original==r['start']
            yield r,cursor
            cursor+=r['bytes']
            original=r['end']
        assert cursor==limit and original==z

def repack(raw):
    assert H(raw)==PARENT
    out=bytearray(raw)
    for r,at in spans():
        src=r['start']
        b=raw[src:src+r['bytes']]
        assert H(b)==r['encoded']
        out[at:at+len(b)]=b
        for i in ([12,33] if r['id']==12 else [r['id']]):
            p=off(38,0xc0fc)+i
            assert off(raw[p],raw[p+66]|raw[p+132]<<8)==src
            out[p]=(at-16)//8192
            out[p+66]=(at-16)&255
            out[p+132]=0xa0+(((at-16)>>8)&31)
    return bytes(out)

def recover(image):
    out=bytearray(image)
    old=json.loads((ROOT/'docs/qa/music-storage-capacity-next-v2-1204.json').read_bytes())['records']
    for r,at in spans():
        b=image[at:at+r['bytes']]
        assert H(b)==r['encoded']
        original=old[r['id']]
        previous=Bias.convert(b,original['decoded_bytes'],2)[0]
        assert H(previous)==original['encoded_SHA256']
        out[r['start']:r['end']]=b+previous[len(b):]
    return out

def base(raw):
    rows=list(Menu.read_rows(raw))
    rows.append(rows[13]|dict(name=JR.Labels.tiles('THOMAS'),raw_id=10,variant_pointer=0x5fe5,variant_value=64))
    directory=Menu.make(raw,rows)
    data=bytearray(Menu.apply(repack(raw),directory['records']))
    assert list(Menu.read_rows(bytes(data)))==rows
    p=Kung.component(layout={'TH_CORE':(0xa324,800),'TH_SCORE':(0xdb9d,741)})
    for bank,pc,key in ((42,0xa324,'TH_CORE'),(114,0xdb9d,'TH_SCORE')):
        blob=p['images'][key]
        addr=off(bank,pc)
        data[addr:addr+len(blob)]=blob
    return data,p

def cpu_test(image):
    doc=json.loads((ROOT/'docs/qa/music-storage-capacity-next-v2-1204.json').read_bytes())
    roots={}
    for r,at in spans():
        i=r['id']
        encoded=image[at:at+r['bytes']]
        decoded=Bias.convert(encoded,doc['records'][i]['decoded_bytes'],2)[1]
        assert H(decoded)==r['decoded']
        roots[i]=at,encoded,decoded
    Bias.cpu(image,roots)

def build(raw):
    data,p=base(raw)
    symbols={'DkMusic'+k:p['symbols']['ThMusic'+k]for k in ('Init','Cue','Tick')}
    symbols.update(DkActive=p['projection'][0xf5],LoopMask=0x6f59)
    host=JR.D.SOURCE[JR.D.SOURCE.index(' lda $0777'):].replace('#28','#$ca')
    host=host.replace('jmp $df1c','jmp Restore').replace('jmp $df0b','''lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
Restore:
 lda #$a6
 jmp $9a0c''')
    host=host.replace(' sta LoopMask\n bne Cue',' ldy Loops,x\n sty LoopMask\n bne Cue')
    src=''.join(f'{k}=${v:04x}\n'for k,v in symbols.items())+GATE+host+'.byte '+','.join(map(str,MASKS))+'\nLoops:\n.byte '+','.join(map(str,LOOPS))+'\n'
    src=src.replace('Masks:', '.segment "TABLES"\nMasks:')
    parts=assemble(src,{'GATE':(0xc118,61),'HOST':(0xa642,183),'TABLES':(0xde82,170)})['images']
    a=off(114,0xde82)
    data[a:a+len(parts['TABLES'])]=parts['TABLES']
    gate=parts['GATE']
    dw=(ROOT/'reference/new-roster-audio/darkwing/Darkwing Duck (1993-02)(Capcom).nsf').read_bytes()
    a=off(50,0xc118)
    assert data[a:a+61]==dw[0x2198:0x2198+61]
    data[a:a+len(gate)]=gate
    a=off(50,0xc4c6)
    assert data[a:a+4]==bytes.fromhex('c90ff01e')
    data[a:a+4]=bytes.fromhex('4c18c1ea')
    a=off(42,0xa642)
    data[a:a+len(parts['HOST'])]=parts['HOST']
    return bytes(data),symbols

if __name__=='__main__':
    data,s=build(ROM.read_bytes())
    print(H(data),s)
    cpu_test(data)
