"""One Mesen queue for the two Pit playlists and unchanged class tracks."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import json
import compose_pit_fast_1212 as C
import run_pit_rooms_1212 as Pit
import run_pit_openings_1212 as Opening
import run_parodius_playlist_1212 as Ships
import run_ff_playlists_native_1211 as FF

H,B,one,Menu=C.H,Pit.B,C.one,Ships.Menu
PIN='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
OUT=C.ROOT/'build/pit-native-1212/receipt.json'
CANDIDATE=C.ROOT/'build/pit-fast-openings-1212/receipt.json'
FROZEN=C.ROOT/'docs/qa/pa-area-delivery-1212.json'
INDEX=(13,41)


def controller(raw):
    with patch.object(Ships.Rooms,'observer',Pit.observer):
        text=Ships.controller(raw)
    text=one(text,"for i=1,11 do press('up')end\n for hero=30,32 do", """for i=1,13 do press('down')end
 for _,hero in ipairs({13,41})do
 if hero==41 then for i=1,15 do press('up')end end""")
    text=one(text,"heroes[hero+1]..' '..tostring(cue)","(hero==13 and 'PIT' or 'GB PIT')..' '..tostring(cue)")
    text=one(text,'paRead(0x6f37)~=0xf0','paRead(0x6f37)~=0xf6')
    text=text.replace('15 Parodius area','10 Pit area').replace('Three ships with five','Two Pit variants with five')
    Pit.Rooms.PREV.LuaRuntime().compile(text)
    return text


def playlist(image,installed):
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    assert H(image)==PIN and H(raw)==(PIN if installed else C.PARENT)
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert previous.startswith(b'-- Shared Mesen queue idle.')and not guard['matching_patch_files']
    try:
        if not installed:target.write_bytes(image)
        script.write_bytes(controller(image).encode())
        result=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',PIN,300,long_no_capture=True)
        obs=result.pop('receipt')
        assert result['passed'] and not result['images'] and not result['outputs_written'],(obs.get('reason'),len(obs.get('results',[])))
        rows,calls=obs['results'],obs['pa']['calls']
        assert len(rows)==10 and len(calls)==rows[-1]['last']
        pitch={}
        for i,row in enumerate(rows):
            variant,area=divmod(i,5)
            assert (row['hero'],row['index'])==(INDEX[variant],area)
            assert row['ticks']==row['nmis']and row['static_frames']==30 and row['max_NMI_cycles']<29780
            assert row['first']==(1 if not i else rows[i-1]['last']+1)
            group=calls[row['first']-1:row['last']]
            req=C.TRACKS[variant][area]
            source=Pit.replay(group)
            assert source['requests']==[req],(variant,area,source)
            tones=[(j,a,v)for j,r in enumerate(group[:260])for a,v in r['events']if 0x4000<=a<=0x400b and a%4>=2]
            assert tones
            digest=H(json.dumps(tones,separators=(',',':')).encode())
            assert pitch.setdefault(req,digest)==digest
            row.update(name=C.NAMES[variant],area=C.ROLES[area],pitch_SHA256=digest,source=source)
            print(row['name'],row['area'],row['ticks'],row['max_NMI_cycles'],req,flush=True)
        assert len(set(pitch.values()))==len(pitch)==7
        return dict(passed=True,mode='downloads'if installed else 'candidate',ROM_SHA256=PIN,rows=rows,
                    driver_calls=len(calls),distinct_pitch_signatures=len(pitch),result=result)
    finally:
        script.write_bytes(previous)
        if not installed:target.write_bytes(raw)
        assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard


def verify_openings(before,after,delivery=False):
    assert before['passed'] and after['passed']and before['cases'].keys()==after['cases'].keys()
    delta={}
    for name,row in before['cases'].items():
        now=after['cases'][name]
        assert now['measured_Main']==row['measured_Main']
        assert (now['APU_SHA256']==row['APU_SHA256'])==(delivery or name not in C.NAMES),name
        delta[name]=now['lag']-row['lag']
        if delivery:assert delta[name]==0
    return delta


def old_playlists(image,out):
    # GB PIT is appended. Moving up from Mario now takes one extra step.
    base=Ships.controller
    def nav(data):
        return one(base(data),"for i=1,11 do press('up')end","for i=1,12 do press('up')end")
    with patch.object(Ships,'C',C.Area),patch.object(Ships.Rooms,'C',C.Area),patch.object(Ships,'controller',nav):
        ship=Ships.run(image,out,installed=True)
    base=FF.controller
    def nav_ff(data):
        return one(base(data),"for i=1,4 do press('up')end","for i=1,5 do press('up')end")
    version=SimpleNamespace(PIN=PIN,Prev=FF.Latest.Prev)
    with patch.multiple(FF,Area=C,Latest=version,OUT=out,controller=nav_ff):
        FF.main()
    classes=json.loads(out.read_bytes())
    assert classes['passed'] and classes['ROM_SHA256']==PIN and len(classes['rows'])==28
    assert classes['original_calls']==8764 and classes['distinct_pitch_signatures']==14
    previous=json.loads(FROZEN.read_bytes())
    for old,new in ((previous['FF'],classes),(previous['menu'],ship)):
        assert len(old['rows'])==len(new['rows'])
        new['timing_comparison']=[]
        for a,b in zip(old['rows'],new['rows']):
            # The 42nd menu row changes the top-level index wrap. Compare
            # actual source music and all user-visible playback observations.
            def playback(r):
                out=dict(r,source=dict(r['source']))
                del out['max_NMI_cycles']
                out['source'].pop('peak_driver_cycles',None)
                return out
            assert playback(a)==playback(b),(a['name'],a['area'],playback(a),playback(b))
            # Peak execution costs are measured separately from the logical
            # source result. Keep the whole NMI inside a physical frame.
            timing=dict(name=b['name'],area=b['area'],NMI_delta=b['max_NMI_cycles']-a['max_NMI_cycles'])
            assert 0<b['max_NMI_cycles']<29780
            if 'peak_driver_cycles' in b['source']:
                peak=b['source']['peak_driver_cycles']
                assert 0<peak<=b['max_NMI_cycles']
                timing['driver_delta']=peak-a['source']['peak_driver_cycles']
            new['timing_comparison'].append(timing)
    return classes,ship


def main():
    image=C.compose(C.parent())
    assert H(image)==PIN and C.inverse(image)==B.ROM.read_bytes()
    paths=(__file__,Pit.__file__,Opening.__file__,C.__file__,C.Base.__file__,C.Core.__file__,C.Base.Gate.__file__,
           C.Base.Menu.__file__,Pit.Rooms.__file__,Ships.__file__,FF.__file__,B.Native.__file__)
    q=dict(passed=False,candidate_SHA256=PIN,parent_SHA256=C.PARENT,captures=0,
           bindings={Path(k).name:H(Path(k).read_bytes())for k in paths})
    try:
        first=q['openings']=json.loads(CANDIDATE.read_bytes())
        assert first['ROM_SHA256']==PIN
        q['lag_delta']=verify_openings(json.loads(Opening.OUT.read_bytes()),first)
        print('Lag change',q['lag_delta'],flush=True)
        q['menu']=playlist(image,False)
        with patch.object(Pit,'C',C):
            q['rooms']=Pit.run(image,OUT)
        assert all(H(Path(k).read_bytes())==q['bindings'][Path(k).name] for k in paths)
        assert max(q['lag_delta'].values())<=0
        q['passed']=True
    except BaseException as error:
        q['failure']=repr(error)[:600]
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
