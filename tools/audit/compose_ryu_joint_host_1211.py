"""Conditional F6/Rg10 Ryu host, minimal retained-score relocation, no ROM.

Retires only proven family10 records, moves encoded13/15 literally, and keeps
the accepted DW E145 transport. The Ryu interior entry is FDFF withA=B7.
"""
from functools import lru_cache
from pathlib import Path
import json

import compose_darkwing_joint_host_v3_1211 as Base
import component_ryu_joint_host_1211 as Ry

ROOT,H,off,Joint=Base.ROOT,Base.H,Base.off,Base.Joint
PARENT='c3baa9a4dca418dd47deede61682484ad99a563925013885f3aa304f12fda260'
OUT=ROOT/'build/ryu-joint-host-1211/receipt.json'
CORE_BANK,RAW_BANKS=55,(53,54)
RETIRED=(16,17,18,19,20,21,46,54,55,56,57)
MOVES={15:377201,13:335068}
SAMPLE_SLOT=377201+5460
E_SAMPLE=(110,0xf980,0xfc81)
QUALIFIED=False
FROZEN_PROGRAM,FROZEN_PLAN=Base.program,Base.plan


def one(body,before,after):
    assert body.count(before)==1,(before,body.count(before))
    return body.replace(before,after,1)


def authority():
    Base.authority()
    assert H(Path(Base.__file__).read_bytes())=='b70f9fe6829a323ee9d6dd9caf9b7be3777d17168d68773167af0a8438dcad18'
    path=ROOT/'docs/qa/darkwing-music-host-source-1211.json'
    assert H(path.read_bytes())=='011578bc6f81deed944e992e684b61e1d3c8794039365886b00407954a2cae51'
    q=json.loads(path.read_bytes());assert q['passed']and q['candidate_SHA256']==PARENT
    for name,digest in q['bindings'].items():assert H(Path(name).read_bytes())==digest
    return Joint.authority()


