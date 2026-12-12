"""DW V3: proven direct reads and a six-cell C51-owned private loan.

The original E125-byte prefix and A102/C38 lifecycle remain byte-literal.
The owned20-byte DW entry maps C51 before its logical CurrentBankC update.
"""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import json

import compose_darkwing_joint_host_v2_1211 as Base
import component_darkwing_six_cell_mixer_1211 as Dw

ROOT,H,off,PARENT,Joint,FF=Base.ROOT,Base.H,Base.off,Base.PARENT,Base.Joint,Base.FF
CORE_BANK,DATA_BANKS=51,(49,50)
OUT=ROOT/'build/darkwing-proven-read-core-1211/receipt.json'
QUALIFIED=False
FROZEN_PROGRAM,FROZEN_PLAN=Base.program,Base.plan


def authority():
    Base.authority()
    assert H(Path(Base.__file__).read_bytes())=='0a59d57e7b1ddd089346c431c2f972c80006a5c667e5815d800e94e698eea19a'
    assert H(Path(Dw.__file__).read_bytes())=='7429f770916f58e421d588e9a8a48e8674a82054415fa51da8dbe08a73c2a80f'
    return Joint.authority()


@lru_cache(None)
def program():
    authority();base=FROZEN_PROGRAM();p=dict(base);dw=Dw.program()
    new='''
lda #$b3
sta $5116
jsr DwLoanBridge
sta CurrentBankC
sta $5116
lda #$e6
sta $5115
rts
'''
    e_source=base['sources']['e'].split('JDwCallBridge:',1)[0]+'JDwCallBridge:'+new
    names=dict(base['symbols'],DwLoanBridge=dw['symbols']['DwLoanBridge'])
    e=Joint.Kirby.V1.assemble(Joint.declarations(names)+e_source,{'JBRIDGE':(0xfd80,145)})
    assert len(e['images']['JBRIDGE'])==145 and e['images']['JBRIDGE'][:125]==base['e']['images']['JBRIDGE'][:125]
    symbols=dict(base['symbols']);symbols.update(e['symbols']);symbols.update({k:v for k,v in dw['symbols'].items()if k.startswith('Dw')or k=='JDwCoreReturn'})
    p.update(dw=dw,e=e,symbols=symbols,sources=dict(base['sources'],e=e_source))
    return p


@lru_cache(None)
def plan():
    authority();p=program();original=FROZEN_PLAN();rows=[]
    for row in original:
        if row['bank']==51 and row['PC']==0xc000:
            blob=p['dw']['images']['DW_CORE'];at=row['offset']
            # The shorter owned core uses the authenticated FF-parent bytes
            # already in V2's row, without consulting an installed image.
            assert len(blob)<=len(row['before'])
            before=row['before'][:len(blob)]
            q=authority();assert any(lo<=at<at+len(blob)<=hi for lo,hi in(r['span']for r in q['packing']['remaining_free_fragments']))
            rows.append(dict(row,before=before,after=blob,role='DW V3 proven-reader core and six-cell loan'))
        elif row['bank']==51 and row['PC']==p['dw']['APIs']['Dispatch']:
            rows.append(dict(row,after=p['dw']['images']['DW_DISPATCH'],role='DW V3 exact relocated Init/Play dispatch vectors'))
        elif row['bank']in Joint.E_BANKS:rows.append(dict(row,after=p['e']['images']['JBRIDGE'],role='literalE125 plus DW-only20B six-cell entry'))
        else:rows.append(dict(row))
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT;image=bytearray(raw)
    for r in plan():
        at=r['offset'];assert raw[at:at+len(r['before'])]==r['before'],r['role'];image[at:at+len(r['after'])]=r['after']
    for name,blob in program()['dw']['images'].items():
        pc=0xc000 if name=='DW_CORE'else program()['dw']['APIs']['Dispatch']
        assert image[off(51,pc):off(51,pc)+len(blob)]==blob,('Complete assembled component publication',name)
    return bytes(image)


def inverse(image):
    image=bytes(image);raw=bytearray(image)
    for r in plan():
        at=r['offset'];assert image[at:at+len(r['after'])]==r['after'];raw[at:at+len(r['before'])]=r['before']
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image;return raw


def parent():
    authority();raw=Joint.ROM.read_bytes();digest=H(raw)
    if digest==FF.PARENT:image=FF.compose(raw)
    elif digest==PARENT:image=raw
    elif digest=='0f1af65a81f7710a4da791ecf8af25fe7f9790a18ce67939c2c6e873aea5541b':image=Base.inverse(raw)
    else:image=inverse(raw)
    assert H(image)==PARENT
    return image


def describe(raw):
    program();plan()
    with patch.object(Base,'program',program),patch.object(Base,'plan',plan),patch.object(Base,'compose',compose),patch.object(Base,'inverse',inverse):
        q=Base.describe(raw)
    p=program();q.update(version='Darkwing host V3',loan_cells=6,loan_ZP=[0xde,0xe4],
        return_source_hook=dict(bank=51,PC=p['symbols']['JDwCoreReturn']),
        old_E125_literal=True,A102_C38_literal=True,
        publication='PhysicalC51 is selected before logicalCurrentBankC; fixed68B IRQ clone remains exact; no nestedNMIclaim.')
    for path in(Path(__file__),Path(Dw.__file__),Path(Dw.Base.__file__),ROOT/'tools/audit/check_darkwing_joint_host_v3_1211.py'):
        if path.exists():q['bindings'][str(path.resolve())]=H(path.read_bytes())
    return q


if __name__=='__main__':
    q=describe(parent());print('DW_V3_HOST '+json.dumps({k:q[k]for k in('candidate_SHA256','assembled','inverse_exact','return_source_hook')},separators=(',',':')),flush=True)
