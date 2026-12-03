"""One durable source-only aggregate for the exact a6 parser candidate.

No ROM writer, installer or emulator access. Each completed stage is flushed
to the same receipt before another stage begins. Native qualification belongs
to Root. Historical rejected prototypes are kept as explicit negative scope.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import compose_shared_parser_batch_1203 as C
import check_shared_parser_batch_1203 as B
import check_shared_parser_batch_units_1203 as Units
import check_shared_inv_ammo_readers_1203 as Readers
import check_shared_wwf_readmapped_extent_1203 as Footer

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/shared-main-hook-study-1130/receipt.json'
ROOT_ISR = ROOT/'docs/qa/shared-parser-root-isr-partial-1203.json'
DEPENDENCIES = {
    'docs/qa/shared-parser-native-funding-source-1203.json': '0d05eaa931543edb117ca67330a7084ac271491b6a72128b4ec93eeed91b751c',
    'docs/qa/shared-parser-front-source-1203.json': '0d8e8514ce17104a74823fd11081b9bd16b51579947750f87a364a4e63001f31',
    'docs/qa/shared-parser-root-isr-partial-1203.json': 'c0cdbde15c601a3cf53db8d41f3f3b5ce460cc1de3fe75b3aae3aa86be813179',
}
H = lambda value: sha256(value).hexdigest()


def current_parent():
    raw = B.T.ROM.read_bytes()
    if H(raw) != C.PARENT:
        import compose_shared_ff_body_decode_1203 as Body
        raw = Body.inverse(raw, expected_parent=C.PARENT)
    assert H(raw) == C.PARENT
    return raw


def bindings():
    result = {}
    for module in tuple(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if not name:
            continue
        path = Path(name).resolve()
        if path.suffix == '.py' and (path.is_relative_to(ROOT) or str(module.__name__).startswith('py65')):
            key = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()
            result[key] = H(path.read_bytes())
    result[Path(__file__).resolve().relative_to(ROOT).as_posix()] = H(Path(__file__).read_bytes())
    for name, expected in DEPENDENCIES.items():
        path = ROOT/name
        assert H(path.read_bytes()) == expected, ('Exact retained source stage', name)
        result[name] = expected
        dep = json.loads(path.read_text())
        for source, value in dep.get('source_SHA256', {}).items():
            assert H((ROOT/source).read_bytes()) == value, ('Inherited immutable source binding', source)
            if source in result:
                assert result[source] == value
            result[source] = value
    for name in ('src/inventory_data.inc', 'src/bass_audio.s',
                 'tools/reference/wwf_roster_native_support_v1.s'):
        result[name] = H((ROOT/name).read_bytes())
    return result


def retained_own_ISR():
    """Compact recovery of actual completed14268 stdout; no case relabelling."""
    return dict(passed=True, source_CPU_only=True, Mesen=False,
        execution=dict(session=14268, returncode=0,
            provenance='Compact summary of retained completed STRICT_MAPPER_FINAL stdout; no rerun or invented case rows.'),
        parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
        checker_SHA256='21f89014afa8df994a2f917f7448031488beb6e1669fb8915053cc7839e724a1',
        original_ISR_SHA256='5948842aa0f877bb49aa0b0bc13949b94f926eaf3f7c26862f7ac1fbdfb4a56d',
        rows=[dict(name='MARIO', cuts=88, vectors=dict(irq=88, nmi=88),
                   dead_CPU_stack=[], remaining_unread_dead_CPU_stack=[], named_WWF_backup_publications={}),
              dict(name='HULK HOGAN', cuts=88, vectors=dict(irq=88, nmi=88),
                   dead_CPU_stack=[], remaining_unread_dead_CPU_stack=[],
                   named_WWF_backup_publications={'(1, 8186)':78,'(1, 8187)':78,'(1, 8184)':71})],
        mapper_ledgers=dict(complete_Main_ledgers=352, next_normal_NMI_Main_ledgers=352,
                            net_A_transaction_reduction=2464),
        interrupted_own_A_restore_sites={'(255, 61674)':176,'(255, 61647)':176},
        actual_R6_R7_and_parser_key_ISR_preservation=True,
        mirror_normalized_dead_history_read_before_overwrite=0,
        retained_5114_5116_5117_and_ordered_hardware_exact=True,
        no_interrupted_A_view_vector_reads=True,
        named_WWF_scope=dict(physical_WRAM_bank=1, fields=['1FF8','1FFA','1FFB'],
            meanings=['NextBank162','target_low16C','target_high16D'],
            writers=['C3:DE39','C3:DE45','C3:DE4B'], readers=['C3:DE9B','C3:DEA7','C3:DEAD'],
            callback_private_equality='All bytes except exactly these source-dead transport publications; no SavedP/returnedA/wholefooter waiver.',
            next_NMI='Exact named writers overwrite before every subsequent read; all private RAM exact after next normal NMI/Main.',
            complete_reader_domain_dependency='check_shared_wwf_readmapped_extent_1203.qualify plus exact SmcImage absolute-reader census.'))


def init(raw):
    image = C.compose(raw)
    root = json.loads(ROOT_ISR.read_text())
    assert set(root['stages']) == {'FF FIGHTER','SONIC'}
    assert all(stage['passed'] and stage['candidate_SHA256'] == C.CANDIDATE
               and not stage['limited_smoke'] for stage in root['stages'].values())
    return dict(passed=False, source_CPU_only=True, Mesen=False, ROM_files=0,
                parent_SHA256=C.PARENT, candidate_SHA256=C.CANDIDATE,
                stages=dict(own_strict_mapper=retained_own_ISR(),
                            root_strict_mapper=root['stages']),
                rejected_X0=B.REJECTED_X0,
                inherited_model_timing_note='py65 DECabs CE counts3 rather than NES6; cost ledgers add3 per executed DECabs. Old/new counts were equal in measured Main.',
                scope='First actual distant parse retained; only contiguous next empty slots with current Floaty0 replayed. Sixth parser and every reached actor/Floaty/frenzy/vine/loop handler retained.',
                canonical_inverse_to_exact_parent=C.inverse(image)==raw,
                bindings=bindings())


def save(data):
    data['bindings'] = bindings()
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    print('PARSER_AGGREGATE '+json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(),
        SHA256=H(OUT.read_bytes()), passed=data['passed'], stages=list(data['stages'])),separators=(',',':')),flush=True)


def execute(data, raw, stage):
    assert stage not in data['stages'], ('Completed stages are immutable',stage)
    base = B.Funding.Previous.PARENT
    import compose_shared_wwf_oam_tag_current_1203 as WWF
    old = WWF.inverse(raw, expected_parent=base)
    if stage == 'finite':
        value = B.Funding.finite(old)
    elif stage in ('callbacks','getter-isr'):
        image = C.compose(raw)
        info = dict(parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
                    getter_bytes=96, current_full_joint_composition=True,
                    prototype_adapter='Only Funding.prototype image selection is replaced by exact stricta6→03dd; callback/ISR algorithms unchanged.')
        with patch.object(B.Funding, 'prototype', lambda source:(image,info) if H(source)==C.PARENT else (_ for _ in ()).throw(AssertionError('Current funding source pin'))):
            value = B.Funding.callbacks(raw) if stage=='callbacks' else B.Funding.interrupts(raw)
    elif stage == 'units':
        value = Units.qualify(raw)
    elif stage == 'mains':
        value = B.joint_mains(raw)
    elif stage == 'goomba':
        value = B.natural_goomba(raw)
    elif stage == 'readers':
        value = Readers.qualify(raw,C.compose(raw))
    elif stage == 'footers':
        value = Footer.qualify(raw)
    elif stage == 'bass':
        import check_shared_parser_mapper_bass_1203 as Bass
        value = Bass.qualify(raw)
    else:
        raise AssertionError(('Unknown stage',stage))
    assert value['passed'], stage
    data['stages'][stage] = value
    save(data)


def finalize(data, raw):
    required = {'own_strict_mapper','root_strict_mapper','finite','callbacks','getter-isr',
                'units','mains','goomba','readers','footers','bass'}
    assert set(data['stages']) == required, ('Remaining source gates',required-set(data['stages']))
    stages = data['stages']
    rows = stages['own_strict_mapper']['rows']+stages['bass']['rows']
    rows += [r for stage in stages['root_strict_mapper'].values() for r in stage['rows']]
    assert {r['name'] for r in rows} == {'MARIO','HULK HOGAN','FF FIGHTER','SONIC','BASS'}
    assert all(r['cuts']==88 and r['vectors']=={'irq':88,'nmi':88} for r in rows)
    assert stages['finite']['cases'] == 262144 and stages['units']['cases']==1792
    assert stages['mains']['paired_Main'] == 30
    assert C.inverse(C.compose(raw)) == raw
    data.update(passed=True, source_qualified=True,
                summary=dict(getter_primitive_pairs=262144,typed_suffix_cases=1792,
                             full_changed_gateway_worker_ISR_vectors=880,
                             strict_current_and_next_Main_mapper_ledgers_each=880,
                             real_cold_idle_Right_A_Main_pairs=30,
                             no_new_RAM_or_per_frame_cache=True),
                native_qualification='Not performed by this source checker; Root owns separate private/Downloads tests.')
    save(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stages', nargs='+', choices=('init','finite','callbacks','getter-isr','units',
                                                  'mains','goomba','readers','footers','bass','finalize'))
    args = parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw = current_parent()
    data = json.loads(OUT.read_text()) if OUT.exists() else None
    for stage in args.stages:
        if stage=='init':
            assert data is None, 'Never replace existing completed stages'
            data=init(raw);save(data)
        elif stage=='finalize':
            assert data is not None
            finalize(data,raw)
        else:
            assert data is not None and not data['passed']
            execute(data,raw,stage)


if __name__=='__main__':
    main()
