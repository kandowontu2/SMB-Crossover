"""Consolidate completed frame-cache source gates; no CPU/native replay.

All immutable inputs and flattened current file bindings are checked before
the sole output is written. This is source qualification, not installation,
all-roster traversal, full-stage gameplay, native cadence or lag-free proof.
"""
import ast
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

import compose_shared_ff_frame_cache_1203 as C

ROOT=C.ROOT
OUT=ROOT/'build/ff-lease-ram-source-1203/receipt.json'
H=lambda b:sha256(b).hexdigest()
COMPOSER='1afc8376d2bad04b469ea49c0db26f97406fc49cc057d5a6458b18f57c4cdaeb'
MAIN_CHECKER='c9ddf77c298987117e37482aa856b668559d87141b62927aeaa975d28c8580b9'
OLD_COMPOSER='04bd4fd51e4277c8a6081b2a02e6e6ed3def4aa60706ca0f3b32df866acdb7a4'
DOCS={
 'ram':('shared-ff-lease-ram-final-source-1203.json','ff3ce0a7af15b79354b63df36abdb71f9c12715e61a1e75b20ad02316f419d47'),
 'memory':('shared-ff-frame-cache-memory-source-1203.json','38e6a6438079d44ed8810c1e0a1ac5df150c54f3370b0e247ab7637d77e043ac'),
 'isr':('shared-ff-frame-cache-isr-source-1203.json','9da79dded892095b19ce4ab62c74a21a4679b866964658404a5508d1a7fd6162'),
 'public_isr':('shared-ff-frame-cache-public-isr-source-1203.json','b7b84a4de8485d02fd8174da98284ad5e0002d4e7d1a0214a9fdedb69b72bc48'),
 'funding':('shared-ff-frame-cache-funding-source-1203.json','933aaa1898c2ed6e80f2cfa8d68396b8e4dcd32dccea45225b72e42e1b0b7d8d'),
 'protocol':('shared-ff-frame-cache-protocol-source-1203.json','c20f2ec25280065063710e3e4cbecb28f2f427da4597ab0337a599b83f225a96'),
 'main':('shared-ff-frame-cache-corrected-main-source-1203.json','234542c96c9b861484688d1d2ed2b65aae164b0dceb8e4e3b0198b1ab7c03632'),
 'controls':('shared-ff-frame-cache-corrected-controls-source-1203.json','5b921c6d42efc382802e0e746248a9a69b8536bc573eab3c89c217b731da2183'),
 'lifetime':('shared-ff-auth-lifetime-source-1203.json','7132c9353d4e5071e173d80d3e0f2f283f5975533f4da95498cd1bac69049c95'),
 'boundaries':('shared-ff-lease-boundaries-source-1203.json','6160b002a5ae66b4cea534970177af89cce2e8e1be0c238da57ce064f317d5ef'),
 'dispatch_primitive':('shared-ff-gate-dispatch-source-1203.json','2db3419ab41f3d5d6da2345cc1ced4637339ec72263b327f3488738d05180681'),
 'layout_primitive':('shared-ff-gate-layout-source-1203.json','965ba83178e4eaa14e1f1f952d64c96238f64a566b990c2b080f51fa8c1ad27b'),
 'internal_primitive':('shared-ff-internal-check-source-1203.json','567fa1cfc4a8d3c5ee1cc17a285c83e7df05c4453f33690f0f8080a8e527671a'),
 'end_primitive':('shared-ff-frame-end-source-1203.json','30db8fb5642dee3e854a126166a831b3e3f2ad96f5e0fa62902c0d0b87928473')}


def normalized(path):
    p=Path(path);p=(p if p.is_absolute()else ROOT/p).resolve()
    return p,p.relative_to(ROOT).as_posix()if p.is_relative_to(ROOT)else p.as_posix()


def bind(name,digest,bindings):
    path,key=normalized(name)
    assert path.is_file()and H(path.read_bytes())==digest,('Current file binding',key)
    assert key not in bindings or bindings[key]==digest,('Conflicting binding',key)
    bindings[key]=digest


def flatten(value,bindings):
    if isinstance(value,list):
        for row in value:flatten(row,bindings)
    elif isinstance(value,dict):
        for key,child in value.items():
            if key in('bindings','source_SHA256','current_bindings','sources')and isinstance(child,dict):
                for name,digest in child.items():
                    if isinstance(digest,str)and len(digest)==64:bind(name,digest,bindings)
            else:flatten(child,bindings)


