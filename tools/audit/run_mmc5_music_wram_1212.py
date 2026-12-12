"""Root-only 32/64 KiB MMC5 diagnostic. Never installs a game candidate."""
from pathlib import Path
import json
import run_parodius_openings_1212 as Open
import component_sunny_native_1212 as Sunny

B,H=Open.B,Open.H
PIN='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
OUT=B.ROOT/'build/mmc5-music-wram-1212/receipt.json'


def image(raw,header):
    asm='''
.segment "DIAG"
Reset:
sei
cld
ldx #$ff
txs
inx
stx $2000
stx $2001
stx $4015
stx $0400
stx $0401
stx $0402
lda #3
sta $5100
lda #2
sta $5102
lda #1
sta $5103
lda #$ff
sta $5117
ldx #0
WriteBanks:
stx $5113
txa
ora #$a0
sta $6000
sta $7fff
inx
cpx #8
bne WriteBanks
ldx #0
ReadBanks:
stx $5113
lda $6000
sta $0420,x
lda $7fff
sta $0430,x
txa
ora #$a0
cmp $0420,x
bne NextBank
cmp $0430,x
bne NextBank
lda $0401
ora Masks,x
sta $0401
NextBank:
inx
cpx #8
bne ReadBanks
lda $0401
cmp #$ff
bne Finished
lda #4
sta $5116
ldx #0
CopyCode:
lda RamCode,x
sta $c000,x
inx
cpx #RamEnd-RamCode
bne CopyCode
jsr $c000
Finished:
lda #$42
sta $0400
Loop:
jmp Loop
Masks:
.byte 1,2,4,8,16,32,64,128
RamCode:
lda #$a7
sta $0402
rts
RamEnd:
'''
    a=Sunny.Mixer.Joint.Kirby.V1.assemble(asm,{'DIAG':(0xe000,0x300)})
    result=bytearray(raw);result[10]=header
    off=16+127*8192
    result[off:off+len(a['images']['DIAG'])]=a['images']['DIAG']
    result[off+0x1ffa:off+0x2000]=bytes([0,0xe0])*3
    return bytes(result),dict(header_byte10=header,code_bytes=len(a['images']['DIAG']))


def controller(pin,expected):
    return r'''
local frame=0
local done=false
local function read(a)return emu.read(a,emu.memType.nesDebug)end
local function json(v)
 if type(v)=='table'then
  local q={}
  if #v>0 then for _,x in ipairs(v)do q[#q+1]=json(x)end;return '['..table.concat(q,',')..']'end
  for k,x in pairs(v)do q[#q+1]=string.format('%q',tostring(k))..':'..json(x)end
  table.sort(q);return '{'..table.concat(q,',')..'}'
 elseif type(v)=='string'then return string.format('%q',v)
 elseif type(v)=='boolean'or type(v)=='number'then return tostring(v)
 else return 'null'end
end
emu.addEventCallback(function()
 if done then return end
 frame=frame+1
 if frame<4 then return end
 done=true
 local low={};local high={}
 for i=0,7 do low[#low+1]=read(0x420+i);high[#high+1]=read(0x430+i)end
 local size=emu.getMemorySize(emu.memType.nesWorkRam)
 local mask=read(0x401)
 local executed=read(0x402)
 local passed=read(0x400)==0x42 and size==@@EXPECTED@@
 if size==65536 then passed=passed and mask==255 and executed==0xa7
 else passed=passed and mask~=255 and executed==0 end
 print('\nSMB_NATIVE_RECEIPT '..json({passed=passed,ROM_SHA256='@@PIN@@',
  frames=frame,work_RAM_bytes=size,distinct_bank_mask=mask,RAM4_execution_marker=executed,
  low_edge_tags=low,high_edge_tags=high,script_RAM_writes=0,captures=0,
  diagnostic_only=true,game_qualification=false}))
 emu.stop(passed and 0 or 1)
end,emu.eventType.endFrame)
'''.replace('@@PIN@@',pin).replace('@@EXPECTED@@',str(expected))


def main():
    raw=B.ROM.read_bytes();assert H(raw)==PIN
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}
    assert not guard['matching_patch_files']
    q=dict(passed=False,installed_SHA256=PIN,cases=[],captures=0,installed_changes=False,
        scope='Private reset-only diagnostic; bank distinction and CPU RAM execution, not game integration or hardware-console qualification.')
    try:
        for header,size in((9,32768),(10,65536)):
            test,info=image(raw,header);target.write_bytes(test)
            script.write_text(controller(H(test),size),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(test),60,long_no_capture=True)
            obs=result.pop('receipt');q['cases'].append(dict(info=info,result=result,observation=obs))
            assert result['passed']and not result['images']and not result['outputs_written'],obs
            assert obs['script_RAM_writes']==0
            print(size,obs['distinct_bank_mask'],obs['RAM4_execution_marker'],flush=True)
        q.update(passed=True,source_SHA256=H(Path(__file__).read_bytes()))
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
