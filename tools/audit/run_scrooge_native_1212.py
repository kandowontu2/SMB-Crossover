"""Verify seven Scrooge requests and navigation using real buttons in Mesen."""
from pathlib import Path
import json
from unittest.mock import patch
import run_pit_native_1212 as Previous
import run_pit_browser_1212 as Browser
import run_scrooge_rooms_1212 as Music
import run_scrooge_openings_1212 as Opening
import compose_scrooge_area_1212 as C

H,B,one,Ships=C.H,Music.B,C.one,Previous.Ships
OUT=C.ROOT/'build/scrooge-playlist-1212/receipt.json'


def controller(raw):
    with patch.object(Ships.Rooms,'observer',Music.observer):
        text=Ships.controller(raw)
    text=one(text,"for i=1,11 do press('up')end\n for hero=30,32 do","for i=1,15 do press('down')end\n for hero=15,15 do")
    text=one(text,'for cue=0,4 do','for cue=0,6 do')
    text=one(text,'if cue<4','if cue<6')
    text=one(text,'paRead(0x6f37)~=0xf0','paRead(0x6f37)~=0xf7')
    text=text.replace('15 Parodius area','seven Scrooge').replace('Three ships with five area themes each','One Scrooge playlist')
    Music.Rooms.PREV.LuaRuntime().compile(text)
    return text


def playlist(image,installed=False):
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    assert H(raw)==(H(image)if installed else C.PARENT)
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert previous.startswith(b'-- Shared Mesen queue idle.')and not guard['matching_patch_files']
    try:
        if not installed:target.write_bytes(image)
        script.write_bytes(controller(image).encode())
        result=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',H(image),300,long_no_capture=True)
        obs=result.pop('receipt')
        assert result['passed'] and not result['images'] and not result['outputs_written'],(obs.get('reason'),len(obs.get('results',[])))
        rows,calls=obs['results'],obs['pa']['calls']
        assert len(rows)==7 and len(calls)==rows[-1]['last']
        pitch={}
        for i,row in enumerate(rows):
            assert (row['hero'],row['index'])==(15,i)
            assert row['ticks']==row['nmis']and row['static_frames']==30 and row['max_NMI_cycles']<29780
            assert not row['visible_scroll_writes']and row['APU_writes']and not row['IRQ_calls']
            assert row['first']==(1 if not i else rows[i-1]['last']+1)
            group=calls[row['first']-1:row['last']]
            req=C.TRACKS[i]
            source=Music.replay(group)
            assert source['requests']==[req],(i,source)
            tones=[(j,a,v)for j,r in enumerate(group[:260])for a,v in r['events']if 0x4000<=a<=0x400b and a%4>=2]
            assert tones
            digest=H(json.dumps(tones,separators=(',',':')).encode())
            assert pitch.setdefault(req,digest)==digest
            row.update(name=C.NAME,area=C.ROLES[i],title=C.SONGS[req],pitch_SHA256=digest,source=source)
            print(row['area'],row['title'],row['ticks'],row['max_NMI_cycles'],flush=True)
        assert len(set(pitch.values()))==len(pitch)==5
        return dict(passed=True,mode='downloads'if installed else 'candidate',ROM_SHA256=H(image),rows=rows,
                    driver_calls=len(calls),distinct_pitch_signatures=len(pitch),result=result)
    finally:
        script.write_bytes(previous)
        if not installed:target.write_bytes(raw)
        assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard


def browser(image,out):
    base=Browser.controller
    def observed(raw):
        return one(base(raw),'paRead(0x6f37)~=0xf6 and not paBank',
                            'paRead(0x6f37)~=0xf6 and paRead(0x6f37)~=0xf7 and not paBank')
    with patch.multiple(Browser,C=C,OUT=out,controller=observed),patch.object(Previous,'PIN',H(image)):
        Browser.main()
    return json.loads(out.read_bytes())


def main():
    image=C.compose(C.parent())
    q=dict(passed=False,ROM_SHA256=H(image),parent_SHA256=C.PARENT,captures=0,
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,Music.__file__,Browser.__file__,B.Native.__file__)})
    try:
        q['menu']=playlist(image)
        q['browser']=browser(image,OUT)
        q['passed']=q['menu']['passed'] and q['browser']['passed']
    except BaseException as e:
        q['failure']=repr(e)[:600]
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