def construction_equivalence(main,current_metadata,image):
    old=subprocess.run(['git','show','2e15b62f:tools/audit/compose_shared_ff_frame_cache_1203.py'],
        cwd=ROOT,check=True,capture_output=True).stdout
    assert H(old)==OLD_COMPOSER
    def function(source):
        return next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='construction')
    old_ast=ast.dump(function(old),include_attributes=False)
    new_ast=ast.dump(function(Path(C.__file__).read_bytes()),include_attributes=False)
    assert old_ast==new_ast,'Only compose/inverse/describe/journal ABI was appended'
    for proof in main:
        assert proof['construction']['source_SHA256']==OLD_COMPOSER
        assert proof['construction']['edits']==current_metadata['edits']
        assert proof['candidate_SHA256']==H(image)==C.CANDIDATE
        assert proof['source_SHA256']==MAIN_CHECKER
    return dict(passed=True,historical_git_object='2e15b62f',executed_composer_SHA256=OLD_COMPOSER,
        current_composer_SHA256=COMPOSER,construction_function_AST_SHA256=H(old_ast.encode()),
        construction_AST_identical=True,exact_edit_journals_and_image_identical=True,
        added_ABI='Current compose/inverse/describe/patch_data; old CPU stages are not relabelled as executing thislaterfile.')


def runtime_hooks(raw,image,docs):
    def get(code,bank,pc,n):
        at=C.off(bank,pc);return code[at:at+n]
    assert get(raw,62,0xaa71,4)==bytes.fromhex('babd0401')
    assert get(image,62,0xaa71,4)==bytes.fromhex('4cc3b0ea')
    assert get(image,62,0xb0c3,12)==bytes.fromhex('a9008dee07babd04014c75aa')
    stores=[]
    for pc in(0xaacd,0xab32,0xabd5):
        assert get(raw,62,pc-2,5)==bytes.fromhex('a9008de0df')
        assert get(image,62,pc,3)==bytes.fromhex('207fae')
        stores.append(dict(PC=pc,new='207fae',dominated_by_zero_A=True))
    assert get(image,62,0xae7f,7)==bytes.fromhex('8dee078de0df60')
    assert get(image,62,0xb098,12)==bytes.fromhex('0848a9bf8dee0768284c24ae')
    assert get(raw,62,0xb457,3)==bytes.fromhex('4c24ae')
    assert get(image,62,0xb457,3)==bytes.fromhex('4c98b0')
    end=get(image,63,0xb41b,45)
    assert end.count(bytes.fromhex('8dee078d3901'))==1
    assert get(image,62,0xb48e,3)==bytes.fromhex('4cc7ac')
    assert get(raw,62,0xb46b,0xb48e-0xb46b)==get(image,62,0xb46b,0xb48e-0xb46b)
    key=bytes.fromhex('a716000c01ec0e521c7648ffcfc9a9ba')
    assert get(raw,62,0xaf0e,16)==get(image,62,0xaf0e,16)==key
    assert raw[1048592:]==image[1048592:],'Everyprivatepacket/sourcecookie unchanged'
    E_bridges=[]
    for bank in(119,120,125,127):
        before=get(raw,bank,0xe02b,45)
        assert before==get(image,bank,0xe02b,45),'FixedEbridge includingRogueE033 staysunchanged'
        assert get(raw,bank,0xe033,3)==get(image,bank,0xe033,3)
        E_bridges.append(dict(physical_bank=bank,PC=0xe02b,bytes=45,SHA256=H(before),E033_interior_unchanged=True))
    writers=docs['lifetime']['own_header_writers']
    assert writers['physical_bank']==3 and writers['physical_header_half_open']==[0x1fe0,0x1ff0]
    assert [row[0]for row in writers['loader_writer_heads']]==[0xaacd,0xaaea,0xab1a,0xab22,0xab32]
    assert docs['lifetime']['header_equality_not_8KB_runtime_hash']
    return dict(passed=True,raw_query_entry=0xaa2d,query_failure_revoke=dict(hook=0xaa71,thunk=0xb0c3),
        own_validity_zero_hooks=stores,shared_clear_then_DFE0_store=dict(PC=0xae7f,bytes='8dee078de0df60'),
        header_writer_dominance='AACDclear precedes bulkAAEA, thenAB1Acookie bytes15..1 andAB22validA7last; AB32failure andABD5explicitinvalidate also clearlease beforetheirDFE0write. Offstate cannot grantpositive evenif anNMI fullcheck succeedsbetweenleaseclear andheaderstore. No newUI heartbeat can run reentrantly inthissynchronousloader.',
        UI_arms_BF_before_its_always_full_raw_query=True,first_scoped_consumer_still_requires_positive_fullcheck=True,
        Main_end_revoke_zero_precedes_NmiDisable_zero=True,existing_Ready_engine_pause_timer_predicates_byte_exact=True,
        expected_directory_cookie=key.hex(),expected_key_PC=0xaf0e,all_private_CHR_packets_and_cookies_unchanged=True,
        header_build_cookie_compared_not_recomputed_payload_hash=True,fixed_E_bridge_spans=E_bridges,
        current_private_and_interrupt_writer_theorem=DOCS['lifetime'][0],
        source_write_contract='Initialized admittedMain/audio/renderer andtypedloader/cold/retire graph only. No arbitraryrawcopier, malformedpointer or unsignalledpost-positiveheader mutation.',
        C5116='Hitstill savesCurrentC, publishesraw3 coherently andrestoresC/5116. No mappertransaction removed ornormalized; exactoldAA41/newAD02 pendingC gap +FF:E407 restore is retained by ISRproof.')


