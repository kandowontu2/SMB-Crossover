"""Private Celeste playback with original pulse channels and a reduced kit."""
import component_celeste_dmc_1214 as Kit
from unittest.mock import patch
import pack_celeste_music_1214 as Cel
import component_split_music_1214 as S
import probe_celeste_front_1214 as P
import json
OUT=S.ROOT/'build/celeste-host-1214'
SRC="""
.segment "GATE"
 lda $730a
 eor #4
 ora $6002
 bne Old
 lda #6
 sta $5116
 jmp Player
Old:
 jmp $ae22
.segment "HOST"
Player:
 lda #$fd
 sta $5117
 ldx #2
Save:
 lda $00,x
 pha
 lda $de,x
 pha
 dex
 bpl Save
 lda #5
 sta $5115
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
 sta $deac
 cpx #5
 bcs NotArea
 stx $deab
NotArea:
 cpx #13
 bne SelectTrack
 lda #48
 sta $deac
SelectTrack:
 lda Tracks,x
 pha
 lda #$ff
 sta $deb8
 sta $deb9
 lda #8
 sta $deb1
 sta $deb5
 ldy #254
 jsr Init
 lda #255
 ldx #5
Fill:
 sta $dd02,x
 dex
 bpl Fill
 dec $dd03
 pla
 pha
 tay
 jsr Init
 pla
 sta Current
 lda #$5a
 sta $deaa
Tick:
 lda $deaa
 cmp #$5a
 beq CheckEnable
 jmp Exit
CheckEnable:
 lda $5015
 and #3
 cmp #3
 beq Ready
 lda #3
 sta $5015
 lda #$ff
 sta MHi
 sta MHi+1
 sta $deb8
 sta $deb9
Ready:
 lda $deac
 beq Advance
 dec $deac
 bne Advance
 ldx $deab
 cpx #5
 bcc ResumeArea
 ldx #0
ResumeArea:
 jmp Found
Advance:
 jsr Play
 ldx #1
 ldy #4
Mix:
 lda $0156,x
 beq Music
 lda #$ff
 sta $deb8,x
 bne Next
Music:
 lda $deb0,y
 sta $4000,y
 lda $deb1,y
 cmp $deba,x
 bne Sweep
 lda $deb8,x
 cmp #$ff
 bne Period
 lda $deb1,y
Sweep:
 sta $deba,x
 sta $4001,y
Period:
 lda $deb2,y
 sta $4002,y
 lda $deb3,y
 cmp $deb8,x
 beq Next
 sta $deb8,x
 sta $4003,y
Next:
 ldy #0
 dex
 bpl Mix
 lda $0159
 bne Exit
 lda $debc
 sta $400c
 lda $debe
 sta $400e
 sta $400f
 jmp Exit
Stop:
 lda #0
 sta $deaa
 sta $deab
 sta $deac
 sta $5015
 sta $4015
Exit:
 ldx #0
Pop:
 pla
 sta $de,x
 pla
 sta $00,x
 inx
 cpx #3
 bne Pop
 lda #$85
 sta $5115
 lda $7da1
 jmp $e7fd
Tracks:
 .byte 23,54,55,56,58,25,59,32,32,35,10,32,35,9
"""
def original_banks():
    with patch.object(Cel,'OUT',OUT/'component.json'):
        _,donor,player,score,_=Cel.assemble()
    sy=player['symbols']
    asm='Init=%d\nPlay=%d\nCurrent=%d\n'%(sy['songinit'],sy['m_play'],sy['v_cursong'])
    asm+='MHi=%d\n'%sy['v_mfreqhi']
    obj=S.M.assemble(asm+SRC,{'GATE':(0xbb92,21),'HOST':(0xdb00,512)})
    code=bytearray(player['image'])
    Kit.route(code,sy,Cel.profiles())
    for reg in (0,1,2,3,12,14,15):
        op=0x99 if reg<4 else 0x8d
        addr=bytes([op,reg,0x40])
        assert 1<=code.count(addr)<=4
        code=code.replace(addr,bytes([op,0xb0+reg,0xde]))
    host=obj['images']['HOST']
    assert player['used']<0x1b00
    code[0x1b00:0x1b00+len(host)]=host
    return score,bytes(code),obj,donor,sy

