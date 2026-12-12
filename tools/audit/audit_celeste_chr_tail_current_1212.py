"""Current typed Celeste tail review; source CPU only, no cartridge writer.

Rebind existing exact owner evidence rather than treating old source layouts
or nonzero/zero payload bytes as grants.  Keep actual failed/unknown edges.
"""
from pathlib import Path
import json
import traceback
import re
import inspect
from collections import Counter
import prototype_chr_zero_alias_1212 as Base
import audit_steve_wave_carrier_1113 as Keepers
import steve_armor_art_1112 as Art
import sunny_integrated_controls_v1 as Sunny
from celeste_host_controls_v4 import cmseed

ROOT,H,ROM,PIN=Base.ROOT,Base.H,Base.ROM,Base.PIN
OUT=ROOT/'build/celeste-chr-tail-current-1212/receipt.json'
TAIL=set(range(743,756))


def off(bank,pc):return 16+bank*8192+(pc&8191)


def bytes_at(raw,bank,pc,n):return raw[off(bank,pc):off(bank,pc)+n]


def source_tables(raw,b):
    w=Base.Compiler.Joint.Old.T.W
    ledger=json.loads(Art.LEDGER.read_bytes());assert H(Art.LEDGER.read_bytes())==Art.LEDGER_PIN
    exact=[];changed=[]
    for row in ledger['current_table_bindings']:
        (exact if H(raw[row['offset']:row['offset']+row['bytes']])==row['SHA256']else changed).append(row['name'])
    assert len(exact)==44 and len(changed)==10
    # The old full authority genuinely fails its exact historical FF image
    # reproduction on this newer parent.  Preserve that negative, reuse only
    # its independently executed table/selector prefix, then rebind the actual
    # current FF graph below.  Do not assert old source reproduction here.
    prefix=inspect.getsource(Keepers.current_writers).split('    old_ff=',1)[0]
    prefix+='    return dict(changed_tables_rebound=rebound,whole_tables_exact=len(exact))\n'
    scope=dict(Keepers.__dict__);exec(compile(prefix,'<source-table-only-prefix>','exec'),scope)
    authority=scope['current_writers'](raw)
    assert set(authority['changed_tables_rebound'])==set(changed)
    domains=dict(ledger['exact_finite_domains'])
    old_smb=domains.pop('SMB3 seven forms81frames')
    domains['SMB3 current shared table and seven offsets']=list(range(524,544))
    # Current real CmDraw has the already-qualified one-window patch.  Source
    # src/celeste_mario_render.s still contains the obsolete four-window loop.
    pc=w.address(b,'CmDraw');at=w.location(b,'CmDraw')
    assert raw[at+46:at+56]==bytes.fromhex('c001d0d94cfabdeaeaea')
    bank_at=w.location(b,'CmArtBanks');banks=list(raw[bank_at:bank_at+26])
    assert set(banks)=={0,1,2}
    domains['Celeste']=[740+x for x in sorted(set(banks))]
    # Retired table aliases are replaced by their reached current domains.
    # The other inherited domains are conservative supersets, so exclusion
    # remains valid even where they deliberately retain unused values.
    hits={name:sorted(TAIL.intersection(values))for name,values in domains.items()if TAIL.intersection(values)}
    assert not hits,hits
    private=[]
    for row in ledger['inherited_private_writer_chunks_exact']:
        exact_chunk=any(H(raw[Base.CHR+p*1024:Base.CHR+(p+1)*1024])==row['SHA256']for p in row['pages'])
        private.append(dict(segment=row['segment'],pages=row['pages'],whole_chunk_exact=exact_chunk))
    assert sum(r['whole_chunk_exact']for r in private)==13
    assert {r['pages'][0]for r in private if not r['whole_chunk_exact']}=={898,900}
    return dict(passed=True,tables=54,whole_tables_exact=exact,changed_tables_source_rebound=authority['changed_tables_rebound'],
        current_authority=authority,inherited_finite_domains=len(domains),candidate_intersections=hits,
        discarded_stale_SMB3_domain_included_impossible_pages=any(v>1023 for v in old_smb),
        actual_SMB3_domain=list(range(524,544)),current_CmDraw_PC=pc,
        actual_CmDraw_changed_body_hex=raw[at:at+56].hex(),actual_Celeste_frame_bank_values=banks,
        Celeste_pages=domains['Celeste'],private_chunks=private,
        historical_full_authority_binding_failed='Exact source-reproduced FF893..900 differs on current4fa; table prefix only was reused.',
        table_prefix_source_SHA256=H(prefix.encode()),FF_current=ff_current(raw))


