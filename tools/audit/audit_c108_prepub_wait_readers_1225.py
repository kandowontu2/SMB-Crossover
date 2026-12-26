"""Fresh static reader/caller rebinding for the exact206B prepub child.

Original stream recurrences retain their original identity. Current bytes,
new helper read domains and all three typed incoming sites are inspected.
No helper, publisher, NMI or CPU fixture is executed.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json,time
import audit_c108_music_helper_readers_1225 as Prior
import study_music_c108_prepub_wait_layout_1225 as S
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Prior.ROOT;H=Prior.H
KEY='Music_C108_prepub_wait_reader_exclusion_1225'
CHILD='6aa38b43e3d6f4b0ab0a14ee8f5a3636d306a1ed37664dda0ddd5f0907514a67'
SOURCE='c5e5d2ebf9aad52074bb3d181d4bdfe02d9556bf9e860e6e21042b889de5c471'
PRIOR_SOURCE='805f157ed2474c06f6ebe1227da24c4a2f2a1b6f97f75142f3fa1d8cc8865bfb'


def own(obj,p,pc,n):
    matches=[]
    for name,(start,capacity)in p['layout'].items():
        data=obj['images'].get(name,b'')
        if start<=pc and pc+n<=start+len(data):matches.append(data[pc-start:pc-start+n])
    assert len(matches)==1,(hex(pc),n,len(matches));return matches[0]


def helper(raw,old,extents,private):
    assert H(Path(S.__file__).read_bytes())==SOURCE
    p=S.program();delta,grant,parent,image=S.local_records(raw,p)
    assert H(parent)==S.Held.PARENT and H(image)==CHILD
    assert S.F.B.apply(parent,delta)==image and S.F.B.apply(image,delta,True)==parent
    full,again=S.F.B.local_records(raw,p)
    assert grant==again and S.F.B.apply(image,full,True)==raw
    assert len(delta)==len(full)==3
    obj=p['obj'];z=obj['symbols'];rows=obj['instructions'];code=obj['images']['HELPER']
    assert len(code)==206 and p['sizes']['EXT']==464 and p['sizes']['LOAD']==250
    start,end=grant['file_half_open'];assert end-start==206
    assert image[start:end]==code and z['MusicPrepare']==0xaf32 and z['MusicPublishWait']==0xafa5
    assert z['MusicPublishWait']-z['MusicPrepare']==115 and 0xb000-z['MusicPublishWait']==91
    bank=Prior.off(108,0xc000)
    assert image[bank:start]==raw[bank:start]and image[end:bank+8192]==raw[end:bank+8192]
    assert image[Prior.off(108,0xd000):bank+8192]==raw[Prior.off(108,0xd000):bank+8192]
    assert H(raw[start:end])==grant['required_preimage_SHA256']and raw[start:end]==b'\xff'*206
    source_at=next(a for a,b,c in full if len(b)==512)
    assert image[source_at+510:source_at+512]==raw[source_at+510:source_at+512]
    assert p['sizes']['AUX']==24 and p['sizes']['SPLIT']==19
    assert (z['Pulse'],z['Fetch'])==(0xda87,0xda70)
    assert z['Pulse']>>8==z['Fetch']>>8==0xda and z['Pulse']&128 and not(z['Fetch']&128)
    operand_writers=[r for r in rows if r['op']in('STA','STX','STY','INC','DEC')and r.get('operand')==z['ReadSite0']+1]
    assert len(operand_writers)==1 and operand_writers[0]['segment']=='HELPER'
    assert own(obj,p,z['ReadSite0'],3)==b'\x20'+z['Fetch'].to_bytes(2,'little')
    assert S.contracts(raw,p)['assembled_only']
    heads={r['pc']for r in rows if r['segment']=='HELPER'}
    local=[];transport=[];absolute=[];indexed=[];zp=[];writes=[]
    read_ops={'LDA','LDX','LDY','CMP','CPX','CPY','BIT','ORA','EOR','AND','ADC','SBC'}
    for row in rows:
        if row['segment']!='HELPER':continue
        op,mode,operand=row['op'],row['mode'],row.get('operand')
        if mode=='rel':assert operand in heads
        assert mode not in('ind','inx','iny')
        if op in('JSR','JMP'):
            assert mode=='abs'
            if operand==0x15a:
                assert op=='JSR'and row['pc']>z['NativePublisher'];transport.append(row)
            else:
                assert operand in heads;local.append(row)
        if op in read_ops and mode in('abs','abx','aby'):
            if mode=='abx':
                assert op=='LDA'and operand==z['StreamStart']-6
                assert [operand+6,operand+16]==[0xd943,0xd94d]
                indexed.append(dict(PC=row['pc'],operand=operand,index_domain=[6,15],effective_half_open=[0xd943,0xd94d],physical_WRAM=4))
            else:
                assert mode=='abs'and not 0xa000<=operand<0xc000
                domain='C4 live ReadSite0 operand'if operand==z['ReadSite0']+1 else'WRAM4 committed cache tag'if operand==0xdff0 else'PPUSTATUS'if operand==0x2002 else'Existing native input/control/guard'
                absolute.append(dict(PC=row['pc'],op=op,address=operand,domain=domain))
        if mode=='zpx':
            assert op in('LDA','STA')and operand==0
            zp.append(dict(PC=row['pc'],op=op,base=0,index_domain=[0,7],effective_half_open=[0,8],role='Save/restore all8 live native ZP, genuine stack'))
        if op in('STA','STX','STY','INC','DEC'):writes.append(row)
    assert len(indexed)==1 and len(zp)==2 and len(transport)==1
    assert own(obj,p,z['FinalSaveZ']-2,11).hex()=='a207b50048ca10faee7507'
    assert own(obj,p,z['FinalPopZ']-2,12).hex()=='a200689500e8e008d0f89860'
    # Exact compiled third entry: A14 replaces only the final publisher's
    # descriptor, then uses Carry to distinguish the reviewed continuation.
    final=[r for r in rows if r['segment']=='LOAD'and r['op']=='LDA'and r['mode']=='imm'and r.get('operand')==0xec]
    assert len(final)==1;final=final[0];descriptor=final['pc']-10
    expected=bytes((0xa9,z['MusicPublishWait']&255,0x8d,0x6c,1,0xa9,z['MusicPublishWait']>>8,0x8d,0x6d,1,0xa9,0xec,0x20,0x5a,1))
    assert own(obj,p,descriptor,15)==expected and image[Prior.off(14,descriptor):Prior.off(14,descriptor)+15]==expected
    post=own(obj,p,descriptor+15,14)
    assert post[:5]==bytes.fromhex('688d4601b0')
    assert any(r['pc']==descriptor+19 and r['op']=='BCS'and r['operand']==z['FinalVblankDone']for r in rows)
    calls=[dict(PC=r['pc'],target=r['operand'],physical_WRAM=4,transport='Direct JSR')for r in rows if r['op']=='JSR'and r.get('operand')in(z['MusicPrepare'],z['MusicExit'])and r['segment']=='EXT']
    assert len(calls)==2
    incoming=calls+[dict(physical_PRG=14,descriptor_PC=descriptor,JSR_PC=descriptor+12,target=z['MusicPublishWait'],raw_bank=0xec,transport='Actual foreground015A FarCall descriptor')]
    publishers=[source_at+r['pc']-0xda2c for r in rows if r['segment']=='EXT'and r['op']=='LDA'and r['mode']=='imm'and r.get('operand')==0xec]
    assert len(publishers)==2;third=Prior.off(14,final['pc']);publishers.append(third)
    scan=Prior.ingress(image,old,extents,private,new_source_files=publishers)
    assert scan['passed']and not scan['unclassified']
    third_leads=[r for r in scan['publisher_leads']if r['file']==third]
    assert len(third_leads)==1 and third_leads[0]['pattern']=='a9ec205a01'
    third_leads[0]['role']='New exact A14 EC:MusicPublishWait foreground descriptor; genuine nested RAM transport, runtime lifetime remains separate'
    assert own(obj,p,z['NativePublisher'],16)==bytes.fromhex('a93d8d6c01a9a08d6d01a9be205a0160')
    # The underlying exact existing129B publisher proof is rebound, not run.
    pub_path=ROOT/'docs/qa/shared-chr-deadline-qualification-1221.json';pub=json.loads(pub_path.read_bytes())
    assert pub['qualified'];ps=pub['changed_span'];a,b=ps['file_half_open'];replacement=bytes.fromhex(ps['replacement_hex'])
    assert raw[a:b]==image[a:b]==replacement and b-a==129
    assert raw[Prior.off(62,0xa03d):Prior.off(62,0xa03d)+8]==bytes.fromhex('adee73f0034cd3a0')
    tags=own(obj,p,z['Tags'],16);assert tags[10:12]==bytes((99,100))
    accepted=[v for v in range(256)if((v-99)&255)>>1==0];assert accepted==[99,100]
    return dict(layout_candidate_SHA256=CHILD,source_SHA256=SOURCE,helper_SHA256=H(code),helper_bytes=206,
        compact_existing_helper_bytes=115,new_prepublisher_wrapper_bytes=91,unused_bytes=0,
        helper_A_half_open=[0xaf32,0xb000],helper_C_alias_half_open=[0xcf32,0xd000],
        original_C108_core_and_raw_page8_literal=True,whole_206_FF_preimage_and_local_inverse=True,
        parent3172_SHA256=H(parent),three_parent_records=[dict(file_start=a,bytes=len(b),before_SHA256=H(b),after_SHA256=H(c))for a,b,c in delta],
        source_EXT_bytes=464,source_AUX_bytes=24,source_SPLIT_bytes=19,source_used=510,original_source_tail2_literal=True,
        Pulse_Fetch_two_value_contract=dict(Pulse=z['Pulse'],Fetch=z['Fetch'],same_high=0xda,Pulse_negative=True,Fetch_positive=True,
            initial_reader='Fresh mount ReadSite0 JSRFetch',sole_low_writer=operand_writers[0],
            writer_values='Only unchanged authored MusicGate LDA#<Pulse or LDA#<Fetch; LDA setsN andSTA/RTS preserveN for compact BPL Prepare/Exit.',
            final_score_guard='CommittedTags10/11 are99/100; explicitSEC/SBC99/LSR admits exactly99/100, in addition to negative ReadSite0 operand.'),
        incoming=incoming,helper_local_control_flow=local,helper_absolute_reads=absolute,indexed_C4_reads=indexed,indexed_native_ZP_reads_and_writes=zp,
        helper_writes=writes,external_transport_calls=transport,
        final_A14_descriptor=dict(PC=descriptor,hex=expected.hex(),post_return14_hex=post.hex(),
            typed_carry='CPX8 at admitted PopZ exitsC1; foreign BIT2002/CLC returnsC0. Existing RAMSTA/PLA/STA/LDA/RTS and A14PLA/STA0146 preserveC untilBCS. Original outerPLP retains public flags. Static authored instruction contract only.'),
        NativePublisher_outgoing=dict(raw_bank=0xbe,target=0xa03d,helper_PC=z['NativePublisher'],
            existing_entry8_hex=raw[Prior.off(62,0xa03d):Prior.off(62,0xa03d)+8].hex(),
            current_compact129_SHA256=H(replacement),retained_publication_receipt=str(pub_path.relative_to(ROOT)),retained_receipt_SHA256=H(pub_path.read_bytes()),
            source_scope='Exact previously qualified normal publisher code only; inputXFF, nested FarCall SMC, partially published CHR/NMI upper-latch lifetime are NEW execution obligations.'),
        candidate_publisher_ingress=scan,assembled_static_contracts=S.contracts(raw,p),
        execution_scope='Static code/layout and immutable current data only; no helper, publisher, forced NMI, periodic NMI, source caller fixture or native emulator execution.')


def run(output):
    started=time.monotonic();assert H(Path(Prior.__file__).read_bytes())==PRIOR_SOURCE
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Prior.PIN
    path=output/'receipt.json';initial=json.loads(path.read_bytes());frozen={k:H(Prior.compact(v))for k,v in initial.items()if k!=KEY}
    old,grant,binding=Prior.frozen();spans=Prior.spans(raw,old,grant);kirby=Prior.kirby(raw,old);foreign,extents=Prior.foreign(raw,old)
    private,private_binding=Prior.private_domains(raw,old);current=Prior.ingress(raw,old,extents,private);assert current['passed']
    new=helper(raw,old,extents,private)
    q=dict(schema='music-c108-prepub-wait-reader-exclusion-1225/v1',passed=True,source_only=True,CPU_executions=0,
        source_qualified=False,native_qualified=False,installed=False,Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),
        current_ROM_SHA256=H(raw),layout_candidate_SHA256=CHILD,layout_source_SHA256=SOURCE,prior_reader_module_SHA256=PRIOR_SOURCE,
        retained_binding=binding,current_code_rebind=spans,Kirby_current_read_rebind=kirby,foreign_current_rebind=foreign,
        current_private_domains=private_binding,current_publisher_ingress=current,new_helper_static_reader_exclusion=new,
        scope='Fresh exact current22 original code/table images and finite typed audio/ROM/private read domains; new206 helper115+91 and three incoming typed sites. All prior recurrence/runtime/caller proofs keep their original hashes/scope; no full composer or new allocation.',
        pending='Separate new public/foreign CPU qualification and explicit root approval before any forced/periodic NMI. Actual completed-cookie audio, nativepublisherX/data/SMC/stack/5130/CHR/header/name/queue and late-latched maps/timing remain new obligations. No runtime/native/delivery promotion.',seconds=round(time.monotonic()-started,3))
    with patch.object(Store,'KEY',KEY):Store.save(path,q)
    after=json.loads(path.read_bytes());assert {k:H(Prior.compact(v))for k,v in after.items()if k!=KEY}==frozen
    assert H(Path(S.__file__).read_bytes())==SOURCE and H(Path(Prior.__file__).read_bytes())==PRIOR_SOURCE
    print('C108_PREPUB_STATIC_READERS',CHILD,H(Prior.compact(q)),q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
