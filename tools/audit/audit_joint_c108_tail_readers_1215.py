"""Read-only current joint C108 CF32..<D000 owner/reader exclusion.

No allocation, ROM mutation, emulator or new source tree. Rebind the exact
joint compiler, registered finite streams and retained complete Kirby source
recurrences to the installed image. Current public/RDA and mapper leads are
checked again, including decoded private packets.
"""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import argparse,json

import audit_prg111_ui_funding_1214 as Legacy
import review_kirby_page8_reads_1211 as Page8
import compose_prince_byte_restore_1215 as Prince
import compose_jay_steve_byte_group_1215 as Jay
import study_cf_cold_gamma_layout_1215 as CF

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
C,SMB,Residency=Legacy.Host,Legacy.SMB,Legacy.Residency
off=Legacy.off
BANK,LO,HI=108,0xcf32,0xd000
SPAN=(off(BANK,LO),off(BANK,HI))
PIN='9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'


def overlap(a,z,b,y):return max(a,b)<min(z,y)


def compiler(raw):
    p,binding=Legacy.program_bind(raw);z=p['symbols']
    assert p['funding']['core_bytes']==LO-0xc000==3890
    segments=[]
    for name,blob in p['c']['images'].items():
        pc=next(r['pc']for r in p['c']['instructions']if r['segment']==name)
        assert 0xc000<=pc<pc+len(blob)<=LO
        assert raw[off(BANK,pc):off(BANK,pc)+len(blob)]==blob
        segments.append(dict(name=name,CPU=[pc,pc+len(blob)],bytes=len(blob),SHA256=H(blob)))
    assert max(r['CPU'][1]for r in segments)==LO
    assert z['JCallHi']+4==LO
    assert raw[SPAN[0]:SPAN[1]]==b'\xff'*(HI-LO)
    # The original exclusive producer initializes all eight banks to FF,
    # copies the four raw banks and page8, then writes just these C images.
    source,plan=C.Kirby.V1.source();payload=source[128:]
    assert len(payload)==36864
    assert raw[off(108,0xd000):off(108,0xd000)+4096]==payload[0x8000:]
    bridge=[]
    for bank in(109,110):
        blob=p['e']['images']['JBRIDGE'];pc=0xfd80
        assert raw[off(bank,pc):off(bank,pc)+len(blob)]==blob
        bridge.append(dict(bank=bank,CPU=[pc,pc+len(blob)],SHA256=H(blob)))
    authority=C.authority()
    assert not any(overlap(*SPAN,*row['new_span'])for row in authority['packing']['placements'])
    return p,dict(passed=True,span=dict(physical_PRG=BANK,C_CPU=[LO,HI],A_alias=[0xaf32,0xb000],
        E_alias=[0xef32,0xf000],file=list(SPAN),bytes=HI-LO,SHA256=H(raw[SPAN[0]:SPAN[1]])),
        exclusive_producer='compose_kirby_smb3_host_1211.plan: initialize104..111 toFF; write original payload104..107 and108 upper4096; write only compiled C images belowCF32.',
        original_lease_receipt_SHA256=C.REVIEW_SHA,segments=segments,last_literal=['JCallHi',z['JCallHi'],4],
        current_joint_host_and_gates=binding,current_E_bridges=bridge,
        original_page8_protected=dict(C_CPU=[0xd000,0xe000],bytes=4096,SHA256=H(payload[0x8000:])),
        no_legacy_relocation_intersection=True)