def ff_current(raw):
    import check_sonic_eighth_cold_owner_1110 as F
    old=F.C.ROM.read_bytes();assert H(old)==F.C.PIN
    before=F.FF.proposal(old)[0]
    bundle=F.C.Current.W.bundle(raw)
    roots0=F.FF.Funding.gateways(before,F.C.Current.W.bundle(before))
    roots1=F.FF.Funding.gateways(raw,bundle)
    roots_equal=roots0==roots1 and len(roots0)==37
    base=Base.CHR+893*1024;kernels=[r[base:base+8192]for r in(before,raw)]
    flows=[F.FF.Funding.walk(r,[pc for _,pc in roots])for r,roots in zip(kernels,(roots0,roots1))]
    chrbyte=F.Alias.address(bundle,'SmChrBank')
    def writers(kernel,flow):
        direct={};indirect={}
        for pc,row in flow[0].items():
            op,mode=row['mnemonic'],row['mode']
            if op not in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')or mode=='acc':continue
            blob=kernel[pc-0xa000:pc-0xa000+row['bytes']]
            if mode in('inx','iny','ind'):indirect[pc]=blob.hex();continue
            if mode not in('abs','abx','aby'):continue
            operand=int.from_bytes(blob[1:],'little');hi=operand+(255 if mode in('abx','aby')else 0)
            if operand<=chrbyte<=hi or any(operand<=b and a<=hi for a,b in((0x2000,0x2007),(0x5000,0x5207))):direct[pc]=blob.hex()
        return direct,indirect
    before_w,after_w=[writers(k,f)for k,f in zip(kernels,flows)]
    ranges=((0xb443,0xb620),(0xb68b,0xb6fe),(0xbb60,0xbcef))
    literal=[kernels[0][lo-0xa000:hi-0xa000]==kernels[1][lo-0xa000:hi-0xa000]for lo,hi in ranges]
    records=before[16+93*8192:16+94*8192]==raw[16+93*8192:16+94*8192]
    passed=roots_equal and before_w==after_w and all(literal)and records and not any(f[2]for f in flows)
    targeted=ff_targeted(raw,kernels[1])
    return dict(passed=passed,target743_755_exclusion=targeted,
        actual_gateway_counts=[len(roots0),len(roots1)],gateway_roots_exact=roots_equal,
        removed_gateway_pairs=sorted(set(roots0)-set(roots1)),added_gateway_pairs=sorted(set(roots1)-set(roots0)),
        reachable_instructions=[len(f[0])for f in flows],
        all_direct_CHR_MMIO_writer_and_indirect_writer_sites_exact=before_w==after_w,
        direct_writer_counts=[len(w[0])for w in(before_w,after_w)],indirect_writer_counts=[len(w[1])for w in(before_w,after_w)],
        body_publication_pickup_ranges=[dict(start=lo,end=hi,literal=v)for(lo,hi),v in zip(ranges,literal)],
        source_record_bank93_exact=records,unresolved_indirect_jumps=[f[2]for f in flows],
        current_complete_ROM_source_reproduced=False,
        retained_baseline_input=str(F.C.ROM.relative_to(ROOT)),retained_baseline_SHA256=H(old),
        new_or_changed_direct_writers=[dict(PC=pc,before=before_w[0].get(pc),after=after_w[0].get(pc))for pc in sorted(set(before_w[0])|set(after_w[0]))if before_w[0].get(pc)!=after_w[0].get(pc)],
        new_or_changed_indirect_writers=[dict(PC=pc,before=before_w[1].get(pc),after=after_w[1].get(pc))for pc in sorted(set(before_w[1])|set(after_w[1]))if before_w[1].get(pc)!=after_w[1].get(pc)])


