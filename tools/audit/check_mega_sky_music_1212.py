"""Exercise area changes, music ownership and all 24 single-bit SFX requests."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_mega_sky_music_1212 as C
import check_legacy_area_music_1211 as Prior

T,Host,tick=Prior.T,Prior.Host,Prior.tick
OUT=C.ROOT/'build/mega-sky-music-1212/receipt.json'


@contextmanager
def world():
    with T.context(),patch.object(T.N,'NesMPU',Host.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Host.CPU),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        yield


def selection(m):
    return tuple(T.N.get(m,n) for n in ('MmAudioCurrentSong','MmAudioAreaSong','MmAudioEngine'))


def observe(m,ticks):
    pitch=sha256()
    tones=[0,0,0,0]
    peak=0
    for i in range(ticks):
        peak=max(peak,tick(m))
        for addr,v in m.joint_io_writes:
            if 0x4000<=addr<=0x400f and addr&3>=2:
                tones[(addr-0x4000)//4]+=1
                if addr<0x400c:pitch.update(bytes((i>>8,i&255,addr&255,v)))
    assert sum(tones[:3])
    return dict(pitch=pitch.hexdigest(),ticks=ticks,tone_writes=tones,source_NMI_peak=peak,selection=selection(m))


def check(image):
    base=T.Q.P.start(image,'MEGA MAN')
    areas=[]
    for index,song in enumerate(C.SELECT):
        m=T.N.fork(base)
        T.N.put(m,AreaMusicQueue=1<<index,EventMusicQueue=0)
        r=observe(m,96)
        assert r['selection']==(song,song,3 if index==0 else 2),r
        areas.append(r)
        print('MEGA_AREA',index,r,flush=True)
    assert len({r['pitch'] for r in areas})==5
    assert areas[4]['tone_writes'][2] and areas[4]['tone_writes'][3]
    for queue in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in range(8):
            f=T.N.fork(m)
            tick(f,**{queue:1<<bit})
            for _ in range(3):tick(f)
            assert selection(f)==(8,8,2) and not T.N.get(f,queue)
    tick(m,GamePauseStatus=1)
    assert T.N.get(m,'MmAudioPaused')
    for _ in range(3):tick(m)
    tick(m,GamePauseStatus=0)
    resumed=observe(m,96)
    assert resumed['selection']==(8,8,2) and resumed['tone_writes'][2]
    tick(m,AreaMusicQueue=64)
    assert selection(m)==(5,5,2)
    tick(m,AreaMusicQueue=16)
    assert selection(m)==(8,8,2)
    tick(m,EventMusicQueue=64)
    assert T.N.get(m,'MmAudioHurryTimer')>0
    for _ in range(170):tick(m)
    assert not T.N.get(m,'MmAudioHurryTimer') and selection(m)==(8,8,2)
    tick(m,AreaMusicQueue=128)
    assert selection(m)[:2]==(0,0)
    tick(m,AreaMusicQueue=1)
    assert selection(m)==(1,1,3)
    return dict(areas=areas,resume=resumed,sky_SFX_queue_bits_consumed=24,
                star_to_sky=True,hurry_return=True,silence_ground_restart=True)


def main():
    raw=C.Joint.ROM.read_bytes()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    paths=[Path(p) for p in (__file__,C.__file__,Prior.__file__,Host.__file__,T.__file__,
                             C.ROOT/'src/megaman_audio.s',C.ROOT/'tools/reference/import_megaman_audio.py')]
    sources=C.ROOT/'.upstream/mm2/audio'
    ptr=sources/'track_pointers.asm'
    score=sources/'music/get_weapon.asm'
    assert ptr.read_text().splitlines()[24].strip()=='.WORD music_get_weapon'
    assert score.read_text().count('loop 0, @loop_1')==2
    paths.extend((ptr,score))
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),
           changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b],
           bindings={str(p.resolve()):C.H(p.read_bytes()) for p in paths})
    assert q['changed']==[C.CHANGE]
    print('MEGA_SKY',q['candidate_SHA256'],q['changed'],flush=True)
    try:
        with world():
            q['result']=check(image)
        assert all(C.H(Path(k).read_bytes())==h for k,h in q['bindings'].items())
        q['passed']=True
    except BaseException as exc:
        q['failure']=repr(exc)[:500]
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('MEGA_SKY_SOURCE',q['passed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
