"""Actual area selection from a fresh start, preserved cues and active playback."""
from pathlib import Path
from hashlib import sha256
import json
from unittest.mock import patch
import compose_legacy_area_music_1211 as C
import audit_area_music_variety_1211 as Audit

Host,T=Audit.Host,Audit.T
OUT=C.ROOT/'build/legacy-area-music-source-1211/receipt.json'


def tick(m,**fields):
    if fields:T.N.put(m,**fields)
    T.clear(m)
    return T.normal_nmi(m)


def observe(m,n):
    pitches=sha256()
    peak=0
    tones=0
    for i in range(n):
        peak=max(peak,tick(m))
        for addr,value in m.joint_io_writes:
            if 0x4000<=addr<0x400c and addr&3>=2:
                tones+=1
                pitches.update(bytes((i,addr&255,value)))
    return dict(sha=pitches.hexdigest(),tones=tones,peak=peak)


def row(image,name):
    m=T.Q.P.start(image,name)
    old,table=C.TABLES[int(name in C.CV)][1:]
    result=[]
    for index in range(5):
        f=T.N.fork(m)
        T.N.put(f,AreaMusicQueue=1<<index,EventMusicQueue=0)
        r=observe(f,64)
        r['request']=T.N.get(f,'RgAudioSong')
        assert r['request']==table[index] and r['tones']>0,(name,index,r)
        if index==4 or old[index]!=table[index]:
            for key in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
                tick(f,**{key:1})
                tick(f)
            tick(f,GamePauseStatus=1)
            for _ in range(3):tick(f)
            tick(f,GamePauseStatus=0)
            assert T.N.get(f,'RgAudioSong')==table[index]
            r['resumed']=observe(f,64)
            assert r['resumed']['tones']>0
            tick(f,AreaMusicQueue=128)
            assert T.N.get(f,'RgAudioSilenced')!=0
            tick(f,AreaMusicQueue=1)
            assert T.N.get(f,'RgAudioSilenced')==0 and T.N.get(f,'RgAudioSong')==1*(name in C.LINKS)+42*(name in C.CV)
        result.append(r)
    assert len({r['sha'] for r in result})==5
    return result


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    q=dict(passed=False,candidate_SHA256=C.H(image),parent_SHA256=C.PARENT,rows={},
           bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in (__file__,C.__file__,Host.__file__,T.__file__)},
           changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b])
    print('LEGACY_MUSIC',q['candidate_SHA256'],q['changed'],flush=True)
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    with T.context(),patch.object(T.N,'NesMPU',Host.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Host.CPU),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        for name in C.HEROES:
            q['rows'][name]=row(image,name)
            print(name,[r['tones'] for r in q['rows'][name]],flush=True)
            save()
    assert all(C.H(Path(p).read_bytes())==h for p,h in q['bindings'].items())
    q['passed']=True
    save()
    print(C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