def ff_targeted(raw,kernel):
    from verify_native_relocation import NesMPU
    body=bytes.fromhex('a000b1038506291f8d7f5c1869f48d086b')
    fx=bytes.fromhex('b1038d7f5c1869f48d086b')
    publish=bytes.fromhex('ad7f5c1869f4a2029001e8ac0e5c4c75a2')
    assert kernel[0x14d7:0x14d7+len(body)]==body
    assert kernel[0x686:0x686+len(fx)]==fx
    assert kernel[0x15ff:0x15ff+len(publish)]==publish
    stores=[0xa000+i for i in range(8190)if kernel[i:i+3]==bytes.fromhex('8d086b')]
    assert stores==[0xa68e,0xb4e5]
    counts=list(kernel[0x800:0x80e]);starts=list(kernel[0x80e:0x81c])
    indices={start+n for start,count in zip(starts,counts)for n in range(count)}
    assert indices==set(range(44))
    pointers=[kernel[0x81c+i]+256*kernel[0x848+i]for i in range(44)]
    assert all(0xa000<=p<0xbffc for p in pointers)
    fx_pages=[kernel[p-0xa000+3]for p in pointers];assert set(fx_pages)<=set(range(32))
    m=[0]*65536;m[0xa000:0xc000]=kernel;m[3],m[4]=0,0x78
    lows=set();physical=set();cases=0
    for value in range(256):
        m[0x7800]=value;c=NesMPU(memory=m,pc=0xb4d7);c.p=0x61
        for _ in range(12):
            if c.pc==0xb4e8:break
            c.step()
        assert c.pc==0xb4e8 and m[0x5c7f]==value&31 and m[0x6b08]==(244+(value&31))&255
        lows.add(m[0x6b08]);cases+=1
    for page in range(32):
        for window in range(12):
            m[0x5c7f]=page;m[0x5c0e]=window
            c=NesMPU(memory=m,pc=0xb5ff);c.sp=224;c.stPushWord(0x7aff)
            for _ in range(40):
                if c.pc==0x7b00:break
                c.step()
            assert(c.pc,c.sp)==(0x7b00,224)
            actual=m[0x147+window]+256*(m[0x73e0+window]&3)
            assert actual==756+page and actual not in TAIL
            physical.add(actual);cases+=1
    assert not lows.intersection(range(231,244))
    return dict(passed=True,scope='Candidate-specific source-valid FF page exclusion, not old37root behavior equivalence.',
        actual_instructions=dict(body_header_and31=body.hex(),Fx_header_page=fx.hex(),publisher_carry=publish.hex()),
        exact_current_SmChrBank_store_PCs=stores,all256_source_header_CPU_cases=256,
        all32pages12windows_actual_publisher_CPU_cases=384,source_Fx_entries=14,
        canonical_Fx_descriptors=44,current_Fx_counts=counts,current_Fx_starts=starts,current_Fx_header_pages=fx_pages,
        body_page_domain=[0,31],all_valid_published_pages=sorted(physical),SmChrBank_low_domain=sorted(lows),
        candidate_requires_upper2_low231_243=True,all_highs_still_exclude_candidate_for_these_lows=True,
        source_valid_input_contract='FfRenderChunk owns masked body page; FfHostCullChunk uses entry144..157 and normalized chunk<count to choose one of44 canonical descriptors. Init/clear yields page0; source calls preserve their established valid constructed-state ABI.')


def celeste_records(raw,b):
    # Exercise current assembled selection + one-window publication, rather
    # than accepting the historical source drawing loop as current code.
    q=cmseed(b,0);pages=set();tiles=set();calls=0;pointer_domains=set()
    for pose in range(26):
        for face in(1,2):
            q.put(PlayerFacingDir=face,Player_Rel_XPos=96,Player_Rel_YPos=160,
                Player_Y_Position=160,CurrentOAMOffset=0,PlayerOutlinesOff=0)
            Sunny.run(q,'CmGraphics::Select',x=pose)
            expected=740+q.get('CmGfxBank');assert expected in(740,741,742)
            before=[(q.get('CurrentCHRBank',i),q.get('X5ChrMode',i))for i in range(1,12)]
            Sunny.run(q,'CmDraw')
            assert before==[(q.get('CurrentCHRBank',i),q.get('X5ChrMode',i))for i in range(1,12)]
            assert q.get('CurrentCHRBank')+256*(q.get('X5ChrMode')&3)==expected
            Sunny.run(q,'HpPrepareNativePointers')
            Sunny.run(q,'DrawMetasprite',x=233)
            end=q.get('CurrentOAMOffset');assert end in(8,16)
            record=[]
            for i in range(0,end,4):
                tile=q.m[0x201+i];window=((tile&1)*4096+(tile&254)*16)//1024
                assert window==0,(pose,face,tile,window)
                record.append(tile);tiles.add(tile)
            ptr=q.get('SmPosePtr')+256*q.get('SmPosePtr',1);pointer_domains.add(ptr)
            pages.add(expected);calls+=1
    return dict(passed=True,current_selected_records=calls,both_faces_all26poses=True,
        actual_reached_player_pages=sorted(pages),actual_body_tile_values=sorted(tiles),
        all_current_body_OAM_uses_window0=True,other11_logical_windows_literal=True,
        unique_native_record_pointers=len(pointer_domains),no_tail_page_selected=True)


