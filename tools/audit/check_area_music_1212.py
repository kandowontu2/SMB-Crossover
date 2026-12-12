"""Repeat the 505 independent requests on the continuous WWF image, in memory."""
from pathlib import Path
from unittest.mock import patch
import json
import time

import audit_area_music_variety_1211 as First
import check_mario_native_music_1211 as Current
import run_wwf_continuous_1212 as WWF

C,T,H=WWF.C,First.T,WWF.H
OUT=C.ROOT/'build/area-music-1212/receipt.json'
OLD=C.ROOT/'docs/qa/area-music-variety-1211.json'


def main():
    start=time.monotonic()
    raw=C.compose(C.parent())
    assert H(raw)==WWF.PIN and T is Current.T
    old=json.loads(OLD.read_bytes())
    assert old['complete'] and old['frames_per_cue']==First.FRAMES==12
    names=list(T.Q.P.Current.Cadence.Previous.roster(raw))
    assert len(names)==101 and set(names)==old['rows'].keys()
    bindings={Path(k).name:H(Path(k).read_bytes()) for k in
              (__file__,First.__file__,Current.__file__,C.__file__,T.__file__,T.Q.P.__file__,OLD)}
    flagged=[n for n,r in old['rows'].items() if r['shared_pitch'] or r['no_tone_writes']]
    report=json.loads(OUT.read_bytes()) if OUT.exists() else dict(
        passed=False,complete=False,ROM_SHA256=WWF.PIN,bindings=bindings,areas=First.AREAS,frames=First.FRAMES,
        scope='Source CPU. One cold start per roster identity. Independent area request from that state. '
              '12 normal NMIs. Opening pitch and voice comparisons do not establish whole song identity or original provenance.',
        flagged_before=flagged,rows={})
    assert report['bindings']==bindings and report['ROM_SHA256']==WWF.PIN
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    with T.context(),patch.object(T.N,'NesMPU',Current.CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Current.CurrentCPU),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        for name in dict.fromkeys((*C.NAMES,*flagged,*names)):
            if name in report['rows']:continue
            if time.monotonic()-start>480:break
            r=First.check(raw,name)
            report['rows'][name]=r
            if len(report['rows'])%10==0 or r['shared_pitch'] or r['no_tone_writes']:
                print(len(report['rows']),name,r['shared_pitch'],r['no_tone_writes'],flush=True)
            save()
    report['flagged_now']=[n for n,r in report['rows'].items() if r['shared_pitch'] or r['no_tone_writes']]
    report['complete']=report['rows'].keys()==set(names)
    report['passed']=report['complete'] and all(len(r['results'])==5 for r in report['rows'].values())
    report['requests']=len(report['rows'])*5
    save()
    print(report['requests'],report['flagged_now'],flush=True)


if __name__=='__main__':main()
