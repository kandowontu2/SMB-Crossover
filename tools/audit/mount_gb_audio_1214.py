"""Private GB music adapter. Exercise both stage and event dispatch."""
import json
import stage_gb_bank_1214 as G
import trace_gb_audio_1214 as T
import run_mini_music_1214 as Mini
S=G.S
OUT=S.ROOT/'build/gb-mount-1214'
def mount(image,entry,z,tag=G.I.EXTRA[-1]):
    data=bytearray(image)
    def replace(bank,pc,old,new):
        pos=S.M.off(bank,pc)
        assert image[pos:pos+len(old)]==old
        data[pos:pos+len(new)]=new
    # Let the alternate pass through the prior stage override to the family gate.
    replace(102,0xbee7,b'\xc9\x02',b'\xc9\x01')
    replace(50,0xc13b,b'\x08',b'\x09')
    replace(50,0xc150,b'\xf0\xdd',b'\x06')
    src=f"""
.segment "GB"
 cpx #9
 beq Check
 jmp {z['ArthurEntry']}
Check:
 ldx #1
 cpx $5fe0
 bne Other
 cpx $0771
 bne Other
 lda $7307
 cmp #8
 bne Run
 lda $73ca
 bne Other
Run:
 lda #4
 sta $5116
 lda $dff0
 cmp #{tag}
 bne Other
 jmp {z['Arthur']}
Other:
 lda #$a6
 jmp $9a06
"""
    pos=S.M.off(14,z['Arthur'])
    assert image[pos:pos+13]==bytes.fromhex('a9ee8d1751a9058d16514c00c0')
    obj=S.M.assemble(src,{'GB':(0xa140,58)})
    replace(14,0xa140,b'\x4c'+z['ArthurEntry'].to_bytes(2,'little'),obj['images']['GB'])
    return bytes(data)
def menu(raw,image,entry,count=75,periods=None):
    watch="""
local function fresh()return {active=0,pitches={},writes=0,calls=0,ticks=0,changes={}}end
local cf=fresh()
local function r8(a)return emu.read(a,emu.memType.nesDebug)end
emu.addMemoryCallback(guarded(function(pc)
 if bank(0xa000)==14 and bank(0xe000)==110 and r8(0xdf2b)==171 then
  cf.active=cf.active+1
  cf.track=r8(0xdf12)
  cf.period=r8(0x7284)+256*(r8(0x7285)&7)
 end
end),emu.callbackType.exec,0x9a0c)
emu.addMemoryCallback(guarded(function(a,v)
 if r8(0x73c9)==41 then
  cf.writes=cf.writes+1
  cf.pitches[tostring(v)]=true
 end
end),emu.callbackType.write,0x4002)
"""
    with T.patch.object(Mini,'watch',lambda *_:watch):
        t=Mini.menu_controller(image,{},False)
    t=Mini.G.one(t,"for i=66,66,-1 do\n press('up')",f"for i=42,42,-1 do\n for j=1,{count-41} do press('up') end")
    target,script=T.B.SHARED/'candidate.nes',T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        result=T.native(script,target,image,t)['results']
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    if periods is None:periods=json.loads((S.ROOT/'docs/qa/gb-music-1214.json').read_bytes())['periods']
    rows=[row['driver'] for row in result]
    for i,(d,period) in enumerate(zip(rows,periods,strict=True)):
        print(i,d,flush=True)
        assert d['active']>=275 and d['track']==i and d['period']==period,d
        assert str(period&255) in d['pitches'],d
    return rows
def test(raw):
    with G.patch.object(G,'OUT',OUT):
        image,entry,z=G.test(raw,mount=True)
    image=mount(image,entry,z)
    cues=menu(raw,image,entry)
    watch="""
qm={ticks=0,commands=0,exit=0,original=0}
emu.addMemoryCallback(guarded(function(pc)
 local k=string.format('%%d:%%d:%%d',bankAt(pc),emu.read(0x101,emu.memType.nesDebug),emu.read(0x102,emu.memType.nesDebug))
 qm[k]=(qm[k] or 0)+1
 if bankAt(0xa000)==14 and bankAt(0xe000)==110 then
  qm.ticks=qm.ticks+1
  if emu.read(0x101,emu.memType.nesDebug)>0 or emu.read(0x102,emu.memType.nesDebug)>0 then qm.commands=qm.commands+1 end
 end
end),emu.callbackType.exec,%d)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==102 then qm.original=qm.original+1 end
end),emu.callbackType.exec,0xb890)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(0xa000)==14 and bankAt(0xe000)==110 then
  local k='exit'..emu.read(0x727d,emu.memType.nesDebug)..':'..emu.read(0xdf2b,emu.memType.nesDebug)
  qm[k]=(qm[k] or 0)+1
  if emu.read(0xdf2b,emu.memType.nesDebug)==171 then qm.exit=qm.exit+1 end
 end
end),emu.callbackType.exec,0x9a0c)
"""%entry
    rows=T.inspect(image,watch)
    assert rows['GB PIT']['ticks']>=64 and rows['GB PIT']['exit']>=64
    assert not rows['PIT']['ticks'] and rows['PIT']['original']>=64
    return dict(parent=S.H(raw),candidate=S.H(image),rows=rows,cues=cues,scope='Private synthetic playback. No commercial score or nightly.')
if __name__=='__main__':
    result=test(S.ROM.read_bytes())
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
