"""Check the mixer edits against the 68-row release trace."""
from music_eight_1214 import ROOT,OUT,ROM,S,T,json
import run_cv3_regression_1214 as R

def run():
    image=ROM.read_bytes()
    raw=S.ROM.read_bytes()
    reference=json.loads((ROOT/'docs/qa/music-eight-regression-1214.json').read_bytes())
    names=[r['character'] for r in reference['rows']]
    assert len(names)==68
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        target.write_bytes(image)
        rows=T.native(script,target,image,R.controller(image,names,True))['results']
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
    fields=('character','events','hash','ticks','pixel_hash','first','last')
    delta={a['character']:[k for k in fields if a[k]!=b[k]]
           for a,b in zip(reference['rows'],rows,strict=True)}
    delta={k:v for k,v in delta.items() if v}
    print('rows',len(rows),'differences',delta,flush=True)
    report=dict(reference=reference['candidate'],image=S.H(image),rows=len(rows),
                fields=fields,differences=delta)
    (OUT/'regression.json').write_text(json.dumps(report,indent=2)+'\n')
    assert not delta

if __name__=='__main__':run()
