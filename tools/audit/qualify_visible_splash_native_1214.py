"""Root-owned boot/splash timing and four bounded visual samples."""
import json
import importlib
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import profile_boot_native_1214 as Boot
import compose_visible_boot_splash_1214 as Splash


def controller(image):
    text=Boot.controller(image)
    donor=Path('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text()
    begin=donor.index("local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    helper=donor[begin:donor.index("guarded('setup'",begin)]
    text=text.replace('local frame,done,mask=0,false,0',helper+'\nlocal frame,done,mask=0,false,0',1)
    text=text.replace(' frame=frame+1',''' frame=frame+1
 if result.first_visible>=0 and mask&24==0 then result.blank_after_first_visible=(result.blank_after_first_visible or 0)+1 end
 if frame==12 or frame==144 or frame==380 then
  print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
 end''',1)
    text=text.replace("result.title_ready=frame;result.title_cycle=s['cpu.cycleCount'];finish", "result.title_ready=frame;result.title_cycle=s['cpu.cycleCount'];print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()));finish",1)
    text=text.replace('if result.first_title_flag>=0 and mask&24~=0 then','if result.first_title_flag>=0 and frame>=result.first_title_flag+8 and mask&24~=0 then',1)
    return text


def main():
    raw=T.B.ROM.read_bytes()
    if '--component'in sys.argv:
        layer=importlib.import_module(sys.argv[sys.argv.index('--component')+1]);image=layer.compose(raw);assert layer.inverse(image)==raw
    else:
        image=Splash.compose(raw,grant=True);assert Splash.inverse(image,grant=True)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(controller(image),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),120)
        path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
        q.setdefault('native_visible_splash',{})[T.H(image)]=response
        path.write_text(json.dumps(q))
        assert response['passed']and 1<=len(response['images'])<=4,response['receipt']['reason']
        b=response['receipt']['boot'];assert 0<=b['first_visible']<30,b
        assert len(response['images'])==4 and len({im['SHA256']for im in response['images'][:3]})==1,'LOADING snapshots must remain pixel-identical'
        print(json.dumps(dict(candidate=T.H(image),boot=b,images=len(response['images']))),flush=True)
    finally:
        script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main()
