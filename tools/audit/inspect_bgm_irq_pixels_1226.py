"""One bounded paired-stage inspection PNG; no sequence or ROM output."""
from pathlib import Path
from unittest.mock import patch
from io import BytesIO
import base64,json
from PIL import Image,ImageChops,ImageDraw
import qualify_deferred_music_native_1226 as N
import qualify_madeline_native_1226 as Native
import component_bgm_irq_gate_1226 as G

def run():
    B=N.Lives.T.B;raw=B.ROM.read_bytes();records,_=G.plan(raw);image=G.apply(raw,records)
    rows=Native.R.roster(raw);target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    images=[]
    try:
        for data in (raw,image):
            with patch.object(N.Lives.T.Q.R.PREV,'roster',lambda unused:rows):
                text=N.Lives.controller(data,rows['SMB3 MARIO'],transition=True,settled=True)
            marker="finish(true,'Actual lives screen through first four ordinary stage Main completions; intentional timer hold reported separately')"
            assert text.count(marker)==1
            text=text.replace(marker,"print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()));"+marker)
            target.write_bytes(data);script.write_text(text,encoding='utf-8')
            result=B.Native.run(script,target,Path('build/madeline-1226/capture'),N.H(data),180)
            assert result['passed'] and len(result['images'])==3
            images.append(Image.open(BytesIO(base64.b64decode(result['images'][2]['base64']))).convert('RGB'))
    finally:
        script.write_bytes(idle);target.write_bytes(raw)
    diff=ImageChops.difference(*images);bbox=diff.getbbox()
    points=[(x,y)for y in range(diff.height)for x in range(diff.width)if diff.getpixel((x,y))!=(0,0,0)]
    out=Image.new('RGB',(256*3,264),(20,20,20));draw=ImageDraw.Draw(out)
    for i,(label,picture)in enumerate(zip(('Current','IRQ gate','Difference'),(*images,diff))):
        draw.text((i*256+4,4),label,fill='white');out.paste(picture,(i*256,24))
    out.save('build/madeline-1226/irq-pixels.png')
    print(json.dumps(dict(bbox=bbox,different_pixels=len(points),first_points=points[:20])),flush=True)

if __name__=='__main__':run()
