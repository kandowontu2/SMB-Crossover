"""Rebind the existing C108 child reader proof to AEC2 and a local layout.

No full joint-host composer, encoder, recovery tree, ROM output or helper
execution.  Old recurrence results retain their original SHA and scope;
current code/data bytes and the proposed new read sites are checked here.
"""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import argparse,json,struct
import study_music_c108_pulse_alternative_1225 as Candidate

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
OLD_KEY='JointC108_tail_reader_exclusion_1215'
OLD_SHA='218524680b01645e9f67f403012a8d44811acbd3f5f639405143b9516c880310'
KEY='Music_C108_current_reader_exclusion_1225'
off=lambda b,p=0xa000:16+b*8192+(p&8191)
compact=lambda v:json.dumps(v,separators=(',',':')).encode()


def frozen():
    path=ROOT/'build/ff-main-hot-lag-1214/receipt.json'
    old=json.loads(path.read_bytes())[OLD_KEY]
    assert H(compact(old))==OLD_SHA and old['passed']
    grant_path=ROOT/'docs/qa/allocations/jay-lives-c108-tail-1215.json'
    grant=json.loads(grant_path.read_bytes())
    assert grant['reader_exclusion']['canonical_receipt_SHA256']==OLD_SHA
    assert grant['reader_exclusion']['source_SHA256']==old['source_SHA256']
    current_sources={name:H((ROOT/name).read_bytes())for name in old['bindings']}
    assert current_sources==old['bindings'],'Frozen source changed; do not replay/relabel the old proof'
    return old,grant,dict(receipt=str(path.relative_to(ROOT)),namespace=OLD_KEY,
        receipt_subtree_SHA256=OLD_SHA,original_ROM_SHA256=old['current_SHA256'],
        source_bindings=current_sources,grant_SHA256=H(grant_path.read_bytes()))


def spans(raw,old,grant):
    rows=old['owner']['current_joint_host_and_gates']['images']+old['owner']['current_E_bridges']
    checked=[]
    for row in rows:
        first,last=row['CPU'];a=off(row['bank'],first);blob=raw[a:a+last-first]
        assert H(blob)==row['SHA256'],('Current original code/table image changed',row)
        checked.append(dict(name=row.get('name','JBRIDGE'),bank=row['bank'],CPU=[first,last],SHA256=H(blob)))
    a,b=grant['file_half_open'];tail=raw[a:b]
    assert tail==b'\xff'*206 and H(tail)==grant['required_preimage_SHA256']
    page=old['owner']['original_page8_protected'];start=off(108,page['C_CPU'][0])
    assert H(raw[start:start+page['bytes']])==page['SHA256']
    assert old['owner']['last_literal']==['JCallHi',0xcf2e,4]
    return dict(passed=True,current_images_exact=checked,current_image_count=len(checked),
        current_core_bytes=3890,current_core_half_open=[0xc000,0xcf32],
        inherited_compiled_instruction_heads=old['code_literals']['compiled_instruction_heads'],
        inherited_code_proof_rebound_by_exact_complete_images=True,
        original_page8_SHA256=page['SHA256'],child_preimage_SHA256=H(tail),
        original_audit_not_rerun_or_relabelled=True)


def kirby(raw,old):
    path=ROOT/old['Kirby']['retained_proof'];proof=json.loads(path.read_bytes())
    assert H(path.read_bytes())==old['Kirby']['retained_proof_SHA256'] and proof['passed']and proof['complete']
    plan=json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['kirby']
    source=(ROOT/plan['source']).read_bytes()
    assert H(source)==plan['source_sha256']==old['Kirby']['source_NSF_SHA256']
    reads=defaultdict(set);tracks=[]
    for name,row in proof['tracks'].items():
        assert row['passed']and row['exact_recurrence']and not row['page8_reads']
        count=0
        for domain in row['ROM_data_domains']:
            bank=domain['bank'];assert bank in (104,105,106,107)
            for first,last in domain['CPU_half_open']:
                assert 0xa000<=first<last<=0xc000
                wanted=source[128+(bank-104)*8192+(first&8191):128+(bank-104)*8192+(first&8191)+last-first]
                actual=raw[off(bank,first):off(bank,first)+last-first]
                assert actual==wanted,('Current retained Kirby read bytes changed',name,bank,first,last)
                reads[bank].update(range(first,last));count+=last-first
        tracks.append(dict(track=int(name),current_read_intervals_bytes=count,
            original_boundary_SHA256=row['canonical_boundary_SHA256'],original_play_calls=row['play_calls']))
    counts={str(bank):len(v)for bank,v in sorted(reads.items())}
    assert counts==old['Kirby']['current_raw_read_domain_bytes']
    dmc=old['Kirby']['DMC'];assert H((ROOT/'docs/qa/kirby-dmc-review-1211.json').read_bytes())==dmc['receipt_SHA256']
    first,last=dmc['CPU'];assert H(raw[off(109,first):off(109,first)+last-first])==dmc['SHA256']
    return dict(passed=True,original_recurrence_proof_SHA256=H(path.read_bytes()),recurrences_rerun=False,
        current_complete_registered_read_domains_exact=True,track_count=len(tracks),tracks=tracks,
        unique_current_read_bytes_by_bank=counts,physical_A_domain=[104,105,106,107],
        physical108_child_excluded=True,current_Kirby_DMC_sample_exact=True,
        mapper_and_init_proof_scope='Original typed58-song source mapper values2/4/6 and current exact host init/clear/map images; no arbitrary selector or old-savestate claim.')


