"""Locate the actual WORLD text in existing lives PNGs, without new captures."""
import base64
import io
import json
import argparse
from collections import Counter
from pathlib import Path
from PIL import Image


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--image',default='a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8')
    parser.add_argument('--bucket',default='lives_native',choices=('lives_native','lives_native_transitions','lives_native_settled','lives_native_foot'))
    parser.add_argument('--require-correct',action='store_true')
    args=parser.parse_args()
    path=Path('build/global-lag-1214/dispatch.json')
    q=json.loads(path.read_bytes())
    parent=args.image
    rows=q[args.bucket][parent]
    def load(row,index=1):return Image.open(io.BytesIO(base64.b64decode(row['images'][index]['base64']))).convert('RGB')
    def colors(image):
        counts=Counter(image.getdata());background=counts.most_common(1)[0][0]
        return sorted(c for c in counts if c!=background and max(c)>12 and min(c)<240)
    baseline=q['lives_native']['a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8']['MARIO']
    reference=load(baseline).crop((88,80,128,88)).tobytes()
    assert len(set(reference))>1
    result={}
    for name,row in rows.items():
        image=load(row)
        ys=[y for y in range(233)if image.crop((88,y,128,y+8)).tobytes()==reference]
        menu_colors=colors(load(row,0).crop((96,152,128,196)))
        lives_colors=colors(image.crop((96,72,128,125)))
        result[name]=dict(WORLD_y=ys,expected_y=80,correct=ys==[80],image_SHA256=row['images'][1]['SHA256'],
            menu_colors=menu_colors,lives_colors=lives_colors,palette_subset=set(lives_colors)<=set(menu_colors))
    if args.bucket=='lives_native':q.setdefault('lives_native_layout_pixels',{})[parent]=result
    else:q.setdefault('lives_native_layout_pixels_current',{}).setdefault(parent,{})[args.bucket]=result
    path.write_text(json.dumps(q))
    print(json.dumps(dict(checked=len(result),wrong={n:r['WORLD_y']for n,r in result.items()if not r['correct']},
        palette_review={n:[r['menu_colors'],r['lives_colors']]for n,r in result.items()if not r['palette_subset']})))
    if args.require_correct:assert result and all(r['correct']for r in result.values()),'Lives WORLD position differs from the native y80 layout'


if __name__=='__main__':main()
