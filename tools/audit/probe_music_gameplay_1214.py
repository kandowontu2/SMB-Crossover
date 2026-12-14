"""Observe actual physical CHR pair usage after the regular 1-1 start."""
import json,re,sys
import audit_celeste_tails_1214 as T
from shared_decode_music_1214 import PIN,S
OUT=S.ROOT/'build/music-gameplay-1214'
PAGES=dict(json.loads((S.ROOT/'docs/qa/music-packing-1214.json').read_bytes())['pages'])
NAMES=('ROGUE DAWN','SOPHIA III','CHIP','DALE','BASS','ZELDA II LINK','FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF','OCTOPUS','TWINBEE','PENTAROU')
def controller(raw,row):
    text=T.Q.R.Open.controller(raw,row)
    init=['local probe={elapsed=0,reads={},states={},maxX=0,fire=0,select=0}']
    for p,start in PAGES.items():
        init.append(f"""emu.addMemoryCallback(function(a)
 local j='p{p}'
 local rec=probe.reads[j] or {{hits=0,tail=0,last=0}}
 probe.reads[j]=rec
 rec.hits=rec.hits+1
 local offset=a%1024
 if offset>= {start} then rec.tail=rec.tail+1 end
 rec.last=math.max(rec.last,offset)
end,emu.callbackType.read,{p*1024},{p*1024+1023},emu.cpuType.nes,emu.memType.nesChrRom)""")
    text=T.G.one(text,'local function finish(ok,why)','\n'.join(init)+'\nlocal function finish(ok,why)')
    text=T.G.one(text,'audio=audio,phases=phases,','audio={},probe=probe,phases=phases,')
    text=T.G.one(text,'#audio.frames<=192','#audio.frames<=950')
    text=T.G.one(text,'emu.setInput({right=',"""if probe.elapsed>0 then
 if pad&64~=0 then probe.fire=probe.fire+1 end
 if pad&32~=0 then probe.select=probe.select+1 end
end
 emu.setInput({a=pad&128~=0,b=pad&64~=0,up=pad&8~=0,left=pad&2~=0,right=""")
    text=T.G.one(text,'frame<=2000','frame<=3000')
    text,n=re.subn(r" if ticks>=\d+ then assert\(ticks==\d+ and phases\[2\].*?;return end",''' if phases[2] and phases[2].after then
  probe.elapsed=probe.elapsed+1
  local f=probe.elapsed
  local k='s'..r(15)
  probe.states[k]=(probe.states[k] or 0)+1
  probe.maxX=math.max(probe.maxX,x())
  if f==1 then probe.startLives=r(0x75f) end
  probe.endLives=r(0x75f)
  if f<=24 then pad=64
  elseif f<=36 then pad=0
  elseif f<=54 then pad=68
  elseif f<=64 then pad=0
  elseif f<=72 then pad=32
  elseif f<=80 then pad=0
  elseif f<=100 then pad=72
  elseif f<=122 then pad=192
  elseif f<=170 then pad=0
  else pad=1 end
  if f>=620 then finish(true,'Physical gameplay read probe');return end
 end''',text)
    assert n==1
    return text
def main(names):
    raw=T.B.ROM.read_bytes()
    assert T.H(raw)==PIN and not T.B.check(T.B.ROM)['matching_patch_files']
    roster=T.Q.R.PREV.roster(raw)
    script=T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    OUT.mkdir(exist_ok=True)
    path=OUT/'proof.json'
    q=json.loads(path.read_bytes()) if path.exists() else dict(parent=PIN,source=T.H(S.ROOT.joinpath('tools/audit/probe_music_gameplay_1214.py').read_bytes()),rows={})
    assert q['source']==T.H(S.ROOT.joinpath('tools/audit/probe_music_gameplay_1214.py').read_bytes())
    try:
        for name in names:
            if name in q['rows']:continue
            data=T.native(script,T.B.ROM,raw,controller(raw,roster[name]))['probe']
            assert data['elapsed']==620 and data['fire'] and data['select'] and data['maxX']>0
            print(name,data,flush=True)
            q['rows'][name]=data
            path.write_text(json.dumps(q,indent=2)+'\n')
    finally:script.write_bytes(idle)
if __name__=='__main__':main(sys.argv[1:] or NAMES)