def foreign(raw,old):
    f=old['foreign_tables'];public=[];rda=[]
    table=raw[off(79):off(79)+8192]
    for i in range(144):
        j=table[0x1975+i];public.append((i,table[0x1a33+j],table[0x18e5+i]+256*table[0x1a05+j]))
    for kind,count,bo,ho in (('lower',192,0x7dbb7,0x7dc77),('upper',32,0x7de4f,0x7de6f)):
        for i in range(count):rda.append((kind,i,raw[bo+i],raw[ho+i]))
    assert H(json.dumps(public).encode())==f['public_table_SHA256']
    assert H(json.dumps(rda).encode())==f['RDA_table_SHA256']
    assert not any(tag&127==108 for _,tag,_ in public)
    assert not any(tag&127==108 for _,_,tag,_ in rda)
    bias_path=ROOT/'docs/qa/music-bias-1213.json';assert H(bias_path.read_bytes())==f['current_bias_SHA256']
    bias={r['id']:r for r in json.loads(bias_path.read_bytes())['rows']}
    original_path=ROOT/'docs/qa/kirby-bank-lease-review-1211.json'
    assert H(original_path.read_bytes())==old['owner']['original_lease_receipt_SHA256']
    original={r['id']:r for r in json.loads(original_path.read_bytes())['records']}
    extents=[]
    for row in f['active54_full_legacy_score_extents']:
        n=row['id'];alias={29:0,47:38}.get(n,n);source=bias.get(alias,original[n]);a,b=row['file']
        assert H(raw[a:b])==source.get('encoded',source.get('SHA256'))
        assert b<=off(108,0xcf32)or a>=off(108,0xd000)
        extents.append((a,b))
    descriptor=raw[off(38,0xc0fc):off(38,0xc0fc)+198]
    assert H(descriptor)==f['descriptor_SHA256']
    streams=old['SMB3']['complete_registered_intro_loop_streams']
    assert H(raw[off(111):off(111)+7706])==old['SMB3']['pool_SHA256']
    for row in streams:
        a,b=row['A_CPU'];assert H(raw[off(111,a):off(111,a)+b-a])==row['SHA256']
    return dict(passed=True,current_public144_and_RDA224_full_tables_exact=True,
        public144_physical108_entries=[],RDA224_physical108_entries=[],
        current_full_legacy_records_exact=54,current_descriptor_SHA256=H(descriptor),
        current_SMB3_streams_exact=len(streams),current_SMB3_pool_SHA256=old['SMB3']['pool_SHA256'],
        original_full_finite_stream_decode_not_rerun=True,
        original_typed_loop19_reset_and_dormant12_bypass_retained_by_exact_code_and_data=True),extents


