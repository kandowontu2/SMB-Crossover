"""Export compact, SHA-scoped final UI evidence; never install or run Mesen.

Root runs this only when its native queue is idle, with the bounded runner's
global-lag output root/max-files2. Old observations retain their original SHA.
"""
from pathlib import Path
from hashlib import sha256
import argparse,base64,importlib,io,json
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
BASE='a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8'
UI='49e805a69f02c5af58a3761c1a3dd593f1f5d5ca2b641cb3dd9b6dd2a02e6094'
FRAME='cda17c3a157f760f63b378899e55e3fdc918d9167aadb879b4bdd84c4e145616'
FINAL='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
CORE='872e8556698871546bc141f1f0cfb0b33201439f996aa3c22f3a8660f21bab89'
HEADER='bdfd90c8789ed2a9efd62740eb4f0354c8f039f4f321d6af21c8b3f1973d6dd0'
BROWSER='373fa1322093cdc2f5c3715d0b5670c8f79ce530c2c0ba6a6ec383db6eeca66f'
FILES=dict(own='build/shared-attribute-render-1214/receipt.json',
    audio='build/ff-main-hot-lag-1214/receipt.json',dispatch='build/metal-warm-header-1214/receipt.json',
    native='build/global-lag-1214/dispatch.json')
WWF=('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT')
NAV_FIELDS=('chrome_changed_frames','render_disabled_endframes','visible_render_disable_writes',
    'visible_render_enable_writes','visible_PPU_writes','visible_PPU_reads')
SELECT_FIELDS=('blank_frames','header_changed_frames','visible_CHR_writes','visible_mask_on',
    'visible_mask_off','visible_PPU_writes','busy_CHR_changes')
H=lambda b:sha256(b).hexdigest()
digest=lambda q:H(json.dumps(q,sort_keys=True,separators=(',',':')).encode())


