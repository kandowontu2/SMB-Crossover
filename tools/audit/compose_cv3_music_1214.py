"""Private CV3 bridge. Keep Simon and the existing native Castlevania SFX path."""
import json
from component_cv3_dmc_1214 import player,encode,p,compile_player,word
from compact_cv3_music_pages_1214 import ROOT,ROM
import compose_cv3_loader_1214 as L
from unittest.mock import patch
from compose_mini_music_1214 import assemble,off,H
NAMES=('GRANT','SYPHA','ALUCARD')
GROUPS=json.loads((ROOT/'docs/qa/cv3-layout-1214.json').read_bytes())['playlists']
def cues(ids):
    a,b,c,d,e=ids
    return bytes(p[0xcf80+i]for i in (a,b,c,d,e,c,e,26,15,18,22,15,27,26))

# The CV1 wrapper's former ZP address list is unused after its unrolled save
# and restore. Retain Simon's original status update and all three FX calls.
HOOK="""
.segment "CALL"
 jsr Select
 nop
 nop
.segment "SELECT"
Select:
 lda $5fe7
 bne Guest
 lda #15
 jmp $eceb
Guest:
 lda #5
 sta $5115
 jsr $bf50
 lda #$9b
 sta $5115
 rts
.segment "OLDINIT"
 php
 pha
 lda $5fe7
 bne Skip
 pla
 plp
 jmp $a187
Skip:
 pla
 plp
 rts
"""
SERVICE="""
.segment "MOUNT"
 lda #6
 sta $5116
 lda #$fd
 sta $5117
 jsr Request
 lda #$9c
 sta $5116
 rts
Request:
 lda $0102
 and #$7f
 bne Event
 lda $0101
 and #$7f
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
 lda #1
 sta $bf1f
 lda $dc00,x
 jmp Start
Tick:
 lda $bf1f
 beq Idle
 jmp Play
Idle:
 rts
Status:
 php
 pha
 lda $715d
 bne Keep
 pla
 pha
 sta $72e5
 lda $72de
 and #8
 ora $72e5
 sta $72e6
 sta $4015
Keep:
 pla
 plp
 rts
"""
def audio():
    banks=[]
    _,labels,_=compile_player()
    for group in GROUPS:
        ids=group['cues']
        core,score,z=player(ids)
        assert not any(core[0xff0:0x1100]) and not any(score[0x1c00:0x1f80])
        score[0x1c00:0x1c0e]=cues(ids)
        def put(a,b):
            core[a-0xa000:a-0xa000+len(b)]=b
        src='Start=$%04x\nPlay=$%04x\n'%(z['Start'],z['Play'])+SERVICE
        # Rebase all original RAM accesses and both clear stores into A5.
        sites=[]
        for a in [*labels.values(),z['Clear'],z['Clear']+3,z['Start']+6]:
            i=a-0xa000
            from py65.devices.mpu6502 import MPU
            op,mode=MPU.disassemble[core[i]]
            if mode not in ('abs','abx','aby'):continue
            addr=int.from_bytes(core[i+1:i+3],'little')
            if 0x6f3d<=addr<0x704d:
                put(a+1,word(addr-0x6f3d+0xaff0))
            if op=='STA' and (0x4000<=addr<0x4010 or addr==0x4015):
                name='Status' if addr==0x4015 else 'W%d%s'%(addr,mode)
                sites.append((a,name))
                if name=='Status' or '\n'+name+':' in src:continue
                suffix=',x' if mode=='abx' else ''
                assert mode in ('abs','abx')
                src+=f'\n{name}:\n sta ${addr-0x4000+0x7282:04x}{suffix}\n php\n inc ${addr-0x4000+0x72aa:04x}{suffix}\n plp\n rts\n'
        obj=assemble(src,{'MOUNT':(0xbf50,176)})
        put(0xbf50,obj['images']['MOUNT'])
        for a,name in sites:put(a,b'\x20'+word(obj['symbols'][name]))
        if not banks:banks.append(bytes(core))
        assert bytes(core)==banks[0]
        banks.append(bytes(score))
    return banks,list(map(encode,banks))
def build(raw):
    banks,parts=audio()
    print('sizes',list(map(len,parts)),sum(map(len,parts)),flush=True)
    with patch.object(L,'archive',lambda:(banks,parts)):
        image,z,_=L.compose(raw)
    data=bytearray(image)
    blobs=assemble(HOOK,{'CALL':(0xdca8,5),'SELECT':(0xdd21,24),'OLDINIT':(0xd9a3,16)})
    for key,addr,expected in [('CALL',0xdca8,'a90f20ebec'),('SELECT',0xdd21,'babbbcbdbebf'+'e0e1e2e3e4e5e6e7e8e9eaebecedeeef2260'),('OLDINIT',0xd9a3,'4c87a1'+'ea'*13)]:
        pos=off(28,addr)
        blob=blobs['images'][key]
        assert data[pos:pos+len(blob)]==bytes.fromhex(expected)[:len(blob)],key
        data[pos:pos+len(blob)]=blob
    return bytes(data),z
if __name__=='__main__':print(H(build(ROM.read_bytes())[0]))
