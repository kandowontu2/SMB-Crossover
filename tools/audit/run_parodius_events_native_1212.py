"""Root queue: all42 Parodius Music Test choices and cold gameplay controls."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_parodius_events_1212 as C
import run_parodius_playlist_1212 as Short
import run_parodius_rooms_1212 as Rooms
import run_tmnt_baseline_1212 as Open

B,H=Short.B,C.H
OUT=C.ROOT/'build/parodius-events-native-1212/receipt.json'
PIN='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
CONTROLS=(*C.NAMES,'PIT','LEONARDO','FF FIGHTER','KIRBY','DARKWING DUCK','MARIO')
EVENT_ROLES=(7,8,9,10,8,9,11)


def controller(image):
    text=Short.controller(image)
    for before,after in(('for i=1,11 do press(\'up\')end','for i=1,30 do press(\'down\')end'),
        ('for cue=0,4 do','for cue=0,13 do'),('if cue<4 then','if cue<13 then'),
        ('#pa.calls<=5600','#pa.calls<=18000')):
        text=Short.one(text,before,after)
    Rooms.PREV.LuaRuntime().compile(text);return text


def menu(image,installed=False):
    raw=B.ROM.read_bytes();assert H(raw)==(PIN if installed else C.PARENT)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}and not guard['matching_patch_files']
    q=dict(passed=False,ROM_SHA256=PIN,rows=[],captures=0)
    try:
        target.write_bytes(image);script.write_bytes(controller(image).encode())
        result=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',PIN,300,long_no_capture=True)
        obs=result.pop('receipt');q['result']=result
        assert result['passed']and not result['images']and not result['outputs_written'],obs.get('reason')
        rows,calls=obs['results'],obs['pa']['calls'];assert len(rows)==42 and len(calls)==rows[-1]['last']
        pitches={}
        for i,row in enumerate(rows):
            ship,index=divmod(i,14);assert(row['hero'],row['index'])==(30+ship,index)
            assert row['ticks']==row['nmis']and row['static_frames']==30
            group=calls[row['first']-1:row['last']]
            replay=Rooms.replay(group)
            track=C.TRACKS[ship][index if index<7 else EVENT_ROLES[index-7]]
            expected=[track]if index<7 else[C.TRACKS[ship][0],track]
            assert replay['requests']==expected,(ship,index,replay['requests'],expected)
            tones=[(j,a,v)for j,r in enumerate(group[:260])for a,v in r['events']if 0x4000<=a<=0x400b and a%4>=2]
            assert tones
            q['rows'].append(dict(name=C.NAMES[ship],index=index,requests=replay['requests'],source=replay,
                ticks=row['ticks'],static_frames=row['static_frames'],pixel_hash=row['pixel_hash'],
                max_NMI_cycles=row['max_NMI_cycles'],pitch_SHA256=H(json.dumps(tones,separators=(',',':')).encode())))
            print('Parodius native',C.NAMES[ship],index,replay['requests'],flush=True)
        q.update(passed=True,driver_calls=len(calls),sample_reads=obs['pa']['sample_reads'],
            max_NMI_cycles=max(r['max_NMI_cycles']for r in rows))
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and script.read_bytes()==idle and B.check(B.ROM)==guard
    return q


def run(image,installed=False):
    assert H(image)==PIN
    q=dict(passed=False,ROM_SHA256=PIN,captures=0,installed_launch=installed)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        q['menu']=menu(image,installed);save()
        raw=B.ROM.read_bytes()
        with patch.object(Open,'PARENT',H(raw)):
            q['openings']=Open.run(image,'downloads'if installed else'candidate',OUT,CONTROLS)
        q['bindings']={Path(x).relative_to(C.ROOT).as_posix():H(Path(x).read_bytes())for x in(__file__,C.__file__,Short.__file__,Rooms.__file__)}
        q['passed']=True
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:save()
    return q


if __name__=='__main__':run(C.compose(C.parent()))
