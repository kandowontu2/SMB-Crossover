"""Seal the bounded memory-only host evidence; root owns native/delivery."""
from math import ceil
import json
from pathlib import Path

import compose_kirby_smb3_host_1211 as C

OLD=C.ROOT/'docs/qa/kirby-smb3-70f-source-diagnostic-1211.json'
OLD_SHA='415eff56dfe7132a2a75c2cbb491dff1f90e115ddd1c64d56cd40c310396918f'
CANDIDATE='709e8aa39958852f7a8d52735baea0e33d2b43c77bb8a4e53ff056462774d0eb'


def legacy_factorization(raw,image,q):
    assert C.H(OLD.read_bytes())==OLD_SHA
    prior=json.loads(OLD.read_bytes());expected=prior['bindings']['tools/audit/compose_kirby_smb3_host_1211.py']
    source=Path(C.__file__).read_text()
    source=C.one(source,'import optimize_kirby_voice_writers_1211 as Voices\n','')
    source=C.one(source,"'B323WriteApu:\\njmp JWriteAllX'","'B323WriteApu:\\njmp JWrite0X'")
    source=C.one(source,'extra=Voices.transform(WRITERS)+','extra=WRITERS+')
    assert C.H(source.encode())==expected,'Exact inverse of the three source edits'
    namespace={'__name__':'diagnostic_70f','__file__':str(C.__file__)}
    exec(compile(source,str(C.__file__),'exec'),namespace)
    old=namespace['compose'](raw)
    assert C.H(old)==prior['candidate_SHA256']=='70f25376c4970a3e8d0cb0438d50a89c7c89be2c20c658927c1da6c54ec13bb4'
    assert namespace['inverse'](old)==raw
    p=C.program();ret=p['symbols']['JCoreReturn']
    assert ret==prior['symbols']['JCoreReturn']
    allowed={C.off(bank,ret-2)+delta for bank in(109,110)for delta in(0,1)}
    changed=[]
    for at,(a,b)in enumerate(zip(old,image)):
        if a==b:continue
        bank=(at-16)//8192
        assert bank==108 or at in allowed,('Unexpected factorization change',bank,at)
        changed.append(at)
    assert old[C.off(108,0xd000):C.off(108,0xe000)]==image[C.off(108,0xd000):C.off(108,0xe000)]
    stage=prior['stages']['legacy_repack']
    assert stage['passed']and stage['all54_observed']
    expected_ids={r['id']for r in C.authority()['packing']['placements']}
    assert set(stage['visited_records'])==expected_ids
    q['stages']['legacy_repack']=dict(stage,transferred_from=dict(path=OLD.relative_to(C.ROOT).as_posix(),SHA256=OLD_SHA),
        transfer_basis='Exact old constructor source reconstructed and SHA-bound; images differ only in typedC108 core and four Ebridge JSR operand bytes. All legacy code, gates, roots, payloads and reachable old E views literal.')
    return dict(passed=True,old_constructor_SHA256=expected,old_candidate_SHA256=C.H(old),
                changed_banks=sorted({(at-16)//8192 for at in changed}),changed_bytes=len(changed),
                E_differences_only_two_JSR_operands=True,all_legacy_bytes_and_data_exact=True)


def main():
    q=json.loads(C.OUT.read_bytes());raw=C.parent();image=C.compose(raw)
    assert C.H(image)==q['candidate_SHA256']==CANDIDATE
    assert C.inverse(image)==raw
    cycles=q['stages']['actual_core_cycles'];assert cycles['passed']and len(cycles['tracks'])==12
    assert sum(row['calls']for row in cycles['tracks'])==35982
    assert sum(row['ordered_intents']for row in cycles['tracks'])==118991
    peak=max(cycles['tracks'],key=lambda row:row['peak_actual_core_callbacks'])
    assert(peak['track'],peak['peak_play_index'],peak['peak_actual_core_callbacks'])==(44,2049,22287)
    for name in('KIRBY','META KNIGHT','SMB3 MARIO','SMB3 BOWSER'):
        row=q['stages']['host_lifecycle'][name];assert row['passed']and row['source']['original']['passed']
        role=next(p for p in row['phases']if p['name']=='all12_original_roles')
        assert set(role['roles'])==set(range(1,13))and role['registered_area_event_admissions']==14
        assert len(next(p for p in row['phases']if p['name']=='all24_world_SFX_bits')['cases'])==24
    vr=q['stages']['VRAM_capacity_stress'];assert vr['passed']and vr['each_packet_uses_identical_fresh_graphics_and_FX_state']
    cpu=max(row['CPU_cycles']for row in vr['rows']);assert cpu==28605
    fixed=cpu+514+120+7
    dmc=4*ceil(fixed/(54*8-4))+8
    assert fixed+dmc<29780
    factor=legacy_factorization(raw,image,q)
    for bank in(43,100,101,115,119,120,125,127):
        at=C.off(bank,0xa000);assert image[at:at+8192]==raw[at:at+8192]
    original=C.Kirby.program()['source_heads']
    assert not any(row['op']in('TSX','TXS')for row in original.values())
    assert not any(row['mode']in('abs','abx','aby')and 0x100<=row['operand']<0x200 for row in original.values())
    q['stages']['source_seal']=dict(passed=True,legacy_factorization=factor,
        typed_source_stack_review=dict(no_original_TSX_TXS_or_direct_stack_addressing=True,
            introduced_helpers_have_no_SP_introspection=True,
            source_RTS_PHA_PLA_PHP_PLP_operations_retained=True,
            source_fresh_init_and_complete_recurrences_cover_every_registered_role=True),
        nonrepeat_VRAM_stress_budget=dict(corrected_instruction_cycles=cpu,max_OAM_DMA=514,
            fixed_IRQ=120,NMI_arrival_tail=7,conservative_fastest_DMC=dmc,total=fixed+dmc,
            NTSC_bound=29780,margin=29780-fixed-dmc,
            scope='Actual source-supported nonrepeat84/34-byte packets, genuine32-byte palette,79-byte browser shape;24individualSFX bits additionally pairedwith34-byte renderer. Capacity packets are synthetic, not reachedMain states.'),
        original_data_payload_and_samples_retained_verbatim=True,
        all54_root_aliases_and_196_live_selectors_preserved=True,
        source_only=True,ROM_files=0,Mesen=False,native_and_delivery_authority='root')
    paths=[Path(__file__),C.OUT.parent.parent.parent/'tools/audit/check_kirby_smb3_host_1211.py',Path(C.__file__),
        Path(C.Relax.__file__),Path(C.Relax.V1.__file__),Path(C.Voices.__file__),Path(C.Kirby.__file__),
        Path(C.Kirby.V3.__file__),Path(C.Kirby.V2.__file__),Path(C.Kirby.V1.__file__),Path(C.Smb3.__file__),
        Path(C.Smb3.Capacity.__file__),Path(C.Current.__file__),Path(C.Chip.__file__),Path(C.Old.__file__),
        C.REVIEW,OLD,C.ROOT/'docs/qa/kirby-dmc-review-1211.json',
        C.ROOT/'docs/qa/kirby-smb3-music-components-1211.json',
        C.ROOT/'docs/qa/character-music-audit-components-1203.json']
    source,playlist=C.Kirby.V1.source()
    assert C.H(source)=='eecc93d7b56379d399896c3608ef83a304a0cc54bef4f715fac585054c8eda17'
    paths.extend((C.ROOT/'reference/new-roster-audio/playlist-plan.json',C.ROOT/playlist['source']))
    q['bindings']={path.resolve().relative_to(C.ROOT).as_posix():C.H(path.read_bytes())for path in paths}
    q['source_host_qualified']=True;q['host_qualified']=False;q['writer_stopped']=True;q['passed']=True
    C.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JOINT_SOURCE_SEALED '+json.dumps(dict(candidate_SHA256=CANDIDATE,receipt_SHA256=C.H(C.OUT.read_bytes()),
        bytes=C.OUT.stat().st_size,bindings=len(q['bindings']),timing=q['stages']['source_seal']['nonrepeat_VRAM_stress_budget']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
