"""One temporary panel from five retained, verified native screenshots."""
import base64
import io
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont


def main():
    q=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    rows=q['lives_native_foot']['004351e7f3fa1c60d972c4e081383d8dceb64ac818ac80569dc6ac172d5ceba1']
    names=('MARIO','SMB1 BOWSER','RAPHAEL','VIC VIPER','QUICK MAN')
    out=Image.new('RGB',(1320,232),(20,24,30));draw=ImageDraw.Draw(out)
    draw.text((8,4),'Private build: actual emulator captures',font=ImageFont.load_default(),fill='white')
    for i,name in enumerate(names):
        row=rows[name];assert row['receipt']['menu_foot_pixels']['bounds'][3]==199
        image=Image.open(io.BytesIO(base64.b64decode(row['images'][0]['base64']))).convert('RGB')
        crop=image.crop((96,152,160,200)).resize((256,192),Image.Resampling.NEAREST)
        x=i*264;out.paste(crop,(x+4,20));draw.text((x+8,216),name,font=ImageFont.load_default(),fill='white')
    out.save('build/ui-source-checkpoint-1214/menu-alignment.png')
    print('Five actual foot199/floor-blue captures, one temporary panel; no new emulator captures')


if __name__=='__main__':main()