class Recorder:
    def __init__(self):
        self.data={k:json.loads((ROOT/p).read_bytes())for k,p in FILES.items()}
        self.errors=[];self.sources={};self.proofs=[];self.coverage={}

    def check(self,condition,label):
        if not condition:self.errors.append(label)
        return bool(condition)

    def source(self,path,expected=None):
        p=Path(path)
        if not p.is_absolute():p=ROOT/('tools/audit'if len(p.parts)==1 and p.suffix=='.py'else'')/p
        if not self.check(p.is_file(),'Missing source '+str(p)):return
        actual=H(p.read_bytes())
        try:label=p.relative_to(ROOT).as_posix()
        except ValueError:label=str(p)
        self.sources[label]=actual
        if expected is not None:self.check(actual==expected,'Source binding '+label)

    def gate(self,bucket,key,field='passed',bindings=()):
        q=self.data[bucket].get(key)
        if not self.check(isinstance(q,dict),'Missing source gate '+key):return {}
        self.check(q.get(field)is True,'Incomplete source gate '+key+'.'+field)
        for path,sha_field in bindings:self.source(path,q.get(sha_field,'MISSING'))
        if str(q.get('composer','')).endswith('.py')and q.get('composer_SHA256'):
            self.source(q['composer'],q['composer_SHA256'])
        for mapping in('sources','current_source_bindings'):
            for path,expected in q.get(mapping,{}).items():
                if str(path).endswith('.py')and isinstance(expected,str)and len(expected)==64:self.source(path,expected)
        self.proofs.append(dict(aggregate=FILES[bucket],namespace=key,evidence_SHA256=digest(q),
            required_flag=field,passed=q.get(field)is True,observed_candidate_SHA256=q.get('candidate_SHA256',q.get('name_candidate_SHA256')),
            observed_source_SHA256=q.get('source_SHA256'),observed_composer_SHA256=q.get('composer_SHA256',q.get('composer_source_SHA256')),
            row_count=len(q['rows'])if isinstance(q.get('rows'),(dict,list))else None,
            historical_component_source_qualified=q.get('source_qualified')))
        return q

    def source_gates(self):
        own,au,di=self.data['own'],self.data['audio'],self.data['dispatch']
        names=self.gate('own','roster_canonical_final_1214','source_qualified',
            [('tools/audit/compose_roster_canonical_names_1214.py','name_source_SHA256')])
        prior=own.get('roster_canonical_names_1214',{});stages=prior.get('stages',{})
        for key in('leaf','matrix','warm','interrupts'):self.check(stages.get(key,{}).get('passed')is True,'Canonical retained '+key+' stage')
        self.check(stages.get('leaf',{}).get('cases')==17088 and stages.get('matrix',{}).get('actual_native_text_cases')==1010,'Canonical leaf17088/matrix1010 retained')
        self.check(len(names.get('rows',{}))==101 and names.get('warm',{}).get('passed'),'Canonical final101/warm')
        self.proofs.append(dict(aggregate=FILES['own'],namespace='roster_canonical_names_1214.stages',evidence_SHA256=digest(stages),
            observed_candidate_SHA256=prior.get('candidate_SHA256'),observed_source_SHA256=prior.get('source_SHA256'),
            passed=all(stages.get(k,{}).get('passed')is True for k in('leaf','matrix','warm','interrupts')),
            scope='Prior canonical100-byte leaf stages retained at original image. Later Ready compact16 proof supersedes that leaf; live canonical publisher and typed normal consumers stay protected.'))
        self.coverage['canonical_names']=dict(base_leaf_cases=17088,actual_native_text_cases=1010,final_identities=101,
            repeated_warm_calls=stages.get('warm',{}).get('actual_warm_calls'),prior_actual_ISR=stages.get('interrupts',{}).get('vectors'))
        self.gate('own','roster_canonical_portrait_relay_lift_1214')
        self.gate('dispatch','lives_chr_loan_final_source_1214','source_qualified',
            [('tools/audit/compose_lives_chr_loan_1214.py','composer_SHA256')])
        self.gate('dispatch','shared_ui_preview_transport_1214','source_qualified',
            [('tools/audit/compose_shared_ui_preview_1214.py','composer_source_SHA256')])
        self.gate('dispatch','character_select_atomicity_1214','source_qualified')
        for key in('BGM_UI_delta_1214','BGM_UI_delta_ISR_1214','BGM_UI_queue_fence_1214','BGM_UI_queue_fence_ISR_1214'):
            path='component_bgm_queue_fence_1214.py'if'queue_fence'in key else'component_bgm_delta_queue_1214.py'
            self.gate('own',key,'source_qualified',[('tools/audit/'+path,'composer_source_SHA256')])
        for key in('BGM_UI_delta_category_1214','BGM_UI_delta_active_1214','BGM_UI_delta_stop_NMI_1214'):
            self.gate('own',key)
        self.gate('dispatch','menu_palette_budget_all101_1214','all101_coupled_producers_passed',
            [('tools/audit/compose_menu_palette_budget_1214.py','composer_source_SHA256')])
        self.gate('dispatch','menu_palette_budget_actual_ISR_1214','actual_reached_ISR_cuts_passed',
            [('tools/audit/compose_menu_palette_budget_1214.py','composer_source_SHA256')])
        layout=self.gate('audio','Menu_preview_layout_final_1214','source_qualified')
        self.check(layout.get('all101',{}).get('cases')==101,'Layout101 source count')
        ready=self.gate('audio','Lives_ready_final_1215',bindings=[('tools/audit/compose_lives_ready_1215.py','composer_SHA256')])
        self.check(ready.get('compact_leaf',{}).get('all_public_cases')==32704,'Ready compact16 public32704 proof')
        self.coverage['Ready']=dict(compact_leaf=ready.get('compact_leaf'),actual_ISR=ready.get('actual_ISR'))
        for key in('Lives_ready_publication_1215','Lives_ready_ISR_1215','Lives_ready_warm_1215','Lives_ready_call_contracts_1215'):
            self.gate('audio',key)
        self.gate('audio','Thomas_standing_UI_origin_qualification_1215',
            bindings=[('tools/audit/compose_thomas_lives_pose_1215.py','component_source_SHA256')])
        for key in('Thomas_late_lives_palette_qualification_1215','Thomas_late_lives_palette_API_1215',
                    'Thomas_late_lives_palette_warm_1215','Thomas_late_lives_palette_ISR_1215'):
            self.gate('audio',key,bindings=[('tools/audit/compose_thomas_lives_palette_1215.py','component_source_SHA256')])
        thomas_final=self.gate('audio','Thomas_late_lives_palette_final_1215')
        self.gate('own','Rogue_status_partial_actual_1215',
            bindings=[('tools/audit/qualify_rogue_status_partial_1215.py','source_SHA256')])
        for key in('Rogue_late_lives_palette_publication_1215','Rogue_late_lives_palette_ISR_1215',
                    'Rogue_late_lives_palette_ABI_1215','Rogue_late_lives_palette_warm_1215'):
            self.gate('audio',key,bindings=[('tools/audit/compose_lives_rogue_palette_1215.py','component_source_SHA256')])
        rogue_final=self.gate('audio','Rogue_late_lives_palette_final_1215')
        self.coverage['late_palettes']={name:{k:q[k]for k in('candidate_SHA256','composer_SHA256','gates','actual_ISR','power_scope','source_scope')if k in q}
            for name,q in(('Thomas',thomas_final),('Rogue',rogue_final))}
        self.coverage['cold_readers']={}
        for key in('Prince_cold_bit_reader_final_1215','Jay_Steve_cold_reader_final_1215','CF_cold_put_loops_final_1215'):
            cold=self.gate('own',key,'source_qualified')
            self.coverage['cold_readers'][key]={k:v for k,v in cold.items()if k not in('sources','current_binding','changes','packet','source')}
        # These two primitive receipts retain their earlier composer SHA.
        # Current closure/all101/transport/deadlines below bind the final source.
        for key in('menu_NMI_header_decoder_1215','menu_NMI_header_actual_cases_1215'):self.gate('dispatch',key)
        for key in('menu_NMI_header_closure_1215',
                    'menu_NMI_header_all101_1215','menu_NMI_header_transport_1215',
                    'menu_NMI_header_foreign_deadlines_1215','menu_NMI_header_return404_1215'):
            self.gate('dispatch',key,bindings=[('tools/audit/compose_menu_nmi_header_1215.py','composer_SHA256')])
        core=self.gate('dispatch','Lives_UI_integration_BGM_budget_1215')
        self.check(core.get('candidate_SHA256')==CORE and len(core.get('rows',{}))==75,'Actual Core75 BGM source coverage')
        overlay=self.gate('dispatch','UI_delivery_overlay_source_1215')
        self.check(overlay.get('candidate_SHA256')==UI and overlay.get('core_SHA256')==CORE,'Final49e source overlay binding')
        self.check(set(overlay.get('final_affected_BGM_rows',[]))=={0,4,51,61,62,63,64},'Final seven BGM rows')
        self.check(len(overlay.get('rows',{}))==7 and overlay.get('closure',{}).get('complete_A99_C116_and_menu_normalizers_fence_atomic_literal'),
            'Final seven BGM rows and unchanged code closure')
        self.coverage['BGM_source']=dict(Core_observed_image_SHA256=CORE,Core_rows=75,Core_phase_count=sum(len(v.get('phases',[]))for v in core.get('rows',{}).values()),
            overlay_observed_image_SHA256=UI,overlay_rows=7,reused_Core_rows=68,Fence_summary=own.get('BGM_UI_queue_fence_1214',{}).get('summary'))
        frame=self.gate('own','Menu_card_contrast_child_1215','source_qualified',
            [('tools/audit/compose_menu_card_contrast_1215.py','source_SHA256')])
        self.check(len(frame.get('rows',{}))==101 and all(r.get('visible_bottom')==199 and r.get('opaque_bottom')==199 for r in frame.get('rows',{}).values()),'Frame101 opaque/visible bottoms')
        wwf=self.gate('dispatch','WWF_lives_origin_1215','source_qualified',
            [('tools/audit/compose_wwf_lives_origin_1215.py','composer_source_SHA256'),
             ('tools/audit/qualify_wwf_lives_origin_1215.py','source_SHA256')])
        self.check(len(wwf.get('rows',{}))==6,'WWF six source owners')
        menu_bgm=wwf.get('menu_bgm',{})
        self.check(menu_bgm.get('passed')and len(menu_bgm.get('menu',{}))==6 and len(menu_bgm.get('rows',{}))==8,'WWF unchanged six menu/eight representative BGM routes')
        catalog=menu_bgm.get('actual_BGM75_directory',[])
        self.check(len(catalog)==75 and all(r['raw']!=29 for r in catalog)and menu_bgm.get('WWF_BGM_rows')==0,'Actual BGM75 WWF exclusion')
        self.coverage['WWF_lives']=dict(source_candidate_SHA256=wwf.get('candidate_SHA256'),owners=6,ownership=wwf.get('ownership'),
            lives_rows_fixture_source_SHA256=wwf.get('lives_rows_fixture_source_SHA256'),
            unchanged_lives_fixture_functions_SHA256=wwf.get('unchanged_lives_fixture_functions_SHA256'),
            fixture_revision_note=wwf.get('fixture_revision_note'),menu_rows=6,representative_BGM_rows=8,
            BGM_phase_image_labels=menu_bgm.get('phase_image_labels'),BGM_scope=menu_bgm.get('scope'))
        self.coverage['Sound_Test_catalog']=dict(stable_rows=75,BGM_view_groups=72,
            excluded_WWF_roster_entries=list(WWF),scope='Existing catalog excludes all six WWF identities. Core75/final7 evidence is not full101 music/SFX-row coverage; final presentation child preserves this gap.')
        self.gate('audio','ZeldaII_workspace_qualification_1214',
            bindings=[('tools/audit/compose_zelda2_loader_workspace_1214.py','composer_SHA256')])
        # The binding receipt regenerates the exact earlier tested machine
        # image and separately binds the current reproducible composer source.
        self.gate('audio','Visible_boot_splash_CPU_1214')
        self.gate('audio','Visible_boot_splash_binding_1214')

    def controls(self,q,fields,count,label):
        self.check(q.get('passed')is True and len(q.get('results',[]))==count,label+' native result/count')
        totals={f:sum(row.get(f,0)for row in q.get('results',[]))for f in fields}
        self.check(not any(totals.values()),label+' native flicker counters')
        return dict(samples=len(q.get('results',[])),counters=totals,evidence_SHA256=digest(q),
            fixture_revision=q.get('fixture_revision'),native_execution=q.get('native_execution'))

    def lives(self,image,names):
        group=self.data['native'].get('lives_native_foot',{}).get(image,{})
        reference_group=self.data['native'].get('lives_native_foot',{}).get(UI,{})
        reference=Image.open(io.BytesIO(base64.b64decode(reference_group['MARIO']['images'][1]['base64']))).convert('RGB').crop((88,80,128,88)).tobytes()if'MARIO'in reference_group else b''
        result={}
        for name in names:
            row=group.get(name)
            if not self.check(isinstance(row,dict),'Missing native lives '+image[:8]+' '+name):continue
            receipt=row['receipt'];qm=receipt.get('qm',{})
            self.check(receipt.get('ROM_SHA256')==image and receipt.get('passed')is True,'Native lives image/result '+name)
            self.check(qm.get('name_matches_canonical_menu')and qm.get('stage_display_contract',{}).get('passed'),name+' canonical menu/lives/stage contract')
            self.check(len(qm.get('stage_Main_costs',[]))>=4,name+' first four stage Main')
            self.check(not receipt.get('script_RAM_writes'),name+' controller-only native')
            picture=Image.open(io.BytesIO(base64.b64decode(row['images'][1]['base64']))).convert('RGB')
            result[name]=dict(native_receipt_passed=receipt.get('passed')is True,images_SHA256=[im['SHA256']for im in row['images']],
                WORLD_y80_template_exact=picture.crop((88,80,128,88)).tobytes()==reference,
                lives_entry=qm.get('lives_entry'),confirm_to_lives_frames=qm.get('confirm_to_lives_frames'),
                name_matches_canonical=bool(qm.get('name_matches_canonical_menu')),stage_display_contract=qm['stage_display_contract'],
                stage_Main_costs=qm['stage_Main_costs'],menu_foot_pixels=receipt.get('menu_foot_pixels'),
                receipt_SHA256=digest(receipt))
        return result

    def native_evidence(self):
        n=self.data['native'];out={}
        group=n.get('lives_native_foot',{}).get(UI,{})
        self.check(len(group)==101,'Final49e actual all101 lives count')
        out['all101_menu_lives_stage']=dict(observed_image_SHA256=UI,rows=self.lives(UI,group),
            reuse_scope='All101 canonical names/stage endpoints; other95 lives presentations reused under exact final three-byte closure. Six WWF WORLD occlusions are preserved as old failures and superseded only by fresh final six. Old menu RGB/BlackMage visible194 is not relabeled as newframe evidence.')
        old_world_failures={name for name,row in out['all101_menu_lives_stage']['rows'].items()if not row['WORLD_y80_template_exact']}
        self.check(old_world_failures==set(WWF),'Final49e95 clean WORLD plus exactly six retained WWF failures')
        chunks=n.get('character_select_flicker_chunks_native',{}).get(HEADER,{})
        chosen=('0:0','1:8','9:15','16:22','23:27','28:28','29:31')
        checked={k:self.controls(chunks.get(k,{}),SELECT_FIELDS,len(chunks.get(k,{}).get('results',[])),'CharacterSelect '+k)for k in chosen}
        self.check(sum(v['samples']for v in checked.values())==505,'Header full505 samples (exclude overlapping23:23 pilot)')
        mini=self.controls(n.get('character_select_phase_native',{}).get(HEADER,{}),SELECT_FIELDS,16,'Mini phases')
        out['character_select']=dict(observed_image_SHA256=HEADER,chunks=checked,Mini_short_pulses=mini,
            reuse_scope='505 ordinary navigation samples plus16 Mini phase schedules on HeaderUI. Header/NMI/menu executable code is literal through final49e/Core closure and final presentation-only three-byte child; no claim these were rerun on finalSHA.')
        bgm={}
        for first in range(0,72,12):
            key=f'{first}:{first+11}';q=n.get('BGM_navigation_batches_native',{}).get(BROWSER,{}).get(key,{})
            bgm[key]=self.controls(q,NAV_FIELDS,96,'BGM '+key)
        out['BGM_navigation']=dict(observed_image_SHA256=BROWSER,groups=72,samples=576,batches=bgm,
            reuse_scope='Original576 tap samples retain373SHA. Source Core75 verifies later Header timing, final49e seven affected rows are compared with Core and68 reused; unchanged finalA99/C116/atomic/fence code is guarded. Final-frame Sunny nonzero-cue held control is separately observed.')
        out['Sunny_cue3_held']=dict(observed_image_SHA256=FRAME,
            result=self.controls(n.get('BGM_navigation_sunny_cue3_native',{}).get(FRAME,{}),NAV_FIELDS,8,'Frame Sunny cue3 held'),
            reuse_scope='Eight actual stopped/playing Dpad held samples on framecda, physically settled playback; WWF ColdPortrait-only operand has no BGM ingress under its source controls.')
        z=n.get('ZeldaII_workspace_native_1214',{})
        self.check(z.get('candidate')==UI and z.get('native',{}).get('passed')and z.get('original_NSF_comparison',{}).get('passed'),'Final49e Zelda original driver')
        self.check(len(z.get('original_NSF_comparison',{}).get('rows',[]))==15,'Zelda15 choices')
        out['ZeldaII']=dict(observed_image_SHA256=z.get('candidate'),original_NSF_comparison=z.get('original_NSF_comparison'),
            evidence_SHA256=digest(z),reuse_scope='55 normalized private bytes+16-byte APU image over15x96 original-driver ticks; no waveform claim. Final three-byte child changes no music code/data.')
        splash=n.get('native_visible_splash',{}).get(UI,{})
        self.check(splash.get('passed')and len(splash.get('images',[]))==4 and splash.get('receipt',{}).get('boot',{}).get('first_visible')==6,'Final49e four splash frames')
        out['splash']=dict(observed_image_SHA256=UI,boot=splash.get('receipt',{}).get('boot'),
            images_SHA256=[im['SHA256']for im in splash.get('images',[])],evidence_SHA256=digest(splash),
            reuse_scope='Actual49e cold boot; final three-byte presentation child touches neither splash nor cold boot resources.')
        out['frame_examples']=dict(observed_image_SHA256=FRAME,rows=self.lives(FRAME,('FF BLACK MAGE','MARIO','SONIC')),
            reuse_scope='Fresh frame31 examples retaincdaSHA. Final WWF-only change has no ingress for these owners.')
        for name,row in out['frame_examples']['rows'].items():
            foot=row['menu_foot_pixels'];self.check(foot.get('floor_matches_blue')and foot.get('bounds',[None]*4)[3]==199,'Fresh frame foot199 '+name)
        final_rows=self.lives(FINAL,WWF)
        reference=Image.open(io.BytesIO(base64.b64decode(group['MARIO']['images'][1]['base64']))).convert('RGB').crop((88,80,128,88)).tobytes()if'MARIO'in group else b''
        for name in final_rows:
            im=Image.open(io.BytesIO(base64.b64decode(n['lives_native_foot'][FINAL][name]['images'][1]['base64']))).convert('RGB')
            exact=im.crop((88,80,128,88)).tobytes()==reference
            self.check(exact,'Final WWF WORLD y80 unobscured '+name)
            final_rows[name]['WORLD_y80_template_exact']=exact
        out['WWF_corrected_lives']=dict(observed_image_SHA256=FINAL,rows=final_rows,
            reuse_scope='Fresh final6 only; canonical names/lives/WORLD and first4 stage Main. Old49e raised-arm overlap is never counted as a passing WORLD result.')
        out['final_lives_layout_coverage']=dict(identities=101,reused_from_49e=95,fresh_final_WWF=6,
            observed_images_SHA256=[UI,FINAL],WORLD_y80_template_exact=(old_world_failures==set(WWF)and len(final_rows)==6 and all(r['WORLD_y80_template_exact']for r in final_rows.values())))
        return out

    def build(self):
        self.source_gates()
        final=importlib.import_module('compose_final_ui_checkpoint_1215')
        frame=importlib.import_module('compose_ui_frame_checkpoint_1215')
        ui=importlib.import_module('compose_ui_delivery_checkpoint_1215')
        delta=importlib.import_module('compose_delta_menu_checkpoint_1214')
        raw=(Path('C:/Users/kando/Downloads')/'SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
        self.check(H(raw)==BASE,'Exact installed pre-delivery parenta9')
        if H(raw)!=BASE:raise AssertionError('Final recorder must run before Downloads replacement')
        ui_image=ui.compose(raw);frame_image=frame.compose(raw);image=final.compose(raw)
        self.check((H(ui_image),H(frame_image),H(image))==(UI,FRAME,FINAL),'Frozen UI/frame/final image binding')
        inverse_exact=final.inverse(image)==raw
        self.check(inverse_exact,'Exact complete inverse to parenta9')
        legacy_path=ROOT/'docs/qa/ui-menu-delivery-1215.json';legacy=json.loads(legacy_path.read_bytes())
        self.check(legacy.get('image')==BROWSER and legacy.get('browser_journal')==delta.browser_journal(),'Legacy373 inverse journal remains correctly scoped')
        differences={i:(a,b)for i,(a,b)in enumerate(zip(ui_image,image))if a!=b}
        expected={544289:(0x21,0x31),544296:(0x21,0x31),794611:(24,48)}
        self.check(differences==expected,'Exactly two frame colors and WWF96:BFE3 operand')
        self.check(image[16+66*8192+(0xa564&8191):16+66*8192+(0xa564&8191)+3]==bytes.fromhex('a90060'),'Optional walking remains held')
        for name in('compose_final_ui_checkpoint_1215.py','compose_ui_frame_checkpoint_1215.py',
                    'compose_ui_delivery_checkpoint_1215.py','compose_lives_ui_checkpoint_1215.py','compose_delta_menu_checkpoint_1214.py',
                    'compose_menu_ui_checkpoint_1214.py','compose_verified_ui_checkpoint_1214.py','compose_lives_ui_bundle_1214.py',
                    'compose_splash_zelda2_candidate_1214.py','compose_wwf_lives_origin_1215.py',Path(__file__).name):
            self.source('tools/audit/'+name)
        self.source('tools/audit/finalize_lives_palettes_1215.py')
        evidence=self.native_evidence()
        return dict(schema='ui-nightly-qualification-1215/v1',image_SHA256=H(image),parent_SHA256=H(raw),
            qualified=not self.errors,installed=False,public_tester_updated=False,Mesen_invoked_here=False,ROM_files=0,
            qualification_scope='Private integrated UI/cold-reader candidate. Each source/native observation keeps its own exactSHA and explicit reuse scope. Not a complete roster1-1, zero-lag, full-campaign, all-track waveform or delivered-nightly claim.',
            sources=[dict(path=p,SHA256=h)for p,h in sorted(self.sources.items())],source_evidence=self.proofs,source_coverage=self.coverage,
            native_evidence=evidence,final_descendant_closure=dict(observed_parent_SHA256=UI,exact_changes=[dict(file_offset=i,before=a,after=b)for i,(a,b)in sorted(differences.items())],
                complete_inverse_to_a9=inverse_exact,all_other_image_bytes_literal=differences==expected,Frame101_source_and_WWF6_source_required=True),
            reconstruction=dict(browser_journal_observed_image_SHA256=BROWSER,browser_journal=delta.browser_journal(),
                legacy_journal_path='docs/qa/ui-menu-delivery-1215.json',legacy_journal_document_SHA256=H(legacy_path.read_bytes()),
                legacy_inverse_contract='Keep legacy image373, not final0a43. The final journal can seed Delta._BROWSER_JOURNAL for standalone inverse; never relabel the legacy proof image.',
                inverse_order='Final WWF, Frame, CF, RoguePalette, RogueFunding, ThomasPalette, Header, JaySteve, Prince, ThomasOrigin, Ready, UI parents.'),
            pending_qualification=self.errors,remaining=['Root final Downloads launch/patch guards, candidate-byte verification and same-file Drive update are separate delivery steps.',
                'Cold loading still takes visible time; measured reader savings do not mean zero loading or zero gameplay lag.',
                'Existing Sound Test75-row/72-group catalog omits the six WWF roster entries; extending that catalog is a separate followup. No full101 music/SFX-row coverage claim.',
                'Optional highlighted walking is held; alignment reuses its funded code space. BGM pictures remain static.',
                'Full roster ability/traversal1-1 acceptance and extended cosmetic review remain separate.'])


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);p.add_argument('--check-only',action='store_true');args=p.parse_args()
    result=Recorder().build()
    if not args.check_only:
        assert args.output and args.output.resolve()==(ROOT/'build/global-lag-1214').resolve(),'Exact authorized final output root'
        target=args.output/'ui-nightly-qualification-1215.json';target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(image_SHA256=result['image_SHA256'],qualified=result['qualified'],installed=False,
        source_gates=len(result['source_evidence']),source_files=len(result['sources']),manifest_bytes=len(json.dumps(result,indent=2).encode()),pending=result['pending_qualification'])),flush=True)


if __name__=='__main__':main()
