"""Cold PPU-to-WRAM Sunny music diagnostic; no game or allocator admission."""
from pathlib import Path
import json
import run_parodius_openings_1212 as Open
import check_sunny_cold_public_1212 as Public
import run_mmc5_music_wram_1212 as Diag

B,H,N=Open.B,Open.H,Public.Native
PIN=Diag.PIN
OUT=B.ROOT/'build/sunny-ram-player-1212/receipt.json'
UPDATES=64


def construct(raw,p,source,bank,index):
    component=bytearray(8192)
    for name,blob in p['images'].items():
        at=p['slots'][name][0]-0xc000;component[at:at+len(blob)]=blob
    score=source[16+bank*8192:16+(bank+1)*8192]
    api=p['APIs']
    text=f'''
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
stx $0404
stx $0405
lda #3
sta $5100
sta $5101
lda #2
sta $5102
lda #1
sta $5103
lda #$ff
sta $5117
Vblank1:
bit $2002
bpl Vblank1
Vblank2:
bit $2002
bpl Vblank2
lda #4
sta $5113
lda #0
sta $00
lda #$60
sta $01
lda #$e4
sta $02
lda #2
sta $03
jsr Load8K
lda #5
sta $5113
sta $5115
lda #$60
sta $01
jsr Load8K
lda #0
sta $5113
lda #4
sta $5116
lda #0
sta $00
lda #$60
sta $01
ldy #0
lda #0
Clear:
sta ($00),y
iny
bne Clear
inc $01
ldx $01
cpx #$80
bne Clear
lda #5
sta ${N.SCORE_TAG:04x}
jsr Fields
lda #<{api['Init']}
sta ${Public.TARGET:04x}
lda #>{api['Init']}
sta ${Public.TARGET+1:04x}
lda #$80
ldx #0
ldy #$80
jsr ${p['public']:04x}
AfterInit:
inc $0400
inc $0405
jsr Fields
lda #<{api['PlaySong']}
sta ${Public.TARGET:04x}
lda #>{api['PlaySong']}
sta ${Public.TARGET+1:04x}
lda #{index}
ldx #0
ldy #0
jsr ${p['public']:04x}
AfterPlay:
inc $0400
inc $0405
Tick:
bit $2002
bpl Tick
jsr Fields
lda #<{api['Update']}
sta ${Public.TARGET:04x}
lda #>{api['Update']}
sta ${Public.TARGET+1:04x}
jsr ${p['public']:04x}
AfterUpdate:
inc $0400
inc $0404
lda $0404
cmp #{UPDATES}
bne Tick
inc $0405
jsr Fields
lda #<{api['Stop']}
sta ${Public.TARGET:04x}
lda #>{api['Stop']}
sta ${Public.TARGET+1:04x}
jsr ${p['public']:04x}
AfterStop:
inc $0400
lda #$42
sta $0406
Loop:
jmp Loop
Fields:
lda #{bank}
sta ${N.private(0x2a):04x}
sta ${N.private(0x42):04x}
lda #{index}
sta ${N.private(0x40):04x}
rts
Load8K:
ldx #8
Page:
lda $03
sta $5130
lda $02
sta $5127
sta $512b
bit $2002
lda #$1c
sta $2006
lda #0
sta $2006
lda $2007
ldy #0
Copy:
lda $2007
sta ($00),y
iny
bne Copy
inc $01
lda $01
and #3
bne Copy
inc $02
bne PageNext
inc $03
PageNext:
dex
bne Page
rts
'''
    a=N.Mixer.Joint.Kirby.V1.assemble(text,{'DIAG':(0xe000,0x1f00)})
    image=bytearray(raw);image[10]=10
    start=16+127*8192;image[start:start+len(a['images']['DIAG'])]=a['images']['DIAG']
    image[start+0x1ffa:start+0x2000]=bytes([0,0xe0])*3
    chrstart=1048592+740*1024
    image[chrstart:chrstart+8192]=component;image[chrstart+8192:chrstart+16384]=score
    return bytes(image),a


