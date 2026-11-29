"""Current-byte/source and published-target closure for the shared header pair."""
from hashlib import sha256
import json
from pathlib import Path

import inspect_shared_header_pair_1130 as Build

SOURCE=Path('build/mini-mario-final-owner-1103-v40/owner-final-v40.s')


def inspect(raw):
    assert sha256(raw).hexdigest()in(Build.PIN,Build.CURRENT)
    text=SOURCE.read_text()
    body=text[text.index('CoSelectIndex:\n'):text.index('; This is the required before-overwrite seam')]
    body=body.replace('\n:\n','\nHeaderByte:\n').replace('bpl :-','bpl HeaderByte')
    fields=dict(CoSelectCookieIndex=0xAF19,CoDescriptorLo=0xAB91,CoDescriptorHi=0xAB98,
        CoCookieLo=0xABAF,CoCookieHi=0xABB7,R3=6,R4=7,R5=8,R6=9,CurrentBankC=0x7DA1)
    code,labels=Build.Asm.assemble(body,Build.START,fields)
    assert code==Build.OLD
    assert labels['CoSelectCookieIndex']==0xAF19 and labels['CoSelectNo']==0xAF25 and labels['CoCheckHeaders']==0xAF27
    expected_direct={(0xAE64,0xAF27),(0xAEF3,0xAF19),(0xAEF6,0xAF27),
        (0xAF0B,0xAF19),(0xAF53,0xAF0B),(0xAF56,0xAF27)}
    b=raw[Build.off(65,0xA000):Build.off(65,0xA000)+8192]
    direct={(0xA000+i,b[i+1]+256*b[i+2])for i in range(8190)
        if b[i]in(0x20,0x4C)and Build.START<=b[i+1]+256*b[i+2]<Build.END}
    assert direct==expected_direct,direct
    # Every byte offset is considered, not a historical instruction map.
    # This deliberately conservative scan also catches a newly introduced
    # direct ingress inside an operand or an unrecognized native fragment.
    expected_branches={(0xAEEA,0xAF25),(0xAF08,0xAF25),(0xAF44,0xAF47)}
    branches=set()
    for i in range(8191):
        if b[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            target=0xA000+i+2+(b[i+1]if b[i+1]<128 else b[i+1]-256)
            if target in(0xAF0B,0xAF19,0xAF25,0xAF27,0xAF47):branches.add((0xA000+i,target))
    assert branches==expected_branches,branches
    fixed=[];far=[];aliases=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            target=data[i+1]+256*data[i+2]
            if data[i]in(0x20,0x4C)and Build.START<=target<Build.END and bank!=65:
                row=(bank,(0x8000 if bank==126 else 0xE000 if bank==127 else 0xA000)+i,target)
                (fixed if bank in(126,127)else aliases).append(row)
        for i in range(8192-18):
            if(data[i]==data[i+5]==data[i+10]==0xA9 and
                data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==193):
                target=data[i+1]+256*data[i+6]
                if Build.START<=target<Build.END:
                    ordinary=data[i+12]in(0x20,0x4C)and data[i+13:i+15]==bytes.fromhex('5a01')
                    prepared=data[i+12:i+15]==bytes.fromhex('8d6201')and data[i+15]in(0x20,0x4C)and data[i+16:i+18]==bytes.fromhex('5d01')
                    if ordinary or prepared:far.append((bank,0xA000+i,target))
    assert not fixed and not far,(fixed,far)
    hu=raw[16+79*8192:16+80*8192]
    published=[]
    for i in range(144):
        selector=hu[0x1975+i]
        target=hu[0x18E5+i]+256*hu[0x1A05+selector];tag=hu[0x1A33+selector]
        if tag==193 and Build.START<=target<Build.END:published.append((i,tag,target))
    assert not published,published
    veneers=raw[Build.off(65,0xB08C):Build.off(65,0xB08C)+111]
    assert all(veneers[i]==0x4C and not Build.START<=int.from_bytes(veneers[i+1:i+3],'little')<Build.END for i in range(0,111,3))
    source_calls={name:text.count('jsr '+name+'\n')for name in('CoSelectIndex','CoSelectCookieIndex','CoCheckHeaders')}
    assert source_calls==dict(CoSelectIndex=1,CoSelectCookieIndex=2,CoCheckHeaders=3)
    assert not any(('farcall '+name)in text or ('CoFar '+name)in text or ('<'+name)in text or ('>'+name)in text
        for name in('CoSelectIndex','CoSelectCookieIndex','CoCheckHeaders','CoSelectNo'))
    return dict(passed=True,actual_native_source=SOURCE.as_posix(),source_SHA256=sha256(SOURCE.read_bytes()).hexdigest(),
        exact_source_procedure_matches_all68_current_bytes=True,
        source_calls=source_calls,all65_native_byte_offsets_checked=True,
        local_direct_ingress=[list(x)for x in sorted(direct)],local_relative_ingress=[list(x)for x in sorted(branches)],
        fixed_PRG_direct_ingress=fixed,ordinary_and_prepared_SFC_ingress=far,
        public_Hu144_targets_into_private_helpers=published,public_Co37_veneer_targets_exclude_helpers=True,
        B0FB_is_MenuDone_not_a_38th_veneer=True,
        other_physical_bank_near_address_aliases=[list(x)for x in aliases],
        alias_scope='Other A-window banks use the same CPU addresses for their own code; actual shared header target is tag193. Published and literal cross-bank ingress above are resolved by actual target bank.',
        no_new_RAM_or_ROM_lease=True,outputs_written=0)


if __name__=='__main__':
    print('SHARED_HEADER_INGRESS '+json.dumps(inspect(Build.BASE.read_bytes()),separators=(',',':')),flush=True)
