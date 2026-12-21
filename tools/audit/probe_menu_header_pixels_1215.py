"""Three actual frames around a menu header anomaly; no video/frame forest."""
from pathlib import Path
import argparse,base64,importlib,json
from PIL import Image
import audit_character_select_flicker_native_1214 as Menu


def controller(raw):
    text=Menu.controller(raw,slot_range=(28,28))
    donor=Path('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text()
    start=donor.index("local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    helper=donor[start:donor.index("guarded('setup'",start)]
    marker='local nav=nil';assert text.count(marker)==1
    text=text.replace(marker,helper+'\nlocal headerBefore=false\nlocal changedAt=nil\nlocal capturedChanged=false\nlocal recovered=false\n'+marker,1)
    old='nav.header_hash=headerPixels();nav.header_changed_frames=0'
    assert text.count(old)==1
    text=text.replace(old,old+'''
   if not headerBefore and before.slot==28 and direction=='up' then
    print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()));headerBefore=true
   end
''',1)
    old='if headerPixels()~=nav.header_hash then nav.header_changed_frames=nav.header_changed_frames+1 end'
    assert text.count(old)==1
    text=text.replace(old,'''
 if headerPixels()~=nav.header_hash then
  nav.header_changed_frames=nav.header_changed_frames+1
  if headerBefore and not changedAt then
   changedAt=frame
  end
 end
 if changedAt and not capturedChanged and frame>=changedAt+1 then
  capturedChanged=true;print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
 end
 if changedAt and not recovered and frame>=changedAt+3 then
  recovered=true;print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
  results[#results+1]=nav
  finish(true,'Three actual frames: stable header, first changed header, recovery. Read-only capture.');return
 end
''',1)
    return text


def run(out,component):
    T=Menu.T;raw=T.B.ROM.read_bytes();image=component.compose(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    lua=controller(image)
    try:
        target.write_bytes(image);script.write_text(lua,encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),240)
    finally:script.write_bytes(idle);target.write_bytes(raw)
    assert T.B.ROM.read_bytes()==raw and len(response['images'])<=3
    out.mkdir(parents=True,exist_ok=True)
    for i,item in enumerate(response['images']):(out/f'image-{i}.png').write_bytes(base64.b64decode(item['base64']))
    pixels=[]
    if len(response['images'])==3:
        frames=[Image.open(out/f'image-{i}.png').convert('RGB')for i in range(3)]
        for number in(1,2):
            points=[(x,y)for y in range(32)for x in range(256)if frames[0].getpixel((x,y))!=frames[number].getpixel((x,y))]
            pixels.append(dict(frame=number,different_pixels=len(points),bounds=[min(x for x,y in points),min(y for x,y in points),max(x for x,y in points),max(y for x,y in points)]if points else None))
    q=dict(passed=bool(response['passed'])and len(response['images'])==3,diagnostic=True,installable=False,
        parent_SHA256=T.H(raw),candidate_SHA256=T.H(image),source_SHA256=T.H(Path(__file__).read_bytes()),
        component_SHA256=T.H(Path(component.__file__).read_bytes()),script_SHA256=response['script_SHA256'],
        images=[v['SHA256']for v in response['images']],screenshot_delay_after_buffer_change=1,
        scope='Mesen screenshot is one completed framebuffer behind getScreenBuffer at endFrame; changed frame captured on following callback. No gameplay assertion weakened.',
        header_pixel_differences=pixels,receipt=response.get('receipt'))
    (out/'receipt.json').write_text(json.dumps(q,indent=2)+'\n')
    print('MENU_HEADER_PIXELS',q['passed'],pixels,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',default='study_jay_menu_fast_current_1215');a=p.parse_args();run(a.output,importlib.import_module(a.component))
