"""Static current-NMI conditional ownership; no target execution.

Retain the precise pending-HUD input writer instead of claiming all live
publisher inputs immutable from an insufficient admitted tuple.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Path(__file__).resolve().parents[2];H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_normal_NMI_conditional_ownership_1225'
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
CHILD='6aa38b43e3d6f4b0ab0a14ee8f5a3636d306a1ed37664dda0ddd5f0907514a67'


def data(raw,bank,pc,n):
    at=16+bank*8192+(pc&8191);return raw[at:at+n]


def exact(raw,bank,pc,hex):
    expected=bytes.fromhex(hex);actual=data(raw,bank,pc,len(expected));assert actual==expected,(bank,pc,actual.hex())
    return dict(physical_PRG=bank,PC=pc,bytes=len(actual),hex=actual.hex(),SHA256=H(actual))


def image(raw,bank,pc,n):
    actual=data(raw,bank,pc,n)
    return dict(physical_PRG=bank,CPU_half_open=[pc,pc+n],SHA256=H(actual))


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    path=output/'receipt.json';d=json.loads(path.read_bytes());compact=lambda v:json.dumps(v,separators=(',',':')).encode()
    frozen={k:H(compact(v))for k,v in d.items()if k!=KEY}
    reader=d['Music_C108_prepub_wait_reader_exclusion_1225'];assert reader['layout_candidate_SHA256']==CHILD
    pending=exact(raw,116,0xcd28,'aded7330034c00c0ad9e7dd048ad7407d015adae04c92ad015a50fc908d00fad7507d00a4c2dcd')
    full=exact(raw,116,0xcd56,'a500c9aff0034c4bcea501c904f0034c4bcead9f7df0034c4bceadae04c92ab0034c4bce4ca0cd')
    cancel=exact(raw,116,0xce4b,'aded7329038ded73a9018df55d4c2dcd')
    commit=exact(raw,116,0xcbfc,'aded733006ad71074c0ec0ad9e7df0034c22cd088a489848ad0260c912f0034c0bcd')
    commit_cancel=exact(raw,116,0xcd0b,'aded7329038ded73a9008d9e7da9018df55d68a868aa28ad71074c0ec0')
    chr_guard=exact(raw,126,0x8092,'ad4601d0034c2781')
    chr_call=exact(raw,126,0x809a,'ad450148a9be8d1551203da0aa688d15518a4c2281')
    normal=image(raw,127,0xe37b,0x96)
    imported=[]
    for bank in(109,110,127):
        assert data(raw,bank,0xe37b,0x96)==data(raw,127,0xe37b,0x96)
        assert data(raw,bank,0xfffa,2)==bytes.fromhex('3ce3')
        imported.append(dict(normal=image(raw,bank,0xe37b,0x96),vectors=data(raw,bank,0xfffa,6).hex(),
            complete_prefix=image(raw,bank,0xe33c,0x3f)))
    # The current normal body is equal in all three registered E images.
    # Their two lag-call operand bytes differ and are not used in this scope.
    diffs={str(b):[0xe000+i for i in range(0x33c,0x411)if data(raw,b,0xe000+i,1)!=data(raw,127,0xe000+i,1)]for b in(109,110)}
    assert all(v==[0xe373,0xe374]for v in diffs.values())
    nmi_gate=exact(raw,126,0x9ff6,'a9dd8d16514c0edfea')
    pre_tail=exact(raw,93,0xdf6a,'28a9cd48a92748a9f44cc580')
    c_loader=exact(raw,126,0x80c2,'8da17d8d165160')
    # Actual audio front end differs from the standalone v9 source proposal.
    audio=exact(raw,127,0xf05d,'ad450148a9e08d15514cb9bc')
    audio_head=exact(raw,96,0xbcb9,'4cdfbe')
    owner=exact(raw,96,0xbedf,'08ad0260c9199004c921900cad7d72c919f005a9bf4c34fe4c3bfe')
    fixed_foreign=exact(raw,127,0xfe34,'288d15514c48b4788a4cbcbc')
    rogue_gate=exact(raw,63,0xb448,'08ad0773c908f0052033b4b0034c31b5')
    rogue_mode=exact(raw,63,0xb433,'ad7107f00ead0260c902d007adee5f4ad001601860')
    vanilla=exact(raw,63,0xb550,'2868ad7107f00ead0260c91bd012ade55f2908f017ad026020ccae4cd8f0')
    filter=exact(raw,63,0xaecc,'d00a208daef005ad0b73c92060')
    native=exact(raw,127,0xf0d8,'f005a9008d1550ad450148a9858d15512023aa4ccef0')
    smc=raw[8208:8241];assert smc==bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    sources=['src/reset.s','src/parodius_hud_queue.s','src/samus_freeze_render.s','src/music_drivers/audio.s',
        'src/remaining_audio.s','src/mmc5.s','src/smb2_roster_common_audio_v9.s','src/rogue_dawn_audio_scheduler_hooks_v5.s']
    q=dict(schema='music-c108-normal-NMI-conditional-ownership-1225/v1',passed=True,static_only=True,CPU_executions=0,
        current_ROM_SHA256=PIN,candidate_SHA256=CHILD,source_SHA256=H(Path(__file__).read_bytes()),Mesen=False,ROM_files=0,installed=False,
        exact_source_bindings={n:H((ROOT/n).read_bytes())for n in sources},candidate_static_reader_SHA256=H(compact(reader)),
        admitted_tuple=dict(OperMode=0,menu=2,raw=16,variant_mask_domain=[0x20,0x40],AddrCtrl=0,queue_first_byte=0,ReloadCHRBank=0,DisableScreenFlag=1,I=1,NmiDisable_at_regular_entry=0),
        normal_NMI_registered_E_images=imported,imported_lag_only_differences=diffs,
        current_NMI_C_transport=dict(gateway=nmi_gate,registered_palette_bridge=image(raw,93,0xdf0e,0x68),bridge_tail_to_C116_Pre=pre_tail,
            C116_pre_range=image(raw,116,0xcd28,0x146),C116_UpdateScreen_and_post=image(raw,116,0xc000,0x52),
            cold_palette_bridge=image(raw,117,0xc9c2,13),foreign_raw16_return_bridge=image(raw,70,0xc816,0x45),
            current_fixed_C_map_leaf=c_loader,
            contract='NormalNMI saves originalCurrentC on genuine stack; gateways use manual5116/80C5 and genuine stacked return heads, not015AforegroundSMC. FinalE403 restoresCurrentC and physical5116. Low5113 remains existingRAM0 in actual admitted fixture; no new mapping is introduced.'),
        exact_conditional_live_input_writer=dict(pre_pending_dispatch=pending,full_general_guard=full,cancel_writer=cancel,
            input_address=0x73ed,input_name='X5HudChrUpper',missing_predicate='73ED bit7 clear, or separately prove pending path retains this input.',
            static_path='CD28 LDA73ED/BMI CD30; when HUDinactive andctrl0, the empty offset0/1 context fails42-byte guard atCD73/75 andJMP CE4B; CE4B LDA73ED/AND3/STA73ED. This branch tests noOperMode/rawidentity beforethewrite.',
            additional_state_condition='This explicit path uses nativeemptyOffset<42 andinitialNmiR0/R1=AF/04; HUDphysical0 is sufficient. Those are branch conditions, not manufactured runtime test inputs.',
            broad_history_claim=False,observed_diagnostic_profile='Cadence exact15B publisher profile has73ED=0, so it excludes this conditional path. No all-history invariant is inferred.'),
        second_pending_cleanup=dict(commit_dispatch=commit,foreign_raw16_cleanup=commit_cancel,
            contract='If pending73ED reaches postflushCommit withHUDinactive, raw16 failsCMP18 and branchesCD0B, which writes73ED&3 andHUDactive0. This is a distinct conditional native writer; usual preCancel may already clearpending.'),
        CHR_publication=dict(guard=chr_guard,conditional_publisher=chr_call,
            scoped_result='ProvidedReload0 enters8097 JMP8127 RTS and skipsA62X5PublishChr completely, independentmode84/85/HUDactive. If an earlier NMI branch raisesReload, orscopechanges, this must be rebound.',
            special84_85='Modes84/85 alone cannot bypassReload0 guard. Their A9C0 publisherleaf is unentered onthisbranch; the separately retained Carry proof doesnot widenNMI ownership.'),
        actual_AudioUpdate_Mode0_chain=dict(resident_front=audio,A96_entry=audio_head,A96_owner_dispatch=owner,fixed_mapper=fixed_foreign,
            A63_Rogue_gate=rogue_gate,Mode0_CLC_refusal=rogue_mode,foreign_Mode0_route=vanilla,raw16_filter=filter,fixed_vanilla_tail=native,
            simple_chain_predicate='CurrentSelected16 andoldRgAudioCharacter727D !=25 takes96:BEF2→127:FE34→63:B448. Mode0 makes63:B433 returnCLC androutesB531foreigncleanup→B552Mode0→B565→F0D8 nativeA5:AA23.',
            old_owner25_branch='96:BEF7→FE3B→96:BCBC is actualdistinct manualtransport/cold gate. This audit doesnot close all oldowner25 continuations or assert they writeSMC/CHR; do not substitute standaloneS2v9source.',
            source_proposal_counterexample='Standalone src/smb2_roster_common_audio_v9.s beginsa differentB600gate; actualF05D mapsE0andJMPBCB9, andactual63:B600 is anotherheaderhook. ItsoldownerretireSMCsourcewastherefore discarded asunbound, not counted ascurrentwriter.',
            source_only_vanilla_hud_restore='RemainingAudioBegin HUD5130/5128 restoration isbypassed bynormalMode0vanillaroute; it also hasDisableScreenFlag guard. No broadallold-owner/audioleaf no-write proof claimed.'),
        foreground_SMC33=dict(ROM_load_half_open=[8208,8241],run_half_open=[0x15a,0x17b],initial_SHA256=H(smc),
            manual_C_path_uses_SMC=False,all_current_audio_branches_SMC_closed=False,
            scope='Do not confuse a manualstack/80C5 mapperwithforeground015A. Full currentold-owner andnativeA5 audioCFG/inputdomains remain separate; observedfunctionalSMCpreservation iscadenceevidence.'),
        all_requested_live_inputs_immutable_proved=False,all_upper_latch_writes_closed=False,
        conclusion='Supplied admittedtuple isinsufficientfor no mutation ofANYlivepublisherinput: currentpendingHUDcancel writes73ED. Keep exactobservedpublisherinput predicates. No generic5130/512x/SMC writer orcounterexample is inferredfromunboundsource; remainingaudio/leafclosure isexplicitlyopen.',
        no_state_repair_or_fabricated_testcase=True)
    with patch.object(Store,'KEY',KEY):Store.save(path,q)
    after=json.loads(path.read_bytes());assert {k:H(compact(v))for k,v in after.items()if k!=KEY}==frozen
    print('NORMAL_NMI_CONDITIONAL_OWNERSHIP',H(compact(q)),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
