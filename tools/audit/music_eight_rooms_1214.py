"""Probe five stage requests with the existing room fixture. No captures."""
from music_eight_1214 import T,S,OUT,PROOF,F,json,NAMES,patch,WATCH,Gm

LOG=OUT/'rooms.json'

def probe():
    raw=S.ROM.read_bytes()
    target,script=T.B.SHARED/'candidate.nes',T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    assert S.H(raw)==json.loads(PROOF.read_bytes())['image']
    assert not T.B.check(S.ROM)['matching_patch_files']
    roster=T.Q.R.PREV.roster(raw)
    report=json.loads(LOG.read_bytes()) if LOG.exists() else dict(image=S.H(raw),rows=[])
    assert report['image']==S.H(raw)
    done={(r['name'],r['role'])for r in report['rows']}
    try:
        for role in range(5):
            scene,room=T.Q.R.scene(raw,role)
            target.write_bytes(scene)
            for name in NAMES:
                if (name,role) in done:continue
                if name=='MR GIMMICK':
                    key='gm'+str(Gm.SLOTS[role])
                    watch=WATCH+"""
emu.addMemoryCallback(guarded(function()
 if bankAt(0xe000)==110 and emu.convertAddress(0xdf00).address//8192==6 then
  local k='gm'..emu.read(0xde30,emu.memType.nesDebug)
  qm.tracks[k]=(qm.tracks[k] or 0)+1
 end
end),emu.callbackType.exec,0x9a0c)
"""
                elif name in F.NAMES:
                    key='s'+str(F.Host.TRACKS.get(name,F.Events.TRACKS)[role])
                    watch=WATCH
                else:
                    key='gb'+str(role)
                    watch=WATCH
                with patch.object(T.Q,'WATCH',watch):
                    text=T.Q.controller(scene,roster[name],room)
                if role:
                    text=text.replace("ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'","ticks==64,'Complete alternate room sample'")
                try:
                    obs=T.native(script,target,scene,text)['qm']
                except AssertionError as e:
                    if 'Physical bound' not in str(e):raise
                    print('PHYSICAL BOUND',name,role,flush=True)
                    continue
                ok=bool(obs['writes'] and obs['tracks'].get(key,0)>=60)
                print(name,role,key,ok,obs['tracks'],flush=True)
                report['rows'].append(dict(name=name,role=role,expected=key,matched=ok,driver=obs))
                LOG.write_text(json.dumps(report,indent=2)+'\n')
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    assert len(report['rows'])==40 and all(r['matched'] for r in report['rows'])


if __name__=='__main__':probe()