def private_domains(raw,old):
    # Decode only actual current inputs. No encoder, inverse, source replay or
    # complete joint-host constructor is invoked.
    import compose_prince_cold_bit_reader_1215 as Prince
    import compose_jay_steve_cold_bit_reader_1215 as Jay
    import study_cold_byte_codecs_1215 as Codec
    import study_cf_cold_gamma_layout_1215 as CF
    import music_source_pin_1221 as Pin
    # Operational exact journal inverses only.  This is not a source composer.
    normalized=raw;journals=[]
    for _ in range(10):
        if H(normalized)==Pin.PIN:break
        for name in Pin.JOURNALS:
            path=ROOT/'docs/qa'/name
            if not path.exists():continue
            journal=json.loads(path.read_bytes())
            if journal.get('qualified')and journal.get('image_SHA256')==H(normalized):
                normalized=Pin.reverse(normalized,journal)
                journals.append(dict(path=str(path.relative_to(ROOT)),SHA256=H(path.read_bytes()),
                    image_SHA256=journal['image_SHA256'],parent_SHA256=journal['parent_SHA256']))
                break
        else:raise AssertionError('No exact qualified installed journal')
    assert H(normalized)==Pin.PIN and normalized==Pin.normalize(raw)
    data=Prince.Packet.carrier(raw);cursor=data[Prince.Packet.WORKER+277+8:Prince.Packet.WORKER+277+11]
    head=(cursor[0]+30)*1024+cursor[1]+256*cursor[2]-0xc00
    assert head==31865
    rows=tuple(struct.iter_unpack('<4H',data[Prince.CONFIG+5:Prince.TABLE+13]))
    assert len(rows)==5 and rows[4]==(0xc000,0xc000,254,254)
    assert tuple(r[1]for r in rows[:4])==(0xa000,0xc800,0xc100,0xa000)
    assert tuple(r[3]for r in rows[:4])==(8159,6112,1607,4054)
    packed=[None]*4;position=head
    for i in (0,3,1):packed[i]=data[position:position+rows[i][2]];position+=rows[i][2]
    original=data[position:position+254];position+=254
    canonical=bytearray(original)
    assert canonical[0xaa:0xac]==bytes.fromhex('00c0')and canonical[0xec:0xee]==bytes.fromhex('fe00')
    canonical[0xaa:0xac]=Prince.NEW[0xaa:0xac];canonical[0xec:0xee]=Prince.NEW[0xec:0xee]
    assert bytes(canonical)==Prince.NEW
    packed[2]=data[position:position+rows[2][2]];position+=rows[2][2]
    prince=tuple(Prince.Packet.Packet.decode(packed[i],rows[i][3])if i==2 else Codec.decode(packed[i],rows[i][3])for i in range(4))
    assert Prince.Packet.Packet.cookie(prince,data[:position])==raw[Prince.COOKIE:Prince.COOKIE+16]
    assert data[position:]==b'\xff'*(len(data)-position)
    jay=Jay.carrier(raw);assert jay[9787:]==b'\xff'*(10048-9787)
    decoded=Codec.decode(jay[1024:9787],10855)
    archive=raw[CF.AT:CF.AT+15360]
    parts=[CF.parse(archive[a:b],size)[0]for a,b,size in ((512,5949,8192),(5949,9979,6912),(9979,14975,8192))]
    payload=parts[0]+b'\xff'*1280+parts[1]+parts[2]
    domains=[('Prince_role'+str(i),bytes(v),None)for i,v in enumerate(prince)]
    domains+=[('Jay_Steve_scatter',decoded,None),('CF_decoded24K',payload,None)]
    expected={r['name']:r for r in old['current_ingress']['scanned_domains']}
    for name,data,_ in domains:assert H(data)==expected[name]['SHA256']and len(data)==expected[name]['bytes']
    qualifications=[]
    for name in ('prince-output-end-qualification-1215.json','cf-short-gamma-qualification-1215.json','cf-overflow-qualification-1215.json'):
        path=ROOT/'docs/qa'/name;q=json.loads(path.read_bytes());assert q['qualified']
        if name.startswith('prince'):assert q['image_SHA256']==H(normalized)
        relevant=[]
        for row in q['sources']:
            if Path(row['path']).name in ('study_prince_output_end_1215.py','study_prince_verify_read_1215.py',
                'study_prince_stage_pages_1215.py','study_cf_short_gamma_1215.py','study_cf_overflow_1215.py'):
                assert H((ROOT/row['path']).read_bytes())==row['SHA256'];relevant.append(row)
        qualifications.append(dict(path=str(path.relative_to(ROOT)),SHA256=H(path.read_bytes()),
            original_image_SHA256=q['image_SHA256'],algorithm_source_bindings=relevant,original_scope=q['scope']))
    # Current compressed bytes retain the same format and final output. Their
    # executable prefix changes retain the baseline qualification plus the
    # exact, already qualified installed delta chain above.
    prince_normal=Prince.Packet.carrier(normalized);jay_normal=Jay.carrier(normalized)
    actual_prince=Prince.Packet.carrier(raw)
    assert actual_prince[head:position]==prince_normal[head:position]
    assert jay[1024:9787]==jay_normal[1024:9787]
    assert archive[512:14975]==normalized[CF.AT+512:CF.AT+14975]
    return domains,dict(passed=True,decode_only=True,no_encoder_or_joint_composer=True,
        source_pin_module_SHA256=H(Path(Pin.__file__).read_bytes()),normalized_qualified_A146_SHA256=H(normalized),
        qualified_exact_inverse_journals=journals,retirement_and_native_scope_retained_from=qualifications,
        current_Prince_carrier_SHA256=H(actual_prince),current_Prince_header_SHA256=H(actual_prince[:head]),
        current_Prince_cookie=raw[Prince.COOKIE:Prince.COOKIE+16].hex(),current_Prince_original254_exact=True,
        current_CF_prefix512_SHA256=H(archive[:512]),current_Jay_cookie=raw[Jay.COOKIE_SITES[0]:Jay.COOKIE_SITES[0]+16].hex(),
        encoded_streams_equal_qualified_A146=True,all_current_final_output_hashes_equal_old_reader_domains=True,
        old_inspector_counterexample='study_prince_byte_restore_1215.inspect_packet rejects the current optimized decoder; old CF480 prefixSHA also differs. No old decoder was replayed or relabelled.',
        standalone_template_counterexample='Unbound output_end.program and cf_overflow.program templates do not reproduce post-A146 installed prefixes; exact qualified image/journal bindings are used instead.',
        current_decode_not_runtime_prefix_requalification=True)


