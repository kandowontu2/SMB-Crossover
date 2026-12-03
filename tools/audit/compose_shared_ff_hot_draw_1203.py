"""Unqualified current FF direct public-draw route, in memory only.

Reflow the source-owned118B HotNewCharacterDraw prefix, retaining current33's
special row. Classification never modifies Y, so its redundant stack pair
funds a tenth FF row and classifier. No packet/RAM/cookie edit.
"""
from hashlib import sha256
from pathlib import Path

import check_ff_hot_draw_forwarding_1110 as Assembly
import study_shared_main_calls_1203 as Main

ROOT=Path(__file__).resolve().parents[2]
T=Main.T
PARENT='7380136e0f7a03008a8fda03f189d2dbb05dca685ad77f8206bf7533038fc06a'
CANDIDATE='f8936d74a1a142e0c42d80952a5617f85dab17cad022549157c604f155122b7d'
QUALIFIED=False
TAG,START,END=0xc2,0xb4a4,0xb51a
SOURCE=ROOT/'tools/reference/ff_hot_draw_forwarding_1110.s'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+(b&127)*8192+(p&8191)
TARGETS=('RlDraw','CdNewDrawDispatch','CdNewDrawDispatch','LmDrawGate','JnDrawDispatch',
         'M3NewDrawDispatch','VvDrawDispatch','TnDraw','NrDraw')

OLD=bytes.fromhex('08488a489848a20cad0260c909d005adeb5fd027ad0260c914b018c90fb011c90ad009ade55f2944c940f007a20dd00baad008a214c921d002a20ebdf1b48d6c01bdfab48d6d01bd03b58d620168a868aa688d6a01284c2ffeecf0269ec1e80dfaa2b0a8b0a5a6aaaaa3a1cfcfd7dde0dacdd9fcd9fc')


def program():
    bundle=T.W.Symbols.bundle()
    fields={name:T.W.address(bundle,name)for name in('SelectedCharacter','RlVariant','FmAlts',
        'FarcallJmpTarget_SMC','NextBank_SMC','SafecallA_SMC','FarCallCommon')}
    fields['CharacterBass']=9
    targets=[]
    for i,name in enumerate(TARGETS):
        pc=T.W.address(bundle,name);bank=((T.W.location(bundle,name)-16)//8192)|128
        if i==2:bank,pc=0xd7,0xb026
        fields.update({f'Lo{i}':pc&255,f'Hi{i}':pc>>8,f'Bank{i}':bank})
        targets.append((bank,pc))
    assert targets[1]==(0xcf,0xa8f0)and targets[2]==(0xd7,0xb026)
    public=T.W.address(bundle,'FwServiceVeneers')+6
    assert public==0xb406
    fields.update(FfRowLo=public&255,FfRowHi=public>>8,
                  BtRowLo=targets[2][1]&255,BtRowHi=targets[2][1]>>8)
    pre='\n'.join(f'{name}=${value:04x}'for name,value in fields.items())+'\n'
    assemble=Assembly.Fix.V1.Asm.assemble
    old_source=SOURCE.read_text().replace('cmp #22','cmp #33').replace(
        'FfRowLo','BtRowLo').replace('FfRowHi','BtRowHi').replace(
        'Bank0,Bank1,190','Bank0,Bank1,Bank2').replace('jmp FarCallCommon+3','jmp $fe2f')
    old=assemble(pre+old_source,{'HOT':(START,END-START)})
    assert old['used']['HOT']==116 and OLD[:116]==old['images']['HOT']
    assert OLD[116:]==bytes.fromhex('d9fc')
    source=old_source.replace(' tya\n pha\n','',1).replace(' pla\n tay\n','',1)
    source=source.replace('Low:\n ldx #13\n','Low:\n inx\n')
    block='''Middle:
 tax
 bne Pick
Default:
 ldx #20
 cmp #33
 bne Pick
 ldx #14
Pick:'''
    replace='''Default:
 ldx #21
 cmp #22
 beq Pick
 dex
 cmp #33
 bne Pick
 lda #14
Middle:
 tax
Pick:'''
    assert source.count(block)==1;source=source.replace(block,replace)
    source=source.replace('Lo7,Lo8','Lo7,Lo8,FfRowLo').replace(
        'Hi7,Hi8','Hi7,Hi8,FfRowHi').replace('Bank7,Bank8','Bank7,Bank8,190')
    new=assemble(pre+source,{'HOT':(START,END-START)})
    assert new['used']['HOT']==117
    return dict(old=OLD,new=new['images']['HOT'].ljust(118,b'\xea'),
        old_symbols=old['symbols'],new_symbols=new['symbols'],new_used=117,
        old_source=old_source,new_source=source,targets=targets,
        public_FF_target=(0xbe,public),fields=fields)


def static_extents(raw):
    assert H(raw)==PARENT
    p=program();at=off(TAG,START)
    assert raw[at:at+118]==p['old'],'Current source-owned frontend differs'
    assert raw[off(0xbe,0xb406):off(0xbe,0xb406)+3]==bytes.fromhex('4c1cb3')
    assert raw[off(0xbe,0xb31c):off(0xbe,0xb31c)+10]==bytes.fromhex('08202daab0034c0aac28')
    return((at,p['old'],p['new']),)


def compose(raw):
    raw=bytes(raw);image=bytearray(raw)
    for at,old,new in static_extents(raw):image[at:at+len(new)]=new
    image=bytes(image)
    assert len(image)==len(raw)==2097168
    assert image[off(TAG,END):off(TAG,END)+108]==raw[off(TAG,END):off(TAG,END)+108]
    for bank in(62,124):
        at=off(bank,0xa000);assert image[at:at+8192]==raw[at:at+8192]
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    image=bytes(image);p=program();at=off(TAG,START)
    assert image[at:at+118]==p['new']
    raw=image[:at]+p['old']+image[at+118:]
    assert H(raw)==PARENT and compose(raw)==image
    if expected_parent is not None:assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
    return raw


def describe(raw):
    image=compose(raw);p=program()
    return dict(qualified=False,parent_SHA256=H(raw),candidate_SHA256=H(image),tag=TAG,
        owned_half_open=[START,END],old_bytes=118,new_used_bytes=117,
        current33_special_row_retained=p['targets'][2],
        funding='Y is never modified by classification/lookup; remove its redundant save/restore4B, Low INX saves1B, old explicit118B owned region contains2B following table suffix. New classifier adds2B and row adds3B.',
        public_FF_target=p['public_FF_target'],public_owner_and16byte_cookie_gate_unchanged=True,
        full_BE_and_FC_banks_byte_exact=True,following_ThSharedDrawHot108bytes_exact=True,
        no_RAM_packet_cookie_or_ROM_file=True,source_SHA256=H(Path(__file__).read_bytes()),
        obligations=['Actual FC key/callsite predicate equivalence, all public/interior/data/table readers.',
            'Complete callback/Main/IRQ/NMI and actual performance qualification remain open.'])


if __name__=='__main__':
    import json
    print('FF_HOT_DRAW_DRAFT '+json.dumps(describe(T.ROM.read_bytes()),separators=(',',':')),flush=True)
