"""Real menu, lives card and initial gameplay controls for Madeline."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse
import base64
import json
import compose_madeline_jukebox_1226 as C
import roster_madeline_1226 as R
import capture_lives_native_1214 as Lives

H = lambda value:sha256(value).hexdigest()


def candidate():
    installed = Lives.T.B.ROM.read_bytes()
    parent=C.source_parent(installed)
    image,meta,records = C.build(parent,flag_address=0x7ffc,flag_mask=128,
        carrier_evidence='compact_madeline_names_1226 carrier_closure and qualify_carrier; root native qualification')
    assert C.inverse(image,records)==parent
    return installed,image,meta,records


def verify(names=('MADELINE','CELESTE MARIO','MARIO','MINI MARIO'), *, preview=False, downloads=False,
           receipt_name='madeline-native-1226.json'):
    raw,image,meta,records = candidate()
    roster = R.roster(image)
    B = Lives.T.B
    target,script = B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle = script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    if downloads:assert raw==image
    report = dict(candidate_SHA256=H(image),parent_SHA256=H(raw),passed=False,rows={},
        scope='Actual controller selection, canonical name/lives portrait and first gameplay updates. Existing physics unchanged; not a new full-stage or hardware-audio claim.')
    path = Path('docs/qa',receipt_name)
    try:
        target.write_bytes(image)
        for name in names:
            row=roster[name]
            with patch.object(Lives.T.Q.R.PREV,'roster',lambda data:roster):
                text=Lives.controller(image,row,transition=True,settled=True)
            text=text.replace("r(0x7ffc)==0", "(r(0x7ffc)&127)==0")
            text+='''
emu.addEventCallback(guarded(function()
 if not qm.boot_title_ready_frame and r(0x6004)==1 and r(0x775)==0 and r(0x7307)==0 then
  qm.boot_title_ready_frame=frame
 end
end),emu.eventType.endFrame)
'''
            script.write_text(text,encoding='utf-8')
            response=B.Native.run(script,B.ROM if downloads else target,Path('build/madeline-1226/capture'),H(image),180)
            qm=response['receipt'].get('qm',{})
            images=response['images']
            result=dict(passed=response['passed'],receipt=response['receipt'],
                launch_context='Downloads' if downloads else 'Private candidate',
                images=[{k:v for k,v in item.items() if k!='base64'} for item in images],
                script_SHA256=response['script_SHA256'],emulator_SHA256=response['emulator_SHA256'])
            report['rows'][name]=result
            path.write_text(json.dumps(report,separators=(',',':'))+'\n')
            assert response['passed'] and len(images)==2,(name,response['receipt'].get('reason'))
            menu=qm['menu_name_tiles']
            life=qm['lives']['top_name_row']
            assert Lives.name_glyphs(menu)==Lives.name_glyphs(life[:18]),(name,'Lives name')
            contract=Lives.stage_display_contract(name,row,menu,qm['stage_top_name_row'],qm.get('stage_hud_values',{}))
            assert contract['passed'],(name,'Gameplay name',contract)
            assert qm.get('lives_to_stage_frames') is not None
            result['canonical_menu_lives_stage_names']=True
            if preview and name=='MADELINE':
                Path('build/madeline-1226/preview.png').write_bytes(base64.b64decode(images[0]['base64']))
            print('MADELINE_NATIVE',name,'PASS',qm.get('lives_to_stage_frames'),flush=True)
        report['passed']=True
        path.write_text(json.dumps(report,separators=(',',':'))+'\n')
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
        assert target.read_bytes()==B.ROM.read_bytes()==raw
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('names',nargs='*')
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    verify(tuple(args.names) if args.names else ('MADELINE','CELESTE MARIO','MARIO','MINI MARIO'),preview=args.preview)
