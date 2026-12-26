"""Static original-publisher specialleaf flags and conditional producers.

No CPU execution, state fixture, composer, ROM/native output or inferred space.
The universal menu tuple is explicitly left open; leaf Carry is closed.
"""
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
import argparse,json
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Path(__file__).resolve().parents[2];H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_publisher_producer_invariants_1225'
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
CHILD='6aa38b43e3d6f4b0ab0a14ee8f5a3636d306a1ed37664dda0ddd5f0907514a67'
READER='50db21a4d07e88bd41ab4a167c3b9e2ebc5c24b3a32df36ab473e1baa0227e80'


def blob(raw,bank,pc,n):
    a=16+bank*8192+(pc&8191);return raw[a:a+n]


def span(raw,bank,pc,hex):
    expected=bytes.fromhex(hex);actual=blob(raw,bank,pc,len(expected));assert actual==expected,(bank,pc,actual.hex())
    return dict(physical_PRG=bank,PC=pc,bytes=len(actual),hex=actual.hex(),SHA256=H(actual))


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    path=output/'receipt.json';d=json.loads(path.read_bytes());frozen={k:H(json.dumps(v,separators=(',',':')).encode())for k,v in d.items()if k!=KEY}
    reader=d['Music_C108_prepub_wait_reader_exclusion_1225']
    assert H(json.dumps(reader,separators=(',',':')).encode())==READER and reader['layout_candidate_SHA256']==CHILD
    leaf=span(raw,62,0xa9c0,'08c984f010c985f01a29038d3051ad470128090060a9028d3051ad47011869a84cefa9a9008d3051ad47010a1869c028090060')
    entry=span(raw,62,0xa0d8,'ade0731022c984f048c985f044d00d')
    call=span(raw,62,0xa129,'20c0a9b0dd')
    cases=[]
    for mode,leaf_path,addition in((0x84,[0xa9c0,0xa9c1,0xa9c3,0xa9d5,0xa9d7,0xa9da,0xa9dd,0xa9de,0xa9e0,0xa9ef,0xa9f0,0xa9f2],0xa8),
                             (0x85,[0xa9c0,0xa9c1,0xa9c3,0xa9c5,0xa9c7,0xa9e3,0xa9e5,0xa9e8,0xa9eb,0xa9ec,0xa9ed,0xa9ef,0xa9f0,0xa9f2],0xc0)):
        cases.append(dict(mode=mode,publisher_entry_condition=f'Latest CMP#{mode:02X} equality branch toA129',
            defined_incoming_C=1,leaf_instruction_PC_path=leaf_path,internal_ADC_has_explicit_CLC=True,internal_ADC_immediate=addition,
            PHP_at=0xa9c0,matching_PLP_at=0xa9ef,return_tail='PLP;ORA#00;RTS',defined_outgoing_C=1,
            caller_A12C_BCS_always_taken=True,incoming_publisher_C_irrelevant_to_leaf_C=True))
    # Current initialized producer building blocks. These are local contracts,
    # not a fabricated global dominator proof across all menu histories.
    setter=span(raw,62,0xa275,'9947018a2903098099e073a9018dee738d460160')
    clear=span(raw,62,0xa29e,'a900a20b9de073ca10fa8dec738ded738dee73a9018d460160')
    menu=span(raw,66,0xa056,'ad0260c901d005addd73d017adee73f0128d6a01a99e8d6c01a9a28d6d01a9be205a0160')
    z2=span(raw,69,0xbf23,'8d6a01a9568d6c01a9a08d6d01a9c2205a01a9008d057e8df9738d845d8d955d8d965d60')
    body=span(raw,97,0xc38c,'ad0b732960f01dc960f019e0039006a61ef002a2044a4a4a69d4ac7107f009a0004c40c0a9c4a00260')
    pose=span(raw,96,0xa276,'a9e120c2808e0b5c208cc38d086b8d470148ad3e05c902d0058a6906aa38bd32c08d066ba9c1ea8d076ba9e98de10698aa68a0008d6a01a9758d6c01a9a28d6d01a9be4c5a01')
    source_paths=['tools/reference/sonic_sms_native_skin_1110.s','tools/reference/mike_alternate_native_1110.s',
        'tools/reference/jay_silius_mike_resident_1110.s','src/mmc5_expanded.s','src/protoman_cold.s','src/zelda2_link_menu.s',
        'src/character_select.s','src/new_roster_dispatch.s','src/cheats.s','src/cheats_four.s','src/player_outlines.s','src/inventory.s',
        'src/kamikaze_mario.s','tools/reference/sonic_static_portrait_1110.s']
    sources={n:H((ROOT/n).read_bytes())for n in source_paths}
    text={n:(ROOT/n).read_text()for n in source_paths}
    assert 'SonicNmiSlot0:\n    php\n    cmp #$84'in text[source_paths[0]]
    assert 'Return:\n    plp\n    ora #0\n    rts'in text[source_paths[0]]
    cheats=text['src/cheats_four.s'];active=cheats.split('.proc CheatsActive\n')[1].split('.endproc')[0]
    assert ' lda OperMode\n cmp #MODE_GAMEPLAY\n bne No'in active
    assert ' lda OperMode_Task\n cmp #3\n bne No'in active
    assert ' lda GameEngineSubroutine\n cmp #8\n bne No'in active
    fullpower=cheats.split('Mike:cpx #CHARACTER_MIKE\n')[1].split('M3:cpx #17')[0]
    assert not any(n in fullpower for n in('X5ChrMode','X5WideChrActive','SsChrActive','InvHudActive'))
    source_order=text['src/character_select.s'].split('CheckConfirm:\n')[1].split('CheckDirection:\n')[0]
    assert source_order.index('farcall CheatsApplyStartingLevel')<source_order.index('farcall NrFreshGameInit')
    outline=text['src/player_outlines.s']
    assert not any(n in outline for n in('X5ChrMode','X5WideChrActive','SsChrActive','InvHudActive'))
    fields=dict(X5ChrMode=[0x73e0,0x73ec],X5SpecialChrUpper=0x73ec,X5HudChrUpper=0x73ed,
        X5WideChrActive=0x73ee,SsChrActive=0x7e05,InvHudActive=0x7d9e,SelectedCharacter=0x6002,variant=0x730b)
    q=dict(schema='music-c108-publisher-producer-invariants-1225/v1',passed=True,static_only=True,CPU_executions=0,
        Mesen=False,ROM_files=0,installed=False,current_ROM_SHA256=H(raw),candidate_SHA256=CHILD,source_SHA256=H(Path(__file__).read_bytes()),
        candidate_reader_key='Music_C108_prepub_wait_reader_exclusion_1225',candidate_reader_SHA256=READER,bound_sources=sources,fields=fields,
        closed_specialleaf_Carry=dict(passed=True,current_publisher_dispatch=entry,current_call_and_BCS=call,current_leaf=leaf,cases=cases,
            result='Both actual publisher84/85 paths defineC1 at equalityCMP beforeJSR. LeafPHP savesC1; all reachable special pathsPLP that savedvalue beforeORA#0/RTS. BCS is defined taken, not incoming-publisher-C taint or unknownleafoutput.',
            other_flags='Leaf restores savedV/D/I/C, andORA#0 definesN/Z from returnA. Internal ADC V/C do not escape PLP. This does not prove arithmetic returnA under a decimal-enabled software model; actual2A03 decimal semantics and real admittedD0 remain separate bindings.',
            leaf_data='Only absolute0147 source read,5130 write and one genuinePHP stack byte. No00..07 addressing. No claim that NMI preserves live5130/stack/partialCHR at these newly included heads.',
            exact_registered_call_domain='Only current publisherA129 JSR reached by its preceding84/85 equalitybranches; no arbitrary standalone/private leaf entry closure.'),
        checked_current_producer_building_blocks=dict(set_physical=setter,clear_modes=clear,ProtoMenuPrepare=menu,Z2MenuPrepare=z2,
            shared_body_selector=body,shared_pose=pose),
        conditional_Jay_Steve_body_mode=dict(predicate='Raw16,730B&60 equal20/40, ordinary CompactMikePose ->C97:C38C with OperMode0.',
            result='C38C returnsY0 from LDY0771/BEQRTS. PoseTYA/TAX passes upper0, thenLDY0. X5SetPhysicalChr writes onlymode[0]=80 andWideActive1, Reload1. The body low is D8/DC respectively; other11mode bytes are not written by this setter.',
            universal_dominator_proved=False),
        conditional_mode_clear=dict(predicate='ProtoMenuPrepare on raw16 andWideActive nonzero executes exactX5ClearChrModes.',
            result='All12modes and both upper bytes andWideActive become0; it does not clearHUD/Ss active. Z2MenuPrepare unconditionally clearsSs after itsProtoMenuPrepare call.',
            universal_latest_QueueSelection_route_proved=False),
        normal_alts=dict(shared_mask=[0x20,0x40],mode84_owner='Kamikaze/raw0+MarioVariant3 authored skin or matching SonicSkinSelect path',
            mode85_owner='Sonic raw43 staticportrait, or raw0+MarioVariant10 authored skin. Neither is raw16 body setter.',
            stale_owner_retirement_needs_dominator_proof=True),
        outlines=dict(source_has_no_CHR_mode_or_active_field_writes=True,source_scope='PlayerRemoveOutlines transforms pose records/cache only; sharedCompactMikePose mode publication is outside that source. This does not newly close every linked outline/palette callback.'),
        powercheat_order=dict(CheatsActive_source_predicate='OperMode1/task3/GameEngineSubroutine8/unpaused; Mode0 fails.',
            Mike_fullpower_source_writes='Health/maxhearts/tier/ammo/dirty only, no four inspected CHR mode/active fields.',
            Start_order='Current A14 Game wraps the selected-menu original fresh-init call: musicLoad/publisher finishes BEFORE Confirm tail94:BE58. SourceCheckConfirm applies starting-level first; fresh-game init and later gameplay full-power initialization cannot be assumed to clear pre-publisher fields.',
            source_starting_level_has_no_CHR_clear=True,compiled_all_cheat_ingress_order_closed=False),
        all_legitimate_Start_mode_tuple_closed=False,
        observed_tuple_is_not_promoted='Cadence observedJay modes80,00x11/Wide1/HUD0/SS0. This audit proves the ordinary body writer can produce it, not that every legitimate prior menu/gameplay/cheat/outline history must produce it.',
        observer_history='Initial static check reached saving but a loop variable shadowed the receiptPath; no receipt or target state was written. Renamed in this observer before first successful receipt; candidate/source parents unchanged.',
        remaining_open=['Current QueueSelection is patched at66:AA51 and uses later readiness/name/palette/preview bridges. The complete latest linked producer CFG and all returning-title histories were not reconstructed here; sourceZ2/Proto helpers alone are not a dominance proof.',
            'HUDactive may retain earlier inventory publication until an actual hide/cleanup writer runs. No universalHUD0 claim is made from source reset order or one observation.',
            'Even if the ordinary clear+body sequence dominates, all further callbacks beforeStart/publisher and nativeNMI flag/mode writes must retain that tuple. Keep runtime input predicates on every forced-head test.',
            'Broader84/85 leaf NMI/5130/stack/address/data testing remains separate even though the Carry relation is closed. No widened interrupt scope is implied.'])
    with patch.object(Store,'KEY',KEY):Store.save(path,q)
    after=json.loads(path.read_bytes());assert {k:H(json.dumps(v,separators=(',',':')).encode())for k,v in after.items()if k!=KEY}==frozen
    print('PUBLISHER_STATIC_INVARIANTS',H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