def sunny_negative(raw,b):
    # This records the useful owner exclusion without mislabeling the old
    # Sunny reservation as an available resource.  Most of its tail was reused.
    w=Base.Compiler.Joint.Old.T.W
    code=bytes_at(raw,81,0xb4b6,116)
    signature=bytes.fromhex('bd8cd18d086b');assert signature in code
    table=bytes_at(raw,94,0xd18c,35)
    assert set(table)=={212,213,214,215}
    asset=(ROOT/'chr/characters/sunny.chr').read_bytes()
    rows=[]
    for page in range(724,740):
        data=raw[Base.CHR+page*1024:Base.CHR+(page+1)*1024]
        rows.append(dict(page=page,SHA256=H(data),nonzero_bytes=sum(bool(v)for v in data),
            equals_supplied_Sunny_asset=data==asset[(page-724)*1024:(page-723)*1024]))
    assert all(r['equals_supplied_Sunny_asset']for r in rows[:4])
    assert not all(r['equals_supplied_Sunny_asset']for r in rows[4:])
    return dict(passed=True,Sunny_actual_body_pages=sorted({512+x for x in table}),
        Sunny_source_Draw_one_window=True,current_Draw_hex=bytes_at(raw,81,0xb586,35).hex(),
        unavailable_historical_tail=list(range(728,740)),current_pages=rows,
        keepers={'ExMapRow_and_shared_Ex_descriptor':list(range(728,736)),
                 'Excitebike_body':[736,737,738], 'Steve_wave_source_carrier':[739]},
        no_Sunny_tail_grant=True)


def raw_inventory(raw):
    ops={0x8d,0x8e,0x8c,0x9d,0x99,0x0e,0x1e,0x4e,0x5e,0x2e,0x3e,0x6e,0x7e,0xce,0xde,0xee,0xfe}
    prg=raw[16:Base.CHR];rows=[]
    for at in range(len(prg)-2):
        value=int.from_bytes(prg[at+1:at+3],'little')
        if prg[at]in ops and 0x5120<=value<=0x512b:
            bank,o=divmod(at,8192)
            rows.append(dict(bank=bank,offset=o,hex=prg[at:at+3].hex(),operand=value,
                status='data-pattern-not-code'if(bank,o)in((53,0x293),(54,0x200))else'writer-boundary-needs-owner-ledger'))
    assert len(rows)==50
    return dict(raw_explicit_patterns=50,patterns=rows,instruction_boundary_review=boundaries(raw,rows),
        scope='Raw explicit absolute/indexed/RMW operands only. This is not an independent proof of all instruction boundaries, indirect writes or runtime reachability.',
        known_noncommon_alias_counterexamples=[dict(bank=85,PC=0xb717,role='Thomas16 source-row table includes511'),
            dict(bank=96,PC=0xde2b,role='WWF source-row table includes667')],
        global_blank_alias_allocation_rejected=True)


