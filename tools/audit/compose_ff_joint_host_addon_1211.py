"""Conditional source-only FF addon on pinned joint709e8aa3; no lease/ROM.

Reassemble versioned extensions from frozen central source without editing it.
FF code/tables use C47 and the complete score uses A48, exclusively inside
authenticated free pool after all54 retained record placements. Existing E
bridge saves/restores caller C/ZP and returns A102. FF's own no-DMC status
writer preserves its score A view; fixed ED1A retains its real A9D contract.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path

import compose_kirby_smb3_host_1211 as Joint
import prepare_final_fantasy_music_host_1211 as Compact
import ff_music_test_registration_1211 as Ui

ROOT,H,off=Joint.ROOT,Joint.H,Joint.off
PARENT='709e8aa39958852f7a8d52735baea0e33d2b43c77bb8a4e53ff056462774d0eb'
JOINT_SHA='5826b6480a599cad5d33f38cbddad6b173d5fc1f8516ca6c60f928ff4370941e'
RELAX_SHA='1dfe5689c82d00ae8e8983c214ebd387180cac5b4875a2fef94bee041fdd3834'
VOICES_SHA='eae8df3403777cabebdd885dbe2c689ed79db7895b3da37f09b553977822ece3'
COMPACT_SHA='6a80774c260be02be905428c472eaf71a2d1028c4cc62a939d86cd4fc0c94519'
CORE_BANK,SCORE_BANK=47,48
CORE_TAG,SCORE_TAG=CORE_BANK|128,SCORE_BANK|128
OUT=ROOT/'build/ff-joint-host-addon-1211/receipt.json'
QUALIFIED=False


def one(text,before,after):
    assert text.count(before)==1,(before,text.count(before));return text.replace(before,after,1)


def authority():
    for path,digest in((Path(Joint.__file__),JOINT_SHA),(Path(Joint.Relax.__file__),RELAX_SHA),(Path(Joint.Voices.__file__),VOICES_SHA),(Path(Compact.__file__),COMPACT_SHA)):
        assert H(path.read_bytes())==digest,('Frozen source changed',str(path))
    Compact.authority();q=Joint.authority();assert q['packing']['retained_records']==54
    return q


@lru_cache(None)
def program():
    authority();old=Joint.program();s=dict(old['symbols']);s.update({n:old['gate']['symbols'][n]for n in('JHostRelay','JExtraFamily')});_,bank=Compact.Core.original()
    ff=Compact.program(bank,zp=0xe3);body=ff['source']
    assert body.count(' adc #$40')==2;body=body.replace(' adc #$40',' adc #$20')
    body=one(body,'FfWrite4015:\n jmp $eceb','FfWrite4015:\n jmp FfHostStatus')
    body+='''
FfHostStatus:
 sta GuestNativeEnable
 php
 pha
 lda GuestMixMask
 and #8
 ora GuestNativeEnable
 sta GuestCombinedEnable
 sta $4015
 pla
 plp
 rts
.segment "FF_DISPATCH"
'''
    dispatch=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    body+='FfHostDispatch:'+dispatch.replace('JCallHi','FfCallHi').replace('JCallLo','FfCallLo')
    body+='FfCallLo:\n.byte 0,0,0,0,<(FfNativeInit-1),<(FfPB000-1)\n'
    body+='FfCallHi:\n.byte 0,0,0,0,>(FfNativeInit-1),>(FfPB000-1)\n'
    core=Compact.Core.assemble(Joint.declarations(s)+body,{'FF_CORE':(0xc000,2048),'FF_DISPATCH':(s['JDispatch'],128)})
    assert core['symbols']['FfHostDispatch']==s['JDispatch']
    assert core['images']['FF_CORE'][core['symbols']['FfTables']-0xc000:core['symbols']['FfTables']-0xc000+726]==bank[0x32f3:0x35c9]
    e_source=one(Joint.E_SOURCE,'lda #$ec\nsta CurrentBankC\nsta $5116\nldx #13',f'''lda JMode
cmp #4
bcc JOriginalC
lda #${CORE_TAG:02x}
sta CurrentBankC
sta $5116
lda #${SCORE_TAG:02x}
sta $5115
jmp JChosenC
JOriginalC:
lda #$ec
sta CurrentBankC
sta $5116
JChosenC:
ldx #13''')
    e=Joint.Kirby.V1.assemble(Joint.declarations(s)+e_source,{'JBRIDGE':(0xfd80,0xfe11-0xfd80)})
    a_source=one(Joint.A_SOURCE,'JType:\nlda SelectedCharacter\ncmp #13','JType:\nlda SelectedCharacter\ncmp #22\nbeq JTypeFf\ncmp #13')
    a_source=one(a_source,'JTypeForeign:\n','JTypeFf:\nlda #$f4\nsec\nrts\nJTypeForeign:\n')
    a_source=one(a_source,'lda SelectedCharacter\ncmp #13\nbne JInitSmb3','lda SelectedCharacter\ncmp #22\nbeq JInitFf\ncmp #13\nbne JInitSmb3')
    a_source=one(a_source,'JRetire:\n','''JInitFf:
ldx JParam
lda FfHostTracks,x
sta JParam
lda #4
sta JMode
jmp JInitCall
JRetire:
''')
    tracks=[Compact.Core.ROLES[k]for k in('normal','water','underground','castle','bonus','intro','star','die','game_over','win','win_castle','hurry')]
    a_source=one(a_source,'.segment "JUNIVERSAL"','FfHostTracks:\n.byte '+','.join(f'${x:02x}'for x in tracks)+'\n.segment "JUNIVERSAL"')
    a_source=one(a_source,'lda SelectedCharacter\ncmp #13\nbeq JKirbyPlay','lda SelectedCharacter\ncmp #22\nbeq JFfPlay\ncmp #13\nbeq JKirbyPlay')
    a_source=one(a_source,'JKirbyPlay:\n','JFfPlay:\nlda #5\nbne JPlayMode\nJKirbyPlay:\n')
    a_source=one(a_source,'cmp #13\nbeq JMenuKirby','cmp #22\nbeq JMenuFf\ncmp #13\nbeq JMenuKirby')
    a_source=one(a_source,'JMenuOwner:\n','JMenuFf:\nlda #$f4\nbne JMenuTag\nJMenuOwner:\n')
    ac=dict(s);ac.update(e['symbols'])
    a=Joint.Kirby.V1.assemble(Joint.declarations(ac)+a_source,{'JENTRY':(0xb800,0x90),'JPRE':(0xb890,0x429),'JUNIVERSAL':(0xbcb9,0xa7),'JSTATUS':(0xbd60,0xc000-0xbd60)})
    syms=dict(s);syms.update(e['symbols']);syms.update(a['symbols'])
    syms.update({name:value for name,value in core['symbols'].items()if name.startswith('Ff')})
    gate=Joint.Kirby.V1.assemble(Joint.declarations(syms)+'''
.segment "FF_GATE"
FfExtraFamily:
cmp #22
bne FfLegacyFamily
jmp JHostRelay
FfLegacyFamily:
jmp JExtraFamily
''',{'FF_GATE':(0xc0ee,14)})
    syms.update(gate['symbols'])
    return dict(old=old,core=core,a=a,e=e,gate=gate,symbols=syms,score=ff['score'],tracks=tracks,
        sources=dict(core=body,a=a_source,e=e_source))


def parent():
    authority();raw=Joint.ROM.read_bytes()
    if H(raw)==Joint.PARENT:image=Joint.compose(raw)
    elif H(raw)==PARENT:
        image=raw;assert H(Joint.inverse(raw))==Joint.PARENT
    else:image=inverse(raw) # Exact installed addon journal, never a guessed parent.
    assert H(image)==PARENT
    return image


@lru_cache(None)
def plan():
    q=authority();p=program();rows=[]
    # Derive preimages from retained source. The only installed bytes read by
    # the parent's journal are its source-verified unchanged E127 template.
    joint_rows=Joint.plan()
    def previous(bank,pc,size):
        at=off(bank,pc)
        if bank in Joint.E_BANKS:
            r=next(r for r in joint_rows if r['bank']==bank and len(r['after'])==8192)
            return r['after'][pc&8191:(pc&8191)+size]
        if bank==38:
            if 0xc000<=pc<pc+size<=0xc0fc:return Joint.selectors()[pc-0xc000:pc-0xc000+size]
            for name,data in p['old']['gate']['images'].items():
                start=next(r['pc']for r in p['old']['gate']['instructions']if r['segment']==name)
                if start<=pc<pc+size<=start+len(data):return data[pc-start:pc-start+size]
            raise AssertionError(('Unclassified C38 preimage',hex(pc),size))
        assert bank in(CORE_BANK,SCORE_BANK,102)
        data=bytearray(Joint.source_music(at,size))
        for r in joint_rows:
            lo,hi=max(at,r['offset']),min(at+size,r['offset']+len(r['after']))
            if lo<hi:data[lo-at:hi-at]=r['after'][lo-r['offset']:hi-r['offset']]
        return bytes(data)
    def add(bank,pc,data,role,pool=False):
        data=bytes(data);at=off(bank,pc)
        if pool:assert any(lo<=at and at+len(data)<=hi for lo,hi in(r['span']for r in q['packing']['remaining_free_fragments'])),('Not authenticated free pool',role,at,len(data))
        before=previous(bank,pc,len(data))
        if before!=data:rows.append(dict(bank=bank,PC=pc,offset=at,before=before,after=data,role=role,source_pool=pool))
    for name,data in p['core']['images'].items():
        pc=0xc000 if name=='FF_CORE'else p['old']['symbols']['JDispatch']
        add(CORE_BANK,pc,data,name,True)
    add(SCORE_BANK,0xa000,p['score'],'complete original FF score',True)
    for name,data in p['a']['images'].items():
        pc=next(r['pc']for r in p['a']['instructions']if r['segment']==name)
        assert 0xb800<=pc<pc+len(data)<=0xc000
        add(102,pc,data,'versioned central '+name)
    for bank in Joint.E_BANKS:
        add(bank,0xfd80,p['e']['images']['JBRIDGE'],'mode4/5 FF C/A transport')
        old=bytes([0x20])+p['old']['symbols']['JFinish'].to_bytes(2,'little')
        at=off(bank,0xf069);assert previous(bank,0xf069,3)==old
        add(bank,0xf069,bytes([0x20])+p['symbols']['JFinish'].to_bytes(2,'little'),'mixer Finish relay retarget')
    gate_before=b'\x4c'+p['old']['gate']['symbols']['JExtraFamily'].to_bytes(2,'little')
    site=0xcbd5;assert previous(38,site,3)==gate_before
    add(38,site,b'\x4c'+p['symbols']['FfExtraFamily'].to_bytes(2,'little'),'first family FF ingress extension')
    add(38,0xc0ee,p['gate']['images']['FF_GATE'],'fourth retired Kirby/Meta selector row')
    for r in Ui.program()['records']:rows.append(dict(r,source_pool=False))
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


def describe(raw):
    p=program();image=compose(raw);assert inverse(image)==bytes(raw)
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    q=authority();preserved=0
    for record in q['packing']['placements']:
        a,z=record['new_span'];assert H(image[a:z])==record['SHA256'];preserved+=1
    for bank in(100,101,115,119,120,125,127):assert image[off(bank,0xa000):off(bank,0xa000)+8192]==raw[off(bank,0xa000):off(bank,0xa000)+8192]
    assert image[off(63,0xb448):off(63,0xb5df)]==raw[off(63,0xb448):off(63,0xb5df)]
    return dict(passed=True,source_only=True,conditional_on_joint_acceptance=True,physical_lease_granted=False,
        host_or_native_qualified=False,ROM_files=0,Mesen=False,parent_SHA256=PARENT,candidate_SHA256=H(image),
        inverse_exact=True,all54_retained_encoded_records_literal=preserved,
        proposed=dict(owner_tag=0xf4,secondary_owner=22,all_four_FF_classes_share=True,source_RAM=[0x7400,0x7465],new_RAM=0,
            core_bank=CORE_BANK,score_bank=SCORE_BANK,modes=[4,5],no_DMC=True),
        bytes=dict(core={k:len(v)for k,v in p['core']['images'].items()},score=len(p['score']),central_A={k:len(v)for k,v in p['a']['images'].items()},E_bridge=len(p['e']['images']['JBRIDGE'])),
        callback_contract='Own C-resident status wrapper preservesAXYP and scoreA48; fixed ECEB/ED1A remainsA9D for its actual mixer callers. Common E bridge returns A102 and exact caller C/ZP.',
        music_test=Ui.program()['metadata'],preimages_independent_of_installed_addon=True,
        journal=[{k:r[k]for k in('bank','PC','offset','role','source_pool')}|dict(bytes=len(r['after']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in plan()],
        bindings={str(x.resolve()):H(x.read_bytes())for x in(Path(__file__),Path(Joint.__file__),Path(Joint.Relax.__file__),Path(Joint.Voices.__file__),Joint.REVIEW,Path(Compact.__file__),Compact.FROZEN,Path(Compact.Core.__file__),Path(Ui.__file__),ROOT/'src/sound_test.s',ROOT/'src/sound_test_tables.inc')})


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args();assert args.output.resolve()==OUT.resolve()
    q=describe(parent());args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('FF_JOINT_ADDON '+json.dumps({k:q[k]for k in('passed','parent_SHA256','candidate_SHA256','bytes','all54_retained_encoded_records_literal')},separators=(',',':')),flush=True)
    print('FF_JOINT_RECEIPT '+H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
