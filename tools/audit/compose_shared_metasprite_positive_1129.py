"""069a shared renderer with exact positive and negative Y fast paths.

Both signed Y paths compare their adjusted high byte directly with zero.
The shared rare clipped-cell path repairs overflow from native Yhi bit6.
The cold loop arrangement preserves the common X-sign branch's CPU page.
"""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from unittest.mock import patch

import compose_shared_metasprite_loop_1129 as Base
import compose_shared_metasprite_reflow_1129 as Reflow

PARENT=Base.PARENT
CANDIDATE='0ab2617295f0c4865f2857453348daae8806c4077a6517e17aea109862ffcf6d'
REFLOW_SOURCE='748522bbc17e6ce9e10c96a5712684fa627fbbc936063cdc1c5da1420df3ee4b'
H=lambda b:sha256(b).hexdigest()


def worker():
    source=Path(Reflow.__file__).read_bytes()
    assert H(source)==REFLOW_SOURCE
    function=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='worker')
    text=next(ast.literal_eval(n.value)for n in function.body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name)and t.id=='text'for t in n.targets))
    edits=(
        (' adc #$fe\n beq ContinueY\n cmp #$7f\n bne Skip3\n clv\n beq Skip3',
         ' adc #$fe\n beq ContinueY\n bne YClipFlags'),
        (' adc #0\n cmp #1\n bne Skip3',' adc #$ff\n bne YClipFlags'),
        ('Skip4:\n dey\nSkip3:',
         'YClipFlags:\n cmp #$7f\n bne Skip3\n bit $0a\n bcs Skip3\nSkip4:\n dey\nSkip3:'),
    )
    for before,after in edits:
        assert text.count(before)==1
        text=text.replace(before,after,1)
    code,labels=Base.Asm.assemble(text,Base.START,{'PaletteMask':Base.END-1})
    assert len(code)==len(Base.OLD)-1
    code+=b'\x20'
    x_branch=labels['RenderLoop']+3
    y_branch=labels['ContinueX']+4
    assert (x_branch+2)//256==labels['PositiveX']//256
    assert (y_branch+2)//256==labels['PositiveY']//256
    return code,labels,dict(bytes=len(code),worker_SHA256=H(code),source_SHA256=H(text.encode()),
        labels=labels,new_RAM=0,new_PRG_or_CHR_bytes=0,
        positive_X_BPL_PC=x_branch,positive_X_BPL_no_page_cross=True,
        positive_Y_BPL_PC=y_branch,positive_Y_BPL_no_page_cross=True,
        positive_Y_saving=2,negative_Y_saving=2,header_saving=1,nonrotated_return_saving=2,
        full_V_overflow_preserved=True,
        V_proof={'positive_adjusted_7F':{'Yhi7F_low_carry1':'oldV1; BIT Yhi sets1',
            'Yhi80_low_carry0':'oldV0; BIT Yhi clears0'},
            'negative_adjusted_7F':{'Yhi80_low_carry1':'oldV0; BIT Yhi clears0',
            'Yhi81_low_carry0':'oldV0; BIT Yhi clears0'},
            'other_adjusted_values':'adjusted operation already has original V',
            'NZC_at_rare_handler':'overwritten by clip DEY/LDA F8, next CLC or final SEC'},
        source=text)


def transform(raw,reverse=False):
    new=worker()[0]
    before,after=(new,Base.OLD)if reverse else(Base.OLD,new)
    assert len(raw)==2097168 and raw[Base.OFFSET:Base.OFFSET+len(before)]==before
    return raw[:Base.OFFSET]+after+raw[Base.OFFSET+len(before):]


def compose(raw):
    assert H(raw)==PARENT
    image=transform(raw)
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    raw=transform(image,True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def additional_checks(parent,image):
    hist=Counter();groups=Counter();worst=[]
    def pair(group,options,record=None):
        if record is None:
            a,b=Base.fixture(parent,**options),Base.fixture(image,**options)
        else:
            class Packet(Base.Memory):
                def __setitem__(self,key,value):
                    if isinstance(key,slice)and key.start==0x8000:value=record+value[len(record):]
                    return super().__setitem__(key,value)
            with patch.object(Base,'Memory',Packet):
                a,b=Base.fixture(parent,**options),Base.fixture(image,**options)
        for field in('regs','OAM','scratch','cursor','writes'):
            assert a[field]==b[field],(group,options,field,a[field],b[field])
        saved=a['cycles']-b['cycles'];hist[saved]+=1;groups[group]+=1
        if saved<0 and len(worst)<12:worst.append(dict(group=group,options=options,saved=saved))
    for count in(1,2,4,8,16,31,63):
        for yh in(0,1,2,127,128,129,255):
            for dy in(0,1,127,128,255):
                for active in(0,1):pair('repeated_clipped_or_visible',
                    dict(count=count,yh=yh,dy=dy,active=active,rotation=252))
    rng=random.Random(1129)
    for i in range(2048):
        count=rng.choice((2,3,4,7,8,16,24,31,63))
        record=bytes((count*4,))+bytes(rng.randrange(256)for _ in range(count*4))
        pair('mixed_in_memory_records',dict(count=count,x=rng.randrange(256),
            xh=rng.choice((0,1,255,127,128)),y=rng.randrange(256),
            yh=rng.choice((0,1,2,127,128,129,255)),active=rng.randrange(2),
            rotation=rng.randrange(256),attr=rng.randrange(256),flags=rng.randrange(256)),record)
    return dict(passed=True,cases=dict(groups),total_cases=sum(groups.values()),
        saved_cycle_histogram=dict(sorted(hist.items())),regressions=worst,
        fixtures_in_memory=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    parent=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=compose(parent)
    with patch.object(Base,'inverse',inverse):proof=Base.check(parent,image)
    proof['additional']=additional_checks(parent,image)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),base_check_source_SHA256=H(Path(Base.__file__).read_bytes()),
        reflow_source_SHA256=REFLOW_SOURCE,native_worker=worker()[2],
        patch=dict(physical_PRG=Base.BANK,CPU_half_open=[Base.START,Base.END],
            file_offset=Base.OFFSET,before=Base.OLD.hex(),after=worker()[0].hex()),
        outputs=2,installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHARED_RENDERER_POSITIVE '+json.dumps({k:v for k,v in proof.items()if k not in('native_worker','patch')}),flush=True)