def boundaries(raw,rows):
    from py65.disassembler import Disassembler
    from verify_native_relocation import NesMPU
    import component_chr_zero_alias_local_1212 as Local
    p=Local.program();wide={r['pc']-0xa000 for r in p['original_instructions']}
    roots={
        (7,0x13ce):(0x13b9,'RemainingAudioBegin','src/remaining_audio.s',None),
        (29,0x1b1c):(0x1b08,'KrCarrierMap','tools/audit/prepare_karnov_hud_funding_1101_v9.py',[*range(399,407),*range(1019,1023)]),
        (34,0x1dc0):(0x1d9e,'Current metal/descriptor cold mapper','tools/audit/audit_metal_storm_resource_host_1101_v8.py',None),
        (36,0x1598):(0x1589,'BwMapPage','tools/audit/audit_dkjr_review931_readers_1114.py',list(range(927,935))),
        (49,0x12):(0,'Real8000IRQclone','src/reset.s',[0,256,512,768]),
        (62,0xb94):(0xb83,'FwMapPage','tools/audit/ff_wram_loader_v3.s',list(range(893,901))),
        (62,0x1f00):(0x1eeb,'RogueHUDrepublication','src/rogue_dawn_audio_scheduler_hooks_v5.s',None),
        (65,0xa0f):(0xa04,'Current9row mapper','current compiled table pair AA66/AA6F',None),
        (70,0x1c51):(0x1c49,'ArthurPPUstream','tools/audit/audit_karnov_carrier_closure_1101_v4.py',None),
        (70,0x1c54):(0x1c49,'ArthurPPUstream','tools/audit/audit_karnov_carrier_closure_1101_v4.py',None),
        (78,0xf41):(0xf20,'CfRestorePublication','tools/reference/contra_force_loader_proposal_v1.s',None),
        (78,0xf71):(0xf67,'CfMapSourcePage','tools/audit/audit_karnov_loader_bounds_1101_v5.py',list(range(935,959))),
        (82,0x1d35):(0x1d14,'QwLoadRestore','tools/audit/audit_karnov_loader_bounds_1101_v5.py',None),
        (82,0x1d6e):(0x1d63,'QwMapPage','tools/audit/audit_karnov_loader_bounds_1101_v5.py',list(range(884,893))),
        (82,0x1fcf):(0x1fc2,'Current2page source mapper','current compiled DFC2 clause',[501,502]),
        (85,0x1717):(0x170d,'ThRomMapRow','current compiled table B8E0',None),
        (93,0xf2b):(0xf20,'BtMapPage','tools/audit/audit_karnov_loader_bounds_1101_v5.py',list(range(919,927))),
        (96,0x1dfb):(0x1dda,'WfRestorePublication','tools/reference/wwf_roster_cold_v1.s',None),
        (96,0x1e2b):(0x1e21,'WfSourcePage','tools/reference/wwf_roster_cold_v1.s',None),
        (96,0x1f64):(0x1f62,'WfMetaSource','tools/reference/wwf_roster_cold_v1.s',None),
        (104,0x12):(0,'Real8000IRQclone','src/reset.s',[0,256,512,768]),
        (123,0x19e5):(0x19d6,'SharedDescriptorColdMap','tools/audit/audit_mini_carriers_1103_v16.py',None),
        (126,0x12):(0,'Real8000IRQclone','src/reset.s',[0,256,512,768]),
    }
    result=[]
    for row in rows:
        bank,o=row['bank'],row['offset']
        if row['status']=='data-pattern-not-code':continue
        if bank==62 and o<0x275:
            if o>=0xd3:
                assert o in wide
                result.append(dict(bank=bank,offset=o,boundary='Exact current418B source reassembly',keeper='X5wide publisher',domain='Current typed54table+10relocation owner closure'))
                continue
            start=0 if o<0x3d else 0x3d;name='X5ColdInit'if o<0x3d else'Literallegacy publisher';source='src/mmc5_expanded.s';domain=list(range(256))
        else:start,name,source,domain=roots[bank,o]
        m=[0]*65536;m[0xa000:0xc000]=raw[16+bank*8192:16+(bank+1)*8192]
        d=Disassembler(NesMPU(memory=m));pc=0xa000+start
        while pc<0xa000+o:pc+=d.instruction_at(pc)[0]
        assert pc==0xa000+o,('Not an instruction boundary from declared current entry',bank,hex(o),hex(pc))
        result.append(dict(bank=bank,offset=o,declared_entry_offset=start,keeper=name,source_keeper=source,
            instruction_boundary=True,clause_hex=raw[16+bank*8192+start:16+bank*8192+o+3].hex(),valid_page_domain=domain))
    assert len(result)==48
    table_domains={}
    for name,bank,lo,hi,count in [('current12row',34,0xbde2,0xbdee,12),('current9row',65,0xaa66,0xaa6f,9)]:
        low=bytes_at(raw,bank,lo,count);high=bytes_at(raw,bank,hi,count)
        table_domains[name]=sorted({a+256*b for a,b in zip(low,high)})
    table_domains['Thomas16row']=[256+x for x in bytes_at(raw,85,0xb8e0,16)]
    table_domains['WWF16row']=[512+x for x in bytes_at(raw,96,0xdf7a,16)]
    descriptors=[]
    for pc,rows_count in((0xafcb,2),(0xafd2,8),(0xafe5,9)):
        blob=bytes_at(raw,123,pc,3+2*rows_count)
        assert blob[0]==rows_count
        pages=[blob[3+2*i]+256*blob[4+2*i]for i in range(rows_count)]
        assert not TAIL.intersection(pages)
        descriptors.append(dict(bank=123,PC=pc,header_bytes=3,rows=rows_count,
            source_pages=pages,compiled_bytes=blob.hex()))
    assert bytes_at(raw,123,0xb9d6,19)==bytes.fromhex('a5050a186904a8b1068d305188b1068d2351a0')
    assert not any(TAIL.intersection(v)for v in table_domains.values())
    # The Arthur mapper ignores high X bits after two shifts.  Its low range
    # is100..163, which cannot produce candidate low231..243 for ANY latch.
    ar={100+(x>>2)+256*upper for x in range(256)for upper in range(4)}
    assert not TAIL.intersection(ar)
    return dict(explicit_instruction_boundaries=48,declared_current_entries=result,
        finite_noncommon_table_domains=table_domains,Arthur_all256X_any4upper_disjoint=True,
        IRQall4upper_low0_disjoint=True,
        three_current_shared_descriptor_tables_disjoint=descriptors,
        Current11_known_literals=dict(cold_init=7,Proto_font=63,ZeldaII_panel_font=139,
            ZeldaII_restore='Saved prior typed Current11/mode pair',native_background='GetAreaType source-bounded X'),
        source_keepership_conditions_remaining=[
            'Current9row and12row mapper caller bounds must retain their constructor/index contracts; physical tables are current-byte-bound here.',
            'RestorePublication11 needs the initialized/copy low-byte domain, not mode11=0: ZeldaII legitimately uses mode81/low139. This receipt has not independently rebound every indexed CurrentCHRBank writer/caller window domain.',
            'HUDnative/Parodius/SMB3/Karnov tuple ownership must retain coherent constructor/restore domains; arbitrary independently combined low/high fields are not safe for743..755.',
            'Shared123 descriptor source pages inherit the typed Ex/Bub/Mini/etc descriptor contracts; all current descriptor roots are not independently enumerated here.'])