@lru_cache(None)
def program():
    authority();base=FROZEN_PROGRAM();ry=Ry.program();a_source=base['sources']['a']
    # A menu SFX wrapper uses OperMode1/raw10. Its typed request is already
    # captured by RemainingAudioBegin: retain that native SFX path, skip only
    # the retired compressed score and F6 Init/Play, and let JUniversal retire
    # bit4 before releasing E110. Do not clear4015 every SFX frame.
    a_source=one(a_source,'JDwNotType:\nclc\nrts','''JDwNotType:
cmp #10
bne JRyNotType
lda CrossoverMenuState
cmp #8
bne JRyType
lda SoundTestPlaying
cmp #1
bne JRyType
lda SoundTestKind
bne JRyNotType
JRyType:
lda #$f6
sec
rts
JRyNotType:
clc
rts''')
    a_source=one(a_source,'jsr JType\nsta JExpectedTag','''jsr JType
bcs JRyAdmitted
lda #0
sta GuestNativeEnable
sta XgAudioStatus
jmp JQueues
JRyAdmitted:
sta JExpectedTag''')
    a_source=one(a_source,'JInitSmb3:\ncmp #22','JInitSmb3:\ncmp #10\nbeq JInitRy\ncmp #22')
    _,_,spec=Ry.Base.B.source()
    tracks=[spec['types'][role]['track']for role in Ry.Base.B.ROLES]
    # Original plan STAR is null. Its existing shared legacy record8 stays
    # live for other families; F6 retains silence for that requested role.
    values=[255 if value is None else value-1 for value in tracks]
    assert values[6]==255
    a_source=one(a_source,'JRetire:\n','''JInitRy:
lda #$ee
sta $5117
lda #0
ldx #0
JRyClearWork:
sta $7600,x
inx
bne JRyClearWork
ldx #19
JRyClearLow:
sta $7400,x
dex
bpl JRyClearLow
ldx JParam
lda JRyTracks,x
bmi JRyNullTrack
sta JParam
lda #6
sta JMode
lda JExpectedTag
sta XgAudioCharacter
lda #$b7
jsr JRyCallBridge
jmp JInitDone
JRyNullTrack:
lda #0
sta GuestNativeEnable
sta GuestCombinedEnable
sta $4015
lda #1
sta RgAudioSilenced
jmp JInitDone
JRyMenuOther:
cmp #10
beq JRyMenuTag
cmp #22
beq JRyMenuFf
cmp #12
beq JRyMenuDw
jmp JNotOwner
JRyMenuTag:
lda #$f6
jmp JMenuTag
JRyMenuFf:
lda #$f4
jmp JMenuTag
JRyMenuDw:
jmp JDwMenuCheck
JRyTracks:
.byte '''+','.join(f'${n:02x}'for n in values)+'''
JRetire:
''')
    a_source=one(a_source,'bcc JDwPlay','bcc JRyOrDwPlay')
    a_source=one(a_source,'JDwPlay:\n','''JRyOrDwPlay:
cmp #10
beq JRyPlay
jmp JDwPlay
JRyPlay:
lda #7
sta JMode
lda #$b7
jsr JRyCallBridge
jmp JPlayReturn
JDwPlay:
''')
    a_source=one(a_source,'JMenuOther:\ncmp #22\nbeq JMenuFf\ncmp #12\nbne JNotOwner\njmp JDwMenuCheck',
        'JMenuOther:\njmp JRyMenuOther')
    imports=dict(base['symbols'],JRyCallBridge=base['symbols']['JDwCallBridge']+2)
    a=Joint.Kirby.V1.assemble(Joint.declarations(imports)+a_source,
        {'JENTRY':(0xb800,0x90),'JPRE':(0xb890,0x429),'JUNIVERSAL':(0xbcb9,0xa7),'JSTATUS':(0xbd60,0xc000-0xbd60)})
    symbols=dict(imports);symbols.update(a['symbols']);symbols.update({k:v for k,v in ry['symbols'].items()if k.startswith('Ry')or k=='JRyCoreReturn'})
    gate_source=one(base['sources']['gate'],'FfLegacyFamily:\ncmp #12\nbeq JDwIngress\njmp JExtraFamily',
        'FfLegacyFamily:\ncmp #12\nbeq JDwIngress\njmp JRyIngress')
    gate_source+='''
.segment "RY_INGRESS"
JRyIngress:
cmp #10
bne JExtraFamily
jmp JHostRelay
'''
    gate=Joint.Kirby.V1.assemble(Joint.declarations(symbols)+gate_source,
        {'DW_EXTRA':(0xc031,14),'DW_LEGACY':(0xc070,14),'DW_MAP':(0xc0af,14),'DW_FF_GATE':(0xc0ee,14),
            'DW_RELAY':(0xcbe2,6),'RY_INGRESS':(0xc01c,7)})
    symbols.update(gate['symbols'])
    p=dict(base);p.update(ry=ry,a=a,gate=gate,symbols=symbols,host_tracks=values,
        sources=dict(base['sources'],a=a_source,gate=gate_source))
    assert p['e']['images']==base['e']['images']
    return p


def merge(spans):
    out=[]
    for lo,hi in sorted(spans):
        if out and lo<=out[-1][1]:out[-1][1]=max(out[-1][1],hi)
        else:out.append([lo,hi])
    return out


