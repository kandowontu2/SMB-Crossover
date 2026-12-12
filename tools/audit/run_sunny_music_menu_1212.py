"""All Sunny Music Test choices through real controls, with original API replay."""
from pathlib import Path
import json
import compose_sunny_music_1212 as C
import run_sound_menu_current_1130 as Menu
import run_parodius_playlist_1212 as Shared
import sunny_native_observer_1212 as Observe

B,H=Shared.B,C.H
OUT=C.ROOT/'build/sunny-music-menu-1212/receipt.json'


def controller(image):
    text=Menu.controller(image)
    names=[''.join(chr(v+48)if v<10 else chr(v+55)if v<36 else' 'for v in row).rstrip()for row in C.Menu.program()['names']]
    start=text.index('local heroes={');end=text.index('\nlocal frame,',start)
    text=text[:start]+'local heroes='+B.O.G.Current.Cadence.Previous.Timing.value(names)+text[end:]
    def one(before,after):
        nonlocal text
        assert text.count(before)==1,before;text=text.replace(before,after,1)
    one('wait(70);press(\'down\')','wait(300);press(\'down\')')
    one('local function finish(ok,why)','local sunny={calls={},pending=nil}\nlocal function finish(ok,why)')
    one('characters=#results,results=results,captures=0,files_written=0',
        'sunny=sunny,characters=#results,results=results,captures=0,files_written=0')
    one('local function wait(n)',Observe.observer()+'\nlocal function wait(n)')
    index=Menu.E.W.address(Menu.E.W.Symbols.bundle(),'SoundTestIndex')
    one(' for i,name in ipairs(heroes)do',f'''
 for i=1,42 do press('down')end
 for cue=0,13 do
  local i=43
  local name=heroes[i]..' '..tostring(cue)
  local first=#sunny.calls+1
  assert(emu.read({index},emu.memType.nesDebug)==cue,'Actual Sunnycueindex')
''')
    one("active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",'''
  active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  results[#results].index=cue
  results[#results].first=first
  results[#results].last=#sunny.calls
  if cue<13 then press('right')end
''')
    one("if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end",
        "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end")
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,candidate_SHA256=H(image),captures=0,rows=[])
    try:
        target.write_bytes(image);script.write_text(controller(image),encoding='utf8')
        result=B.Native.run(script,target,B.SHARED/'capture',H(image),300,long_no_capture=True)
        obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],(obs.get('reason'),len(obs.get('results',[])))
        assert len(obs['results'])==14
        q['replay']=Observe.compare(obs)
        for row in obs['results']:
            assert row['ticks']==row['nmis']and row['static_frames']==30
            group=obs['sunny']['calls'][row['first']-1:row['last']]
            assert group
            tones=[(i,at,v)for i,c in enumerate(group[:260])for at,v in c['events']if 0x4000<=at<=0x400b and at%4>=2]
            q['rows'].append(dict(row,pitch_SHA256=H(json.dumps(tones,separators=(',',':')).encode()),source_calls=len(group)))
            print('Sunny Music Test',row['index'],row['ticks'],row['max_NMI_cycles'],len(group),flush=True)
        q.update(passed=True,result=result,source_SHA256=H(Path(__file__).read_bytes()),observer_SHA256=H(Path(Observe.__file__).read_bytes()))
    except BaseException as e:q['failure']=repr(e)[:1300];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
