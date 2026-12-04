"""Seal the unqualified FF cleanup proposal and its source admission gap."""
from pathlib import Path
import json

import check_ff_tag_clean_sources_1204 as S
import study_ff_unused_tag_clean_v2_1204 as V2

ROOT=S.ROOT;H=S.H
OUT=ROOT/'build/shared-wwf-side-study-1203/receipt.json'


def qualify(raw):
    assert H(raw)==V2.PARENT
    fit=V2.program(raw);sources=S.qualify(raw)
    observation=ROOT/'docs/qa/ff-oam-clean-observation-1204.json'
    classifiers=ROOT/'docs/qa/ff-clean-classifier-1204.json'
    assert H(observation.read_bytes())=='9c48e58858f96995c95869118cd96ff24766b3e0edf52d74fbf24ee67ee3f33f'
    assert H(classifiers.read_bytes())=='a9a3845e621a089ab785cbf191a7a66d3c249c50654b5f0b07b742a3a75eb433'
    o=json.loads(observation.read_bytes());c=json.loads(classifiers.read_bytes())
    assert o['passed']and not o['complete_producer_theorem']
    assert c['passed']and c['callback_pairs']==507904
    fallback=S.get(raw,62,0xae10,20)
    assert fallback==bytes.fromhex('68288d6a01a9008d6c01a9a08d6d01a9844c5a01')
    flash=S.get(raw,4,0xa2c3,8)
    assert flash==bytes.fromhex('c916d0072076df60')
    marker=S.get(raw,93,0xdf76,130)
    assert marker[:7]==bytes.fromhex('adde06482088a4')
    assert bytes.fromhex('bd020209109d0202')in marker
    # A minimal algebraic negative shows why the palette tuple alone is
    # insufficient. It is not passed off as an earned currentMain state.
    assert V2.predicate(0x85,0)
    value=0x10;assert value&0xef!=value
    bindings=dict(sources['bindings'])
    for p in(Path(__file__),observation,classifiers):bindings[p.resolve().relative_to(ROOT).as_posix()]=H(p.read_bytes())
    return dict(passed=True,study_concluded=True,source_qualified=False,component_admitted=False,
        installed_SHA256=H(raw),runtime_composed=False,ROM_files=0,Mesen=False,
        fitting_unmounted_recipe=dict(source='tools/audit/study_ff_unused_tag_clean_v2_1204.py',
            source_SHA256=H(Path(V2.__file__).read_bytes()),
            extents=[dict(name=n,bytes=len(v),code=v.hex())for n,v in fit['images'].items()],
            native_entries_preserved=['A289','A2CC','B679','B68B','BECF','BFE0'],new_state_bytes=0,
            exact_fit_not_runtime_or_performance_qualification=True),
        prior_proposal=dict(source='tools/audit/study_ff_unused_tag_clean_1204.py',
            source_SHA256=H(Path(V2.Prior.__file__).read_bytes()),
            negative='Turn-positive rule misses normal family5 idle because the nextcursor wraps0.'),
        retained_entry_reader_and_publisher_census=sources,
        classifier_finite=dict(document=classifiers.relative_to(ROOT).as_posix(),SHA256=H(classifiers.read_bytes()),
            callback_pairs=c['callback_pairs'],groups=c['groups'],exact_AXYP_PC_SP=c['exact_AXYP_PC_SP'],
            no_application_writes=c['no_application_writes'],scope='Independent leaf-only comparison; no history admission qualification.'),
        observations=dict(document=observation.relative_to(ROOT).as_posix(),SHA256=H(observation.read_bytes()),
            opening_attack_power_Main_pairs=560,natural_first_Goomba_attack_Main_pairs=728,
            clean_eligible_outside_tags_observed=True,complete_producer_theorem=False,
            caution='FirstGoomba at world161 remained offscreen in these runs; non-Late native world-marker not exercised by those samples.'),
        negative_source_finding=dict(
            full_header_failure_branch=dict(bank=62,PC=0xade7,JSR=0xaa2d,decline_PC=0xae10,
                fallback_bytes=fallback.hex(),effect='Retains original native84:A000 DrawAll fallback and omits FF Late cleanup.'),
            selected22_native_flash_hook=dict(bank=4,PC=0xa2c3,bytes=flash.hex(),
                effect='CMP22/branch thenJSR C:DF76; no FFheader predicate at this hook.'),
            native_world_marker=dict(bank=93,PC=0xdf76,bytes=130,SHA256=H(marker),
                effect='Marks the actual newly-rendered actor span by OR10 into shadowOAMattrs.'),
            required_sequence=['Earlier completeFFPaint publishes a positive palette tuple.',
                'A later fullheader decline can perform nativeDrawAll without a corresponding FF Late Paint.',
                'If native worldmarker executes in its valid C93 context, that unpainted draw may leave bit4 metadata.',
                'A subsequent public/cold repair need not by itself reset the old palette tuple.',
                'A narrower nextusedspan may then expose old tagged attrs outsideUsed while V2 still accepts the tuple.'],
            missing_gate='Prove this sequence impossible in every admitted source/public/lifecycle path, or provide a concrete existing-state revocation/currentframe admission barrier before using the optimization.',
            C93_context_and_complete_sequence_CPU_reproduced=False,
            exact_registered_runtime_counterexample_claimed=False,
            no_new_palette_reset_hidden_bit_or_epoch_semantics_introduced=True),
        predicate_only_negative=dict(lastBlue=0x85,turn=0,accepted=True,unused_attribute_before=0x10,
            old_cleanup_result=0,new_skip_result=0x10,
            scope='Algebraic detached-state counterexample only. This does not establish that the tuple+staleattrs is a source-earned registered state.'),
        admission='V2 stays unqualified and unmounted. Do not advertise the sampled clean invariant as a global writer theorem; cold/public/header-fault history and all pre/post-Late tag producers remain mandatory.',
        source_CPU_cases_rerun=0,bindings=bindings)


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    q=qualify(raw);OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('FF_TAG_CLEAN_NEGATIVE '+json.dumps(dict(study_concluded=True,source_qualified=False,
        bytes=OUT.stat().st_size,bindings=len(q['bindings']),receipt_SHA256=H(OUT.read_bytes()),
        source_SHA256=H(Path(__file__).read_bytes())),separators=(',',':')),flush=True)
