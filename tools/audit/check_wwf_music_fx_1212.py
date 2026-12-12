"""Compare the original sound driver during WWF area changes and actor cue traffic."""
from pathlib import Path
import json
import check_wwf_tracks_1212 as Tracks

C,H=Tracks.C,Tracks.H
OUT=C.ROOT/'build/wwf-music-fx-1212/receipt.json'
CHANNELS=((9,0x10),(15,0x18),(18,0x1c))


def main():
    image=C.compose(C.parent())
    assert H(image)==Tracks.PIN
    baseline=C.Packet.source_program()
    sy=dict(baseline['symbols'])
    sy.update(C.program()['symbols'])
    w=Tracks.Audit.T.W
    bundle=w.Symbols.bundle()
    for n in ('GuestNativeApu','GuestNativeDirty','GuestNativeEnable'):
        sy[n]=w.address(bundle,n)
    packet=C.Packet.Packet.packet(image)
    prg=Tracks.Audit.Source.raw()
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=H(image),source_only=True,rows=[],
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,Tracks.__file__,C.__file__)},
           scope='Inject the actor queue values at the two channel fields written by WfQueueAudioCue. '
                 'All 13 indices on each of three channels, five area changes per wrestler. '
                 'Compare state and intents at every driver call. This does not establish which actions trigger a sound.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        for actor,name in enumerate(C.NAMES):
            m=Tracks.Bus(*packet[:3],sy)
            m.c2[0x2b]=actor
            r=Tracks.Oracle(m,prg,sy)
            count=0
            changed=0
            for area,theme in enumerate(C.TRACKS[actor]):
                assert r.frame(1<<area)==1 and r.requests[-1]==theme
                for effect in range(13):
                    for channel,offset in CHANNELS:
                        value=2*effect
                        if m.c2[0x500+offset]!=value:
                            for at in (0x500+offset,0x563+offset):
                                m.c2[at]=r.original.m[at]=value
                            changed+=1
                        for _ in range(3):
                            assert r.frame()==0 and m.a1[sy['WfAudioScratch']&8191]==theme
                        count+=1
            assert r.requests==list(C.TRACKS[actor]) and count==195
            q['rows'].append(dict(name=name,attempts=count,queue_updates=changed,**r.result()))
            print(name,changed,r.calls['Play'],r.intents,flush=True)
            save()
        q.update(passed=True,attempts=sum(v['attempts']for v in q['rows']),
                 ordered_intents=sum(v['intents']for v in q['rows']))
    except BaseException as e:
        q['failure']=repr(e)[:450]
        raise
    finally:save()


if __name__=='__main__':main()
