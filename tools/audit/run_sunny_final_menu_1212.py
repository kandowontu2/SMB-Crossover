"""Final HUD-combined Sunny music and common-SFX controller qualification."""
from pathlib import Path
import json
from unittest.mock import patch
import compose_sunny_music_hud_1212 as C
import run_sunny_music_menu_1212 as Prior

B,H=Prior.B,C.H
OUT=C.ROOT/'build/sunny-final-menu-1212/receipt.json'

def controller(image,sfx=False):
    with patch.object(Prior,'C',C):text=Prior.controller(image)
    if sfx:
        count=C.Menu.program()['tables']['SoundTestSfxCounts'][-1]
        assert count==9
        text=text.replace("for cue=0,13 do","press('select')\n for cue=0,8 do",1)
        text=text.replace("if cue<13 then press('right')end","if cue<8 then press('right')end",1)
        text=text.replace("r('SoundTestKind')==0","r('SoundTestKind')==1",1)
        text=text.replace("press('a');wait(240)","press('a');wait(30)",1)
        text=text.replace("ticks>=270","ticks>=60",1)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text

def run(image,target):
    script=B.SHARED/'controller.lua';idle=script.read_bytes()
    q={}
    try:
        for sfx in(False,True):
            script.write_text(controller(image,sfx),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),300,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed']and not result['images']and not result['outputs_written'],obs.get('reason')
            assert len(obs['results'])==(9 if sfx else 14)
            assert all(r['ticks']==r['nmis']and r['static_frames']==30 for r in obs['results'])
            if sfx:
                assert len(obs['sunny']['calls'])==0,'Kind1 must retain common SFX ownership'
                replay=None
            else:replay=Prior.Observe.compare(obs)
            q['SFX'if sfx else'music']=dict(rows=obs['results'],replay=replay,result=result)
            print('Final Sunny', 'SFX'if sfx else'music',len(obs['results']),flush=True)
    finally:script.write_bytes(idle)
    return q

def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua';idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),captures=0,
           scope='Final composite: controller14 Sunny music choices with full original replay and nine common SFX choices; static pixels/cadence/IRQ checks. No actor-overlap claim.')
    try:
        target.write_bytes(image);q.update(run(image,target));q['passed']=True
        q['source_SHA256']=H(Path(__file__).read_bytes())
    except BaseException as e:q['failure']=repr(e)[:1300];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')

if __name__=='__main__':main()
