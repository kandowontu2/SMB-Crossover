"""Actual Audio Test for 3 ships by 5 areas. Controller input only."""
import json
from pathlib import Path
import run_sound_menu_current_1130 as Menu
import run_parodius_rooms_1212 as Rooms

C,B,H,one=Rooms.C,Rooms.B,Rooms.H,Rooms.one
OUT=C.ROOT/'build/pa-playlist-1212/receipt.json'


def controller(raw):
    addr=Menu.E.W.address(Menu.E.W.Symbols.bundle(),'SoundTestIndex')
    text=Menu.controller(raw)
    text=one(text,'local function finish(ok,why)','local pa={ticks=0,calls={},sample_reads=0}\nlocal function finish(ok,why)')
    text=one(text,'characters=#results,results=results,captures=0,files_written=0',
                   'pa=pa,characters=#results,results=results,captures=0,files_written=0')
    text=one(text,'local function wait(n)',Rooms.observer(True)+'\nlocal function wait(n)')
    text=one(text,' for i,name in ipairs(heroes)do',"""
 for i=1,11 do press('up')end
 for hero=30,32 do
 for cue=0,4 do
  local name=heroes[hero+1]..' '..tostring(cue)
  local start=#pa.calls
  assert(paRead(%d)==cue,'Wrong cue index')
"""%addr)
    text=one(text,"r('SoundTestHero')==i-1","r('SoundTestHero')==hero")
    text=one(text,"active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",
        """active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  local last=#pa.calls
  assert(last-start>=270 and not pa.current,'Complete calls')
  assert(paRead(0x6f37)~=0xf0 and paBank(0xe000,127),'Stopped playback releases sample bank')
  results[#results].index=cue;results[#results].hero=hero
  results[#results].first=start+1;results[#results].last=last
  if cue<4 then press('right')else press('down')end""")
    text=one(text," print('PASS sustained sound menu '..name)"," print('PASS sustained sound menu '..name)\n end")
    text=one(text,"if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end",
        "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end")
    text=text.replace('Controller-only37 overworld','Controller-only 15 Parodius area').replace(
        'Sustained sound menu all37','Three ships with five area themes each')
    Rooms.PREV.LuaRuntime().compile(text)
    return text


def run(image,out=OUT,installed=False):
    raw=B.ROM.read_bytes()
    assert H(raw)==(H(image)if installed else C.PARENT)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    previous=script.read_bytes()
    assert previous.startswith(b'-- Shared Mesen queue idle.')
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(passed=False,mode='downloads'if installed else 'candidate',ROM_SHA256=H(image),rows=[],captures=0,
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,C.Core.__file__,Rooms.__file__,Menu.__file__,Menu.BASE,B.Native.__file__)})
    try:
        if not installed:target.write_bytes(image)
        script.write_bytes(controller(image).encode())
        result=q['result']=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',H(image),300,long_no_capture=True)
        obs=result.pop('receipt')
        assert result['passed'] and not result['images'] and not result['outputs_written'],(obs.get('reason'),len(obs.get('results',[])))
        rows,calls=obs['results'],obs['pa']['calls']
        assert len(rows)==15 and len(calls)==rows[-1]['last']
        pitch={}
        for i,row in enumerate(rows):
            ship,area=divmod(i,5)
            assert (row['hero'],row['index'])==(30+ship,area)
            assert row['ticks']==row['nmis'] and row['static_frames']==30
            assert row['first']==(1 if not i else rows[i-1]['last']+1)
            group=calls[row['first']-1:row['last']]
            req=C.TRACKS[ship][area]
            source=Rooms.replay(group)
            assert source['requests']==[req],(ship,area,source)
            tones=[(j,a,v)for j,r in enumerate(group[:260])for a,v in r['events'] if 0x4000<=a<=0x400b and a%4>=2]
            assert tones
            digest=H(json.dumps(tones,separators=(',',':')).encode())
            assert pitch.setdefault(req,digest)==digest
            row.update(name=C.NAMES[ship],area=C.ROLES[area],pitch_SHA256=digest,source=source)
            q['rows'].append(row)
            print(row['name'],row['area'],row['ticks'],row['max_NMI_cycles'],req,flush=True)
        assert len(set(pitch.values()))==len(pitch)==7
        q.update(passed=True,driver_calls=len(calls),distinct_pitch_signatures=len(pitch),
                 sample_reads=obs['pa']['sample_reads'],max_NMI_cycles=max(r['max_NMI_cycles']for r in rows))
    except BaseException as e:
        q['failure']=repr(e)[:650]
        raise
    finally:
        script.write_bytes(previous)
        if not installed:target.write_bytes(raw)
        assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    return q


if __name__=='__main__':run(C.compose(C.parent()))
