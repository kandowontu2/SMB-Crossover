"""Fresh119B speed-child reader rebinding; static/source data only."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from unittest.mock import patch
import audit_c108_music_helper_readers_1225 as Prior
import study_music_c108_pair_speed_layout_1225 as S
import qualify_music_c108_nonadmitted_1225 as Store

H=Prior.H
KEY='Music_C108_paired_speed_reader_exclusion_1225'
CHILD='3172d1925fa36f9b1dc5e19d8251914f01daafbc7a4ddd1c015a7c42dc6836b7'
SOURCE='cdbbad30c0dd133c507d14a669d5c0f07228e6651b558c21b9756575f95a972f'


def new_helper(raw,old,extents,private):
    assert H(Path(S.__file__).read_bytes())==SOURCE
    p=S.program();obj=p['obj'];z=obj['symbols'];records,grant=S.B.local_records(raw,p);image=S.B.apply(raw,records)
    assert H(image)==CHILD and S.B.apply(image,records,True)==raw
    code=obj['images']['HELPER'];assert len(code)==119 and z['MusicPrepare']==0xaf32
    start,end=grant['file_half_open'];assert image[start+119:end]==b'\xff'*87
    bank=16+108*8192;assert image[bank:start]==raw[bank:start]and image[end:bank+8192]==raw[end:bank+8192]
    heads={r['pc']for r in obj['instructions']if r['segment']=='HELPER'};reads=[];calls=[];indexed=[]
    for row in obj['instructions']:
        if row['segment']!='HELPER':continue
        op,mode,operand=row['op'],row['mode'],row.get('operand')
        if op in('JSR','JMP'):
            assert mode=='abs'and operand in heads;calls.append([row['pc'],op,operand])
        if mode=='rel':assert operand in heads
        assert mode not in('ind','inx','iny')
        if op in('LDA','LDX','LDY','CMP','CPX','CPY','BIT','ORA','EOR','AND','ADC','SBC')and mode in('abs','abx','aby'):
            if mode=='abx':
                assert op=='LDA'and operand==z['StreamStart']-6
                span=[operand+6,operand+16];assert span==[0xd943,0xd94d]
                indexed.append(dict(PC=row['pc'],operand=operand,index_domain=[6,15],effective_half_open=span,physical_WRAM=4))
            else:
                assert mode=='abs'and not 0xa000<=operand<0xc000
                reads.append(dict(PC=row['pc'],op=op,address=operand))
    assert len(indexed)==1
    source_at=next(a for a,b,c in records if len(b)==512)
    publishers=[source_at+r['pc']-0xda2c for r in obj['instructions']if r['segment']=='EXT'and r['op']=='LDA'and r['mode']=='imm'and r.get('operand')==0xec]
    incoming=[dict(PC=r['pc'],target=r['operand'],physical_WRAM=4)for r in obj['instructions']if r['op']=='JSR'and r.get('operand')in(z['MusicPrepare'],z['MusicExit'])]
    assert len(incoming)==len(publishers)==2
    scan=Prior.ingress(image,old,extents,private,new_source_files=publishers);assert scan['passed']and not scan['unclassified']
    contracts=S.static_contracts(raw,p)
    return dict(layout_candidate_SHA256=CHILD,source_SHA256=SOURCE,helper_SHA256=H(code),helper_bytes=119,unused_FF=87,
        helper_A_half_open=[0xaf32,0xafa9],helper_C_alias_half_open=[0xcf32,0xcfa9],
        original_core_and_raw_page_literal=True,exact_preimage_and_inverse=True,
        incoming_JSR_heads=incoming,helper_local_calls=calls,helper_absolute_reads=reads,indexed_reads=indexed,
        candidate_ingress=scan,new_static_contracts=contracts,
        provenance='Only C4 Dispatch tag6..15 Extended TAX reaches MusicPrepare; MusicGate never changesX before StreamStart-6,X. C staysRAM4; the indexed read is C4, not C108.',
        execution_scope='Static and immutable-data rebinding only. No helper execution or NMI/native qualification in this receipt.')


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Prior.PIN
    old,grant,binding=Prior.frozen();spans=Prior.spans(raw,old,grant);kirby=Prior.kirby(raw,old);foreign,extents=Prior.foreign(raw,old)
    private,private_binding=Prior.private_domains(raw,old);current=Prior.ingress(raw,old,extents,private);assert current['passed']
    helper=new_helper(raw,old,extents,private)
    q=dict(schema='music-c108-paired-speed-reader-exclusion-1225/v1',passed=True,source_only=True,source_qualified=False,native_qualified=False,
        installed=False,Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),prior_reader_module_SHA256=H(Path(Prior.__file__).read_bytes()),
        current_ROM_SHA256=H(raw),layout_candidate_SHA256=CHILD,retained_binding=binding,
        current_code_rebind=spans,Kirby_current_read_rebind=kirby,foreign_current_rebind=foreign,
        current_private_domains=private_binding,current_publisher_ingress=current,new_helper_static_reader_exclusion=helper,
        scope='Fresh AEC2 byte/domain rebinding and new119B helper/static EXT read inspection. Original whole-source recurrence proofs keep their original identities and were not replayed or relabelled.',
        pending='New public32 and explicit root approval before any periodic admitted NMI; every reached interrupt/map/public-return/native cadence/fault/delivery requirement remains separate.')
    with patch.object(Store,'KEY',KEY):Store.save(output/'receipt.json',q)
    print('C108_SPEED_READERS',CHILD,spans['current_image_count'],len(helper['incoming_JSR_heads']),helper['helper_bytes'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);run(ap.parse_args().output)
