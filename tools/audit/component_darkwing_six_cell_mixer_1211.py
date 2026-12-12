"""Append a six-cell private loan to the frozen proven-reader DW core."""
from functools import lru_cache
from pathlib import Path

import component_darkwing_proven_read_mixer_1211 as Base

D,Joint,ROOT,H=Base.D,Base.Joint,Base.ROOT,Base.H
BASE_SHA='d66e5bf966b4ce2838eb25fd640d5f6e790b52c32cecf54fb094674446340356'
LOAN_CELLS=6
BRIDGE='''
DwLoanBridge:
 lda CurrentBankC
 pha
 lda #$b3
 sta CurrentBankC
 ldx #5
DwBorrowSix:
 lda $de,x
 pha
 lda JZpImage,x
 sta $de,x
 dex
 bpl DwBorrowSix
 jsr DwHostDispatch
JDwCoreReturn:
 ldx #0
DwRestoreSix:
 lda $de,x
 sta JZpImage,x
 pla
 sta $de,x
 inx
 cpx #6
 bne DwRestoreSix
 pla
 ldx #14
 rts
'''


@lru_cache(None)
def program():
    assert H(Path(Base.__file__).read_bytes())==BASE_SHA
    base=Base.program();body=base['source']+BRIDGE
    where=base['APIs']['Dispatch']
    dispatch=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    tail='.segment "DW_DISPATCH"\nDwHostDispatch:'+dispatch.replace('JCallHi','DwCallHi').replace('JCallLo','DwCallLo')
    tail+='DwCallLo:\n.byte 0,0,0,0,0,0,<(DwNativeInit-1),<(DwNativePlay-1)\n'
    tail+='DwCallHi:\n.byte 0,0,0,0,0,0,>(DwNativeInit-1),>(DwNativePlay-1)\n'
    names=('JMode','JParam','GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask','CurrentBankC','JZpImage')
    p=D.assemble(Joint.declarations({name:base['fields'][name]for name in names})+body+tail,
        {'DW_CORE':(0xc000,where-0xc000),'DW_DISPATCH':(where,128)})
    for key,value in base.items():
        if key not in p:p[key]=value
    p.update(source=body,loan_cells=LOAN_CELLS,
        APIs=dict(base['APIs'],LoanBridge=p['symbols']['DwLoanBridge'],CoreReturn=p['symbols']['JDwCoreReturn']))
    assert p['images']['DW_CORE'][:len(base['images']['DW_CORE'])]==base['images']['DW_CORE']
    assert p['images']['DW_DISPATCH']==base['images']['DW_DISPATCH']
    assert p['symbols']['DwLoanBridge']==0xc000+len(base['images']['DW_CORE'])
    assert len(p['images']['DW_CORE'])<0xd3ff-0xc000
    return p