def finalize(raw,output=OUT):
    raw=bytes(raw);assert H(raw)==C.PARENT
    assert H(Path(C.__file__).read_bytes())==COMPOSER
    output=Path(output).resolve();assert output==OUT.resolve()and not output.exists()
    bindings={};docs={};inputs={}
    for label,(name,digest)in DOCS.items():
        path=ROOT/'docs/qa'/name;blob=path.read_bytes();assert H(blob)==digest,(label,'Immutable proof')
        proof=json.loads(blob)
        source_fixture=label=='internal_primitive'and proof.get('fixture_only')and not proof.get('runtime_qualified')
        assert proof['passed']and(proof.get('source_CPU_only')or source_fixture)and not proof.get('Mesen',False),label
        parent=proof.get('parent_SHA256',proof.get('input_SHA256'))
        assert parent==C.PARENT,(label,'Wronginput')
        if 'candidate_SHA256'in proof:assert proof['candidate_SHA256']==C.CANDIDATE
        flatten(proof,bindings);bind(path,digest,bindings);docs[label]=proof
        inputs[label]=dict(path=path.relative_to(ROOT).as_posix(),SHA256=digest,passed=True,
            scope=proof.get('scope_complete',proof.get('scope',proof.get('source_contract','Exactretainedsourcegate'))))
    image,metadata=C.construction(raw)
    assert H(image)==C.CANDIDATE and C.inverse(image)==raw
    assert C.compose(raw)==image
    assert C.describe(raw)['edits']==metadata['edits']
    assert metadata['new_code_bytes']==216 and set(metadata['conditional_gate_funders'])==set(C.COLD)and len(C.COLD)==12
    changed={i for i,(a,b)in enumerate(zip(raw,image))if a!=b}
    assert len(changed)==metadata['changed_bytes']
    assert {((i-16)//8192)for i in changed}=={62,63}
    equivalence=construction_equivalence([docs['main'],docs['controls']],metadata,image)
    ram,memory=docs['ram'],docs['memory']
    assert ram['allocation_prerequisite_qualified']and ram['global_all_owner_07EE_exclusion']and ram['no_unresolved_named_domains']
    assert memory['RAM_reservation_implemented']and memory['address']==0x7ee and memory['bytes']==1
    assert memory['only_07EE_reserved']and not memory['old_fields_or_ROM_bytes_moved']
    assert memory['RAM_prerequisite_SHA256']==DOCS['ram'][1]
    assert docs['funding']['funding_reader_ledger_complete']and not docs['funding']['R0_protocol_complete']
    assert docs['protocol']['R0_protocol_complete']and docs['protocol']['source_SHA256']=='651efac24dbe2d19eee3914887d0a1d4c48978e2c2e13041df8b1f6e52323673'
    assert docs['protocol']['frozen_funding_proof_SHA256']==DOCS['funding'][1]
    for key in('previous25_retirement_to_ordinary22_join','genuine_menu_actor_admission','inherited_ordinary_selected22_scratch'):
        assert docs['protocol'][key]['passed']
    main={**docs['main']['stages'],**docs['controls']['stages']}
    assert len(main)==8 and sum(r['pairs']for r in main.values())==224
    expected={'FF FIGHTER':1956,'FF WHITE MAGE':1956,'FF BLACK MAGE':1956,'FF THIEF':1956,
              'MARIO':-4,'MINI MARIO':-4,'ROGUE DAWN':-2,'SAMUS ARAN':-1}
    assert set(main)==set(expected)
    for name,row in main.items():
        assert row['passed']and row['pairs']==28 and row['cycle_savings']=={str(expected[name]):28}
        assert row['all_baseline_07EE_reads_and_writes_zero']and row['all_other_RAM_live_stack_AXYP_and_all_ordered_IO_private_WRAM_OAM_PPU_exact']
    isr=docs['isr'];public=docs['public_isr']
    assert isr['qualification_complete']and isr['owned_changed_cut_stages_complete']
    assert isr['total_changed_cuts']==98 and isr['total_vectors']==294
    assert {k:r['tested_cuts']for k,r in isr['stages'].items()}==dict(heartbeat=8,movement_miss=26,head_hit=23,graphics_hit=25,end=16)
    assert sum(sum(r['vectors'].values())for r in isr['stages'].values())==294
    assert public['qualification_complete']and public['all12_prefixes_complete']
    assert public['total_public_heads']==12 and public['total_changed_cuts']==576 and public['total_vectors']==1728
    assert set(map(int,public['stages']))==set(C.COLD)
    assert all(r['passed']and r['qualification_complete']and r['tested_cuts']==r['available_cuts']==48 and not r['actual_worker_executed']for r in public['stages'].values())
    assert sum(sum(r['vectors'].values())for r in public['stages'].values())==1728
    for proof in(isr,public):
        cells=set(v for r in proof['stages'].values()for v in r['retired_cells'])
        assert proof['future_stack']['passed']and set(proof['future_stack']['covered_retired_cells'])==cells
    assert docs['dispatch_primitive']['pairs']==27200 and docs['dispatch_primitive']['public_gates']==34
    assert sum(docs['layout_primitive']['relocated_gate_comparison']['cases'].values())==16000
    assert docs['internal_primitive']['equivalent_pairs']==20000 and len(docs['internal_primitive']['excluded_unsignalled_mid_scope_header_corruption'])==16
    assert docs['end_primitive']['cases']==dict(end=66048,NMI=66048,NMI_menu8_bypass=256)
    hooks=runtime_hooks(raw,image,docs)
    for name in('tools/reference/ff_frame_cache_memory_1203.inc','tools/reference/ff_frame_cache_memory_1203.s',
                 'tools/reference/ff_frame_cache_memory_1203.cfg','tools/audit/check_shared_ff_frame_cache_main_1203.py'):
        bind(name,H((ROOT/name).read_bytes()),bindings)
    assert bindings['tools/audit/check_shared_ff_frame_cache_main_1203.py']==MAIN_CHECKER
    bind(Path(C.__file__),COMPOSER,bindings)
    here=Path(__file__).resolve();bind(here,H(here.read_bytes()),bindings)
    result=dict(passed=True,source_qualified=True,source_CPU_only=True,Mesen=False,
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,bindings=bindings,
        native_qualified=False,installed=False,ROM_files=0,new_CPU_cases_run_by_finalizer=0,
        composer_module='compose_shared_ff_frame_cache_1203',composer_SHA256=COMPOSER,
        immutable_source_gates=inputs,construction=metadata,executed_constructor_rebinding=equivalence,
        current_declared_RAM=dict(address=0x7ee,bytes=1,name=memory['field'],linker_segment=memory['linker_BSS_segment'],
            explicitly_reserved=True,initialization='FFUIheartbeatBF; noRAMpower assumption; rawfailure/loader/invalidator/endzero revoke.'),
        actual_hook_and_header_lifetime_contract=hooks,
        coverage=dict(whole_Main_pairs=224,genuine_cold_menu_Select_Start_pairs=8,identities=list(main),
            per_identity_cycles_saved_per_Main=expected,
            world_kernel_UI_end_changed_cuts=98,world_kernel_UI_end_IRQ_NMI_vectors=294,
            genuine_normal_NMI_end_cuts=isr['actual_normal_ready_end_cuts'],
            public_positive_prefix_heads=12,public_changed_cuts=576,public_IRQ_NMI_vectors=1728,
            public_prefix_stop='BE:AC0D beforeprivateworker; allsameAXYP/SP/Arg/Target/R0/R1/liveframe/state/IO exceptnew07EE.',
            public_post_retarget_worker_Main_or_next_Main_executions=0,
            public_ordinary_world_capture='Realinitializedwarm16FFMain; onlysourceAPIentryPC/incoming016C/Dretargeted. Warmfixtureconstructionisnot counted aspost-retargetworker continuation.',
            historical_common_decoder_primitive_pairs=27200,historical_relocated_gate_primitive_pairs=16000,
            internal_kernel_primitive_pairs=20000,end_primitive_pairs=132352),
        ISR_lifetime=dict(world_unread_by_stage={k:r['remaining_unread']for k,r in isr['stages'].items()},
            world_retired_union=isr['future_stack']['covered_retired_cells'],public_retired_union=public['future_stack']['covered_retired_cells'],
            future_first_read_source_closed=True,history_not_claimed_already_overwritten=True,
            mapper_or_private_footer_masks=[],individual_RTI_B_only=True,
            pending_C_gap='LiteraloldAA41/newAD02: NMI restorespublishedlogicalC3 atFF:E407 beforethependingSTA5116. Allold/newtransactionsremainliteral.',
            normal_end_publication='LiteraloldBF:B430/newBF:B432 normalNMI changes0139 0→FF atFF:E37B and1461→0 atFE:8124; allold/newendpointnativebytesremainstrict.'),
        scope='Sourcequalificationonlyforexactddfd→4163 within initialized admitted native/private gameplay, renderer, audio, menu andsourceAPI contracts. PublicrawAA2D remainsalwaysfull. Scopedtypedchecks retaineligibility/fallbacks andmayreusepositive onlyinsideinitializedbusyMain withSelected22/previousowner!=25. SourceCPU fixtures andstaticdomainsdonotcertifyallroster1-1/fullstage/allpowerups/nativecadence orzero lag.',
        preserved_domain_limits=[
            'Unsignalledinjectedheader mutation afterpositiveauthentication isexplicitlyexcluded: oldper-callfullreads couldreject whilecachedsourcewouldaccept. Noall-corruption equivalence claim.',
            'Beforefirstsuccessfulcheck, rawpubliccheck, failedcheck, loader/explicitinvalidate andout-of-scope paths retainfullguards andrevocation. ExistingReady/engine/pause/timer/gameplaychecks remainper-call.',
            'Headermeans16-byteidentity/buildcookie+ROMdirectorykey andcanonicalmappercoherence; legitimateworkspace/epoch/OAM/palette changes donot imply8KBrehash orblanketinvalidations.',
            'Originalinitializedvalidmusic/SFXcommandstreams, pose/record/table indices, coherentART mapping, sourcevalidobjectstates andnonwrappedvalidhardwareframes arepreservedpreconditions. Arbitrarypointer/index/rawinterior injections areexcluded.',
            'Actualcurrentcampaignloader has34records/exact3Water streams andUSE_SMB2J_FEATURES0. SMB2J/ANN additionalcampaignengines are notinstalled inthisimage; futurecampaign/data/loader changes requirefreshallocation/sourceproof.',
            'Funding933 remainsR0_protocol_completeFalse historically; separatec20 closesordinary22/previous25/genuinemenuactor admission. UnregisteredrawRenderChunk/forgedMode0 contexts are notsilentlypromoted to genuinecallers.',
            'Originalnon-nestedAudioUpdate/initializedprivatepacket ownership remainsrequired. Nooverrun/reentrantsecondNMI orarbitraryforeignbulkcopy domain isadded.'],
        source_provenance='Originalimmutableproofobjectsretainexecutedsourcepins. Corrected224Main/8coldpairs used04bd4composer; onlylaterABIswereadded,constructionAST/journals/imageareexactlyidentical. NoCPUstagewasrerunorrelabeledbythisfinalizer.',
        pending=['Rootprivatenativecandidatequalification andactualDownloadsqualification/patchguard/installation remainrequired.'])
    for name,digest in bindings.items():assert H(normalized(name)[0].read_bytes())==digest
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(result,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    return dict(passed=True,source_CPU_only=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        path=output.relative_to(ROOT).as_posix(),SHA256=H(output.read_bytes()),bytes=output.stat().st_size,bindings=len(bindings))


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    print('FF_FRAME_CACHE_SOURCE '+json.dumps(finalize(C.Begin.ROM.read_bytes()),separators=(',',':')),flush=True)
