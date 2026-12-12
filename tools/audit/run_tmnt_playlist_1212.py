"""Test the full 14-cue menu, including both game-over and stage-clear requests."""
from pathlib import Path
from unittest.mock import patch
import json

import run_tmnt_rooms_1212 as Music
import run_parodius_playlist_1212 as Ships

B,H,C,one=Music.B,Music.H,Music.C,Music.one
OUT=C.ROOT/'build/tmnt-playlist-1212/receipt.json'
SLOTS=(*range(11),8,9,11)


def controller(raw,hero):
    with patch.object(Ships.Rooms,'observer',Music.observer):
        text=Ships.controller(raw)
    text=one(text,"for i=1,11 do press('up')end\n for hero=30,32 do",
        "for i=1,%d do press('up')end\n for hero=%d,%d do"%(42-hero,hero,hero))
    text=one(text,'for cue=0,4 do','for cue=0,13 do')
    text=one(text,'if cue<4','if cue<13')
    text=one(text,'paRead(0x6f37)~=0xf0','paRead(0x6f37)~=0xf8')
    text=text.replace('15 Parodius area','14 TMNT music').replace('Three ships with five area themes each','One TMNT menu row')
    Music.PREV.LuaRuntime().compile(text)
    return text


def run(image,out=OUT,installed=False,heroes=(33,34,35,36)):
    assert H(image)==Music.Opening.PIN
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    assert H(raw)==(H(image)if installed else C.PARENT)
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert previous.startswith(b'-- Shared Mesen queue idle.') and not guard['matching_patch_files']
    q=dict(passed=False,mode='downloads' if installed else 'candidate',ROM_SHA256=H(image),captures=0,rows=[],runs=[],
        bindings={Path(x).name:H(Path(x).read_bytes())for x in (__file__,C.__file__,Music.__file__,Ships.__file__,Ships.Menu.BASE,B.Native.__file__)})
    def save():
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        pitch={}
        if not installed:target.write_bytes(image)
        for hero in heroes:
            name=Music.NAMES[hero-33]
            script.write_bytes(controller(image,hero).encode())
            result=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',H(image),300,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed']and not result['images']and not result['outputs_written'],(name,obs.get('reason'),len(obs.get('results',[])))
            rows,calls=obs['results'],obs['pa']['calls']
            assert len(rows)==14 and len(calls)==rows[-1]['last']
            q['runs'].append(dict(name=name,result=result,sample_reads=obs['pa']['sample_reads']))
            for i,row in enumerate(rows):
                assert (row['hero'],row['index'])==(hero,i)
                assert row['ticks']==row['nmis']and row['static_frames']==30 and row['max_NMI_cycles']<29780
                assert not row['visible_scroll_writes']and row['APU_writes'] and not row['IRQ_calls']
                assert row['first']==(1 if not i else rows[i-1]['last']+1)
                group=calls[row['first']-1:row['last']]
                req=Music.TRACKS[hero-33][SLOTS[i]]
                source=Music.replay(group)
                assert source['requests']==([req]if i<7 else[1,req]),(name,i,source)
                begin=max(j for j,r in enumerate(group)if r['mode']==8)
                tones=[(j,a,v)for j,r in enumerate(group[begin:begin+260])for a,v in r['events']if 0x4000<=a<=0x400b and a%4>=2]
                assert tones,(name,i)
                digest=H(json.dumps(tones,separators=(',',':')).encode())
                assert pitch.setdefault(req,digest)==digest,(name,i,req,digest)
                row.update(name=name,area=Music.ROLES[SLOTS[i]],track=req+1,title=C.Packed.M.Roles.LABELS[req+1],
                    pitch_SHA256=digest,source=source)
                q['rows'].append(row)
            print('TMNT Audio Test',name,len(rows),len(calls),flush=True)
            save()
        assert len(set(pitch.values()))==len(pitch)==12
        q.update(passed=True,distinct_themes=len(pitch),driver_calls=sum(x['source']['source_calls']for x in q['rows']),
                 peak_NMI_cycles=max(r['max_NMI_cycles']for r in q['rows']))
    except BaseException as exc:
        q['failure']=repr(exc)[:600]
        raise
    finally:
        script.write_bytes(previous)
        if not installed:target.write_bytes(raw)
        assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        save()
    return q


if __name__=='__main__':run(C.compose(C.parent()))
