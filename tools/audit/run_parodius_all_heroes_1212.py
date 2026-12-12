"""Check actual Audio Test transitions, including Vic Viper through Leonardo."""
from pathlib import Path
from unittest.mock import patch
import json
import run_ff_playlists_native_1211 as FF
import run_parodius_area_native_1212 as Test

C,B,H,Rooms=Test.C,Test.Open.B,Test.H,Test.Rooms
one=C.Fast.one
OUT=C.ROOT/'build/pa-all-heroes-1212/receipt.json'


def controller(image):
    with patch.object(FF.N,'C',FF.FF):
        text=FF.N.menu_controller(image)
    text=one(text,'local function finish(ok,why)','local pa={ticks=0,calls={},sample_reads=0}\nlocal function finish(ok,why)')
    text=one(text,'ff=ff,characters=#results,','ff=ff,pa=pa,characters=#results,')
    text=one(text,'local function wait(n)',Rooms.observer(True)+'\nlocal function wait(n)')
    text=one(text,"if active then nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end",
        "if active then assert(not nmiStart,'Recursive NMI');nmis=nmis+1;nmiStart=emu.getState()['cpu.cycleCount']end")
    text=one(text,"'Stop responds '..name);press('down')",
             """'Stop responds '..name)
  assert(paRead(0x6f37)~=0xf0 and not paBank(0xe000,43),'No Parodius sample retention after stop')
  press('down')""")
    Rooms.PREV.LuaRuntime().compile(text)
    return text


def main():
    raw=C.parent()
    image=C.compose(raw)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={script,target}and target.read_bytes()==B.ROM.read_bytes()==raw
    prev=script.read_bytes()
    guard=B.check(B.ROM)
    assert prev.startswith(b'-- Shared Mesen queue idle.') and not guard['matching_patch_files']
    q=dict(passed=False,ROM_SHA256=H(image),captures=0,scope='All 41 selectable heroes in Audio Test, first cue. Start stops each before moving to the next. Musical replay covers the three Parodius ships and four FF classes.',
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,FF.N.__file__,Rooms.__file__)})
    try:
        target.write_bytes(image)
        script.write_bytes(controller(image).encode())
        run=q['result']=B.Native.run(script,target,B.SHARED/'capture',H(image),300,long_no_capture=True)
        obs=run.pop('receipt')
        assert run['passed']and not run['images']and not run['outputs_written'],(obs.get('reason'),len(obs.get('results',[])))
        rows=q['rows']=obs['results']
        assert len(rows)==obs['characters']==41
        assert all(r['static_frames']==30 and r['ticks']==r['nmis']and r['max_NMI_cycles']<29780 and
                   r['APU_writes'] and not r['IRQ_calls'] and not r['visible_scroll_writes'] for r in rows)
        assert not obs['ff'].get('pending')and not obs['pa'].get('current')
        q['ff']=FF.N.source_replay(obs['ff']['calls'])
        q['pa']=Rooms.replay(obs['pa']['calls'])
        assert q['pa']['requests']==[v[0] for v in C.TRACKS]
        assert [r['regs'][0]for r in obs['ff']['calls']if r['kind']=='init']==[v[0]for v in FF.FF.AREAS]
        q.update(passed=True,ticks=sum(r['ticks']for r in rows),max_NMI_cycles=max(r['max_NMI_cycles'] for r in rows))
        print('Audio Test',len(rows),q['ticks'],q['max_NMI_cycles'])
    except BaseException as e:
        q['failure']=repr(e)[:470]
        raise
    finally:
        script.write_bytes(prev)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