def ingress(raw,old,extents,private,*,new_source_files=()):
    domains=[('current_PRG',raw[16:1048592],16),('current_CHR',raw[1048592:],1048592)]+private
    tails=('205a01','4c5a01','205d01','4c5d01','4c2cfe','20c280','4cc280','20c580','4cc580',
        '8d1451','8d1551','8d1651','8d1751','8d45018d1551','8da17d8d1651','8da17da9ec8d1651')
    patterns={bytes.fromhex('a9ec'+t)for t in tails}
    for load,store in ((0xa2,0x8e),(0xa0,0x8c)):
        for register in range(0x5114,0x5118):patterns.add(bytes((load,0xec,store))+register.to_bytes(2,'little'))
    leads=[];unknown=[]
    for name,data,base in domains:
        for needle in sorted(patterns):
            pos=0
            while (pos:=data.find(needle,pos))>=0:
                file=None if base is None else base+pos;bank=(file-16)//8192 if file is not None and file<1048592 else None
                role=None
                if bank in(104,105,106,107)or(bank==108 and(file-16)&8191>=0x1000):role='Retained original NSF raw data'
                elif file is not None and any(a<=file and file+len(needle)<=b for a,b in extents):role='Exact active legacy score data'
                elif bank in(109,110)and file==off(bank,0xfd84)and needle==bytes.fromhex('a9ec8da17d8d1651'):role='Unchanged typed JCallBridge C108 publisher'
                elif file in new_source_files:role='New compiled C4 A108 loan publisher; new lifetime proof remains separate'
                row=dict(domain=name,file=file,bank=bank,pattern=needle.hex(),role=role);leads.append(row)
                if role is None:unknown.append(row)
                pos+=1
    return dict(passed=not unknown,publisher_leads=leads,unclassified=unknown,
        domain_bindings=[dict(name=n,bytes=len(data),SHA256=H(data))for n,data,_ in domains],
        pattern_census_is_regression_check_not_standalone_reachability_proof=True)


