"""Compare five independent area requests on every playable roster route.

This is a screen for shared starts, not an assertion that two recordings with
different starts are different songs. Compare hardware pitch writes separately
from complete voice writes. Keep only aggregates in one resumable report.
"""
from hashlib import sha256
import json
from pathlib import Path
import time
from unittest.mock import patch

import check_ff_joint_host_addon_1211 as Host
import run_ff_class_music_1211 as Delivery

T, C = Host.T, Delivery.C
OUT = C.ROOT/'build/area-music-variety-1211/receipt.json'
AREAS = C.ROLES[:5]
FRAMES = 12


def group(values):
    table = {}
    for area, value in zip(AREAS, values):
        table.setdefault(value, []).append(area)
    return [areas for areas in table.values() if len(areas)>1]


def check(raw, name):
    base = T.Q.P.start(raw,name)
    results = []
    for i in range(len(AREAS)):
        m = T.N.fork(base)
        T.N.put(m, AreaMusicQueue=1<<i, EventMusicQueue=0)
        voice, pitch = sha256(),sha256()
        count, tones, peak = 0,0,0
        for frame in range(FRAMES):
            T.clear(m)
            peak = max(peak,T.normal_nmi(m))
            for addr,val in m.joint_io_writes:
                if 0x4000<=addr<=0x400f or 0x5000<=addr<=0x5007:
                    packet = bytes((frame,addr>>8,addr&255,val))
                    voice.update(packet)
                    count += 1
                    if addr&3 in (2,3) and addr<0x400c:
                        pitch.update(packet)
                        tones += 1
        results.append(dict(voice=voice.hexdigest(),pitch=pitch.hexdigest(),writes=count,tones=tones,
                            peak_source_cycles=peak,area_queue_after=T.N.get(m,'AreaMusicQueue')))
    return dict(results=results,shared_pitch=group([r['pitch'] for r in results]),
                shared_voices=group([r['voice'] for r in results]),
                no_tone_writes=[name for name,r in zip(AREAS,results) if not r['tones']])


def main():
    started=time.monotonic()
    raw=C.Joint.ROM.read_bytes()
    assert C.H(raw)==Delivery.PIN
    bindings = {str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
                (__file__,Delivery.__file__,Host.__file__,T.__file__,T.Q.P.__file__)}
    report = json.loads(OUT.read_bytes()) if OUT.exists() else dict(
        complete=False,ROM_SHA256=Delivery.PIN,bindings=bindings,areas=AREAS,frames_per_cue=FRAMES,
        scope='Cold source start per identity. Cloned world, explicit area requests, 12 normal NMIs. Equal or silent prefixes merit review. Different prefixes alone do not identify a song.',
        rows={},errors={})
    assert report['bindings']==bindings and report['ROM_SHA256']==Delivery.PIN
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    with T.context(),patch.object(T.N,'NesMPU',Host.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Host.CPU),\
         patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
        names = list(T.Q.P.Current.Cadence.Previous.roster(raw))
        assert len(names)==101, len(names)
        priority = ('HULK HOGAN','SMB2 MARIO','PIT','RYGAR','SMB3 MARIO','CHIP','LINK',
                    'RYU HAYABUSA','DARKWING DUCK','FF FIGHTER','MARIO','LEONARDO','KIRBY')
        for name in dict.fromkeys((*priority,*names)):
            if name not in names or name in report['rows'] or name in report['errors']:
                continue
            if time.monotonic()-started>480:
                break
            try:
                row=check(raw,name)
                report['rows'][name]=row
                print('AREA',name,row['shared_pitch'],row['no_tone_writes'],flush=True)
            except Exception as exc:
                report['errors'][name]=repr(exc)[:640]
                print('AREA_EXCEPTION',name,report['errors'][name],flush=True)
                if len(report['errors'])>=3:
                    save()
                    raise
            save()
        report['complete']=set(report['rows'])==set(names)
        report['remaining']=[n for n in names if n not in report['rows']]
        report['source_stable']=all(C.H(Path(p).read_bytes())==h for p,h in bindings.items())
        assert report['source_stable']
        save()
        print('AREA_TESTED',len(report['rows']),'REMAIN',len(report['remaining']),flush=True)


if __name__=='__main__':
    main()
