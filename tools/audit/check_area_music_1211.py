"""Five actual source-host area requests, automatic water entry and Star return."""
from pathlib import Path
from unittest.mock import patch
import json

import compose_area_music_1211 as C
import check_darkwing_joint_host_v3_1211 as Dw
import audit_area_music_variety_1211 as Audit

T = Dw.T
OUT = C.ROOT/'build/area-music-source-1211/receipt.json'


def smb2(image,name):
    base=T.Q.P.start(image,name)
    def tick(m,**kwargs):
        if kwargs:T.N.put(m,**kwargs)
        T.clear(m)
        return T.normal_nmi(m)
    def state(m):
        return [T.N.get(m,'RgAudioRam',i) for i in (72,0x1d,75,76)]
    selected=[]
    for i,want in enumerate((1,2,4,8,32)):
        m=T.N.fork(base)
        tick(m,AreaMusicQueue=1<<i,EventMusicQueue=0)
        actual=state(m)
        assert actual==[want,want,0,1],(name,i,actual)
        selected.append(actual[1])
    m=T.N.fork(base)
    m[T.W.address(m.bundle,'RgAudioRam')+76]=0
    tick(m,AreaType=0,AreaMusicQueue=0,EventMusicQueue=0)
    assert state(m)==[2,2,0,1],(name,'automatic water',state(m))
    tick(m,StarInvincibleTimer=45)
    assert state(m)==[2,16,1,1],(name,'water star',state(m))
    tick(m,StarInvincibleTimer=0)
    assert state(m)==[2,2,0,1],(name,'after star',state(m))
    peak=0
    for _ in range(48):
        peak=max(peak,tick(m))
        assert state(m)==[2,2,0,1]
    return dict(physical_theme_masks=selected,automatic_water=True,star_then_water=True,peak48=peak)


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    print('AREA_MUSIC',C.H(image),flush=True)
    bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
              (__file__,C.__file__,Dw.__file__,Dw.Frozen.__file__,Audit.__file__,T.__file__)}
    baseline=json.loads((C.ROOT/'build/area-music-variety-1211/receipt.json').read_bytes())
    assert baseline['complete'] and baseline['ROM_SHA256']==C.PARENT
    report=dict(passed=False,bindings=bindings,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),
                changed_offsets=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b],rows={})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    save()
    with T.context(),patch.object(T.N,'NesMPU',Dw.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Dw.CPU),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(Dw.Frozen,'C',C.DW):
        for name in (*C.S2,C.DARKWING):
            Dw.CPU.recorder=None
            row=Audit.check(image,name)
            prior=baseline['rows'][name]
            assert prior['shared_pitch']==[['water','underground']] and not row['shared_pitch'],(name,row)
            changed=[i for i,(a,b) in enumerate(zip(prior['results'],row['results'])) if a!=b]
            assert changed==([2] if name==C.DARKWING else [1]),(name,changed)
            if name in C.S2:
                detail=smb2(image,name)
            else:
                r=Dw.Recorder()
                Dw.CPU.recorder=r
                m=T.Q.P.start(image,name)
                for i,want in enumerate((4,6,9,7,11)):
                    T.N.put(m,AreaMusicQueue=1<<i,EventMusicQueue=0)
                    for _ in range(180 if i==2 else 12):
                        T.clear(m)
                        T.normal_nmi(m)
                    assert r.inits[-1]==want,r.inits
                detail=r.result()
                Dw.CPU.recorder=None
            report['rows'][name]=dict(audit=row,change=changed,source=detail)
            save()
            print('AREA_PASS',name,detail,flush=True)
    assert all(C.H(Path(k).read_bytes())==v for k,v in bindings.items())
    report['passed']=True
    save()
    print('AREA_SOURCE',C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
