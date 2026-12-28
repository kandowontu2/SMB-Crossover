"""Resolve recorded menu bodies into P2's one 1 KiB window in memory.

Only exact 8x16 bitmap matches are eligible. No ROM writes or new page
allocations. This is a pose input for renderer work, not a playability test.
"""
from collections import defaultdict
from pathlib import Path
import json

def compile_poses(image):
    from coop_menu_matrix import PARTNERS
    data=json.loads(Path('docs/qa/coop-partner-previews.json').read_text())
    assert data['candidate_SHA256']=='899f7ff5b7bcfd43ad4daf6b7dc91191ba53c82265b8e511dac13d74714a3f59'
    chr_data=image[16+128*8192:]
    assert len(chr_data)==1024*1024
    def tile(page,index):
        p=page*1024+(index&62)*16
        return chr_data[p:p+32]
    lookup=defaultdict(dict)
    for page in range(1024):
        for index in range(0,64,2):
            lookup[tile(page,index)][page]=index
    resolved={}
    split={}
    for name,preview in data['rows'].items():
        if name in PARTNERS:continue
        parts=preview['pieces']
        pages=preview['pages']
        def source(t):
            return pages[(t>>6)+4*(t&1)]
        used={source(t) for _,t,_,_ in parts}
        choices=set.intersection(*(set(lookup[tile(source(t),t)]) for _,t,_,_ in parts))
        if not choices:
            split[name]=sorted(used)
            continue
        page=min(choices & used or choices)
        left=min(x for _,_,_,x in parts)
        right=max(x+8 for _,_,_,x in parts)
        origin=(left+right)//2-8
        feet=max(y for y,_,_,_ in parts)
        packed=bytearray((page&255,((page>>8)<<6)|len(parts)))
        for y,t,attr,x in parts:
            bits=tile(source(t),t)
            offset=t&62 if source(t)==page else lookup[bits][page]
            assert not attr&28 and 0<=feet-y<64 and -128<=x-origin<128
            packed.extend((offset|(attr&192)|((attr>>5)&1), (feet-y)|((attr&3)<<6), (x-origin)&255))
        # Decode as slot 7 and compare every source pixel and attribute.
        for i,(y,t,attr,x) in enumerate(parts):
            code,dy,dx=packed[2+3*i:5+3*i]
            assert tile(packed[0]+256*(packed[1]>>6),code|193)==tile(source(t),t)
            assert (code&192)|((code&1)<<5)|(dy>>6)==attr
            assert feet-(dy&63)==y and (origin+dx)&255==x
        resolved[name]=bytes(packed)
    return resolved,split
