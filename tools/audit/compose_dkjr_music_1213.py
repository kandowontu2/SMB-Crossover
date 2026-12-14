"""Donkey Kong Jr. music routing and a second independent Nintendo score."""
import json
import audit_ff_music_space_1212 as FF
import component_dkjr_music_1213 as Driver
import compose_dk_music_1213 as D
from compose_dk_music_1213 import ROOT,Menu,Labels,assemble,off,H,ROM

PARENT='9866b85ade43ac0e0b0587043b61f088701688dea12a0299caf2d67a01123196'
OUT=ROOT/'build/dkjr-route-1213'
MASKS=(2,4,128,8,1,1,32,16,16,32,8,16,2,64)
GATE='''
.segment "GATE"
 cmp #40
 beq Junior
 jmp $dec7
Junior:
 lda #$e3
 sta $5115
 lda #$dc
 pha
 lda #$d4
 pha
 lda #$b0
 jmp $9a0c
'''
def extend(raw,name,hero,variant=0,value=0):
    rows=Menu.read_rows(raw)
    rows.append(rows[13]|dict(name=Labels.tiles(name),raw_id=hero,variant_pointer=variant,variant_value=value))
    p=Menu._build(raw,rows,*Menu._music(raw,True))
    assert p['metadata']['data_end']<=0xaec0
    data=bytearray(Menu.apply_rows(raw,p['records']))
    for lo,hi in ((0xaec0,0xb500),(0xb575,0xb690)):
        start=off(99,lo)
        data[start:start+hi-lo]=raw[start:start+hi-lo]
    assert Menu.read_rows(data)==rows
    return data

def build(raw):
    assert H(raw)==PARENT
    data=extend(raw,'DONKEY KONG JR',40)
    _,bank=FF.Core.original()
    at=off(48,0xc000)
    assert raw[at:at+7584]==bank[:7584]
    ff=json.loads((ROOT/'docs/qa/ff-space-1212.json').read_bytes())
    reads=FF.graph(bank,set(ff['admitted_requests']))['read']
    assert not reads.intersection(range(0x9aaa,0x9da0))
    p=Driver.component()
    symbols={'DkMusic'+k:p['symbols']['JrMusic'+k] for k in ('Init','Cue','Tick')}
    symbols.update(DkActive=p['projection'][0x6a2],LoopMask=0x6f55)
    declarations=''.join(f'{k}=${v:04x}\n' for k,v in symbols.items())
    src=D.SOURCE[D.SOURCE.index(' lda $0777'):].replace('#28','#40').replace('jmp $df1c','jmp Restore').replace('jmp $df0b','''lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
Restore:
 lda #$a6
 jmp $9a0c''')
    asm=declarations+GATE+'.segment "JR"\n'+src+'.byte '+','.join(map(str,MASKS))+'\n'
    pieces=assemble(asm,{'GATE':(0xdfd1,47),'JR':(0xdcd5,0xdda0-0xdcd5)})['images']
    def put(b,pc,blob):
        at=off(b,pc)
        assert data[at:at+len(blob)]==raw[at:at+len(blob)]
        data[at:at+len(blob)]=blob
    assert raw[off(47,0xdf2c):off(47,0xdf2f)]==bytes.fromhex('4cc7de')
    put(47,0xdf2c,bytes.fromhex('4cd1df'))
    put(47,0xdfd1,pieces['GATE'])
    put(48,0xdcd5,pieces['JR'])
    for k,v in p['images'].items():
        pc,size=p['layout'][k]
        assert len(v)<=size and (pc!=0xdaaa or pc+len(v)<=0xdcd5)
        put(48 if pc>=0xc000 else 99,pc,v)
    return bytes(data),symbols
