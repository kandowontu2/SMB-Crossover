"""Memory-only NMI FIFO bridge funding inside the owned C116 pre-guard.

No installed ROM, source composer, allocation receipt or shared continuation
is changed. One aggregate result is the only generated file.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from py65.devices.mpu6502 import MPU
import compose_menu_nmi_header_1215 as C
import qualify_menu_nmi_header_transport_1215 as T

H=lambda b:sha256(b).hexdigest()


def source(short=(),extent=False):
    text,branches=C.pre_source(short)
    lo=text.index('\nCancel:\n');hi=text.index('\nPreEnd:\n')
    cancel=text[lo:hi]
    text=text[:lo]+'\nFinalCancel:\njmp Cancel\n'+text[hi:]
    at=text.index('\nDeferFull:\n');text=text[:at]+cancel+text[at:]
    if extent:
        old='Source91:\nbcc ExtentChecked\nSource92:\nbeq ExtentChecked\nSource93:\njmp Cancel\nExtentChecked:'
        new='Source91:\nbcc ExtentChecked\nSource92:\nbne Cancel\nSource93:\nExtentChecked:'
        assert text.count(old)==1;text=text.replace(old,new)
    return text,branches


def funding(extent=False):
    compiler=C.assembler();short=set()
    for _ in range(20):
        text,branches=source(short,extent)
        p=compiler.assemble(text,{'PRE':(C.PRE,512)})
        added={i for i,mn,target in branches if -128<=p['symbols'][target]-p['symbols'][f'Long{i}']-2<=127}
        if added<=short:break
        short|=added
    else:raise AssertionError('branch convergence')
    assert len(p['images']['PRE'])<=328
    return dict(code=p['images']['PRE'],source=text,symbols=p['symbols'],instructions=p['instructions'],short=sorted(short))


def compact(raw,extent=False):
    p=C.program();f=funding(extent)
    old=(p['code']+p['header']).ljust(328,b'\xea')
    at=C.off(116,C.PRE);assert raw[at:at+328]==old
    assert C.PRE+len(f['code'])<=p['helper']
    new=f['code'].ljust(p['helper']-C.PRE,b'\xea')+p['header']
    new=new.ljust(328,b'\xea');result=bytearray(raw);result[at:at+328]=new
    assert result[C.off(116,p['helper']):C.off(116,p['helper'])+19]==p['header']
    return bytes(result),f


def closure(f,extent=False):
    """Exact relocated semantic instructions and all original branch targets.

    Only two new, flag-transparent jumps are allowed: original fallthrough at
    the guard's tail and, optionally, moving Native beside Cancel.
    """
    old=C.assembler().assemble(C.program()['original_source'],{'PRE':(C.PRE,328)})
    oldheads={r['pc']:r for r in old['instructions']};newheads={r['pc']:r for r in f['instructions']}
    mapping={v:f['symbols'][k]for k,v in old['symbols'].items()if k.startswith('Source')or k in('Pre','Native','Pending','FullControl','FullGeneral','AttrControl','DeferFull','Attr','ExtentChecked','DeferAttr','AfterPrefix','Cancel','PreEnd')}
    _,branches=C.pre_source();long={i:(mn,target)for i,mn,target in branches}
    checks=0
    for name,pc in old['symbols'].items():
        if not name.startswith('Source'):continue
        i=int(name[6:]);a=oldheads[pc];b=newheads[f['symbols'][name]]
        if extent and i in(92,93):
            if i==92:
                assert a['op']=='BEQ'and a['operand']==old['symbols']['ExtentChecked']
                assert b['op']=='BNE'and b['operand']==f['symbols']['Cancel']
            else:
                assert a['op']=='JMP'and a['operand']==old['symbols']['Cancel']
                assert f['symbols'][name]==f['symbols']['ExtentChecked']
        elif i in long:
            mn,target=long[i];dest=f['symbols'][target]
            if b['op']=='B'+mn[1:].upper():assert b['operand']==dest
            else:assert b['op']==C.INVERSE[mn].upper()and newheads[b['pc']+2]['op']=='JMP'and newheads[b['pc']+2]['operand']==dest
        else:
            assert(a['op'],a['mode'])==(b['op'],b['mode']),(name,a,b)
            expected=mapping.get(a['operand'],a['operand'])if a['op']in('JMP','JSR')or a['mode']=='rel'else a['operand']
            assert b['operand']==expected,(name,a,b,expected)
        checks+=1
    return dict(passed=True,semantic_instruction_checks=checks,all_original_branches_retargeted=True,
        change='Cancel moved immediately after AttrControl; original tail now JMP Cancel.',
        extent_branch_truth_table=([dict(C=carry,Z=zero,old='ExtentChecked'if not carry or zero else'Cancel',new='ExtentChecked'if not carry or zero else'Cancel')for carry in(0,1)for zero in(0,1)]if extent else None),
        limit='CFG operand correspondence plus CPU controls; no interrupt timing or installed/native claim.')


def bridge_fit(f):
    # Layout only. Root owns the actual RAM1 leaf and lifetime closure.
    text='''
Bridge:
php
lda $6002
cmp #16
bne BridgeDone
lda $7da1
pha
lda #1
sta $5115
lda $bfcb
cmp #1
bne Restore
jsr $b800
Restore:
pla
sta $5115
BridgeDone:
plp
'''
    combined=f['source'].replace('Pre:\n',text+'Pre:\n',1)
    p=C.assembler().assemble(combined,{'PRE':(C.PRE,307)})
    assert p['symbols']['Pre']-p['symbols']['Bridge']==32
    assert len(p['images']['PRE'])==306
    return dict(bytes=32,combined_bytes=306,combined_end=C.PRE+306,padding_before_fixed_header=1,source=combined,
        code_hex=p['images']['PRE'][:32].hex(),
        NOT_ready=True,reason='B800 is placeholder; root must choose actual funded RAM leaf. Selected16 plus BFCB==1 needs all initialized foreign-owner/stale-marker lifetime closure before any real worker JSR. No ROM bridge composed; only an isolated returning stub is executed. Worker must preserve NmiR0/R1 and all CHR/PPU state required before original native transport; bridge PHP/PLP preserves incoming flags.')


def bridge_controls(f,fit):
    """Finite stub-only bridge ABI; no real FIFO body or PPU operations."""
    program=C.assembler().assemble(fit['source'],{'PRE':(C.PRE,307)})
    class Bus(list):
        def __init__(self):super().__init__([0]*65536);self.events=[];self.hits=0
        def __getitem__(self,at):
            if at==0xb800:
                assert list.__getitem__(self,0x5115)==1
                self.hits+=1
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if at==0x5115:self.events.append(value)
            super().__setitem__(at,value)
    m=Bus();code=program['images']['PRE'];m[C.PRE:C.PRE+len(code)]=code
    # Deliberately alter A/C/V inside a returning placeholder, leaving X/Y.
    m[0xb800:0xb805]=bytes.fromhex('a9aa18b860')
    m[0:2]=[0xaf,4];m[0x1e1:0x200]=range(31);live=bytes(m[0x1e1:0x200])
    c=MPU(memory=m);rows=0;calls=0;maximum=0
    fixtures=((selected,state,(selected+29*state)&255,p)for p in(0x34,0x35,0x74,0x75)for selected in range(256)for state in range(256))
    from itertools import chain
    fixtures=chain(fixtures,((16,1,tag,p)for tag in range(256)for p in(0x34,0x35,0x74,0x75)))
    for selected,state,tag,status in fixtures:
        m[0x6002]=selected;m[0xbfcb]=state;m[0x7da1]=tag;m[0x5115]=tag;m.events=[];m.hits=0
        c.pc=C.PRE;c.a=0x23;c.x=0x57;c.y=0x9b;c.p=status;c.sp=0xe0;c.processorCycles=0
        for _ in range(32):
            if c.pc==program['symbols']['Pre']:break
            c.step()
        else:raise AssertionError(('bridge bound',selected,state,tag))
        assert(c.x,c.y,c.p,c.sp)==(0x57,0x9b,status,0xe0),(selected,state,tag,status,c.x,c.y,c.p,c.sp)
        assert m[0:2]==[0xaf,4]and bytes(m[0x1e1:0x200])==live
        assert m[0x7da1]==m[0x5115]==tag
        assert m.events==([1,tag]if selected==16 else[])
        assert m.hits==int(selected==16 and state==1)
        rows+=1;calls+=m.hits;maximum=max(maximum,c.processorCycles)
    return dict(passed=True,cases=rows,placeholder_calls=calls,maximum_instruction_cycles_with_stub=maximum,
        exact='All256 Selected values x all256 state bytes x4 C/V states, plus all256 A tags at active gate. Exact X/Y/P/SP, current A shadow/hardware, pointer00/01, caller live stack and ordered mapper writes.',
        scope='Isolated32B bridge only with5B returning LDA/CLC/CLV/RTS stub. No actual FIFO worker, initialized-owner proof, NMI scheduling, interrupt or PPU claim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--persist-docs',action='store_true');a=ap.parse_args()
    p=C.program();q=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,source_SHA256=H(Path(__file__).read_bytes()),variants=[])
    raw=T.R.Probe.I.ROM.read_bytes();at=C.off(116,C.PRE)
    existing=(p['code']+p['header']).ljust(328,b'\xea')
    assert raw[at:at+328]in(p['before'],existing),'Exact owned-function preimage'
    # Do not recursively replay historical UI composers over current children.
    # The control fixture needs only this exact source-owned procedure, its
    # unchanged native generic UpdateScreen and the already funded copy body.
    header=bytearray(raw);header[at:at+328]=existing
    copy_at=C.off(116,0xc999)
    assert raw[copy_at:copy_at+99]in(p['old_copy'],p['copy'])
    header[copy_at:copy_at+99]=p['copy'];header=bytes(header)
    q.update(parent_SHA256=H(raw),owned_function_preimage_SHA256=H(raw[at:at+328]),
        exact_preimage_matches_original=raw[at:at+328]==p['before'],
        component_control_SHA256=H(header))
    for extent in(False,True):
        image,f=compact(header,extent);frees=[C.PRE+len(f['code']),p['helper']]
        row=dict(extent_branch_compact=extent,bytes=len(f['code']),released_before_existing_header=frees,capacity=frees[1]-frees[0],
            compact_SHA256=H(f['code']),source=f['source'],symbols=f['symbols'],closure=closure(f,extent))
        row['HUD_controls']=T.hud(header,image)
        if extent:
            row['bridge_layout']=bridge_fit(f)
            row['bridge_stub_controls']=bridge_controls(f,row['bridge_layout'])
        q['variants'].append(row)
        print('NMI_FUNDING',len(f['code']),frees,row['HUD_controls']['cases'],flush=True)
    a.output.mkdir(parents=True,exist_ok=True)
    receipt=(json.dumps(q,separators=(',',':'))+'\n').encode()
    (a.output/'receipt.json').write_bytes(receipt)
    if a.persist_docs:
        (C.ROOT/'docs/qa/jay-nmi-funding-1215.json').write_bytes(receipt)


if __name__=='__main__':main()