def build(raw,*,capture=None):
    score,code,obj,donor,sy=original_banks()
    if capture is not None:capture.extend([score,code])
    image,z=S.candidate(raw,[score,code])
    data=bytearray(image)
    Kit.overlay(data,donor)
    # B565 dispatches vanilla audio. Use the adjacent padding to pass
    # Z=Celeste through JMP. Both dispatchers check owner and variant.
    a=S.M.off(63,0xb565)
    assert data[a-9:a-7]==bytes.fromhex('d00a')
    data[a-8]=0x12 # Other owners used to fall through eight NOPs.
    assert data[a:a+11]==bytes.fromhex('4cd8f0')+b'\xea'*8
    data[a:a+11]=bytes.fromhex('ad0a7349040d02604cd8f0')
    # Pit switches to E43 inside the call. Every return PC must agree.
    mirrors=tuple(b for b in range(128) if raw[16+8192*b+0x10d8:16+8192*b+0x10ee]==bytes.fromhex('a9008d1550ad450148a9858d15512023aa688d155160'))
    assert mirrors==(43,109,110,119,120,125,127)
    for bank in mirrors:
        a=S.M.off(bank,0xf0d8)
        assert data[a:a+22]==bytes.fromhex('a9008d1550ad450148a9858d15512023aa688d155160')
        assert data[a-10:a-5]==bytes.fromhex('688d155160')
        data[a:a+22]=bytes.fromhex('f005a9008d1550ad450148a9858d15512023aa4ccef0')
    # Mute expansion on entry to pause. Move the internal tone sequence
    # three bytes, keeping A=0 for both clears in its epilogue.
    p=S.M.off(5,0xaa52)
    assert data[p:p+3]==bytes.fromhex('a9008d')
    assert data[p+62:p+81]==bytes.fromhex('addd07c902d005a9008dc707a9008ddd07f014')
    data[p+2:p+65]=bytes.fromhex('8d1550')+data[p+2:p+62]
    data[p+65:p+81]=bytes.fromhex('aedd07e002d0038dc7078ddd074cb7aa')
    assert data[p-12]==0x27 and data[p+59]==0x2c
    data[p-12]+=3
    data[p+59]-=3
    # Bypass the BB92 jump veneer at its only caller.
    for pc,before,after in [(0xbb3b,bytes.fromhex('4c92bb'),bytes.fromhex('4cc2bf')),
                            (0xbb92,bytes.fromhex('4cc2bf')+b'\xea'*18,obj['images']['GATE']),(0xaaac,bytes.fromhex('2022ae'),bytes.fromhex('2092bb'))]:
        a=S.M.off(5,pc)
        assert data[a:a+len(before)]==before and len(after)==len(before)
        data[a:a+len(before)]=after
    return bytes(data),z|sy
if __name__=='__main__':
    raw=P.B.ROM.read_bytes()
    image,z=build(raw)
    watch=P.WATCH+"""
local function measure(a,v)
 if emu.convertAddress(0xc000).address//8192~=6 then return end
 local k=string.format('reg%%04x',a)
 tap[k]=(tap[k] or 0)+1
end
emu.addMemoryCallback(function(a)
 if emu.convertAddress(a).address//8192~=6 then return end
 local area=emu.read(0x101,emu.memType.nesDebug)
 if area~=0 then tap['request'..emu.getState()['ppu.frameCount']]=area end
end,emu.callbackType.exec,0xdb00)
emu.addMemoryCallback(measure,emu.callbackType.write,0x5000,0x5015)
emu.addMemoryCallback(measure,emu.callbackType.write,0x4000,0x4015)
"""
    with patch.object(P,'WATCH',watch):
        result=P.run(image,z,raw)
    for mode,r in result.items():
        print(mode,{k:v for k,v in r.items() if k.startswith('request')},flush=True)
        for a in ('5002','5006','4002','4006','400a','400e'):
            assert r.get('reg'+a,0)>=(70 if mode=='game' else 360),(a,r)
    (OUT/'proof.json').write_text(json.dumps(dict(candidate=S.H(image),result=result),indent=2)+'\n')