def helper(raw,old,extents,private):
    source_SHA=H(Path(Candidate.__file__).read_bytes());p=Candidate.program();obj=p['obj'];z=obj['symbols']
    records,grant=Candidate.local_records(raw,p);image=Candidate.apply(raw,records)
    assert Candidate.apply(image,records,True)==raw
    start,end=grant['file_half_open'];assert image[off(108,0xc000):start]==raw[off(108,0xc000):start]
    assert image[end:off(108,0xc000)+8192]==raw[end:off(108,0xc000)+8192]
    code=obj['images']['HELPER'];assert len(code)==124 and z['MusicPrepare']==0xaf32
    assert image[start+len(code):end]==b'\xff'*82
    reads=[];calls=[];indexed=[];heads={r['pc']for r in obj['instructions']if r['segment']=='HELPER'}
    for row in obj['instructions']:
        if row['segment']!='HELPER':continue
        pc=row['pc'];mode=row['mode'];op=row['op'];operand=row.get('operand')
        if op in('JSR','JMP'):
            assert mode=='abs'and operand in heads;calls.append([pc,op,operand])
        if mode=='rel':
            assert operand in heads,('Helper branch leaves current image',row)
        assert mode not in ('ind','inx','iny'),('New unclassified indirect helper access',row)
        if op in ('LDA','LDX','LDY','CMP','CPX','CPY','BIT','ORA','EOR','AND','ADC','SBC')and mode in('abs','abx','aby'):
            if mode=='abx':
                assert op=='LDA'and operand==z['StreamStart']-6
                span=[operand+6,operand+16]
                assert span==[z['StreamStart'],z['StreamStart']+10]and 0xd943<=span[0]<span[1]<=0xd959
                indexed.append(dict(PC=pc,raw_operand=operand,index_domain=[6,15],effective_half_open=span,physical_WRAM=4))
            else:
                assert mode=='abs'and not 0xa000<=operand<0xc000
                reads.append(dict(PC=pc,op=op,address=operand,physical_WRAM=4 if operand>=0xc000 else None))
    assert len(indexed)==1
    source_at=next(a for a,b,c in records if len(b)==512);new_publishers=[];new_calls=[]
    for row in obj['instructions']:
        if row['segment']=='EXT'and row['op']=='LDA'and row['mode']=='imm'and row['operand']==0xec:
            new_publishers.append(source_at+row['pc']-0xda2c)
        if row['op']=='JSR'and row.get('operand')in(z['MusicPrepare'],z['MusicExit']):
            assert row['segment']=='EXT';new_calls.append(dict(PC=row['pc'],target=row['operand'],physical_WRAM=4))
    assert len(new_calls)==2 and len(new_publishers)==2
    scan=ingress(image,old,extents,private,new_source_files=new_publishers)
    assert not scan['unclassified'],scan['unclassified']
    assert source_SHA==H(Path(Candidate.__file__).read_bytes())
    return dict(layout_only=True,executed=False,helper_source_SHA256=source_SHA,candidate_SHA256=H(image),
        helper_SHA256=H(code),helper_A_half_open=[0xaf32,0xaf32+len(code)],helper_C_alias_half_open=[0xcf32,0xcf32+len(code)],
        helper_bytes=len(code),child_unused_FF=82,original_core_and_page8_literal=True,
        sole_new_helper_JSR_heads=new_calls,helper_local_calls=calls,helper_absolute_reads=reads,indexed_reads=indexed,
        typed_index_provenance='C4 Dispatch routes tag>=6 to Extended. Initialized current route table bounds tag<=15. Extended TAX, then helper MusicGate never writes X; CommonPrepare indexes StreamStart-6,X before LDX8E.',
        table_read_is_C4_not_C108='C remains physicalRAM4 throughout this A108 loan; StreamStart and operand/reader state are in already mounted C4. Actual map/ISR lifetime qualification remains separate.',
        candidate_ingress=scan,new_helper_runtime_native_qualification=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    old,grant,binding=frozen();code=spans(raw,old,grant);k=kirby(raw,old);f,extents=foreign(raw,old)
    private,private_binding=private_domains(raw,old);current=ingress(raw,old,extents,private);assert current['passed']
    proposed=helper(raw,old,extents,private)
    q=dict(schema='music-c108-current-reader-exclusion-1225/v1',passed=True,source_only=True,
        existing_206B_grant_only=True,new_allocation=False,ROM_files=0,Mesen=False,
        source_SHA256=H(Path(__file__).read_bytes()),current_ROM_SHA256=H(raw),retained_binding=binding,
        layout_candidate_SHA256=proposed['candidate_SHA256'],
        current_code_rebind=code,Kirby_current_read_rebind=k,foreign_current_rebind=f,
        current_private_domains=private_binding,
        current_publisher_ingress=current,new_helper_static_reader_exclusion=proposed,
        scope='Fresh AEC2 byte/domain rebinding to a frozen original typed-reader proof and static new helper inspection. Prior full source recurrence/stream results keep their own original identities. No arbitrary selectors, forged frames, malformed pointers or old savestates.',
        prerequisite_scope='Reader exclusion and static new helper sites only. Actual admitted observer execution additionally needs root authorization and the separate foreign public32 proof.',
        pending=['New common-helper all-public-caller/AXYP/SP/ZP/transport/mapper equivalence and real Start admission.',
            'Every transient A14/A108 shadow/map and normal-NMI/IRQ cut, helper stack return and C4 table lifetime.',
            'Native input/wall time/visible pixels, publication failure/retry and final exact-hash delivery.'],
        RDA87_remains_ungranted=True)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    preserved={name:H(compact(outer[name]))for name in ('Music_bank_staging_controller_1221','Music_wait_Rda94_funding_1221')}
    outer[KEY]=q
    assert all(H(compact(outer[name]))==digest for name,digest in preserved.items())
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('C108_AEC2_READERS',q['passed'],'images',code['current_image_count'],'helper',proposed['helper_bytes'],
        'new_calls',len(proposed['sole_new_helper_JSR_heads']),'current_leads',len(current['publisher_leads']),
        'candidate_leads',len(proposed['candidate_ingress']['publisher_leads']),flush=True)


if __name__=='__main__':main()
