"""Nested source-only C116 guard compaction and real C108 Identity bridge.

The frozen funding composer is unchanged. A returning Pump stub is used only
inside CPU fixtures; root must supply and qualify the actual FIFO worker.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
from itertools import chain
import argparse,json
from py65.devices.mpu6502 import MPU
import study_jay_nmi_funding_1215 as Parent
import study_jay_compact_current_1215 as Current
import qualify_jay_nmi_compact_callers_1215 as Prior

C,Transport=Parent.C,Parent.T
Q,R,T,N=Transport.Q,Transport.R,Transport.T,Transport.N
H=lambda b:sha256(b).hexdigest()


@lru_cache(None)
def guard():
    old=Parent.funding(True);text=old['source']
    before='Source0:\nlda X5HudChrUpper\nSource1:\nbmi Pending\nNative:\nSource3:\njmp PnPaletteScreenUpdate\nPending:'
    after='Source0:\nlda X5HudChrUpper\nSource1:\nbpl Native\nPending:'
    assert text.count(before)==1;text=text.replace(before,after)
    before='Source140:\nsta VvHudDirty\nSource141:\njmp Native\nDeferFull:'
    after='Source140:\nsta VvHudDirty\nSource141:\nNative:\nSource3:\njmp PnPaletteScreenUpdate\nDeferFull:'
    assert text.count(before)==1;text=text.replace(before,after)
    p=C.assembler().assemble(text,{'PRE':(C.PRE,307)})
    assert len(old['code'])==274 and len(p['images']['PRE'])==271
    assert -128<=p['symbols']['Native']-p['symbols']['Source1']-2<=127
    return dict(code=p['images']['PRE'],source=text,symbols=p['symbols'],instructions=p['instructions'])


def closure():
    old=Parent.funding(True);new=guard();aheads={r['pc']:r for r in old['instructions']};bheads={r['pc']:r for r in new['instructions']}
    mapping={v:new['symbols'][k]for k,v in old['symbols'].items()if k.startswith('Source')or k in('Pre','Native','Pending','FullControl','FullGeneral','AttrControl','DeferFull','Attr','ExtentChecked','DeferAttr','AfterPrefix','Cancel','PreEnd','FinalCancel')}
    checks=0
    for name,pc in old['symbols'].items():
        if not name.startswith('Source'):continue
        a=aheads[pc];b=bheads[new['symbols'][name]]
        if name=='Source1':
            assert(a['op'],a['operand'])==('BMI',old['symbols']['Pending'])
            assert(b['op'],b['operand'])==('BPL',new['symbols']['Native'])
            assert new['symbols']['Pending']==b['pc']+2
        elif name=='Source141':
            assert(a['op'],a['operand'])==('JMP',old['symbols']['Native'])
            assert(b['op'],b['operand'])==('JMP',new['symbols']['PnPaletteScreenUpdate'])
            assert new['symbols']['Source141']==new['symbols']['Native']==new['symbols']['Source3']
        else:
            assert(a['op'],a['mode'])==(b['op'],b['mode']),(name,a,b)
            expected=mapping.get(a['operand'],a['operand'])if a['op']in('JMP','JSR')or a['mode']=='rel'else a['operand']
            assert b['operand']==expected,(name,a,b,expected)
        checks+=1
    return dict(passed=True,parent_closure=Parent.closure(old,True),semantic_heads=checks,
        new_bytes=271,parent_bytes=274,capacity_before_fixed_header=C.program()['helper']-(C.PRE+271),
        entry_split='N0: old BMI-not/JMPNative equals new BPLNative. N1: old BMIPending equals new fallthroughPending. Branches/JMP leave all registers and flags literal.',
        cancel_tail='Old Cancel JMPNative then Native JMPPalette becomes direct JMPPalette at shared Source141/Native/Source3. No entry is deleted.',
        Native=new['symbols']['Native'])


def current_identity(raw,info):
    lo=info['frontend_labels']['Identity'];hi=info['frontend_labels']['No']+2
    code=raw[C.off(108,lo):C.off(108,lo)+hi-lo]
    source='''.segment "IDENTITY"
Identity:
lda $6002
cmp #16
bne No
lda $730b
and #96
beq No
cmp #96
beq No
lda $0771
cmp #1
bne No
rts
No:
clc
rts
'''
    p=C.assembler().assemble(source,{'IDENTITY':(lo,64)})
    assert p['images']['IDENTITY']==code and p['symbols']['No']+2==hi
    return dict(pc=lo,end=hi,code=code,SHA256=H(code),source=source)


def bridge(identity_pc,pump_pc):
    assert 0xb800<=pump_pc<0xbd00
    text=f'''
Bridge:
php
lda $7da1
pha
lda #$ec
sta $5115
jsr ${identity_pc:04x}
bcc RestoreA
lda #1
sta $5115
lda $bfcb
cmp #1
bne RestoreA
jsr ${pump_pc:04x}
RestoreA:
pla
sta $5115
plp
'''
    source=guard()['source'].replace('Pre:\n',text+'Pre:\n',1)
    p=C.assembler().assemble(source,{'PRE':(C.PRE,307)})
    assert p['symbols']['Pre']-p['symbols']['Bridge']==35 and len(p['images']['PRE'])==306
    return dict(code=p['images']['PRE'],source=source,symbols=p['symbols'],instructions=p['instructions'])


def compose(raw,identity_pc=None,pump_pc=None):
    p=C.program();at=C.off(116,C.PRE)
    original=(p['code']+p['header']).ljust(328,b'\xea')
    inherited=Parent.funding(True)['code'].ljust(307,b'\xea')+p['header']+b'\xea'*2
    assert raw[at:at+328]in(original,inherited),'Exact frozen parent328B preimage'
    g=guard()if identity_pc is None else bridge(identity_pc,pump_pc)
    data=g['code'].ljust(307,b'\xea')+p['header']+b'\xea'*2
    result=raw[:at]+data+raw[at+328:]
    assert result[C.off(116,p['helper']):C.off(116,p['helper'])+19]==p['header']
    return result


def finite(raw,identity,program):
    class Bus(list):
        def __init__(self):super().__init__([0]*65536);self.tag=0;self.events=[];self.calls=0;self.job_reads=0
        def __getitem__(self,at):
            if isinstance(at,int)and 0xa000<=at<0xc000:
                if self.tag==0xec:return raw[C.off(108,at)]
                assert self.tag==1,('Fixture A mapping',hex(at),self.tag)
                if at==0xbfcb:self.job_reads+=1
                if at==0xb800:self.calls+=1
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if at==0x5115:self.tag=value;self.events.append(value)
            super().__setitem__(at,value)
    m=Bus();m[C.PRE:C.PRE+len(program['code'])]=program['code'];m[0xb800:0xb805]=bytes.fromhex('a9aa18b860')
    m[0:2]=[0xaf,4];m[0x1e1:0x200]=range(31);live=bytes(m[0x1e1:0x200]);cpu=MPU(memory=m)
    cases=chain(((s,v,mode,job,(s+job*29+v)&255,p)for s in range(256)for v in(0,32,64,96)for mode in(0,1,2,3)for job in(0,1,2,3,128,255)for p in(0x34,0x35,0x74,0x75)),
        ((16,v,mode,job,(v+mode)&255,p)for v in range(256)for mode in range(256)for job in(0,1,3,128)for p in(0x34,0x75)),
        ((16,v,1,job,(v+job)&255,p)for v in(32,64)for job in range(256)for p in range(256)if p&0x30==0x30),
        ((16,32,1,1,tag,0x75)for tag in range(256)))
    rows=calls=0;maximum=0;cycle_groups={}
    for selected,variant,mode,job,tag,status in cases:
        list.__setitem__(m,0x6002,selected);list.__setitem__(m,0x730b,variant);list.__setitem__(m,0x771,mode);list.__setitem__(m,0xbfcb,job);list.__setitem__(m,0x7da1,tag)
        m.tag=tag;m.events=[];m.calls=m.job_reads=0
        cpu.pc=C.PRE;cpu.a=0x23;cpu.x=0x57;cpu.y=0x9b;cpu.p=status;cpu.sp=0xe0;cpu.processorCycles=0
        for _ in range(60):
            if cpu.pc==program['symbols']['Pre']:break
            cpu.step()
        else:raise AssertionError(('Typed bridge bound',selected,variant,mode,job))
        admitted=selected==16 and variant&96 in(32,64)and mode==1
        assert m.events==([0xec,1,tag]if admitted else[0xec,tag])
        assert m.job_reads==int(admitted)and m.calls==int(admitted and job==1)
        assert(cpu.x,cpu.y,cpu.p,cpu.sp)==(0x57,0x9b,status,0xe0)
        assert m.tag==m[0x7da1]==tag and m[0:2]==[0xaf,4]and bytes(m[0x1e1:0x200])==live
        key='active'if admitted and job==1 else'identity_only'if admitted else'foreign'
        cycle_groups.setdefault(key,set()).add(cpu.processorCycles)
        rows+=1;calls+=m.calls;maximum=max(maximum,cpu.processorCycles)
    return dict(passed=True,cases=rows,Pump_stub_calls=calls,cycle_groups={k:sorted(v)for k,v in cycle_groups.items()},maximum_cycles_with5B_stub=maximum,
        real_C108_Identity_SHA256=identity['SHA256'],all255_foreign_Selected_values_exclude_job_read=True,
        stale_job1_under_mode0_or_wrong_variant_excluded=True,
        scope='Actual current C108 pure Identity bytes, genuine hardware-only A bracket, all256 Selected/variant/mode/job/A-tag domains in stated cross products and all64 P states for actualJay/Steve job domain. Isolated5B returning Pump stub only; no real FIFO/NMI/lifecycle claim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--persist-docs',action='store_true');a=ap.parse_args()
    raw=Current.pending.Inputs.S.T.ROM.read_bytes();base=Current.compose(raw);_,_,info=Current.reference()
    identity=current_identity(base,info);g=guard();b=bridge(identity['pc'],0xb800)
    only=compose(base);typed=compose(base,identity['pc'],0xb800)
    q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,installable=False,
        parent_SHA256=H(raw),current_frame_SHA256=H(base),guard_only_SHA256=H(only),typed_stub_address_image_SHA256=H(typed),
        source_SHA256=H(Path(__file__).read_bytes()),frozen_funding_source_SHA256=H(Path(Parent.__file__).read_bytes()),
        exact_parent328_SHA256=H(base[C.off(116,C.PRE):C.off(116,C.PRE)+328]),
        identity=dict(pc=identity['pc'],end=identity['end'],SHA256=identity['SHA256']),
        closure=closure(),guard_bytes=len(g['code']),bridge_bytes=35,combined_bytes=len(b['code']),
        padding_before_fixed_CE5B_header=1,guard_source=g['source'],bridge_source=b['source'],rows={})
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{};outer['Jay_typed_NMI_bridge_1215']=q
    def save():
        a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();q['guard_HUD']=Transport.hud(base,only);save();print('JAY_TYPED_GUARD_HUD',q['guard_HUD']['cases'],flush=True)
    q['finite_real_Identity']=finite(base,identity,b);save();print('JAY_TYPED_IDENTITY',q['finite_real_Identity']['cases'],flush=True)
    q['unchanged_generic']=Prior.generic(base,only);save()
    q['actual_Main_IRQ_imported_E']=Transport.busy_and_imported(base,typed);save()
    print('JAY_TYPED_IMPORTED',q['actual_Main_IRQ_imported_E']['ISR_counts'],flush=True)
    def foreign_checkpoint(rows):q['actual_foreign_Main_generic_capture']=rows;save()
    q['actual_foreign_Main_generic_capture']=Prior.Life.foreign(base,typed,foreign_checkpoint)
    q['passed']=True
    q['scope']='Source-only35B real-Identity bridge with271B guard within ownedC116 envelope; frozen19B header unchanged. Full initialized foreign/Main/IRQ/busyNMI/importedE and transport controls. Real Pump, active naturaljob NMI, physical timing and failure lifecycle remain separate.'
    save()
    if a.persist_docs:(C.ROOT/'docs/qa/jay-typed-nmi-bridge-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JAY_TYPED_BRIDGE_PASS',H(typed),flush=True)


if __name__=='__main__':main()
