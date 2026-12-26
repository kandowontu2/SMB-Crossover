"""Root native Options toggle and navigation packet/raster check."""
from pathlib import Path
from hashlib import sha256
import argparse,importlib,json
import probe_options_down_1225 as B

H=lambda b:sha256(b).hexdigest()
PARENT='f14993a8cdfd280dfda586c2a8f894736e85e6bc33a4efd2ce276ac3ad835499'


def controller(image):
    text=B.controller(image);start=text.index('local task=coroutine.create(function()')
    assert text.count('#diag.mask_writes<512')==1
    text=text.replace('#diag.mask_writes<512','#diag.mask_writes<1024',1)
    start=text.index('local task=coroutine.create(function()')
    end=text.index('\nend)\n',start)+len('\nend)')
    task='''local task=coroutine.create(function()
 wait(420);press('down');press('start')
 assert(emu.read(L.CrossoverMenuState&8191,emu.memType.nesWorkRam)==4,'Actual Options opens')
 wait(12)
 local shadowBefore=emu.read(0x1eb8,emu.memType.nesWorkRam)
 local behaviorBefore=emu.read(0x1fe1,emu.memType.nesWorkRam)
 local function action(button,wanted)
  local row={frame=frame,button=button,wanted_packet=wanted,focus_before=focus()}
  diag.inputs[#diag.inputs+1]=row;press(button);row.focus_after=focus();wait(2)
  assert(emu.read(L.CrossoverMenuState&8191,emu.memType.nesWorkRam)==4,'Toggle remains Options')
 end
 diag.armed=true
 for row=0,1 do
  assert(focus()==row,'Actual toggle row')
  for _,button in ipairs({'a','start','select','left','right','a'})do action(button,29)end
  if row==0 then action('down',20)end
 end
 for i=1,3 do action('down',20)end
 for i=1,4 do action('up',20)end
 wait(4);diag.armed=false
 assert(focus()==0 and emu.read(0x1eb8,emu.memType.nesWorkRam)==shadowBefore
  and emu.read(0x1fe1,emu.memType.nesWorkRam)==behaviorBefore,'Even toggles preserve initial preferences')
 finish(true,'Twelve real option toggles and eight Up/Down movements');return
end)'''
    return B.Title.apply(text[:start]+task+text[end:])


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PARENT
    module=importlib.import_module(a.component);image=module.compose(raw);assert module.inverse(image)==raw
    assert H(image)=='d8c642cfda285525b9064b3169c8c9e83001781167de67aa84c60cdd27504e09'
    script,target=B.C.T.B.SHARED/'controller.lua',B.C.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    text=controller(image);assert 'emu.write'not in text
    try:
        target.write_bytes(image);script.write_text(text,encoding='utf-8')
        r=B.C.T.B.Native.run(script,target,a.output/'capture',H(image),180)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    q=dict(passed=False,source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        component_source_SHA256=H(Path(module.__file__).read_bytes()),receipt=r['receipt'],
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        scope='Twelve actual toggles across both Options rows using A/Start/Select/Left/Right, plus eight Up/Down moves. Preferences return to initial values; no emulated RAM writes or stored images.')
    path=a.output/'receipt.json'
    if path.exists():
        previous=json.loads(path.read_bytes())
        assert not previous['passed']and previous['candidate_SHA256']==H(image)
        q['previous_attempt']=previous
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(q,separators=(',',':'))+'\n');t.replace(path)
    save();assert r['passed']and not r['images'],r['receipt'].get('reason')
    d=r['receipt']['diagnostic'];assert len(d['inputs'])==20
    packets=[x['queue_offset']for x in d['NMIs']if x['queue_offset']]
    assert packets==[x['wanted_packet']for x in d['inputs']],packets
    assert d['visible_mask_enables']==d['visible_mask_disables']==0
    latencies=[e['cycle']-x['cycle']for x in d['NMIs']if x['queue_offset']for e in x['mask_enables']]
    assert len(latencies)==20 and max(latencies)<2273
    q.update(passed=True,NMI_to_render_enable_cycles=latencies);save()
    print('OPTIONS_TOGGLE_NATIVE_PASSED',H(image),latencies,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',required=True);main(p.parse_args())
