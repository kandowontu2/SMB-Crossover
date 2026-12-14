import json,sys
import compose_goku_music_1213 as C
import run_quick_host_1213 as Q
from unittest.mock import patch
B,H=Q.B,C.H
WATCH="""
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==47 then
  qm.ticks=qm.ticks+1
  if r(0x101)+r(0x102)>0 then
   qm.requests[#qm.requests+1]={r(0x101),r(0x102)}
  end
 end
end),emu.callbackType.exec,0xdda6)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==126 then qm.cue=r(0x6fd0) end
end),emu.callbackType.exec,0x916c)
"""
def run(image,installed=False):
    raw=B.ROM.read_bytes()
    shared,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and shared.read_bytes()==raw
    assert not B.check(B.ROM)['matching_patch_files']
    roster=Q.R.PREV.roster(image)
    rows=[]
    target=B.ROM if installed else shared
    try:
        names=['GOKU','ARTHUR','QUICK MAN']+[n for n in roster if n.startswith('FF ')]
        print(names,flush=True)
        for name in names:
            for role in range(5 if name=='GOKU' and not installed else 1):
                scene,room=Q.R.scene(image,role)
                if installed:assert scene==raw
                else:shared.write_bytes(scene)
                with patch.object(Q,'WATCH',WATCH):
                    script.write_text(Q.controller(scene,roster[name],room),encoding='utf8')
                res=B.Native.run(script,target,B.SHARED/'capture',H(scene),120,long_no_capture=True)
                obs=res['receipt']
                q=obs.get('qm',{})
                print(name,role,q.get('ticks'),q.get('cue'),str(q.get('requests'))[:90],flush=True)
                assert res['passed'] and not res['images'] and not res['outputs_written'],obs.get('reason')
                if name=='GOKU':assert q['ticks']>=64 and q['cue']==role
                else:assert not q['ticks']
                trace=[f['events'] for f in obs['audio']['frames'][:64]]
                rows.append(dict(name=name,role=role,trace=H(json.dumps(trace).encode()),events=sum(map(len,trace)),qm=q))
        assert len({x['trace'] for x in rows if x['name']=='GOKU'})==(1 if installed else 5)
        return dict(candidate=H(image),rooms=rows,installed=installed)
    finally:
        script.write_bytes(idle)
        if not installed:shared.write_bytes(raw)
        assert shared.read_bytes()==B.ROM.read_bytes()==raw
if __name__=='__main__':
    image=C.compose(B.ROM.read_bytes())
    result=run(image)
    (C.OUT/'rooms.json').write_text(json.dumps(result)+'\n')
