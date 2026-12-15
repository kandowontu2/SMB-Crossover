"""One real BGM browser portrait, actual controls and one in-memory PNG."""
import argparse
import importlib
import json
from pathlib import Path
import audit_bgm_navigation_native_1214 as Browse

T=Browse.T


def controller(image,hero):
    text=Browse.controller(image)
    donor=Path('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text()
    helper=donor[donor.index('local function base64(bytes)'):donor.index("\nguarded('setup'",donor.index('local function base64(bytes)'))]
    marker='local task=coroutine.create(function()'
    text=text.replace(marker,"local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'\n"+helper+'\n'+marker,1)
    start=text.index(" local first=r('SoundTestHero')")
    end=text.index('\nend)\n',start)
    task=f'''
 for n=1,128 do if r('SoundTestHero')=={hero} then break end;press('down')end
 assert(r('SoundTestHero')=={hero},'Requested stable browser identity')
 wait(8)
 local row={{hero=r('SoundTestHero'),kind=r('SoundTestKind'),name_tiles={{}},OAM={{}}}}
 for i=0,15 do row.name_tiles[#row.name_tiles+1]=emu.read(0x2068+i,emu.memType.nesPpuDebug)end
 for i=0,255 do row.OAM[#row.OAM+1]=emu.read(0x200+i,emu.memType.nesDebug)end
 results[#results+1]=row
 print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
 finish(true,'One settled browser portrait; actual controls, no RAM writes')
'''
    return text[:start]+task+text[end:]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--component',required=True)
    ap.add_argument('--hero',type=int,required=True);args=ap.parse_args()
    raw=T.B.ROM.read_bytes();component=importlib.import_module(args.component)
    image=component.compose(raw);assert component.inverse(image)==raw
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        target.write_bytes(image);script.write_text(controller(image,args.hero),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),180)
        receipt=response['receipt'];receipt['scope']='One real browser portrait after eight settled frames, controller-only. No playback or all-track claim.'
        receipt['native_execution']={k:response[k]for k in('ROM_SHA256','script_SHA256','emulator_SHA256','seconds','returncode')}
        path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
        q.setdefault('BGM_portrait_native_1215',{}).setdefault(T.H(image),{})[str(args.hero)]={'receipt':receipt,'images':response['images']}
        path.write_text(json.dumps(q));assert response['passed']and len(response['images'])==1,receipt.get('reason')
        print(json.dumps(dict(candidate=T.H(image),hero=args.hero,passed=True)))
    finally:script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main()
