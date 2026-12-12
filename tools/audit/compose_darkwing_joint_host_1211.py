"""Conditional original Darkwing addon on delivered FF46a3; memory only.

The existing four retired C38 selector rows and six-byte relay fund typed
Darkwing ingress. A49/50 retain the complete original payload, C51 holds the
real mixer core. Original native-owner transport and all FF files stay frozen.
"""
from functools import lru_cache
import json
from pathlib import Path

import compose_ff_joint_host_addon_v2_1211 as FF
import component_darkwing_split_mixer_1211 as Dw

Joint,ROOT,H,off=FF.Joint,FF.ROOT,FF.H,FF.off
PARENT='46a315125147eace96cfe13f43a7e107677d671428ed01b2b0c291a0bcaa6cc8'
CORE_BANK=51;DATA_BANKS=(49,50)
OUT=ROOT/'build/darkwing-joint-host-1211/receipt.json'
MIXER_SHA='32e9e2797e5bf2a84afa91b4d42d811a6e39180c8f9bec29d4efb67f9c5fc044'
QUALIFIED=False
FROZEN_FF_PROGRAM,FROZEN_FF_PLAN=FF.program,FF.plan


def authority():
    FF.authority()
    assert H(Path(FF.__file__).read_bytes())=='387ae071c36e2b3fd2905791d8f9f96ffcc1eea8f0d0ab8dfed6e1046b4514bb'
    qualified=ROOT/'docs/qa/ff-music-qualified-1211.json'
    assert H(qualified.read_bytes())=='2fd6e4bb31efb3475b14807c67a45b3000a3080232b65c42ba5b49e48f79c566'
    q=json.loads(qualified.read_bytes());assert q['passed']and q['candidate_SHA256']==PARENT
    assert MIXER_SHA and H(Path(Dw.__file__).read_bytes())==MIXER_SHA,'Darkwing real-mixer source not frozen yet'
    return Joint.authority()


