"""Fast original DW host on FF46a3; dual score windows only inside DW APIs.

The b527 host stays frozen. Its A/C38/type/cue/lifecycle bytes are reused
literally. Only C51, raw49's IRQ prefix and the DW-only initial A view change.
"""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import json

import compose_darkwing_joint_host_1211 as Base
import component_darkwing_dual_window_mixer_1211 as Dw

ROOT,H,off,PARENT,Joint,FF=Base.ROOT,Base.H,Base.off,Base.PARENT,Base.Joint,Base.FF
CORE_BANK,DATA_BANKS=51,(49,50)
OUT=ROOT/'build/darkwing-joint-host-v2-1211/receipt.json'
QUALIFIED=False
FROZEN_PROGRAM,FROZEN_PLAN=Base.program,Base.plan


def authority():
    Base.authority()
    assert H(Path(Base.__file__).read_bytes())=='69fb1bbecd1c84bcf9b84f3282a5842f91cfd60c5676ef28f3f41771830810ec'
    assert H(Path(Dw.__file__).read_bytes())=='cf382750219c091baca24e4839fcd027212f0bead9e70fb5e78087ba371ae7a1'
    return Joint.authority()


@lru_cache(None)
def program():
    authority();base=FROZEN_PROGRAM();p=dict(base);dw=Dw.program()
    before='JDwCallBridge:\nlda CurrentBankC\npha\nlda #$b3\nsta CurrentBankC\nsta $5116\nlda #$b1'
    after=before[:-2]+'b2'
    e_source=FF.Base.one(base['sources']['e'],before,after)
    e=Joint.Kirby.V1.assemble(Joint.declarations(base['symbols'])+e_source,{'JBRIDGE':(0xfd80,145)})
    assert len(e['images']['JBRIDGE'])==145 and e['images']['JBRIDGE'][:125]==base['e']['images']['JBRIDGE'][:125]
    assert e['symbols']['JDwCallBridge']==base['symbols']['JDwCallBridge']
    head=dw['symbols']['DwOriginalHead']-0xc000
    assert len(dw['fixed_irq'])==68 and dw['raw49']==dw['fixed_irq']+dw['source_payload'][68:8192]
    assert dw['images']['DW_CORE'][head:head+68]==dw['source_payload'][:68]
    assert dw['raw50']==dw['source_payload'][8192:]
    symbols=dict(base['symbols']);symbols.update(e['symbols']);symbols.update({k:v for k,v in dw['symbols'].items()if k.startswith('Dw')})
    p.update(dw=dw,e=e,symbols=symbols,sources=dict(base['sources'],e=e_source))
    return p


@lru_cache(None)
def plan():
    q=authority();p=program();original=FROZEN_PLAN();rows=[dict(r)for r in original if r['bank']not in(49,51,*Joint.E_BANKS)]
    parent_rows=(*Joint.plan(),*Base.FROZEN_FF_PLAN())
    def before(bank,pc,size):
        at=off(bank,pc);data=bytearray(Joint.source_music(at,size))
        for r in parent_rows:
            lo,hi=max(at,r['offset']),min(at+size,r['offset']+len(r['after']))
            if lo<hi:data[lo-at:hi-at]=r['after'][lo-r['offset']:hi-r['offset']]
        return bytes(data)
    def add(bank,pc,data,role):
        at=off(bank,pc);data=bytes(data)
        assert any(lo<=at<at+len(data)<=hi for lo,hi in(r['span']for r in q['packing']['remaining_free_fragments']))
        rows.append(dict(bank=bank,PC=pc,offset=at,before=before(bank,pc,len(data)),after=data,role=role,source_pool=True))
    add(49,0xa000,p['dw']['raw49'],'raw49 exactIRQ68 plus literal original payload tail')
    for name,data in p['dw']['images'].items():
        pc=0xc000 if name=='DW_CORE'else Joint.program()['symbols']['JDispatch']
        add(51,pc,data,'fast '+name)
    for bank in Joint.E_BANKS:
        old=next(r for r in original if r['bank']==bank)
        rows.append(dict(old,after=p['e']['images']['JBRIDGE'],role='literal125B parent plus DW initialA50 entry'))
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT;image=bytearray(raw)
    for r in plan():
        at=r['offset'];assert raw[at:at+len(r['before'])]==r['before'],r['role'];image[at:at+len(r['after'])]=r['after']
    return bytes(image)


def inverse(image):
    image=bytes(image);raw=bytearray(image)
    for r in plan():
        at=r['offset'];assert image[at:at+len(r['after'])]==r['after'];raw[at:at+len(r['before'])]=r['before']
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image;return raw


def parent():
    authority();raw=Joint.ROM.read_bytes()
    if H(raw)==FF.PARENT:image=FF.compose(raw)
    elif H(raw)==PARENT:image=raw;assert H(FF.inverse(raw))==FF.PARENT
    else:image=inverse(raw)
    assert H(image)==PARENT;return image


def describe(raw):
    program();plan()
    with patch.object(Base,'program',program),patch.object(Base,'plan',plan),patch.object(Base,'compose',compose),patch.object(Base,'inverse',inverse):
        q=Base.describe(raw)
    p=program();image=compose(raw);at=off(126,0x8000)
    assert image[at:at+8192]==raw[at:at+8192]
    assert p['dw']['fixed_irq']==raw[at:at+68]
    q.update(version='Darkwing host V2',temporary_lower_bank=49,normal_lower_bank=126,entry_A_bank=50,
        pointer_ZP=p['dw']['pointer_ZP'],original_head_retained_C=[p['dw']['symbols']['DwOriginalHead'],p['dw']['symbols']['DwOriginalHead']+68],
        IRQ_clone_SHA256=H(p['dw']['fixed_irq']),lower126_literal=True,
        bank_lifetime='DW APIs publish5114B1/5115B2; publish5114FE before every return. Actual IRQ/5114domain remains separate qualification.')
    for path in(Path(__file__),Path(Dw.__file__),ROOT/'tools/audit/check_darkwing_joint_host_v2_1211.py'):
        if path.exists():q['bindings'][str(path.resolve())]=H(path.read_bytes())
    return q


if __name__=='__main__':
    q=describe(parent());OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('DW_FAST_HOST '+json.dumps({k:q[k]for k in('candidate_SHA256','assembled','inverse_exact')},separators=(',',':')),flush=True)