@lru_cache(None)
def funding():
    q=authority();p=program();placements={r['id']:r for r in q['packing']['placements']}
    assert sum(placements[i]['bytes']for i in RETIRED)==34366
    free=[r['span']for r in q['packing']['remaining_free_fragments']]
    # FF whole47/48 remain reserved. Every other accepted DW allocation is
    # subtracted literally; new family10 spans and the two released complete
    # retained-stream spans then become the conditional pool.
    occupied=[(off(47,0xc000),off(49,0xa000))]
    occupied += [(r['offset'],r['offset']+len(r['after']))for r in FROZEN_PLAN()if r.get('source_pool')and r['bank']not in(47,48)]
    for a,z in occupied:
        next_free=[]
        for lo,hi in free:
            if z<=lo or hi<=a:next_free.append([lo,hi]);continue
            if lo<a:next_free.append([lo,a])
            if z<hi:next_free.append([z,hi])
        free=next_free
    free += [placements[i]['new_span']for i in RETIRED]
    for identity,target in MOVES.items():
        size=placements[identity]['bytes']
        assert any(lo<=target<target+size<=hi for lo,hi in merge(free)),('Move target not funded',identity)
        free.append(placements[identity]['new_span'])
    pool=merge(free)
    uses=[dict(role=f'literal retained record{i}',span=[at,at+placements[i]['bytes']])for i,at in MOVES.items()]
    uses += [dict(role=f'complete source raw bank{bank}',span=[off(bank,0xa000),off(bank,0xa000)+8192])for bank in RAW_BANKS]
    for name,blob in p['ry']['images'].items():
        pc=dict(RY_CORE=0xc000,RY_LOAN=0xcc13,RY_DISPATCH=0xcee2)[name]
        uses.append(dict(role=name,span=[off(CORE_BANK,pc),off(CORE_BANK,pc)+len(blob)]))
    uses.append(dict(role='complete1024B source DMC image',span=[SAMPLE_SLOT,SAMPLE_SLOT+1024]))
    for row in uses:
        a,z=row['span'];assert any(lo<=a<z<=hi for lo,hi in pool),('Use not in conditional pool',row)
    ordered=sorted(uses,key=lambda r:r['span'][0])
    assert all(a['span'][1]<=b['span'][0]for a,b in zip(ordered,ordered[1:]))
    return dict(passed=True,conditional_only=True,physical_lease_granted=False,retired_record_ids=RETIRED,
        retired_bytes=34366,moved_retained_records=MOVES,pool=pool,uses=uses,
        unchanged_shared_record8=True,FF_whole_banks_reserved=[47,48],no_C108_page8_grant=True)


@lru_cache(None)
def parent_layers():return (*Joint.plan(),*Base.Base.Base.FROZEN_FF_PLAN(),*FROZEN_PLAN())


def preimage(bank,pc,size):
    at=off(bank,pc)
    if bank in Joint.E_BANKS:
        row=next(r for r in Joint.plan()if r['bank']==bank and len(r['after'])==8192)
        data=bytearray(row['after'][pc&8191:(pc&8191)+size])
    elif bank==38 and 0xc000<=pc and pc+size<=0xc0fc:data=bytearray(Joint.selectors()[pc-0xc000:pc-0xc000+size])
    elif bank==38 and 0xc0fc<=pc and pc+size<=0xc1c2:data=bytearray(Joint.descriptor_table()[pc-0xc0fc:pc-0xc0fc+size])
    elif bank==38 and pc==0xcbe2 and size<=6:data=bytearray(bytes.fromhex('186de95f2860')[:size])
    else:data=bytearray(Joint.source_music(at,size))
    for row in parent_layers():
        lo,hi=max(at,row['offset']),min(at+size,row['offset']+len(row['after']))
        if lo<hi:data[lo-at:hi-at]=row['after'][lo-row['offset']:hi-row['offset']]
    assert len(data)==size
    return bytes(data)