def controller(pin,p,a):
    lua=Diag.controller(pin,65536).split('emu.addEventCallback(function()',1)[0]
    lua+='local calls={}\nlocal current=nil\n'
    fields=p['fields']
    addr=[*range(0x100,0x1c8),*range(0x300,0x31f),*N.ZP,*N.SCRATCH]
    physical=[Public.IMAGE+list(N.ZP).index(v)if v in N.ZP else N.private(v)for v in addr]
    lua+='local projection={'+','.join(map(str,physical))+'}\n'
    lua+=r'''
local function regs()
 local s=emu.getState()
 return {s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps'] or s['cpu.p'],s['cpu.sp']}
end
local function intent(a,v)if current then current.events[#current.events+1]={a,v}end end
emu.addMemoryCallback(function()
 current={kind=read(0x405),before=regs(),events={},status=read(0x4015)}
end,emu.callbackType.exec,@@PUBLIC@@)
local function finishCall()
 if not current then return end
 current.after=regs();current.state={}
 for _,at in ipairs(projection)do current.state[#current.state+1]=read(at)end
 calls[#calls+1]=current;current=nil
end
'''.replace('@@PUBLIC@@',str(p['public']))
    for label in('AfterInit','AfterPlay','AfterUpdate','AfterStop'):
        lua+=f'emu.addMemoryCallback(finishCall,emu.callbackType.exec,{a["symbols"][label]})\n'
    lua+=f'''emu.addMemoryCallback(function(at,value)intent(at-{fields['GuestNativeApu']}+0x4000,value)end,emu.callbackType.write,{fields['GuestNativeApu']},{fields['GuestNativeApu']+15})
emu.addMemoryCallback(function(at,value)intent(0x4015,value)end,emu.callbackType.write,{fields['GuestNativeEnable']})
emu.addMemoryCallback(function(at,value)if at~=0x4015 then intent(at,value)end end,emu.callbackType.write,0x4010,0x4017)
'''
    lua+=r'''
emu.addEventCallback(function()
 if done then return end
 frame=frame+1
 if read(0x406)~=0x42 and frame<180 then return end
 done=true
 local ok=read(0x406)==0x42 and #calls==67
 print('\nSMB_NATIVE_RECEIPT '..json({passed=ok,ROM_SHA256='@@PIN@@',frames=frame,
  calls=calls,script_RAM_writes=0,captures=0,diagnostic_only=true,game_qualification=false}))
 emu.stop(ok and 0 or 1)
end,emu.eventType.endFrame)
'''.replace('@@PIN@@',pin)
    return lua


def compare(obs,source,bank,index):
    m=N.Original(source);m.regs[6]=bank;m.regs[7]=61;m._map_all()
    kinds=(('Init',0xad17),('PlaySong',0xadad),('Update',0xae69),('Stop',0xad6f))
    intents=0
    for call in obs['calls']:
        for at,value in((0x2a,bank),(0x40,index),(0x42,bank)):list.__setitem__(m,at,value)
        m.status=call['status'];m.events=[]
        a,x,y,flags,sp=call['before'];name,pc=kinds[call['kind']]
        c=N.invoke(m,pc,a,x,y,flags)
        assert [list(v)for v in m.events]==call['events'],(name,'ordered intents')
        assert bytes(call['state'])==N.projection(m),(name,'state')
        after=call['after'];assert(c.a,c.x,c.y,c.p&0xcf)==(*after[:3],after[3]&0xcf),(name,'AXYP',after)
        assert after[4]==sp+2,(name,'stack')
        intents+=len(m.events)
    return dict(calls=len(obs['calls']),ordered_intents=intents,frames=obs['frames'],
        original_state_AXYP_SP_and_ordered_intents_exact=True)


def main():
    raw=B.ROM.read_bytes();assert H(raw)==PIN
    source,*_=N.inputs();p=Public.component()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}
    assert not guard['matching_patch_files']
    q=dict(passed=False,installed_SHA256=PIN,rows=[],captures=0,installed_changes=False,
        scope='Private reset-only ROM, actual buffered PPUDATA cold-copy into64KiB MMC5RAM;14cueoriginal comparisons. No game host, compressed archive, global CHR publisher or allocator admission.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        for cue,(bank,index)in enumerate(zip(N.Source.CUE_BANKS,N.Source.CUE_INDICES)):
            test,a=construct(raw,p,source,bank,index);target.write_bytes(test)
            script.write_text(controller(H(test),p,a),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(test),90,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed']and not result['images']and not result['outputs_written'],(cue,obs)
            row=compare(obs,source,bank,index);row.update(cue=cue,bank=bank,index=index,result=result)
            q['rows'].append(row);save();print('Sunny RAM',cue,row['calls'],row['ordered_intents'],flush=True)
        q.update(passed=True,source_SHA256=H(Path(__file__).read_bytes()),
            component_and_public_cold_loaded_bytes=8192,score_cold_loaded_bytes=8192,
            complete_RAM_image_readback=False,
            development_negative='Bulk full-C-window Lua readback stalled and was removed. The API state/register/intents comparison is the actual tested scope.')
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        save()


if __name__=='__main__':main()