def code_literals(raw,p):
    z=p['symbols'];rows=p['c']['instructions'];heads={r['pc']for r in rows}
    tables={z[n]:size for n,size in(
        ('JOldAddress',7),('JNewAddress',7),('JTokenBanks',10),('JCallLo',4),('JCallHi',4),
        ('B3PairTags',240),('B3PairValues',240),('B323IntroBanks',12),('B323IntroLo',12),
        ('B323IntroHi',12),('B323LoopBanks',12),('B323LoopLo',12),('B323LoopHi',12))}
    direct=[];indexed=[];control=[];indirect=[]
    for row in rows:
        pc=row['pc'];at=off(108,pc);op,mode=C.Kirby.NesMPU.disassemble[raw[at]]
        n=C.Kirby.V1.Study.SIZES[mode];v=int.from_bytes(raw[at+1:at+n],'little')if n>1 else None
        assert pc+n<=LO
        if op in('JSR','JMP'):
            assert mode=='abs',('Unexpected indirect executable entry',pc,op,mode)
            assert not LO<=v<HI
            if 0xc000<=v<0xe000:assert v in heads,(pc,v)
            control.append((pc,op,v))
        if mode=='rel':
            target=pc+2+(v if v<128 else v-256)
            assert target in heads and not LO<=target<HI
        if mode in('iny','inx'):indirect.append((pc,op,mode,v))
        if op not in Page8.READS or mode not in('abs','abx','aby')or v<0xc000:continue
        if mode=='abs':
            assert not LO<=v<HI;direct.append((pc,op,v))
        else:
            assert v in tables,('Unclassified indexed C-ROM read',pc,op,mode,v)
            assert not overlap(v,v+tables[v],LO,HI)
            indexed.append(dict(PC=pc,op=op,mode=mode,CPU=[v,v+tables[v]]))
    # The only synthesized return-address dispatch is finite and owned.
    targets=[]
    for i in range(4):
        target=1+raw[off(108,z['JCallLo'])+i]+256*raw[off(108,z['JCallHi'])+i]
        assert target==z[('KCallInit','KCallPlay','JSmb3Start','JSmb3Tick')[i]] and target in heads
        targets.append(target)
    assert set(raw[off(108,z['JTokenBanks']):off(108,z['JTokenBanks'])+10])=={0xed,0xee}
    return dict(passed=True,compiled_instruction_heads=len(heads),direct_control_edges=len(control),
        direct_C_ROM_reads=direct,indexed_C_ROM_reads=indexed,private_indirect_readers=indirect,
        synthesized_JDispatch_targets=targets,
        indexed_limits='JMode0..3; sample token0..9; address-searchY6..0; registered role0..11; pair tag0..239. All literal extents stop at/beforeCF32.',
        external_sample_E_tags=[109,110])