@lru_cache(None)
def plan():
    q=authority();p=program();funding();rows=[]
    placements={r['id']:r for r in q['packing']['placements']}
    def add(bank,pc,blob,role):
        blob=bytes(blob);before=preimage(bank,pc,len(blob))
        if before!=blob:rows.append(dict(bank=bank,PC=pc,offset=off(bank,pc),before=before,after=blob,role=role))
    for identity,target in MOVES.items():
        row=placements[identity];a,z=row['new_span'];bank=(a-16)//8192;pc=0xa000+((a-16)&8191)
        blob=preimage(bank,pc,z-a);assert H(blob)==row['SHA256']
        bank=(target-16)//8192;pc=0xa000+((target-16)&8191)
        add(bank,pc,blob,f'unchanged encoded retained record{identity}')
        for at,value in((0xc0fc+identity,bank),(0xc0fc+66+identity,pc&255),(0xc0fc+132+identity,pc>>8)):
            add(38,at,[value],f'retained record{identity} descriptor')
    for bank,blob in zip(RAW_BANKS,p['ry']['data_images']):add(bank,0xa000,blob,f'complete original raw bank{bank} with exactIRQ68')
    for name,blob in p['ry']['images'].items():add(CORE_BANK,dict(RY_CORE=0xc000,RY_LOAN=0xcc13,RY_DISPATCH=0xcee2)[name],blob,name)
    sample=p['ry']['sample_image'];assert len(sample)==1024
    bank=(SAMPLE_SLOT-16)//8192;pc=0xa000+((SAMPLE_SLOT-16)&8191)
    add(bank,pc,sample,'complete original1024B DMC source image')
    add(110,0xf980,sample[:769],'only closed769B Ryu sample overlay')
    for name,blob in p['a']['images'].items():
        pc=next(r['pc']for r in p['a']['instructions']if r['segment']==name);add(102,pc,blob,'Ryu central '+name)
    for name,blob in p['gate']['images'].items():
        pc=next(r['pc']for r in p['gate']['instructions']if r['segment']==name);add(38,pc,blob,'Ryu ingress '+name)
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT;image=bytearray(raw)
    for row in plan():
        at=row['offset'];assert raw[at:at+len(row['before'])]==row['before'],row['role'];image[at:at+len(row['after'])]=row['after']
    return bytes(image)


def inverse(image):
    image=bytes(image);raw=bytearray(image)
    for row in plan():
        at=row['offset'];assert image[at:at+len(row['after'])]==row['after'],row['role'];raw[at:at+len(row['before'])]=row['before']
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    authority();raw=Joint.ROM.read_bytes()
    if H(raw)==PARENT:return raw
    if H(raw)==Base.PARENT:return Base.compose(raw)
    return inverse(raw)


def describe(raw):
    p=program();image=compose(raw);assert inverse(image)==raw
    for bank in(47,48,49,50,51,63,99,100,101,108,109,111,115,119,120,125,126,127):
        at=off(bank,0xa000);assert image[at:at+8192]==raw[at:at+8192],('Protected full bank',bank)
    for bank in Joint.E_BANKS:
        at=off(bank,0xfd80);assert image[at:at+145]==raw[at:at+145]
    bindings={str(Path(path).resolve()):H(Path(path).read_bytes())for path in(__file__,Ry.__file__,Ry.Base.__file__,Base.__file__,ROOT/'docs/qa/darkwing-music-host-source-1211.json')}
    return dict(passed=False,source_only=True,ROM_files=0,Mesen=False,physical_lease_granted=False,host_or_native_qualified=False,
        parent_SHA256=PARENT,candidate_SHA256=H(image),inverse_exact=True,bindings=bindings,funding=funding(),
        source_hook=dict(bank=CORE_BANK,PC=p['symbols']['JRyCoreReturn']),
        raw_banks=RAW_BANKS,core_bank=CORE_BANK,host_tracks_zero_based=p['host_tracks'],
        held_reasons=['Powered current STAR/shared-record8 fidelity pending.',
            'Actual F6 lifecycle, MenuSFX and retained-score relocation execution unqualified.',
            'Physical E/DMC lifetime, IRQ/Main admission and native tests unqualified.'],
        exact_DW_E145_preserved=True,interior_E_entry=p['symbols']['JRyCallBridge'],
        assembled={name:dict(bytes=len(blob),SHA256=H(blob))for name,blob in p['ry']['images'].items()},
        journal=[{k:v for k,v in row.items()if k not in('before','after')}|dict(bytes=len(row['after']),before_SHA256=H(row['before']),after_SHA256=H(row['after']))for row in plan()])


if __name__=='__main__':
    q=describe(parent());OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('RYU_HOST_CONDITIONAL '+json.dumps({k:q[k]for k in('candidate_SHA256','assembled','source_hook','inverse_exact')},separators=(',',':')),flush=True)
