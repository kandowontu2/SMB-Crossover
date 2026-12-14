"""Profile current native opening and shared far calls without capture files."""
import sys,json
from pathlib import Path
from hashlib import sha256
import trace_gb_audio_1214 as T
import run_global_opening_lag_1129 as G

OUT=Path('build/global-lag-1214')

def run(names,light=False):
    raw=T.B.ROM.read_bytes()
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    roster=T.Q.R.PREV.roster(raw)
    receipt=dict(image=sha256(raw).hexdigest(),scope='Native opening, music enabled; character-dependent idle/walking sample lengths. Nested far-call costs are inclusive.',rows={})
    try:
        with T.patch.object(G.Cadence,'controller',lambda image,row:T.Q.controller(image,row,0x25)):
            for name in names:
                if light:
                    with T.patch.object(T.Q,'WATCH','qm={}\n'):
                        text=T.Q.controller(raw,roster[name],0x25)
                else:
                    text=G.dispatch_controller(raw,roster[name],costs=True)
                    assert 'shared_dispatch=dispatchReport()' in text
                result=T.native(script,target,raw,text)
                result.pop('audio',None)
                receipt['rows'][name]=result
                print(name,result['inclusive_Main_costs'],flush=True)
                # Preserve each completed observation if a later identity
                # exceeds its bound. Keep one aggregate file for the task.
                OUT.mkdir(exist_ok=True)
                path=OUT/'dispatch.json'
                current=json.loads(path.read_bytes()) if path.exists() else dict(image=receipt['image'],rows={})
                if current['image']!=receipt['image']:
                    prior=current.setdefault('previous_builds',{})
                    prior[current['image']]=current.pop('rows')
                    current['image']=receipt['image']
                    current['rows']={}
                current['rows'][name]=result
                path.write_text(json.dumps(current))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    OUT.mkdir(exist_ok=True)
    path=OUT/'dispatch.json'
    if path.exists():
        old=json.loads(path.read_bytes())
        assert old['image']==receipt['image'],'Do not mix baseline ROMs'
        old['rows'].update(receipt['rows'])
        receipt=old
    path.write_text(json.dumps(receipt))

if __name__=='__main__':
    run([s for s in sys.argv[1:] if s!='--light'] or ['MARIO','MINI MARIO','PRINCE PERSIA'],light='--light' in sys.argv)