@lru_cache(None)
def program():
    authority();base=FROZEN_FF_PROGRAM();p=dict(base);dw=Dw.program();one=FF.Base.one
    e_source=base['sources']['e']+'''
JDwCallBridge:
lda CurrentBankC
pha
lda #$b3
sta CurrentBankC
sta $5116
lda #$b1
sta $5115
jmp JFfBorrowStart
'''
    e=Joint.Kirby.V1.assemble(Joint.declarations(base['symbols'])+e_source,{'JBRIDGE':(0xfd80,145)})
    old_e=base['e']['images']['JBRIDGE'];new_e=e['images']['JBRIDGE']
    assert len(old_e)==125 and len(new_e)==145 and new_e[:125]==old_e
    a_source=one(base['sources']['a'],'JFfNotType:\nclc\nrts','''JFfNotType:
cmp #12
bne JDwNotType
lda DarkwingVariant
beq JDwNotType
lda #$f5
sec
rts
JDwNotType:
clc
rts''')
    a_source=one(a_source,'JInitSmb3:\ncmp #22\nbeq JInitFf\nlda #2',
        'JInitSmb3:\ncmp #22\nbeq JInitFf\ncmp #12\nbeq JInitDw\nlda #2')
    a_source=one(a_source,'JRetire:\n','''JInitDw:
lda #0
ldx #0
JDwClear:
sta $7400,x
inx
cpx #164
bne JDwClear
ldx JParam
lda JDwTracks,x
sta JParam
lda #6
sta JMode
lda JExpectedTag
sta XgAudioCharacter
jsr JDwCallBridge
jmp JInitDone
JDwMenuCheck:
lda DarkwingVariant
beq JDwMenuReject
lda #$f5
jmp JMenuTag
JDwMenuReject:
jmp JNotOwner
JDwTracks:
.byte '''+','.join(f'${n:02x}'for n in dw['host_tracks'])+'''
JRetire:
''')
    # JIsOwner admits only raw12/13/17/22/27 here. Its original cmp13's
    # carry is clear precisely for DW; Kirby's taken success stays first.
    a_source=one(a_source,'cmp #13\nbeq JKirbyPlay\ncmp #22',
        'cmp #13\nbeq JKirbyPlay\nbcc JDwPlay\ncmp #22')
    # Put the DW-only tail after the unconditional Result exit, outside
    # the old-owner admission branch span. JPoll's TSX is dead: no-play
    # retains the prologue X=SP through JIsOwner; play assigns X=SP just
    # after its bridge and changes neither X nor SP before falling here.
    a_source=one(a_source,'JPoll:\ntsx\n','JPoll:\n')
    a_source=one(a_source,'jmp JStatusExit\nJStatusExit:\n','''jmp JStatusExit
JDwPlay:
lda #7
sta JMode
jsr JDwCallBridge
jmp JPlayReturn
JStatusExit:
''')
    a_source=one(a_source,'JMenuOther:\ncmp #22\nbeq JMenuFf\njmp JNotOwner',
        'JMenuOther:\ncmp #22\nbeq JMenuFf\ncmp #12\nbne JNotOwner\njmp JDwMenuCheck')
    ac=dict(base['symbols']);ac.update(e['symbols'])
    bundle=Joint.Old.T.W.Symbols.bundle()
    ac['DarkwingVariant']=Joint.Old.T.W.address(bundle,'DarkwingVariant')
    assert ac['DarkwingVariant']==0x73df
    a=Joint.Kirby.V1.assemble(Joint.declarations(ac)+a_source,{'JENTRY':(0xb800,0x90),'JPRE':(0xb890,0x429),'JUNIVERSAL':(0xbcb9,0xa7),'JSTATUS':(0xbd60,0xc000-0xbd60)})
    symbols=dict(base['symbols']);symbols.update(e['symbols']);symbols.update(a['symbols'])
    symbols.update({name:value for name,value in dw['symbols'].items()if name.startswith('Dw')})
    # All intervals are source-owned in the accepted joint journal. The
    # generic legacy entry reloads its authenticated SelectedCharacter;
    # this also restores A after a failed Darkwing boolean check. Moving
    # LDAE6 across a JMP leaves successful native-owner ingress timing.
    gate_source='''
.segment "DW_EXTRA"
JExtraFamily:
cmp #27
bne JLegacyFamily
lda FmAlts
and #8
bne JLegacyFamily
jmp JHostRelay
.segment "DW_LEGACY"
JLegacyFamily:
lda SelectedCharacter
cmp #13
bcc JLegacyDone
cmp #19
lda #3
rol a
JLegacyDone:
plp
rts
.segment "DW_MAP"
JMapStore:
sta $5115
jmp JEntry
JDwIngress:
lda DarkwingVariant
beq JLegacyFamily
jmp JHostRelay
.segment "DW_FF_GATE"
FfExtraFamily:
cmp #22
bne FfLegacyFamily
jmp JHostRelay
FfLegacyFamily:
cmp #12
beq JDwIngress
jmp JExtraFamily
.segment "DW_RELAY"
JHostRelay:
lda #$e6
jmp JMapStore
'''
    gate=Joint.Kirby.V1.assemble(Joint.declarations(symbols)+gate_source,{'DW_EXTRA':(0xc031,14),'DW_LEGACY':(0xc070,14),'DW_MAP':(0xc0af,14),'DW_FF_GATE':(0xc0ee,14),'DW_RELAY':(0xcbe2,6)})
    symbols.update(gate['symbols'])
    p.update(dw=dw,a=a,e=e,gate=gate,symbols=symbols,sources=dict(base['sources'],a=a_source,e=e_source,gate=gate_source))
    return p


