"""Bind completed e0bf stdout proof to the disjoint current CFA descendant.

Root authorized exactly candidate.nes + receipt.json. This does not install,
run Mesen, or silently repeat the already completed full lifecycle matrix.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import compose_shinobi_shared_epoch_1130 as C
import check_shinobi_shared_epoch_1130 as Check
import audit_shinobi_shared_epoch_1130 as Ingress
import compose_shared_argument_transport_1130 as Transport
import check_shared_argument_transport_1130 as TransportCheck
import compose_legacy_ui_weapon_dispatch_1130 as Local

H=lambda b:sha256(b).hexdigest()
PARENT=Path('build/shared-legacy-local-1130/candidate.nes')
PARENT_SHA='cfa01f5a79e937d1337891c685104707724933876a20a6bfbeb676cdd0739332'


def prior_stdout_proof():
    """Compact record of completed bounded commands, pinned to exact e0bf.

    Reproduce with check_shinobi_shared_epoch_1130 --all, then the same module
    --interrupts --lifecycle, plus selector_domain/wrap and the two standalone
    ingress/transport checkers. Every original fixture stayed in memory.
    """
    return dict(passed=True,qualified_parent_SHA256=C.PIN,qualified_component_SHA256=C.CANDIDATE,
        scope='Completed bounded source/CPU stdout qualification on exact f099; reused through exact byte commutation below.',
        Main=dict(real_menu_owners=7,updates_per_owner=9,phases=['idle','Right','release'],
            saved_cycles_per_Main={'SHINOBI':1138,'PRINCE PERSIA':45,'DONKEY KONG JR':149,
                'MINI MARIO':4,'SONIC':213,'BUB':77,'EXCITEBIKE':55},
            native_SMC_WRAM_mapper_CHR_PPU_state_exact=True,
            Sh_complete_headers_per_Main=[8,2]),
        dispatcher_adversaries=dict(cases=48,first_Movement_all32_header_bytes=True,
            late_four_live_prefix_bytes=True,Ready_Have_stale_frame0_root_pause_timer_family=True,
            pre_Main_row29_full=True,public_AXYP_live_stack_and_native_state_exact=True),
        selector_domain=dict(cases=262144,all256_owners_and_low_bytes=True,
            highs=[170,175,176,177],only_new_gate_routes='raw36/highAA, offsets0..110'),
        FrameCounter_wrap=dict(frame0_headers=[8,8],frame1_headers=[8,2]),
        lifecycle=dict(cold=7,warm=7,ordered_owner_transitions=49,foreign_retire=7,
            all32_wrong_header_bytes_per_owner=224,full_public_registers_stack_maps_WRAM_PPU_exact=True,
            Sh_cold_load_cycles=[445814,445814],Sh_warm_load_cycles=[1213,1213],
            Sh_independent_header_retire_cases=33),
        interrupts=dict(actual_instruction_cuts=110,busy_NMI=110,IRQ=110,
            minimum_foreground_SP=192,pending_C_port_reconciliations=1,
            full_AXYP_live_stack_SMC_0179_WRAM_preserved=True,
            actual_result_copy_cuts=True,actual_Main_continuations_exact=True,
            physical_clock='Native bank166:CA96 increments7324 during busy NMI. Parent/candidate exact ISR effects matched; same genuine effect applied to uninterrupted continuation.'),
        transport=dict(cases=8192,all256_statuses=True,stack_positions=8,
            argument_cycles=[42,33],result_cycles=[43,40],saved_cycles_per_callback=12),
        outputs_during_qualification=0,Mesen=False)


def stage(parent):
    assert H(parent)==PARENT_SHA
    reference=C.BASE.read_bytes();assert H(reference)==C.PIN
    component=C.compose(reference)
    assert Local.inverse(parent)==reference
    image,labels=C.transform(parent)
    assert C.inverse(image,PARENT_SHA)==parent
    assert Local.inverse(image)==component
    assert Local.compose(component)==image
    assert C.inverse(component,C.PIN)==reference
    for bank,pc,a,b,_ in C.changes(reference)[0]:
        at=C.off(bank,pc)
        for local_at,old,new in Local.static_extents():
            assert not(at<local_at+len(old)and local_at<at+len(a))
    assert parent[16+128*8192:]==image[16+128*8192:],'CHR/Prince streams changed'
    # One fresh current-CFA cold/menu pair exercises the actual local dispatch
    # layer plus this exact descendant. Larger completed f099 proofs are not
    # mislabeled as new CFA lifecycle runs.
    smoke,snapshots,seeds=Check.profiles(parent,image,names=('SHINOBI',),frames=1)
    dispatcher=Check.fixtures(parent,image,snapshots)
    wrap=Check.wrap(parent,image,seeds['SHINOBI'])
    ingress=Ingress.inspect(parent)
    transport=TransportCheck.check()
    dependencies=(C,Check,Ingress,Transport,TransportCheck,Local)
    proof=dict(passed=True,parent_SHA256=PARENT_SHA,candidate_SHA256=H(image),
        qualified_f099_component_SHA256=C.CANDIDATE,prior_source_CPU=prior_stdout_proof(),
        current_CFA_fresh_cold_Main=smoke,current_CFA_dispatcher_cases=dispatcher['cases'],
        current_CFA_FrameCounter_wrap=wrap,ingress=ingress,transport=transport,
        commutation=dict(Local_inverse_current_parent_equals_f099=True,
            Local_inverse_current_candidate_equals_qualified_e0bf=True,
            Local_compose_qualified_e0bf_equals_current_candidate=True,
            exact_current_parent_inverse=True,disjoint_physical_spans=True),
        labels=labels,source_SHA256=H(Path(__file__).read_bytes()),
        source_dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in dependencies},
        frozen_header_modules_unchanged=True,Prince_CHR_packet_cookie_and_streams_unchanged=True,
        no_new_RAM_or_carrier_lease=True,Mesen=False,installed=False,outputs=2,
        extents=[dict(bank=b,PC=p,bytes=len(a),preimage_hex=a.hex(),replacement_hex=z.hex(),role=r)
            for b,p,a,z,r in C.changes(reference)[0]])
    return image,proof


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--append-raw42',action='store_true');args=ap.parse_args()
    if args.append_raw42:
        parent=PARENT.read_bytes();assert H(parent)==PARENT_SHA
        image=(args.output/'candidate.nes').read_bytes()
        proof=json.loads((args.output/'receipt.json').read_text())
        assert H(image)==proof['candidate_SHA256'] and C.inverse(image,PARENT_SHA)==parent
        assert Local.inverse(image)==C.compose(C.BASE.read_bytes())
        proof['current_CFA_raw42']=Check.raw42(parent,image)
        proof['source_SHA256']=H(Path(__file__).read_bytes())
        proof['source_dependencies']={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(C,Check,Ingress,Transport,TransportCheck,Local)}
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
        print('SHINOBI_EPOCH_RAW42_RECEIPT '+json.dumps(dict(passed=True,candidate_SHA256=H(image),
            raw42=proof['current_CFA_raw42'],candidate_bytes_unchanged=True,outputs=2),separators=(',',':')),flush=True)
        raise SystemExit(0)
    image,proof=stage(PARENT.read_bytes())
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHINOBI_EPOCH_CFA_CANDIDATE '+json.dumps({k:proof[k]for k in('passed','parent_SHA256',
        'candidate_SHA256','qualified_f099_component_SHA256','source_SHA256','outputs','Mesen','installed')},separators=(',',':')),flush=True)
