"""One temporary contact sheet from retained native menu images, no new captures."""
import base64
import io
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont


def main():
    sha='a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8'
    q=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    rows=q['lives_native'][sha];assert len(rows)==101
    canvas=Image.new('RGB',(1664,1950),(20,24,30));draw=ImageDraw.Draw(canvas)
    font=ImageFont.load_default()
    for i,(name,row)in enumerate(rows.items()):
        image=Image.open(io.BytesIO(base64.b64decode(row['images'][0]['base64']))).convert('RGB')
        crop=image.crop((96,140,192,200)).resize((192,120),Image.Resampling.NEAREST)
        x,y=(i%8)*208,(i//8)*150;canvas.paste(crop,(x+8,y))
        draw.text((x+5,y+123),f'{i:03d} {name}',font=font,fill=(245,245,245))
    canvas.save('build/ui-source-checkpoint-1214/roster-facing.png')
    print('Rendered101 retained portraits into one temporary PNG; no new emulator capture')


if __name__=='__main__':main()
