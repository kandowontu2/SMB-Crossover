"""Conditional actual-tag Ryu core and private14-cell C-bank bridge.

The bridge is colocated at CC13 so the accepted DW E transport is literal:
Ryu calls its FDFF interior STA5116 entry withA=B7. No host or bank grant.
"""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

import component_ryu_real_mixer_1211 as Base

D,Joint,ROOT,H=Base.D,Base.Joint,Base.ROOT,Base.H
BASE_SHA='d71fc7a01f49d7b99b4faaa9671cf4471314076c42f5b5d217d63964b41a5957'
RAW_TAGS=(0xb5,0xb6)
CORE_TAG=0xb7
FROZEN_FAST=Base.F.program
LOAN='''
.segment "RY_LOAN"
RyLoanBridge:
 lda CurrentBankC
 pha
 lda #$b7
 sta CurrentBankC
 ldx #13
RyBorrowFourteen:
 lda $de,x
 pha
 lda JZpImage,x
 sta $de,x
 dex
 bpl RyBorrowFourteen
 jsr RyHostDispatch
JRyCoreReturn:
 ldx #0
RyRestoreFourteen:
 lda $de,x
 sta JZpImage,x
 pla
 sta $de,x
 inx
 cpx #14
 bne RyRestoreFourteen
 pla
 ldx #14
 rts
'''


@lru_cache(None)
def program():
    assert H(Path(Base.__file__).read_bytes())==BASE_SHA
    with patch.object(Base.F,'program',lambda:FROZEN_FAST(RAW_TAGS)):
        base=Base.program.__wrapped__()
    body=base['source']+LOAN
    dispatch=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    tail='.segment "RY_DISPATCH"\nRyHostDispatch:'+dispatch.replace('JCallHi','RyCallHi').replace('JCallLo','RyCallLo')
    tail+='RyCallLo:\n.byte 0,0,0,0,0,0,<(RyNativeInit-1),<(RyNativePlay-1)\n'
    tail+='RyCallHi:\n.byte 0,0,0,0,0,0,>(RyNativeInit-1),>(RyNativePlay-1)\n'
    names=('JMode','JParam','CurrentBankC','JZpImage','GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')
    host=Joint.symbols()
    p=D.assemble(Joint.declarations({name:host[name]for name in names})+body+tail,
        {'RY_CORE':(0xc000,0xcc13-0xc000),'RY_LOAN':(0xcc13,0xcee2-0xcc13),'RY_DISPATCH':(0xcee2,128)})
    for key,value in base.items():
        if key not in p:p[key]=value
    p.update(source=body,host_fields=host,
        APIs=dict(base['APIs'],LoanBridge=p['symbols']['RyLoanBridge'],CoreReturn=p['symbols']['JRyCoreReturn'],Dispatch=p['symbols']['RyHostDispatch']))
    assert p['images']['RY_CORE']==base['images']['RY_CORE']
    assert p['symbols']['RyLoanBridge']==0xcc13 and p['symbols']['RyHostDispatch']==0xcee2
    assert len(p['images']['RY_LOAN'])==44 and len(p['images']['RY_DISPATCH'])==50
    assert p['tags']==RAW_TAGS
    return p
