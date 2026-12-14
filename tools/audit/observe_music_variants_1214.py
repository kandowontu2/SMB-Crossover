"""Record only music selector candidates at launch and after movement."""
import json
from audit_celeste_tails_1214 import B,Q,G,H,native
from shared_decode_music_1214 import PIN,S
OUT=S.ROOT/'build/music-variants-1214'
NAMES=('MIKE JONES','JAY MCCRAY','STEVE HERMANN','SHINOBI','GETSU FUMA','MR GIMMICK','SONIC','SUPER SONIC','ROLL','GB PIT')
def controller(raw,row):
    text=Q.R.Open.controller(raw,row)
    text=G.one(text,'local function finish(ok,why)','''local samples={}
local function sample()
 samples[#samples+1]={raw=r(0x6002),groups=r(0x5fe8),menu=r(0x730b),alts=r(0x5fe5),form=r(0x5ffe),cv=r(0x5fe7),bass=r(0x5feb),pit=r(0x5fe0)}
end
local function finish(ok,why)''')
    text=G.one(text,'identity()\n press(16);menuDone=true','identity();sample()\n press(16);menuDone=true')
    text=G.one(text,'ticks=ticks+1;lastFrame','if ticks==0 or ticks==63 then sample() end\n  ticks=ticks+1;lastFrame')
    return G.one(text,'audio=audio,phases=phases,','audio={},samples=samples,phases=phases,')
def main():
    raw=B.ROM.read_bytes()
    assert H(raw)==PIN and not B.check(B.ROM)['matching_patch_files']
    roster=Q.R.PREV.roster(raw)
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    OUT.mkdir(exist_ok=True)
    path=OUT/'proof.json'
    result=dict(parent=PIN,samples={})
    try:
        for name in NAMES:
            rows=native(script,B.ROM,raw,controller(raw,roster[name]))['samples']
            assert len(rows)==3 and rows[0]['raw']==roster[name]['raw'],(name,rows)
            assert rows[1]==rows[2],(name,rows)
            print(name,rows[-1],flush=True)
            result['samples'][name]=rows
    finally:script.write_bytes(idle)
    path.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
