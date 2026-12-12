"""Cold-selected Parodius source equivalence for twelve lifecycle roles."""
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import json
import compose_parodius_events_1212 as C
import check_parodius_retire_lifecycle_1212 as Original
import check_mario_native_music_1211 as Flat

T,N,H,CPU=Flat.T,Flat.N,C.H,Original.CPU
OUT=C.ROOT/'build/parodius-events-1212/receipt.json'


def run(image,name):
    r=Original.Recorder(image);CPU.recorder=r;m=T.Q.P.start(image,name)
    rows=[]
    def tick(fields=None):
        if fields:N.put(m,**fields)
        before=r.calls['Play'];T.clear(m);T.normal_nmi(m)
        assert r.pending is None and r.calls['Play']-before<=1
        assert N.get(m,'XgAudioCharacter')==0xf0 and m.rawtags[3]==0xab
    for role,track in zip(C.ROLES,C.TRACKS[C.NAMES.index(name)]):
        area,event=Flat.ROLES[role]
        before=len(r.requests);tick(dict(AreaMusicQueue=area,EventMusicQueue=event))
        assert len(r.requests)==before+1 and r.requests[-1]==track,(name,role,r.requests[-2:])
        for _ in range(12):tick()
        rows.append(dict(role=role,source_request=track,full_NMIs=13))
    # Silence holds the same native owner and clears hardware playback.
    tick(dict(AreaMusicQueue=128,EventMusicQueue=0))
    assert not N.get(m,'GuestNativeEnable')
    tick(dict(AreaMusicQueue=1,EventMusicQueue=0))
    before=r.calls['Play'];tick(dict(GamePauseStatus=1));tick()
    assert r.calls['Play']==before
    tick(dict(GamePauseStatus=0))
    return dict(passed=True,hero=name,roles=rows,source=r.result())


def main():
    q=dict(passed=False,captures=0,ROM_files=0,Mesen=False,source_only=True,rows=[])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),inverse=True,
            changed_records=[dict(bank=r['bank'],PC=r['PC'],bytes=len(r['after']))for r in C.records(raw)])
        source=json.loads((C.ROOT/'build/parodius-source-requests-1212/receipt.json').read_bytes())
        assert source['passed']and source['observation']['script_RAM_writes']==0
        requests=source['observation']['requests']
        assert requests[0]['request']==0x46
        assert any(r['request']==0x4a for r in requests)
        assert {r['state80']for r in requests if r['request']==0x92}=={1,2,3}
        assert {r['state80']for r in requests if r['request']==0x96}=={0}
        q['event_provenance']=dict(original_controller_trace_SHA256=H((C.ROOT/'build/parodius-source-requests-1212/receipt.json').read_bytes()),
            title=0x46,selection_intro=0x4a,life_lost=0x92,game_over=0x96,
            Star='Bonus Area reused for SMB Star',win='Source request9A selected for SMB victory',
            hurry='Source boss request7E selected for SMB time warning')
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            for name in C.NAMES:
                q['rows'].append(run(image,name));save();print('Parodius events source',name,'PASS',flush=True)
            CPU.recorder=None
            q['controls']=Flat.foreign_controls(raw,image,('MARIO','MINI MARIO','KIRBY','LEONARDO','PIT','DARKWING DUCK','FF FIGHTER'))
        q['bindings']={Path(x).relative_to(C.ROOT).as_posix():H(Path(x).read_bytes())for x in(__file__,C.__file__,Original.__file__)}
        q['passed']=True
    except BaseException as e:q['failure']=repr(e)[:600];raise
    finally:CPU.recorder=None;save()


if __name__=='__main__':main()