def kirby(raw,p):
    source,_=C.Kirby.V1.source();heads=C.Kirby.V1.closure(source);z=p['symbols']
    proofpath=ROOT/'docs/qa/kirby-page8-read-review-1211.json'
    proof=json.loads(proofpath.read_bytes())
    assert proof['passed']and proof['complete']and set(map(int,proof['tracks']))==set(Page8.Complete.WITNESSES)
    assert proof['bindings']['tools/audit/compose_kirby_smb3_host_1211.py']==H(Path(C.__file__).read_bytes())
    for name in('port_kirby_original_music_1211.py','port_kirby_original_music_v2_1211.py',
        'port_kirby_original_music_v3_1211.py','port_kirby_original_music_v4_1211.py',
        'relax_kirby_branches_v2_1211.py','optimize_kirby_voice_writers_1211.py'):
        key='tools/audit/'+name
        assert proof['bindings'][key]==H((ROOT/key).read_bytes()),key
    for row in proof['static']['executable_and_literal_tables']:
        a,b=row['CPU'];assert H(raw[off(108,a):off(108,b)])==row['SHA256']
    # Retained raw-bank holes now contain TMNT samples. Only the exact
    # complete source-reader domains, not whole-bank equality, are required.
    readsets=defaultdict(set);track_rows=[]
    for key,row in proof['tracks'].items():
        assert row['passed']and row['exact_recurrence']and not row['page8_reads']
        for domain in row['ROM_data_domains']:
            bank=domain['bank']
            for a,b in domain['CPU_half_open']:
                assert not(bank==108 and overlap(a&8191,(b-1&8191)+1,LO&8191,HI&8191))
                assert bank in(104,105,106,107),('Unexpected complete Kirby reader bank',key,domain)
                for pc in range(a,b):
                    expected=source[128+(bank-104)*8192+(pc&8191)]
                    assert raw[off(bank,pc)]==expected,('Current read-domain changed',key,bank,pc)
                    readsets[bank].add(pc&8191)
        values=row['mapper_values'].get(str(0x5115),[])
        assert set(v&127 for v in values)<=set(range(104,108))
        track_rows.append(dict(track=int(key),first=row['first'],period=row['period'],play_calls=row['play_calls'],
            boundary_SHA256=row['canonical_boundary_SHA256'],A_tags=values))
    # All positive source map publishers are fed by the typed init table.
    publishers=[(pc,r['op'],r['operand'])for pc,r in heads.items()
        if r['mode']in('abs','abx','aby')and r['op']in('STA','STX','STY')and r['operand']in(0x5ffa,0x5ffb)]
    assert sorted(publishers)==[(0x8134,'STX',0x5ffa),(0x8138,'STX',0x5ffb)]
    assert source[6]==58
    songbanks=source[128+0xa05:128+0xa05+58];assert set(songbanks)=={2,4,6}
    assert heads[0x812d]['op']=='LDA'and heads[0x812d]['operand']==0x8a05 and heads[0x812d]['mode']=='abx'
    assert heads[0x8133]['op']=='TAX'and heads[0x8137]['op']=='INX'
    assert not any(r['op']in('LDX','TAX','TSX','INX','DEX')for pc,r in heads.items()if 0x812d<pc<0x8133)
    incoming=[(pc,r['op'])for pc,r in heads.items()if r['op']in('JSR','JMP')and r['operand']==0x8105]
    assert sorted(incoming)==[(0x8023,'JSR'),(0xfff7,'JMP')]
    assert heads[0x801e]['op']=='LDA'and heads[0x801e]['mode']=='imm'and heads[0x801e]['operand']==255
    assert heads[0x8020]['op']=='STA'and heads[0x8020]['n']==3
    # Every public host init clears512 native work bytes and installs maps
    # before dispatch; source negativeFF internal reset skips the publisher.
    current=Legacy.SunnyHost.program();a=current['a'];hostsymbols=a['symbols']
    tracks=hostsymbols['JKirbyTracks']
    registered=raw[off(102,tracks):off(102,tracks)+12]
    assert sorted(registered)==sorted(map(int,proof['tracks']))
    ahost=current['sources']['a']
    assert 'ldx #7\nJMaps:\ntxa\ncpx #4\nbcc JSyMapValue\nlda #8\nJSyMapValue:\nsta $7400,x\ndex\nbpl JMaps'in ahost
    assert 'sta $7600,x\nsta $7700,x'in ahost
    dmcpath=ROOT/'docs/qa/kirby-dmc-review-1211.json'
    dmc=json.loads(dmcpath.read_bytes())['stages']['descriptor_closure']
    assert dmc['passed']and dmc['full_future_source_descriptor_domain_closed']
    sample=source[128+0x8c00:128+0x8fe1]
    assert raw[off(109,0xf980):off(109,0xfd61)]==sample
    for rate,address,length,*_ in dmc['configurations']:
        first=0xc000+64*((address+0xf6)&255);end=first+16*length+1
        assert 0xf980<=first<end<=0xfd61
    return dict(passed=True,current_source_heads=len(heads),source_NSF_SHA256=H(source),
        registered_songs=list(registered),complete_retained_recurrences=track_rows,
        retained_proof=str(proofpath.relative_to(ROOT)),retained_proof_SHA256=H(proofpath.read_bytes()),
        current_raw_read_domain_bytes={str(b):len(v)for b,v in sorted(readsets.items())},
        exact_all_future_registered_source_read_domains_rebound=True,
        map_publishers=sorted(publishers),source_song_bank_table=dict(CPU=[0x8a05,0x8a3f],bytes=songbanks.hex(),values=sorted(set(songbanks))),
        source_init_ingress=incoming,host_initial_maps=[0,1,2,3,8,8,8,8],
        A_domain=[104,105,106,107],
        transition_scope='Each host JInitTrack clears both source work pages and reseeds all8maps before init; fixed tables use104, paired source pages2/4/6 map105/106/107. Internal A=FF reset skips the paired publisher. Cross-track resets cannot inherit an A108 map. The exact full recurrence proof closes registered pointer/control commands beyond a short playback prefix.',
        DMC=dict(configurations=len(dmc['configurations']),physical_E=109,CPU=[0xf980,0xfd61],SHA256=H(sample),receipt_SHA256=H(dmcpath.read_bytes())))


