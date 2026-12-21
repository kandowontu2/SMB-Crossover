"""Private settled loading-image and bounded pixel-stability diagnostic."""
from pathlib import Path
from unittest.mock import patch
import argparse,base64,importlib,json
from io import BytesIO
from PIL import Image
import probe_jay_fifo_native_1215 as probe

ORIGINAL=probe.controller


def controller(*args,**kwargs):
    text=ORIGINAL(*args,**kwargs)
    assert text.count('local jayEarlyShot=false')==1
    text=text.replace('local jayEarlyShot=false','local jayEarlyShot=false\nlocal jayEarlyFrames=0\nlocal jayHashKeys=0',1)
    old=' if not jayEarlyShot then'
    assert text.count(old)==1
    new='''
 jayEarlyFrames=jayEarlyFrames+1
 if jayEarlyFrames>=8 then
  local pixels=emu.getScreenBuffer();local h=2166136261
  for y=64,127 do for x=64,191 do
   if x<96 or x>=112 or y<88 or y>=120 then h=((h~pixels[y*256+x+1])*16777619)&0xffffffff end
  end end
  qm.loading_crop_hashes=qm.loading_crop_hashes or {}
  local key=string.format('%08x',h)
  if qm.loading_crop_hashes[key]then qm.loading_crop_hashes[key]=qm.loading_crop_hashes[key]+1
  elseif jayHashKeys<16 then qm.loading_crop_hashes[key]=1;jayHashKeys=jayHashKeys+1
  else qm.loading_extra_crop_states=(qm.loading_extra_crop_states or 0)+1 end
 end
 if not jayEarlyShot and jayEarlyFrames>=8 then'''
    return text.replace(old,new,1)


def run(out,component,name,*,save_images=True):
    observed={}
    def observe(images):
        if len(images)!=3:return
        early=Image.open(BytesIO(base64.b64decode(images[1]['base64']))).convert('RGB')
        final=Image.open(BytesIO(base64.b64decode(images[2]['base64']))).convert('RGB')
        assert early.size==final.size==(256,240)
        outside=inside=0
        for y in range(240):
            for x in range(256):
                p=early.getpixel((x,y))
                if 96<=x<112 and 88<=y<120:inside+=p!=(0,0,0)
                else:outside+=p!=final.getpixel((x,y))
        observed['loading_pixels']=dict(outside_portrait_differences=outside,
            nonblack_pixels_inside_hidden_portrait=inside,
            scope='Actual settled loading image compared to final card outside exact16x32 portrait; no edited image artifact.')
        observed['loading_text_pixels_exact']=outside==0 and inside==0
    with patch.object(probe,'controller',controller):
        result=probe.run(out,component,name,save_images=save_images,image_observer=observe)
    if 'loading_pixels'in observed:result['loading_pixels']=observed['loading_pixels']
    result['checks']['loading_text_pixels_exact']=observed.get('loading_text_pixels_exact',False)
    result['PNG_files_retained']=3 if save_images else 0
    hashes=result['receipt'].get('qm',{}).get('loading_crop_hashes',{})
    result['checks']['loading_crop_stable']=len(hashes)==1 and not result['receipt'].get('qm',{}).get('loading_extra_crop_states')
    result['passed']=all(result['checks'].values())
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print('VISIBLE_FIFO_CHECKS',result['checks'],flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--component',required=True);p.add_argument('--name',default='JAY MCCRAY');p.add_argument('--no-image-files',action='store_true')
    a=p.parse_args();q=run(a.output,importlib.import_module(a.component),a.name,save_images=not a.no_image_files)
    if not q['passed']:raise SystemExit(1)
