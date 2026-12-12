"""Test navigation and sustained playback after appending GB Pit."""
from pathlib import Path
import json
import run_parodius_all_heroes_1212 as All
import run_pit_native_1212 as Test

C,B,one,H=Test.C,Test.B,Test.one,Test.H
OUT=C.ROOT/'build/pit-browser-1212/receipt.json'


def controller(image):
    text=one(All.controller(image),"'FF THIEF'}","'FF THIEF','GB PIT'}")
    text=one(text,"paRead(0x6f37)~=0xf0 and not paBank","paRead(0x6f37)~=0xf0 and paRead(0x6f37)~=0xf6 and not paBank")
    text=one(text,"press('b');assert(r('CrossoverMenuState')==4",
             "assert(r('SoundTestHero')==0,'Wrap to Mario');press('b');assert(r('CrossoverMenuState')==4")
    text=text.replace('all41','all42').replace('41 overworld','42 overworld')
    All.Rooms.PREV.LuaRuntime().compile(text)
    return text


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert H(image)==Test.PIN
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={script,target}and target.read_bytes()==B.ROM.read_bytes()==raw
    prev=script.read_bytes()
    guard=B.check(B.ROM)
    assert prev.startswith(b'-- Shared Mesen queue idle.') and not guard['matching_patch_files']
    q=dict(passed=False,ROM_SHA256=H(image),captures=0,scope='Private controller pass, first cue on every row, including GB PIT and wrap to MARIO.',
           bindings={Path(k).name:H(Path(k).read_bytes())for k in (__file__,C.__file__,All.__file__,All.FF.N.__file__)})
    try:
        target.write_bytes(image)
        script.write_bytes(controller(image).encode())
        run=q['result']=B.Native.run(script,target,B.SHARED/'capture',H(image),300,long_no_capture=True)
        obs=run.pop('receipt')
        assert run['passed']and not run['images']and not run['outputs_written'],(obs.get('reason'),len(obs.get('results',[])))
        rows=q['rows']=obs['results']
        assert len(rows)==obs['characters']==42
        assert all(r['static_frames']==30 and r['ticks']==r['nmis']and r['max_NMI_cycles']<29780 and
                   r['APU_writes'] and not r['IRQ_calls'] and not r['visible_scroll_writes'] for r in rows)
        assert not obs['ff'].get('pending')and not obs['pa'].get('current')
        q['ff']=All.FF.N.source_replay(obs['ff']['calls'])
        q['pa']=All.Rooms.replay(obs['pa']['calls'])
        assert q['pa']['requests']==[v[0] for v in C.Area.TRACKS]
        assert [r['regs'][0]for r in obs['ff']['calls']if r['kind']=='init']==[v[0]for v in All.FF.FF.AREAS]
        q.update(passed=True,ticks=sum(r['ticks']for r in rows),max_NMI_cycles=max(r['max_NMI_cycles'] for r in rows))
        print('Audio Test',len(rows),q['ticks'],q['max_NMI_cycles'])
    except BaseException as error:
        q['failure']=repr(error)[:500]
        raise
    finally:
        script.write_bytes(prev)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={target,script}
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