def smb3(raw,p):
    component,rows,dictionary,pool=SMB.inputs();z=p['symbols'];bound=[]
    assert len(pool)==7706 and raw[off(111,0xa000):off(111,0xa000)+len(pool)]==pool
    emitted=component['emitted_namespace_assembly']
    assert 'cmp #$19\n beq Loop'in emitted and 'Loop:jsr B323Loop\n jmp Read'in emitted
    assert 'lda B323LoopLo,x\n sta XgAudioPtr\n lda B323LoopHi,x\n sta XgAudioPtr+1\n jmp B323ResetDecoder'in emitted
    assert raw[off(108,z['JSmb3Tick']):off(108,z['JSmb3Tick'])+5]==bytes.fromhex('a9ef8d1551')
    for name in('B323IntroBanks','B323LoopBanks'):
        assert set(raw[off(108,z[name]):off(108,z[name])+12])=={111}
    for row in rows:
        transformed=SMB.Capacity.pair_encode(row['units'],dictionary)
        a=row['root']-0xa000;b=a+row['packed_bytes'];blob=pool[a:b]
        decoded=SMB.Capacity.Long.decode(blob,len(transformed))
        assert decoded==transformed and SMB.Capacity.pair_decode(decoded,dictionary)==row['plain']
        assert row['units'][-1]==b'\x19'and 0<=a<b<=7706
        bound.append(dict(role=row['role'],kind=row['kind'],bank=111,A_CPU=[0xa000+a,0xa000+b],bytes=len(blob),SHA256=H(blob)))
    assert len(rows)==24 and len(dictionary)==240
    return dict(passed=True,complete_registered_intro_loop_streams=bound,pool_bytes=len(pool),pool_SHA256=H(pool),
        dictionary_entries=240,raw_source_bank=111,no_speculative_input_read=True,
        terminal19_resets_to_registered_loop_before_another_read=True,
        history_RAM=[0x7400,0x7c00],sample_E_banks=[109,110],sample_E_ranges=[[0xf140,0xf941]],
        source_reader='B3RawByte reads exact(Aptr),Y withY0 then increments16-bit pointer; all24finite token streams fully decoded, not a playback-prefix sample.')


def foreign(raw):
    table=raw[off(79):off(80)];public=[];allpublic=[]
    for i in range(144):
        ix=table[0x1975+i];tag=table[0x1a33+ix];pc=table[0x18e5+i]|table[0x1a05+ix]<<8
        allpublic.append((i,tag,pc))
        if tag&127==108:public.append((i,tag,pc))
    rda=[];allrda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            row=(kind,i,raw[bo+i],raw[ho+i]);allrda.append(row)
            if row[2]&127==108:rda.append(row)
    assert not public and not rda
    biaspath=ROOT/'docs/qa/music-bias-1213.json';bias=json.loads(biaspath.read_bytes())
    prior={r['id']:r for r in C.authority()['records']};current={r['id']:r for r in bias['rows']}
    assert set(current)==set(range(66))-Legacy.RETIRED-{29,47}
    root=off(38,0xc0fc);active=[];dormant=[];extents=[]
    for i in range(66):
        alias={29:0,47:38}.get(i,i);r=current.get(alias,prior[i])
        bank=raw[root+i];pc=raw[root+66+i]|raw[root+132+i]<<8
        a=off(bank&127,pc);b=a+r['bytes'];row=dict(id=i,bank=bank,CPU=pc,file=[a,b],bytes=r['bytes'])
        if i in Legacy.RETIRED:dormant.append(row);continue
        assert H(raw[a:b])==r.get('encoded',r.get('SHA256'))
        assert not overlap(a,b,*SPAN)
        if alias!=i:assert(bank,pc)==(raw[root+alias],raw[root+66+alias]|raw[root+132+alias]<<8)
        active.append(row);extents.append((a,b))
    assert len(active)==54 and len(dormant)==12
    return dict(passed=True,public144_bank108_entries=public,RDA224_bank108_entries=rda,
        public_table_SHA256=H(json.dumps(allpublic).encode()),RDA_table_SHA256=H(json.dumps(allrda).encode()),
        active54_full_legacy_score_extents=active,dormant12_bypassed_original_records=dormant,
        dormant_guard='Exact current C38 typed13/17 and A102 joint host/gates bound by compiler(); original descriptor bytes are not a public raw-pointer ABI.',
        descriptor_SHA256=H(raw[root:root+198]),current_bias_SHA256=H(biaspath.read_bytes())),extents


