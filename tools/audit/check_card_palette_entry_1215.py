"""Trace actual shared palette calls and compare settled BGM OAM and colors."""
import audit_bgm_navigation_native_1214 as browse
import study_card_entry_1215 as trial
import capture_lives_native_1214 as lives


def rogue(image):
    row=browse.T.Q.R.PREV.roster(image)['ROGUE DAWN']
    lua=lives.controller(image,row,transition=True,settled=True,foot=True)
    shot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
    mark='local task=coroutine.create(function()'
    assert lua.count(mark)==1 and lua.count(shot)==2
    return lua.replace(shot,'-- no capture').replace(mark,'''
qm.paletteCalls={rogue=0,shared=0,heads=0,bad=0}
for _,pair in ipairs({{0xbcc0,121,'rogue'},{0xbf98,111,'shared'},{0xb2c7,3,'heads'}}) do
 emu.addMemoryCallback(guarded(function(a)
  local p=emu.convertAddress(a)
  if lifeArmed and p and p.memType==emu.memType.nesPrgRom and p.address//8192==pair[2] then
   local t=qm.paletteCalls
   t[pair[3]]=t[pair[3]]+1
   if a==0xb2c7 and r(a)~=0xad then t.bad=t.bad+1 end
  end
 end),emu.callbackType.exec,pair[1])
end
''' +mark)


def controller(image):
    lua=browse.controller(image)
    start=lua.index(" local first=r('SoundTestHero')")
    stop=lua.index('\nend)\n',start)
    lua=lua[:start]+'''
 for n=1,128 do
  wait(4)
  local row={hero=r('SoundTestHero'),calls=calls,bad=bad,colors={},oam={}}
  for i=0,15 do row.colors[i+1]=emu.read(0x3f10+i,emu.memType.nesPpuDebug) end
  for i=0,255 do row.oam[i+1]=emu.read(i,emu.memType.nesSpriteRam) end
  results[#results+1]=row
  press('down')
  if r('SoundTestHero')==results[1].hero then break end
 end
 finish(true,'Physical palette calls')
''' +lua[stop:]
    return lua.replace('wait(420)','wait(480)').replace('local task=coroutine.create(function()', '''
local calls,bad=0,0
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom and p.address==3*8192+0x12c7 then
  calls=calls+1
  if emu.read(a,emu.memType.nesDebug)~=0xad then bad=bad+1 end
 end
end),emu.callbackType.exec,0xb2c7)
local task=coroutine.create(function()''')


def verify():
    t=browse.T
    raw=t.B.ROM.read_bytes()
    image=trial.compose(raw)
    assert trial.inverse(image)==raw
    script,target=t.B.SHARED/'controller.lua',t.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    pairs=[]
    trace=[]
    try:
        for rom in (raw,image):
            script.write_text(controller(rom),encoding='utf8')
            target.write_bytes(rom)
            result=t.B.Native.run(script,target,t.B.SHARED/'capture',t.H(rom),180)
            assert result['passed'],result['receipt']['reason']
            rows=result['receipt']['results']
            print(t.H(rom),len(rows),rows[-1]['calls'],rows[-1]['bad'],flush=True)
            trace.append(dict(ROM=t.H(rom),heroes=len(rows),calls=rows[-1]['calls'],
                              bad=rows[-1]['bad'],music_script=result['script_SHA256']))
            pairs.append(rows)
        before,after=pairs
        assert len(before)==72 and len(set(r['hero'] for r in before))==len(before)
        assert before[-1]['bad']>0 and after[-1]['bad']==0
        for a,b in zip(before,after,strict=True):
            assert a['hero']==b['hero'] and a['colors']==b['colors'] and a['oam']==b['oam'],a['hero']
        for item,rom in zip(trace,(raw,image),strict=True):
            script.write_text(rogue(rom),encoding='utf8')
            target.write_bytes(rom)
            result=t.B.Native.run(script,target,t.B.SHARED/'capture',t.H(rom),180)
            assert result['passed'],result['receipt']['reason']
            row=result['receipt']['qm']['paletteCalls']
            print('Rogue',row,flush=True)
            assert row['rogue']>0 and row['heads']>=row['rogue']
            assert row['bad']==(row['heads'] if rom==raw else 0)
            item.update(rogue=row,rogue_script=result['script_SHA256'])
        return trace
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)


if __name__=='__main__':
    verify()
