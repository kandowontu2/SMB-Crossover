"""FF-only transport over frozen TMNT joint0ccae; no image writer.

Current readers preserve E3/E4 locally. Echo the original14 JZpImage writes,
but do not borrow caller DE..EB or move unused loan bytes through the stack.
"""
from functools import lru_cache
from pathlib import Path
import json

import compose_tmnt_joint_1212 as Base
import compose_ff_class_music_1211 as FF

ROOT,H,off,ROM=Base.ROOT,Base.H,Base.off,Base.ROM
PARENT='0ccae9e2db61ea462ff40cb7136fb21a31d7d830ce50cf797d3374e3b6f9b144'


@lru_cache(None)
def program():
    ff=FF.program();s=ff['symbols'];core=ff['core']['symbols']
    proof=json.loads((ROOT/'docs/qa/ff-space-1212.json').read_bytes())
    assert proof['passed'] and proof['FF_mounts'][0]['SHA256']==H(ff['core']['images']['FF_CORE'])
    start=ff['selector_pc']+len(ff['selector']['images']['FF_CLASS'])
    assert start==0xc7bb
    e=ff['e'];instructions=e['instructions']
    entry=s['JFfCallBridge']
    hook=next(r for r in instructions if r['pc']>=entry and r['op']=='JMP')
    assert hook['operand']==s['JFfBorrowStart']
    branch=next(r for r in instructions if r['op']=='BNE' and r['operand']==s['JRestore'])
    tail=branch['pc']+2
    expected=bytes.fromhex('68')+b'\x8d'+s['CurrentBankC'].to_bytes(2,'little')+bytes.fromhex('8d1651a9e68d155160')
    assert bytes(e['images']['JBRIDGE'][tail-0xfd80:tail-0xfd80+len(expected)])==expected
    source=f'''.setcpu "6502"
FfHostDispatch=${core['FfHostDispatch']:04x}
JZpImage=${s['JZpImage']:04x}
FfTransportBankReturn=${tail:04x}
.segment "FF_TRANSPORT"
FfTransport:
jsr FfHostDispatch
FfTransportCoreReturn:
ldx #0
FfTransportEcho:
lda JZpImage,x
sta JZpImage,x
inx
cpx #14
bne FfTransportEcho
lda $eb
cpx #14
jmp FfTransportBankReturn
'''
    a=FF.Core.assemble(source,{'FF_TRANSPORT':(start,0xc800-start)})
    blob=a['images']['FF_TRANSPORT'];assert len(blob)==23
    at=off(47,start)
    free=FF.Parent.authority()['packing']['remaining_free_fragments']
    assert any(lo<=at<at+len(blob)<=hi for lo,hi in(r['span'] for r in free))
    before=FF.Joint.source_music(at,len(blob))
    rows=[dict(bank=47,PC=start,offset=at,before=before,after=bytes(blob),role='FF private transport;14 literal image echoes')]
    for bank in FF.Joint.E_BANKS:
        rows.append(dict(bank=bank,PC=hook['pc'],offset=off(bank,hook['pc']),
                         before=b'\x4c'+s['JFfBorrowStart'].to_bytes(2,'little'),
                         after=b'\x4c'+start.to_bytes(2,'little'),role='FF-only final bridge JMP'))
    rows.sort(key=lambda r:r['offset'])
    assert all(x['offset']+len(x['after'])<=y['offset'] for x,y in zip(rows,rows[1:]))
    return dict(a,source=source,symbols=dict(a['symbols'],JFfCallBridge=entry,FfBankReturn=tail),ff=ff,
                records=tuple(rows),hook_PC=hook['pc'],E_banks=FF.Joint.E_BANKS,
                funding=dict(bank=47,C=[start,start+len(blob)],source_pool_preimage_SHA256=H(before)),
                preserved_A102=True,preserved_E43=True,expected_saving=385)


def plan(raw):
    assert H(raw)==PARENT
    rows=program()['records']
    for r in rows:
        at=r['offset'];assert raw[at:at+len(r['before'])]==r['before'],(r['bank'],hex(r['PC']))
    return rows


def apply(raw,rows,undo=False):
    image=bytearray(raw)
    for r in rows:
        before,after=(r['after'],r['before']) if undo else (r['before'],r['after'])
        at=r['offset'];assert image[at:at+len(before)]==before
        image[at:at+len(after)]=after
    return bytes(image)


def compose(raw):
    return apply(raw,plan(raw))


def inverse(image):
    raw=apply(image,program()['records'],True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    if H(raw)==PARENT:return raw
    if H(raw)==Base.PARENT:
        image=Base.compose(raw);assert H(image)==PARENT;return image
    return inverse(raw)