def main():
    q=dict(passed=False,source_CPU_only=True,installed=False,ROM_files=0,allocation_granted=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=ROM.read_bytes();assert H(raw)==PIN
        w=Base.Compiler.Joint.Old.T.W;b=dict(w.Symbols.bundle(),raw=raw)
        q.update(parent_SHA256=H(raw),candidate_pages=sorted(TAIL),candidate_bytes=13*1024)
        asset=(ROOT/'chr/characters/celeste-mario.chr').read_bytes();assert len(asset)==16384
        assert raw[Base.CHR+740*1024:Base.CHR+756*1024]==asset
        q['original_complete_Celeste_asset_exact']=True
        q['Sunny_tail_negative']=sunny_negative(raw,b);q['raw_explicit_writer_census']=raw_inventory(raw);save()
        q['typed_keepers']=source_tables(raw,b);save()
        q['current_Celeste_render']=celeste_records(raw,b);save()
        q.update(passed=False,report_completed=True,local_render_checks_passed=True,
            source_table_keeper_exclusion_passed=True,global_keeper_closure_passed=False,
            remaining_before_resource_grant=['The48explicit current writer boundaries and listed finite mapper/descriptor tables are bound, but the exact constructor/index/window, Current11-copy, HUDtuple and all shared descriptor-root premises remain in source_keepership_conditions_remaining.',
                'Current numeric/indirect/copied-kernel producer closure inherits the labeled frozen owner ledger. FF whole37root equivalence fails on current26roots; its separate candidate-specific masked-page/44Fx-table/640CPU exclusion passes.',
                'Actual PPU reads, all menu/lives and full stage native observations are root-owned and not claimed here.'],
            bindings={str(p.relative_to(ROOT)):H(p.read_bytes())for p in(Path(__file__),Path(Keepers.__file__),Art.LEDGER,
                ROOT/'src/celeste_mario_art.inc',ROOT/'src/celeste_mario_render.s',ROOT/'chr/characters/celeste-mario.chr',
                ROOT/'src/sunny_art.inc',ROOT/'src/sunny.s',ROOT/'chr/characters/sunny.chr',
                Path(Sunny.__file__),ROOT/'tools/audit/celeste_host_controls_v4.py',ROOT/'tools/audit/verify_native_relocation.py',
                ROOT/'tools/audit/check_sonic_eighth_cold_owner_1110.py',ROOT/'tools/audit/check_ff_mux_unused_tail_1110.py')},
            development_negatives=['Full historical keeper authority rejected currentFF893..900 exact-image binding.',
                'Independent actual-current graph found26recognizedFFgateways versus37historical; no old-root identity or body/record-bank equality was assumed.',
                'Sunny old728..739reservation is reused; Celeste tailnonzero source bytes were not called foreign without a selector keeper.'])
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('CELESTE_CHR_TAIL_CURRENT',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
