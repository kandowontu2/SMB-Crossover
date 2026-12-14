"""Private area dispatch trial. No delivery until event and DMC checks pass."""
import sys,json
from unittest.mock import patch
from pathlib import Path
from silius_stage_1214 import P,S,ROOT,package,receipt
import trace_gb_audio_1214 as T

OUT=ROOT/'build/silius-dispatch-1214'
SRC="""
.segment "HOST"
 lda $0777
 and #1
 bne Return
 lda $0102
 bne Stop
 lda $0101
 beq Tick
 bmi Stop
 ldx #0
Find:
 lsr
 bcs Select
 inx
 bne Find
Select:
 cpx #5
 bcs Stop
 lda Songs,x
 sta $dbf0
 bne Run
Tick:
 ldx $dbf0
 beq Return
Run:
 php
 sei
 ldx #$ee
 stx $5117
 ldx #5
 stx $5114
 inx
 stx $5115
 jsr $bc00
 ; Keep the gameplay-compatible E110 sample bank mapped for asynchronous DMA.
 lda #$fe
 sta $5114
 lda #$8e
 sta $5115
 plp
 jmp Done
Stop:
 lda #0
 sta $dbf0
 sta $4015
Done:
 lda #0
 sta $0101
 sta $0102
Return:
 lda #$a6
 jmp $9a0c
Songs:
 .byte 7,9,8,10,5
"""

def embed(scores,*,source=SRC,table=0x1e00):
    a,b=scores['JAY MCCRAY']
    # Translate the five provisional attacks to the fixed gameplay kit.
    # Slots count 64-byte offsets from the first CF sample at $F940.
    b=bytearray(b)
    attacks={219:(1,3),220:(6,3),221:(11,3),224:(5,2),225:(10,1)}
    for i in range(table+2,table+208,4):
        slot,length=attacks[b[i]]
        b[i:i+2]=bytes((0xe5+slot,length))
    b=bytes(b)
    code=S.M.assemble(source,{'HOST':(0xdb00,240)})['images']['HOST']
    assert not any(b[0x1b00:0x1c00])
    return {'JAY MCCRAY':(a,b[:0x1b00]+code+b[0x1b00+len(code):])}

def mount(image,z):
    src=f"""
.segment "GATE"
 cpx #9
 beq Check
 jmp {z['ArthurEntry']}
Check:
 lda $730b
 and #96
 cmp #32
 bne Old
 lda $0771
 cmp #1
 bne Old
 lda #4
 sta $5116
 lda $dff0
 cmp #{P.I.EXTRA[0]}
 bne Old
 lda #6
 sta $5116
 jmp $db00
Old:
 lda #$a6
 jmp $9a06
"""
    data=bytearray(image)
    code=S.M.assemble(src,{'GATE':(0xa140,58)})['images']['GATE']
    for bank,pc,old,new in [(50,0xc13b,b'\x08',b'\x09'),(50,0xc150,b'\xf0\xdd',b'\x10'),
        (14,0xa140,b'\x4c'+z['ArthurEntry'].to_bytes(2,'little'),code)]:
        pos=S.M.off(bank,pc)
        assert image[pos:pos+len(old)]==old
        data[pos:pos+len(new)]=new
    return bytes(data)

WATCH="""
qm={calls=0,songs={},pitches=0}
emu.addMemoryCallback(guarded(function()
 if bankAt(0xe000)==110 and emu.read(0xbc00,emu.memType.nesDebug)==0xa8 and emu.read(0xbc01,emu.memType.nesDebug)==0xa2 then
  qm.calls=qm.calls+1
  local song=emu.read(0xdbf0,emu.memType.nesDebug)
  qm.songs['s'..song]=(qm.songs['s'..song] or 0)+1
 end
end),emu.callbackType.exec,0xbc00)
emu.addMemoryCallback(guarded(function()
 if bankAt(0xe000)==110 then qm.pitches=qm.pitches+1 end
end),emu.callbackType.write,0x4002)
"""

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    raw=S.ROM.read_bytes()
    banks=package(Path('C:/NES/Journey to Silius (USA).nes').read_bytes(),receipt('silius-state'))
    with patch.object(P,'OUT',OUT):
        image,obj,stats=P.pack(raw,{'JAY MCCRAY':banks},silius=True,host=sys.modules[__name__])
    print(stats,flush=True)
    rows=T.inspect(image,WATCH,('JAY MCCRAY','MIKE JONES','STEVE HERMANN'))
    assert rows['JAY MCCRAY']['pitches'] and all(not rows[n]['calls'] for n in ('MIKE JONES','STEVE HERMANN'))
    original=T.Q.controller
    for role,song in enumerate((7,9,8,10,5)):
        if not role:continue
        scene,room=T.Q.R.scene(image,role)
        def alternate(data,row,_):
            return original(data,row,room).replace("ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'","ticks==64,'Alternate opening'")
        with patch.object(T.Q,'controller',alternate):
            d=T.inspect(scene,WATCH,('JAY MCCRAY',))['JAY MCCRAY']
        rows[str(role)]=d
        assert d['calls']>=64 and d['songs'].get('s'+str(song),0)>=64 and d['pitches']
    (OUT/'proof.json').write_text(json.dumps(dict(rows=rows,stats=stats,image=S.H(image),
        scope='Private area dispatch and pulse writes only. Events, effects and DMC unqualified.'),indent=2)+'\n')