@lru_cache(None)
def plan():
    q=authority();p=program();rows=[];joint=Joint.plan();ff=FROZEN_FF_PLAN()
    def before(bank,pc,size):
        at=off(bank,pc)
        if bank in Joint.E_BANKS:
            r=next(r for r in joint if r['bank']==bank and len(r['after'])==8192)
            data=bytearray(r['after'][pc&8191:(pc&8191)+size])
        elif bank==38:
            if pc<0xc0fc:data=bytearray(Joint.selectors()[pc-0xc000:pc-0xc000+size])
            else:
                assert pc==0xcbe2 and size<=6
                data=bytearray(bytes.fromhex('186de95f2860')[:size])
        else:
            assert bank in(49,50,51,102)
            data=bytearray(Joint.source_music(at,size))
        for r in(*joint,*ff):
            lo,hi=max(at,r['offset']),min(at+size,r['offset']+len(r['after']))
            if lo<hi:data[lo-at:hi-at]=r['after'][lo-r['offset']:hi-r['offset']]
        assert len(data)==size;return bytes(data)
    def add(bank,pc,data,role,pool=False):
        at=off(bank,pc);data=bytes(data)
        if pool:assert any(lo<=at<at+len(data)<=hi for lo,hi in(r['span']for r in q['packing']['remaining_free_fragments']))
        previous=before(bank,pc,len(data))
        if previous!=data:rows.append(dict(bank=bank,PC=pc,offset=at,before=previous,after=data,role=role,source_pool=pool))
    dw=p['dw'];data=dw['source_payload'];assert len(data)==16256
    add(49,0xa000,data[:8192],'complete original payload first8192',True)
    add(50,0xa000,data[8192:],'complete original payload remaining8064',True)
    for name,data in dw['images'].items():
        pc=0xc000 if name=='DW_CORE'else Joint.program()['symbols']['JDispatch']
        add(51,pc,data,name,True)
    for name,data in p['a']['images'].items():
        pc=next(r['pc']for r in p['a']['instructions']if r['segment']==name)
        add(102,pc,data,'DW versioned '+name)
    for bank in Joint.E_BANKS:add(bank,0xfd80,p['e']['images']['JBRIDGE'],'literal125B parent plus DW-only20B entry')
    for name,data in p['gate']['images'].items():
        pc=next(r['pc']for r in p['gate']['instructions']if r['segment']==name)
        add(38,pc,data,'source-owned C38 '+name)
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    for r in rows:
        for old in ff:
            if old['source_pool']:assert r['offset']+len(r['after'])<=old['offset']or old['offset']+len(old['after'])<=r['offset']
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
    p=program();image=compose(raw);assert inverse(image)==bytes(raw)
    assert image[:16]==raw[:16]and image[16+128*8192:]==raw[16+128*8192:]
    q=authority()
    for record in q['packing']['placements']:
        a,z=record['new_span'];assert H(image[a:z])==record['SHA256']
    for bank in(47,48,63,99,100,101,108,111,115,119,120,125,127):
        at=off(bank,0xa000);assert image[at:at+8192]==raw[at:at+8192],('Protected bank',bank)
    for bank in Joint.E_BANKS:
        at=off(bank,0xfd80);assert image[at:at+125]==raw[at:at+125]
        at=off(bank,0xfffa);assert image[at:at+6]==raw[at:at+6]
    paths=[Path(__file__),Path(FF.__file__),Path(FF.Fast.__file__),Path(Dw.__file__),Path(Dw.Layout.__file__),Path(Dw.D.__file__),
        p['dw']['source_path'],Dw.D.PLAN,ROOT/'src/expanded_audio.s',ROOT/'src/entrypoint.s',ROOT/'docs/qa/ff-music-qualified-1211.json',Joint.REVIEW]
    return dict(passed=True,source_only=True,ROM_files=0,Mesen=False,physical_lease_granted=False,host_or_native_qualified=False,
        parent_SHA256=PARENT,candidate_SHA256=H(image),inverse_exact=True,
        proposed=dict(tag=0xf5,raw=12,variant='DarkwingVariant nonzero; UI1',negative='Scrooge variant0',
            core_bank=51,data_banks=[49,50],modes=[6,7],shared_state=[0x7400,0x74a4],new_RAM=0,no_DMC=True),
        original_payload_bytes=16256,original_payload_SHA256=H(p['dw']['source_payload']),
        role_tracks_zero_based=p['dw']['host_tracks'],APIs=p['dw']['APIs'],
        assembled=dict(core={n:len(v)for n,v in p['dw']['images'].items()},central_A={n:len(v)for n,v in p['a']['images'].items()},
            C38={n:len(v)for n,v in p['gate']['images'].items()},E_bridge=len(p['e']['images']['JBRIDGE'])),
        parent_E125B_transport_and_Finish_literal=True,all54_retained_records_literal=True,
        complete_FF_core_score_UI_literal=True,all_Chip_and_Mini_source_spans_disjoint=True,
        journal=[{k:r[k]for k in('bank','PC','offset','role','source_pool')}|dict(bytes=len(r['after']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in plan()],
        bindings={str(x.resolve()):H(x.read_bytes())for x in paths})


if __name__=='__main__':
    result=describe(parent());OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('DW_HOST_CONSTRUCTOR '+json.dumps({k:result[k]for k in('candidate_SHA256','assembled','inverse_exact')},separators=(',',':')),flush=True)
