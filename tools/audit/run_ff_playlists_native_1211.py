"""Controller-only sweep of all 28 Final Fantasy music selections from Downloads."""
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
import run_area_music_1211 as Latest

Area, B=Latest.C,Latest.B
FF,N=Area.Prior.C,Area.Prior.N
OUT=Area.ROOT/'build/ff-playlists-native-1211/receipt.json'


def controller(image):
    with patch.object(N,'C',FF):
        text=N.menu_controller(image)
    addr=N.Menu.E.W.address(N.Menu.E.W.Symbols.bundle(),'SoundTestIndex')
    text=N.once(text,'#ff.calls<=1600','#ff.calls<=9600')
    text=N.once(text,' for i,name in ipairs(heroes)do',"""
 for i=1,4 do press('up')end
 for hero=37,40 do
 for cue=0,6 do
  local name=heroes[hero+1]..' '..tostring(cue)
  local start=#ff.calls
  assert(ffRead(%d)==cue,'Wrong displayed cue index')
""" % addr)
    text=N.once(text,"r('SoundTestHero')==i-1","r('SoundTestHero')==hero")
    text=N.once(text,"active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name);press('down')",
        """active=false;press('start');assert(r('SoundTestPlaying')==0,'Stop responds '..name)
  local last=#ff.calls
  assert(last-start>=270 and not ff.pending,'Bounded complete calls')
  results[#results].index=cue;results[#results].hero=hero
  results[#results].first=start+1;results[#results].last=last
  if cue<6 then press('right')else press('down')end""")
    text=N.once(text," print('PASS sustained sound menu '..name)"," print('PASS sustained sound menu '..name)\n end")
    text=N.once(text,"if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end",
        "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end")
    text=text.replace('Controller-only41 overworld','Controller-only 28 Final Fantasy').replace(
        'Sustained sound menu all41','Four classes, seven selections each')
    Latest.Prev.LuaRuntime().compile(text)
    return text


def main():
    image=B.ROM.read_bytes()
    assert FF.H(image)==Latest.PIN and Area.compose(Area.parent())==image
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==image
    previous=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(passed=False,rows=[],captures=0,ROM_SHA256=Latest.PIN,mode='downloads',
           scope='Controller-only menu, 28 openings with driver replay and static screen test. No waveform or complete song duration claim.',
           bindings={str(Path(p).resolve()):FF.H(Path(p).read_bytes()) for p in
                     (__file__,N.__file__,N.Menu.__file__,N.Menu.BASE,FF.__file__,Area.__file__,B.Native.__file__)})
    try:
        script.write_bytes(controller(image).encode())
        result=q['native']=B.Native.run(script,B.ROM,B.SHARED/'capture',Latest.PIN,300,long_no_capture=True)
        obs=result.pop('receipt')
        assert result['passed'] and not result['images'] and not result['outputs_written'],obs['reason']
        rows=obs['results']
        assert len(rows)==28 and obs['ff']['irq_calls']==0
        calls=obs['ff']['calls']
        assert len(calls)==rows[-1]['last']
        print('FF_PLAYLISTS_MEASURED',len(calls),flush=True)
        seen={}
        for i,row in enumerate(rows):
            variant,index=divmod(i,7)
            assert (row['hero'],row['index'])==(37+variant,index)
            assert row['ticks']==row['nmis'] and row['static_frames']==30
            assert row['first']==(1 if not i else rows[i-1]['last']+1)
            group=calls[row['first']-1:row['last']]
            assert {v['hero'] for v in group}=={37+variant}
            expected=FF.track(variant,index+1)
            assert [v['regs'][0] for v in group if v['kind']=='init']==[expected]
            replay=N.source_replay(group)
            assert replay['ordered_APU_intents']>0
            digest=sha256()
            for j,v in enumerate(group[:260]):
                for addr,value in v['events']:
                    if 0x4000<=addr<=0x400b and addr%4>=2:
                        digest.update(bytes((j>>8,j&255,addr&255,value)))
            pitch=digest.hexdigest()
            assert pitch!=sha256().hexdigest()
            assert seen.setdefault(expected,pitch)==pitch
            row.update(name=FF.NAMES[variant],area=FF.ROLES[index],request=expected,title=FF.TRACKS[expected],
                       first260_pitch_SHA256=pitch,source=replay)
            q['rows'].append(row)
            print('FF_TRACK',row['name'],row['area'],row['title'],row['ticks'],flush=True)
        assert len(set(seen.values()))==len(seen)==14
        assert all(FF.H(Path(p).read_bytes())==h for p,h in q['bindings'].items())
        q.update(passed=True,original_calls=len(calls),distinct_pitch_signatures=len(seen),
                 max_cycles=max(r['max_NMI_cycles'] for r in rows))
    except BaseException as e:
        q['failure']=repr(e)[:640]
        raise
    finally:
        script.write_bytes(previous)
        assert B.ROM.read_bytes()==target.read_bytes()==image and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('PLAYLISTS',q['passed'],FF.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
