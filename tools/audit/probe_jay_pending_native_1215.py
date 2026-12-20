"""Stop a private native diagnostic at the first visible-rendering PPU read."""
from pathlib import Path
import argparse
import json
import capture_lives_native_1214 as lives
import study_jay_pending_current_1215 as current

HOOK = '''
local jayMask=0
local jayTransport={reads=0,visible_reads=0}
emu.addMemoryCallback(guarded(function(a,value)jayMask=value end),emu.callbackType.write,0x2001)
emu.addMemoryCallback(guarded(function(a)
 if r(0x6002)~=16 or (r(0x730b)&96)==0 then return end
 local state=emu.read(8192+0x1fcb,emu.memType.nesWorkRam)
 if state~=1 then return end
 qm.jay_transport=jayTransport
 jayTransport.reads=jayTransport.reads+1
 local s=emu.getState()
 local line=s['ppu.scanline']
 if jayMask&24~=0 and line>=0 and line<240 then
  jayTransport.visible_reads=jayTransport.visible_reads+1
  jayTransport.first_unsafe={frame=frame,scanline=line,PC=s['cpu.pc'],mask=jayMask}
  finish(false,'Stopped private diagnostic at visible-rendering PPU read')
 end
end),emu.callbackType.read,0x2007)
'''


def run(out, component=current, save_images=False, name='JAY MCCRAY'):
    T = lives.T
    raw = T.B.ROM.read_bytes()
    image = component.compose(raw)
    script, target = T.B.SHARED/'controller.lua', T.B.SHARED/'candidate.nes'
    idle = script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes() == raw
    lua = lives.controller(image, T.Q.R.PREV.roster(image)[name],
                           transition=True, settled=True, foot=True)
    marker = 'local hardwareNmiStart=nil'
    assert lua.count(marker) == 1
    lua = lua.replace(marker, HOOK+'\n'+marker)
    try:
        target.write_bytes(image)
        script.write_text(lua, encoding='utf8')
        result = T.B.Native.run(script, target, T.B.SHARED/'capture', T.H(image), 180)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    assert T.B.ROM.read_bytes() == raw
    proof = dict(native_qualified=False, installable=False, installed_unchanged=True,
        parent_SHA256=T.H(raw), candidate_SHA256=T.H(image), receipt=result.get('receipt'),
        script_SHA256=result.get('script_SHA256'),
        image_hashes=[i.get('SHA256') for i in result.get('images', [])],
        producer_SHA256=current.H(Path(__file__).read_bytes()),
        component_SHA256=current.H(Path(component.__file__).read_bytes()), name=name)
    out.mkdir(parents=True, exist_ok=True)
    if save_images:
        import base64
        assert len(result.get('images', [])) <= 2
        for i, item in enumerate(result.get('images', [])):
            (out/f'image-{i}.png').write_bytes(base64.b64decode(item['base64']))
    (out/'receipt.json').write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps(proof['receipt']), flush=True)
    return proof


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
