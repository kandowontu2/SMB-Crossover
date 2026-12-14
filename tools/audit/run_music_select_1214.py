"""Exercise private synthetic streams through real menu buttons and cache restoration."""
import json
import select_music_cache_1214 as C
import run_indexed_loader_1214 as L
import run_music_switch_1214 as W
import run_cv3_regression_1214 as R
from audit_celeste_tails_1214 import B,G,H,native
S,I,P=C.S,C.I,C.P
def fixture(raw):
    plan=json.loads((S.ROOT/'docs/qa/music-packing-screened-1214.json').read_bytes())
    assert H(raw)==plan['parent']==I.PIN
    pages=plan['pages']
    starts=pages+[[p,start+256] for p,start in pages[:2]]
    directory=[(1,[(p,start)]) for p,start in starts]
    assert len(directory)==9
    obj=C.assemble(directory)
    image,z=L.build(raw,obj)
    rows,new=P.proposed(raw)
    data=bytearray(P.M.apply(image,P.M.make(image,rows+new)['records']))
    occupied=set()
    for (p,start),tag in zip(starts,I.EXTRA,strict=True):
        # Literal marker and overlapping LZ backrefs. Avoid all shipped assets.
        payload=bytes([0,tag])+bytes([255,255,255])*32+bytes([255,255,31])
        pos=S.CHR+p*1024+start
        extent=set(range(pos,pos+len(payload)))
        assert start+len(payload)<=1024 and not occupied&extent
        assert not any(data[pos:pos+len(payload)])
        data[pos:pos+len(payload)]=payload
        occupied.update(extent)
    return bytes(data),z,rows+new,obj

def test(raw):
    image,z,rows,obj=fixture(raw)
    # Check all bytes in the CPU model before any emulator run.
    m=I.machine(image,obj)
    for i,tag in enumerate(I.EXTRA,8):
        I.run(m,i)
        assert bytes(m[0].ram[5])==bytes([tag])*8192
    text=R.controller(image,list(map(P.label,rows)),True)
    head,tail=text.split(' for i,name in ipairs(heroes)do')
    end=tail[tail.index(" press('b');assert(r('CrossoverMenuState')"):]
    calls=[18,41,42,61,65,66,67,*range(68,75),74,67,66,42]
    route=','.join(str(i) for i in calls)
    body="""
 local route={%s}
 for _,dest in ipairs(route) do
  local pos=r('SoundTestHero')
  local key=dest<pos and 'up' or 'down'
  for j=1,math.abs(dest-pos) do press(key) end
  assert(r('SoundTestHero')==dest,'selection '..dest)
  hits={cold=0,loaded=0,tags={}}
  press('a');wait(130)
  assert(r('SoundTestPlaying')==1 and r('SoundTestCommand')==0,'audition '..dest)
  hits.index=dest
  results[#results+1]=hits
  press('start')
  assert(r('SoundTestPlaying')==0,'stop '..dest)
 end
"""%route
    t=head+W.watch(z,True).replace('bankAt(pc)','bank(pc)')+body+end.replace('Sustained sound menu all37','Music cache routing')
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        results=native(script,target,image,t)['results']
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    print(results,flush=True)
    lookup={18:15,41:16,42:0,61:1,65:2,66:6,67:7}
    prev=0
    for i,obs in zip(calls,results,strict=True):
        tag=lookup.get(i,i-60)
        assert obs['index']==i and obs['tags']==[(I.BASE+I.EXTRA)[tag]],obs
        assert obs['cold']==int(prev!=tag),obs
        prev=tag
    return dict(parent=H(raw),candidate=H(image),checks=results,scope='Synthetic cache tags through real menu A and Start. No music for added rows.')
if __name__=='__main__':
    result=test(B.ROM.read_bytes())
    C.OUT.mkdir(exist_ok=True)
    (C.OUT/'menu.json').write_text(json.dumps(result,indent=2)+'\n')
