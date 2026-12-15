"""Current reader leads for two historical score-tail candidates; no grant.

Keep the six-page CHR capacity study untouched. This audit records positive
reader bindings and every unresolved alias/data/code lead, never treating
the lack of a byte pattern as a complete executable-graph proof.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import re

import inventory_cold_storage_current_1215 as I
import audit_prg111_ui_funding_1214 as Legacy
import check_shared_tail_residency_1130 as Residency
import compose_excite_music_1213 as Excite
import compose_thomas_music_1213 as Thomas
import compose_karnov_music_1213 as Karnov

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
SPANS=((57,0xb0a8,0xb74a),(42,0xa324,0xa6f9))
TARGETS={r[0]for r in SPANS}
off=Legacy.off


def overlap(a,z,b,y):return max(a,b)<min(z,y)


def prior_ownership():
    cfg=(ROOT/'smb1base-mmc5-expanded.cfg').read_text()
    source=(ROOT/'src/expanded_music.inc').read_text()
    rows=[]
    bias=json.loads((ROOT/'docs/qa/music-bias-1213.json').read_bytes())
    for bank,lo,hi in SPANS:
        memory=f'XG_MUSIC_{bank:02X}_MEM';segment=f'XG_MUSIC_{bank:02X}'
        memory_line=re.search(r'^\s*'+memory+r':[^\n]+$',cfg,re.M)
        assert memory_line and f'bank=${bank:02x}'in memory_line[0]
        declarations=re.findall(r'^\s*(\w+):\s*load\s*=\s*'+memory+r'\b[^\n]*$',cfg,re.M)
        assert declarations==[segment]
        asset=f'audio/expanded/playlist-{bank-39:02x}.bin'
        expected=f'.segment "{segment}"\n.incbin "{asset}"'
        assert source.count(expected)==1
        blob=(ROOT/asset).read_bytes();assert len(blob)==8192
        a,z=off(bank,lo),off(bank,hi)
        prior=[{k:r[k]for k in('id','start','end','bytes','saved')}for r in bias['rows']if overlap(a,z,r['start'],r['end'])]
        # Every candidate byte lies in the old authenticated score spans.
        covered=set()
        for row in prior:covered.update(range(max(a,row['start']),min(z,row['end'])))
        assert len(covered)==z-a
        rows.append(dict(bank=bank,A_CPU=[lo,hi],file=[a,z],bytes=z-a,
            original_memory_declaration=memory_line[0].strip(),original_sole_segment=segment,
            original_asset=asset,asset_bytes=len(blob),asset_SHA256=H(blob),prior_score_records=prior,
            prior_owner_basis='Exclusive authored linked music asset plus all exact old score-record byte spans. This records source ownership; no current nonmusic reader exclusion follows from CFG alone.'))
    return rows


def public_and_graphics(raw):
    public=[];bank_data=raw[off(79):off(80)]
    for i in range(144):
        kind=bank_data[0x1975+i];tag=bank_data[0x1a33+kind]
        pc=bank_data[0x18e5+i]|bank_data[0x1a05+kind]<<8
        if tag&127 in TARGETS:public.append(dict(row=i,tag=tag,PC=pc))
    rda=[];all_rda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            row=dict(kind=kind,row=i,bank=raw[bo+i]&127,page=raw[ho+i])
            all_rda.append(row)
            if row['bank']in TARGETS:rda.append(row)
    b=I.Actors.Keepers.Host.W.Symbols.bundle()
    art_at=I.Actors.Keepers.Host.W.location(b,'DwResidentGraphicsBanks')
    art=raw[art_at:art_at+18]
    return dict(public144_target_banks=public,RDA224_target_banks=rda,
        current_named_resident_ART_banks=sorted({v&127 for v in art}),
        named_ART_target_intersections=sorted({v&127 for v in art}&TARGETS),
        public_table_SHA256=H(bank_data[0x18e5:0x1ac3]),
        RDA_table_SHA256=H(json.dumps(all_rda,sort_keys=True).encode()),
        named_ART_file_offset=art_at,named_ART_bytes=art.hex(),
        registered_reader_exclusion=not public and not rda and not ({v&127 for v in art}&TARGETS))


def packet_domains(raw):
    p=I.Prince.inspect(raw);j=I.Jay.inspect(raw)
    cf=I.CF.decode_payload(raw[I.CF.AT:I.CF.AT+15360])
    cf_cookie=bytes.fromhex('a71f0007')+sha256(cf).digest()[:12]
    assert all(raw[a:a+16]==cf_cookie for a in I.CF.COOKIE_SITES)
    domains=[('current_PRG',raw[16:I.CHR],16),('current_CHR',raw[I.CHR:],I.CHR)]
    domains += [(f'Prince_role{i}',v,None)for i,v in enumerate(p['chunks'])]
    domains += [('Jay_Steve_scatter',j['decoded'],None),('CF_decoded_24K',cf,None)]
    return domains


def bank_leads(domains):
    results=[]
    tails=('205a01','4c5a01','205d01','4c5d01','4c2cfe','20c280','4cc280','20c580','4cc580',
           '8d1451','8d1551','8d1651','8d1751','8d45018d1551','8da17d8d1651')
    for name,data,base in domains:
        leads=[]
        for bank in sorted(TARGETS):
            for opcode,store in((0xa9,0x8d),(0xa2,0x8e),(0xa0,0x8c)):
                patterns=[]
                if opcode==0xa9:patterns += [(bytes((opcode,bank|128))+bytes.fromhex(t),t)for t in tails]
                patterns += [(bytes((opcode,bank|128,store))+reg.to_bytes(2,'little'),f'{store:02x}{reg:04x}')for reg in range(0x5114,0x5118)]
                for needle,role in patterns:
                    pos=0
                    while(pos:=data.find(needle,pos))>=0:
                        leads.append(dict(offset=pos,file_offset=None if base is None else base+pos,
                            bank=bank,kind='literal bank/call/mapper lead',pattern=needle.hex(),role=role,
                            context=data[max(0,pos-12):pos+len(needle)+12].hex()))
                        pos+=1
            # Full canonical target-setup includes actual destination PC.
            for pos in range(len(data)-14):
                if(data[pos]==data[pos+5]==data[pos+10]==0xa9 and data[pos+2:pos+5]==bytes.fromhex('8d6c01')
                   and data[pos+7:pos+10]==bytes.fromhex('8d6d01')and data[pos+11]==bank|128
                   and data[pos+12]in(0x20,0x4c)and data[pos+13:pos+15]in(bytes.fromhex('5a01'),bytes.fromhex('5d01'),bytes.fromhex('2cfe'))):
                    leads.append(dict(offset=pos,file_offset=None if base is None else base+pos,
                        bank=bank,kind='canonical complete target setup',PC=data[pos+1]|data[pos+6]<<8,
                        pattern=data[pos:pos+15].hex()))
        # Deduplicate the direct-store subset present in the wider list.
        unique={json.dumps(v,sort_keys=True):v for v in leads}
        results.append(dict(domain=name,bytes=len(data),SHA256=H(data),leads=list(unique.values())))
    return results


def confirmed_audio_owners(raw):
    """Bind the actual later producers occupying both proposed tails."""
    docs={n:json.loads((ROOT/f'docs/qa/{n}-component-1213.json').read_bytes())for n in('excite','thomas')}
    rows=[]
    for name,doc in docs.items():
        component=Excite.Bike if name=='excite'else Thomas.Kung
        assert doc['passed']and doc['qualification']['passed']
        assert H(Path(component.__file__).read_bytes())==doc['source_recipe_SHA256']
        banks={k:57 for k in doc['layout']}if name=='excite'else doc['physical_banks']
        for key,record in doc['layout'].items():
            bank=banks[key];a=off(bank,record['start']);blob=raw[a:a+record['bytes']]
            assert H(blob)==record['SHA256'],('Current authored component',name,key)
            rows.append(dict(owner=name,role=key,bank=bank,A_CPU=[record['start'],record['end']],
                bytes=record['bytes'],SHA256=H(blob),exact_retained_component=True))
    bike=docs['excite'];z={'DkMusic'+k:bike['exports']['EbMusic'+k]for k in('Init','Cue','Tick')}
    z.update(DkActive=bike['active_byte'],LoopMask=0x6f55)
    host=Excite.JR.D.SOURCE[Excite.JR.D.SOURCE.index(' lda $0777'):].replace('#28','#37')
    host=host.replace(' sta LoopMask\n bne Cue',' ldy Loops,x\n sty LoopMask\n bne Cue')
    source=''.join(f'{k}=${v:04x}\n'for k,v in z.items())+Excite.GATE+'.segment "HOST"\n'+host+'.byte '+','.join(map(str,Excite.MASKS))+'\nLoops:\n.byte '+','.join(map(str,Excite.LOOPS))+'\n'
    built=Excite.assemble(source,{'GATE':(0xdfd1,47),'HOST':(0xb0a8,216)})
    for key,bank,pc in(('GATE',47,0xdfd1),('HOST',57,0xb0a8)):
        blob=built['images'][key];assert raw[off(bank,pc):off(bank,pc)+len(blob)]==blob
        rows.append(dict(owner='excite',role=key,bank=bank,A_CPU=[pc,pc+len(blob)],bytes=len(blob),SHA256=H(blob),exact_source_reassembly=True))
    th=docs['thomas'];z={'DkMusic'+k:th['exports']['ThMusic'+k]for k in('Init','Cue','Tick')}
    z.update(DkActive=th['active_byte'],LoopMask=0x6f59)
    host=Thomas.JR.D.SOURCE[Thomas.JR.D.SOURCE.index(' lda $0777'):].replace('#28','#$ca')
    host=host.replace('jmp $df1c','jmp Restore').replace('jmp $df0b','lda #0\n sta $0101\n sta $0102\n sta $0103\n sta $0104\n sta $0105\nRestore:\n lda #$a6\n jmp $9a0c')
    host=host.replace(' sta LoopMask\n bne Cue',' ldy Loops,x\n sty LoopMask\n bne Cue')
    source=''.join(f'{k}=${v:04x}\n'for k,v in z.items())+'.segment "HOST"'+Thomas.GATE.split('.segment "HOST"',1)[1]+host+'.byte '+','.join(map(str,Thomas.MASKS))+'\nLoops:\n.byte '+','.join(map(str,Thomas.LOOPS))+'\n'
    source=source.replace('Masks:', '.segment "TABLES"\nMasks:')
    built=Thomas.assemble(source,{'HOST':(0xa642,183),'TABLES':(0xde82,170)})
    for key,bank,pc in(('HOST',42,0xa642),('TABLES',114,0xde82)):
        blob=built['images'][key];assert raw[off(bank,pc):off(bank,pc)+len(blob)]==blob
        rows.append(dict(owner='thomas',role=key,bank=bank,A_CPU=[pc,pc+len(blob)],bytes=len(blob),SHA256=H(blob),exact_source_reassembly=True))
    # The current Karnov/Thomas bridge preserves the previously authored
    # Thomas target A647; its alternative34 owner goes to17:A22B.
    source=Karnov.GATE.split('.segment "THOMAS"',1)[1].split('.segment "PRINCE"',1)[0]
    bridge=Thomas.assemble('.segment "THOMAS"\n'+source,{'THOMAS':(0xde97,21)})['images']['THOMAS']
    assert raw[off(114,0xde97):off(114,0xde97)+len(bridge)]==bridge
    rows.append(dict(owner='thomas',role='current_Karnov_Thomas_bridge',bank=114,A_CPU=[0xde97,0xde97+len(bridge)],bytes=bridge.hex(),exact_source_reassembly=True))
    # Execute the two real source-guarded bank admissions only as far as
    # their first entry into the occupied tail. No donor profile reruns.
    class Memory(list):
        def __init__(self,c_bank):
            super().__init__([0]*65536);self.a_bank=0x80;self.c_bank=c_bank
        def __getitem__(self,at):
            if isinstance(at,int)and 0xa000<=at<0xc000:return raw[off(self.a_bank&127,at)]
            if isinstance(at,int)and 0xc000<=at<0xe000:return raw[off(self.c_bank&127,at)]
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if at==0x5115:self.a_bank=value
            elif at==0x5116:self.c_bank=value
            super().__setitem__(at,value)
    admissions=[]
    for owner,c_bank,pc,arg,target_bank,target in(('excite',47,0xdfd1,37,57,0xb0a8),('thomas',114,0xde97,10,42,0xa647)):
        m=Memory(c_bank);cpu=I.Actors.Lease.NesMPU(memory=m,pc=pc);cpu.a=arg
        for count in range(40):
            if cpu.pc==target:break
            cpu.step()
        else:raise AssertionError(('Current admitted audio bridge',owner))
        assert m.a_bank==(target_bank|128)
        admissions.append(dict(owner=owner,entry_bank=c_bank,entry_PC=pc,A=arg,
            target_A_bank=target_bank,target_PC=target,instructions=count,cycles=cpu.processorCycles))
    return dict(passed=True,decision='REJECT_BOTH_LARGE_INTERVALS_CURRENT_AUDIO_OWNERS',
        current_components_and_hosts=rows,actual_typed_admissions=admissions,
        Thomas_981B_entirely_in_existing_allocation_envelopes=True,
        Thomas_current_code_subranges=[[0xa324,0xa642],[0xa642,0xa6e9]],
        Thomas_small_gap_only_ungranted=[[0xa6e9,0xa6f9]],
        Excite_current_code_data_subranges=[[0xb0a8,0xb14c],[0xb180,0xb47e],[0xb480,0xb696]],
        Excite_declared_host_envelope=[0xb0a8,0xb180],
        Excite_small_gaps_only_ungranted=[[0xb14c,0xb180],[0xb47e,0xb480],[0xb696,0xb74a]],
        source_reader_exclusion_complete=False,
        scope='Positive current code/data/bridge ownership conclusively rejects a new allocation of either proposed whole interval. Bike gaps52B+2B+180B and Thomas16B remain reserved; no byte-scan-based retirement or other-reader theorem is asserted.')


def run(output):
    raw=I.ROM.read_bytes();assert H(raw)==I.PIN
    own=prior_ownership();registered=public_and_graphics(raw)
    _,host=Legacy.program_bind(raw);music=Legacy.foreign_tables(raw)
    music_hits=[]
    for row in music['current_full_active_legacy_records']:
        bank,pc=row['root'];a=off(bank&127,pc);z=a+row['bytes']
        for b,lo,hi in SPANS:
            if overlap(a,z,off(b,lo),off(b,hi)):music_hits.append(row)
    assert not music_hits
    domains=bank_leads(packet_domains(raw));owners=confirmed_audio_owners(raw)
    q=dict(passed=True,source_only=True,current_SHA256=H(raw),Mesen=False,ROM_files=0,allocation_granted=False,
        candidates=own,current_registered_readers=registered,
        current_legacy_host_guard=host,current54_legacy_score_intersections=music_hits,
        canonical_and_literal_bank_leads=domains,
        confirmed_current_audio_owners=owners,
        decision=owners['decision'],
        source_reader_exclusion_complete=False,
        remaining=['Both proposed whole spans are rejected: current Excitebike and Thomas music code/host/data occupy them.',
            'The small bike gaps52B+2B+180B and Thomas16B require separate complete score/index/interior-entry and other-reader proofs if root wants to pursue them.',
            'An additional literal C42→DA0C lead lies outside the A324..A6F9 target; its classification is unnecessary for this positive-ownership rejection.',
            'Rebind complete CURRENT dynamic E/DMC publisher/helper/lookup domains (historical1203/1130 census predates43/109/110 and imported NSF hosts).',
            'Close any current non-RDA indirect A/C data borrower or cold PPU-source bridge of the exact two intervals under its typed entry, not arbitrary corrupt pointers.',
            'Confirm later explicit allocations/compiled producers do not own any score-tail bytes; original CFG/music ownership alone is insufficient.'],
        sources={Path(p).name:H(Path(p).read_bytes())for p in(__file__,I.__file__,Legacy.__file__,Residency.__file__,Excite.__file__,Thomas.__file__,Karnov.__file__)})
    assert I.ROM.read_bytes()==raw
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Current_cold_PRG_residual_reader_review_1215']=q
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=True,registered=registered['registered_reader_exclusion'],
        leads={v['domain']:len(v['leads'])for v in domains},closed=q['source_reader_exclusion_complete'])),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();run(a.output)