def packets(raw):
    p=Prince.inspect(raw);j=Jay.inspect(raw)
    assert p['byte_restore']and j['byte_group']
    # Current Jay info includes the exact decoded original scatter image.
    decoded=j['decoded']
    archive=raw[CF.AT:CF.AT+15360]
    assert H(archive[:512])==CF.Parent.NEW_SHA
    streams=[]
    for a,b,size in((512,5949,8192),(5949,9979,6912),(9979,14975,8192)):
        out,*_=CF.parse(archive[a:b],size);streams.append(bytes(out))
    payload=streams[0]+b'\xff'*1280+streams[1]+streams[2]
    assert H(payload)==CF.PAYLOAD_SHA
    domains=[('current_PRG',raw[16:1048592],16),('current_CHR',raw[1048592:],1048592)]
    domains += [(f'Prince_role{i}',bytes(v),None)for i,v in enumerate(p['chunks'])]
    domains += [('Jay_Steve_scatter',bytes(decoded),None),('CF_decoded24K',payload,None)]
    return domains


def ingress(raw,p,score_extents):
    domains=packets(raw);patterns=set()
    tails=('205a01','4c5a01','205d01','4c5d01','4c2cfe','20c280','4cc280','20c580','4cc580',
        '8d1451','8d1551','8d1651','8d1751','8d45018d1551','8da17d8d1651','8da17da9ec8d1651')
    for tail in tails:patterns.add(bytes.fromhex('a9ec'+tail))
    for op,store in((0xa2,0x8e),(0xa0,0x8c)):
        for reg in range(0x5114,0x5118):patterns.add(bytes((op,0xec,store))+reg.to_bytes(2,'little'))
    leads=[];unknown=[]
    for name,data,base in domains:
        for needle in sorted(patterns):
            pos=0
            while(pos:=data.find(needle,pos))>=0:
                at=base+pos if base is not None else None
                bank=(at-16)//8192 if at is not None and at<1048592 else None
                role=None
                if bank in(104,105,106,107)or(bank==108 and(at-16)&8191>=0x1000):role='Original NSF raw data, never native instruction head'
                elif at is not None and any(a<=at and at+len(needle)<=b for a,b in score_extents):role='Exact full encoded active legacy music record'
                elif bank in(109,110)and at==off(bank,0xfd84)and needle==bytes.fromhex('a9ec8da17d8d1651'):role='Bound typed JCallBridge C108 publication'
                row=dict(domain=name,offset=pos,file=at,bank=bank,pattern=needle.hex(),classification=role)
                leads.append(row)
                if role is None:unknown.append(row)
                pos+=1
    return dict(passed=not unknown,canonical_bank108_leads=leads,unclassified=unknown,
        scanned_domains=[dict(name=n,bytes=len(b),SHA256=H(b))for n,b,_ in domains],
        retained_fixed_PRG8_banks=[126],retained_E_banks=[43,109,110,119,120,125,127],
        scope='Current authored typed public/private/RDA/ART and saved-bank restore contracts. Byte-pattern census is an independent regression lead check; it does not establish arbitrary machine-code reachability by itself. No arbitrary synthesized bank values, malformed pointers, forged stacks or old savestates.')


def review(raw):
    assert H(raw)==PIN
    p,owner=compiler(raw);code=code_literals(raw,p);k=kirby(raw,p);b=smb3(raw,p);f,extents=foreign(raw);i=ingress(raw,p,extents)
    result=dict(passed=i['passed'],source_only=True,Mesen=False,ROM_files=0,allocation_granted=False,
        current_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),owner=owner,code_literals=code,
        Kirby=k,SMB3=b,foreign_tables=f,current_ingress=i,
        conclusion='Exact206B reader exclusion under current initialized typed owner contracts; root may separately grant a scoped child only after reviewing this receipt.'if i['passed']else'Unclassified current publisher/data lead remains; no free-space or allocation claim.',
        bindings={str(Path(v).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(v).read_bytes())for v in(
            __file__,Legacy.__file__,Page8.__file__,C.__file__,C.Kirby.__file__,C.Kirby.V1.__file__,C.Relax.__file__,C.Voices.__file__,
            SMB.__file__,SMB.Capacity.__file__,SMB.Capacity.Long.__file__,Residency.__file__,Legacy.SunnyHost.__file__,
            Prince.__file__,Prince.Build.__file__,Jay.__file__,Jay.Build.__file__,CF.__file__,CF.Parent.__file__)})
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);args=ap.parse_args()
    q=review(C.ROM.read_bytes());path=args.output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['JointC108_tail_reader_exclusion_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JOINT_C108_TAIL',q['passed'],q['current_SHA256'],'bytes206','unknown',len(q['current_ingress']['unclassified']),flush=True)


if __name__=='__main__':main()
