"""Check natural attack/movement pixels without saving screenshots or videos."""
from unittest.mock import patch
import json
import music_four_1214 as F
import probe_music_gameplay_1214 as P
from silius_menu_1214 import ROOT,T,S

OUT=ROOT/'build/music-art-check-1214'
WATCH="""
 if f==12 or f==46 or f==92 or f==114 or f==190 or f==213 then
  local hash=probe.hash or 2166136261
  probe.grid=probe.grid or {}
  local tiles={}
  for i,v in ipairs(emu.getScreenBuffer()) do
   hash=((hash~v)*16777619)&0xffffffff
   local k=((i-1)//4096)*16+((i-1)%256)//16+1
   tiles[k]=(((tiles[k] or 2166136261)~v)*16777619)&0xffffffff
  end
  probe.grid['f'..f]=tiles
  probe.hash=hash
  probe.frames=(probe.frames or 0)+1
 end
"""


def compare(raw,image,names):
    target,script=T.B.SHARED/'candidate.nes',T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    roster=T.Q.R.PREV.roster(raw)
    results={}
    try:
        for name in names:
            checks=[]
            for data in (raw,image):
                target.write_bytes(data)
                with patch.object(P,'PAGES',{}):
                    text=P.controller(data,roster[name])
                text=P.T.G.one(text,'local f=probe.elapsed','local f=probe.elapsed\n'+WATCH)
                text=text.replace('if f>=620 then','if f>=216 then')
                info=T.native(script,target,data,text)['probe']
                checks.append({k:info[k] for k in ('hash','frames','maxX','fire','select','grid')})
            a,b=[d.pop('grid') for d in checks]
            for frame in a:
                diff=[(i%16,i//16) for i,(x,y) in enumerate(zip(a[frame],b[frame])) if x!=y]
                if diff:print(frame,len(diff),diff[:12],flush=True)
            print(name,checks,flush=True)
            results[name]=checks
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    return results


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    raw=S.ROM.read_bytes()
    import music_eight_1214 as E
    image=E.ROM.read_bytes()
    assert S.H(image)==json.loads(E.PROOF.read_bytes())['image']
    results=compare(raw,image,('MEGA MAN','ROLL','PROTO MAN','BASS','QUICK MAN','DARKWING DUCK'))
    # The audio lookup changes some video-frame boundaries. Isolate the
    # new graphics bytes when a physical-frame comparison differs.
    mismatches=[n for n,(a,b) in results.items() if a!=b]
    isolated=compare(raw,raw[:S.CHR]+image[S.CHR:],tuple(n for n in mismatches if n=='ROLL'))
    (OUT/'proof.json').write_text(json.dumps(dict(parent=S.H(raw),image=S.H(image),
        rows=results,mismatches=mismatches,isolated=isolated,
        scope='Six sampled screen hashes during scripted 1-1 attacks and movement. Isolated uses original program and new CHR.'),indent=2)+'\n')
