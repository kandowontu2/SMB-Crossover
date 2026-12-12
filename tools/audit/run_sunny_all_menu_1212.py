"""All43 current Music Test rows, static screen checks and retired-tail guard."""
from pathlib import Path
import json
import compose_sunny_music_hud_1212 as C
import run_sunny_music_menu_1212 as Sunny

B,H=Sunny.B,C.H
OUT=C.ROOT/'build/sunny-all-menu-1212/receipt.json'


def controller(image):
    text=Sunny.controller(image)
    index=Sunny.Menu.E.W.address(Sunny.Menu.E.W.Symbols.bundle(),'SoundTestIndex')
    before=f''' for i=1,42 do press('down')end
 for cue=0,13 do
  local i=43
  local name=heroes[i]..' '..tostring(cue)
  local first=#sunny.calls+1
  assert(emu.read({index},emu.memType.nesDebug)==cue,'Actual Sunnycueindex')'''
    after=f''' for i,name in ipairs(heroes)do
  local cue=0
  local first=#sunny.calls+1
  assert(emu.read({index},emu.memType.nesDebug)==0,'Actual defaultcueindex')'''
    assert text.count(before)==1;text=text.replace(before,after,1)
    assert text.count("if cue<13 then press('right')end")==1
    text=text.replace("if cue<13 then press('right')end","press('down')",1)
    text=text.replace('local sunny={calls={},pending=nil}',
        'local retiredTailDataReads=0\nlocal sunny={calls={},pending=nil}',1)
    extra='''
emu.addMemoryCallback(guarded(function(at)
 local q=emu.convertAddress(at);if not q or q.memType~=emu.memType.nesPrgRom or q.address//8192~=110 then return end
 local pc=emu.getState()['cpu.pc']
 if pc<0xfd52 or pc>=0xfd80 then retiredTailDataReads=retiredTailDataReads+1 end
end),emu.callbackType.read,0xfd52,0xfd7f)
'''
    text=text.replace('local function wait(n)',extra+'\nlocal function wait(n)',1)
    text=text.replace('sunny=sunny,characters=#results',
        'retired_tail_data_reads=retiredTailDataReads,sunny=sunny,characters=#results',1)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,candidate_SHA256=H(image),captures=0)
    try:
        target.write_bytes(image);script.write_text(controller(image),encoding='utf8')
        result=B.Native.run(script,target,B.SHARED/'capture',H(image),360,long_no_capture=True)
        obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],(obs.get('reason'),len(obs.get('results',[])))
        assert len(obs['results'])==43 and obs['retired_tail_data_reads']==0
        assert all(r['ticks']==r['nmis']and r['static_frames']==30 for r in obs['results'])
        q.update(passed=True,rows=obs['results'],Sunny_replay=Sunny.Observe.compare(obs),
            retired_tail_data_reads=obs['retired_tail_data_reads'],result=result,source_SHA256=H(Path(__file__).read_bytes()))
        print('All43 music rows passed',max(r['max_NMI_cycles']for r in q['rows']),flush=True)
    except BaseException as e:q['failure']=repr(e)[:1300];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
