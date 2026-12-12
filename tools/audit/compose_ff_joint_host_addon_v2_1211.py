"""Memory-only FF addon V2: separate FF transport, original owner fast paths.

Frozen e208 constructor, UI, checker and original source components remain
unchanged. This module replaces only versioned A/E images in its parent709e
journal. No ROM, physical grant, Mesen run or delivery is implied.
"""
from functools import lru_cache
from pathlib import Path

import compose_ff_joint_host_addon_1211 as Base
import optimize_ff_joint_paths_1211 as Fast

FROZEN_PROGRAM,FROZEN_PLAN=Base.program,Base.plan
Joint,Compact,Ui=Base.Joint,Base.Compact,Base.Ui
ROOT,H,off,PARENT=Base.ROOT,Base.H,Base.off,Base.PARENT
CORE_BANK,SCORE_BANK,CORE_TAG,SCORE_TAG=Base.CORE_BANK,Base.SCORE_BANK,Base.CORE_TAG,Base.SCORE_TAG
OUT=ROOT/'build/ff-joint-host-addon-v2-1211/receipt.json'
QUALIFIED=False


def authority():
    assert H(Path(Base.__file__).read_bytes())=='36ed773840ae60e23a349e1b45ae68a8a1b8e47840b57705557d9aa700369801'
    assert H(Path(Ui.__file__).read_bytes())=='3fa9f4cec74f160d187528dbf70811996de0614c718044e304000eb1b4c2c05f'
    return Base.authority()


@lru_cache(None)
def program():
    authority();p=dict(FROZEN_PROGRAM());old=p['old'];s=dict(old['symbols'])
    e_source=Fast.transport(Joint.E_SOURCE,Base.one,CORE_TAG,SCORE_TAG)
    e=Joint.Kirby.V1.assemble(Joint.declarations(s)+e_source,{'JBRIDGE':(0xfd80,0xfe11-0xfd80)})
    original=old['e']['images']['JBRIDGE'];image=e['images']['JBRIDGE']
    assert image[:len(original)]==original and len(image)==len(original)+20
    assert e['symbols']['JFinish']==old['symbols']['JFinish']
    a_source=Fast.transform(p,Base.one);ac=dict(s);ac.update(e['symbols'])
    a=Joint.Kirby.V1.assemble(Joint.declarations(ac)+a_source,{'JENTRY':(0xb800,0x90),'JPRE':(0xb890,0x429),'JUNIVERSAL':(0xbcb9,0xa7),'JSTATUS':(0xbd60,0xc000-0xbd60)})
    symbols=dict(p['symbols']);symbols.update(e['symbols']);symbols.update(a['symbols'])
    p.update(a=a,e=e,symbols=symbols,sources=dict(p['sources'],a=a_source,e=e_source))
    return p


@lru_cache(None)
def plan():
    authority();p=program();rows=[dict(r)for r in FROZEN_PLAN()if r['bank']!=102 and r['bank']not in Joint.E_BANKS]
    joint=Joint.plan()
    def before(bank,pc,size):
        at=off(bank,pc)
        if bank in Joint.E_BANKS:
            r=next(r for r in joint if r['bank']==bank and len(r['after'])==8192)
            return r['after'][pc&8191:(pc&8191)+size]
        data=bytearray(Joint.source_music(at,size))
        for r in joint:
            lo,hi=max(at,r['offset']),min(at+size,r['offset']+len(r['after']))
            if lo<hi:data[lo-at:hi-at]=r['after'][lo-r['offset']:hi-r['offset']]
        return bytes(data)
    def add(bank,pc,data,role):
        previous=before(bank,pc,len(data))
        if previous!=data:rows.append(dict(bank=bank,PC=pc,offset=off(bank,pc),before=previous,after=bytes(data),role=role,source_pool=False))
    for name,data in p['a']['images'].items():
        pc=next(r['pc']for r in p['a']['instructions']if r['segment']==name)
        assert 0xb800<=pc<pc+len(data)<=0xc000
        add(102,pc,data,'V2 original-owner fast paths '+name)
    for bank in Joint.E_BANKS:add(bank,0xfd80,p['e']['images']['JBRIDGE'],'literal old transport plus FF-only20B entry')
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT;image=bytearray(raw)
    for r in plan():
        at=r['offset'];assert raw[at:at+len(r['before'])]==r['before'];image[at:at+len(r['after'])]=r['after']
    return bytes(image)


def inverse(image):
    image=bytes(image);raw=bytearray(image)
    for r in plan():
        at=r['offset'];assert image[at:at+len(r['after'])]==r['after'];raw[at:at+len(r['before'])]=r['before']
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    authority();raw=Joint.ROM.read_bytes()
    if H(raw)==Joint.PARENT:image=Joint.compose(raw)
    elif H(raw)==PARENT:image=raw;assert H(Joint.inverse(raw))==Joint.PARENT
    else:image=inverse(raw)
    assert H(image)==PARENT;return image


def describe(raw):
    # Reuse the frozen description/protection predicates with these APIs.
    from unittest.mock import patch
    program();plan() # Resolve frozen inputs before temporarily binding the APIs.
    with patch.object(Base,'program',program),patch.object(Base,'plan',plan),patch.object(Base,'compose',compose),patch.object(Base,'inverse',inverse):
        q=Base.describe(raw)
    for path in(Path(__file__),Path(Fast.__file__),ROOT/'tools/audit/check_ff_joint_host_addon_v2_1211.py'):
        q['bindings'][str(path.resolve())]=H(path.read_bytes())
    q['version']='FF addon V2';q['old_owner_E_transport_literal']=True;q['old_parent_JFinish_and_F069_literal']=True
    q['callback_contract']+=' FF Init/Play alone call appended JFfCallBridge; old JCallBridge is literal parent.'
    return q
