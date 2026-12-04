"""Foreground boundary catalog for a proposed INTERNAL FF header lease.

No runtime lease, hook, RAM allocation or cartridge edit is made. The native
boundary and typed-selector facts are checked here; arbitrary public/raw-core
entry closure is deliberately not inferred from one idle trace or owner22.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

import check_shared_ff_auth_lifetime_1203 as Lifetime

ROOT=Path(__file__).resolve().parents[2]
ROM=Lifetime.ROM
PARENT=Lifetime.CURRENT
H=lambda q:sha256(q).hexdigest()
off=Lifetime.off
get=Lifetime.get


def guard(raw,bank,pc,value):
    expected=bytes.fromhex(value)
    assert get(raw,bank,pc,len(expected))==expected,('current boundary bytes',bank,hex(pc))
    return dict(bank=bank,PC=pc,bytes=expected.hex(),SHA256=H(expected))


def nd_boundaries(raw):
    writers=[]
    for bank in range(128):
        code=get(raw,bank,0xA000,8192)
        for i in range(8190):
            if code[i]in(0x8D,0x8E,0x8C,0xEE,0xCE,0x0E,0x4E,0x2E,0x6E)and code[i+1:i+3]==b'\x39\x01':
                writers.append((bank,i,code[i]))
    expected=[(63,0x142D,0x8D),(119,0x37B,0xCE),(120,0x37B,0xCE),
              (125,0x37B,0xCE),(126,0x2DB,0x8D),(127,0x37B,0xCE)]
    assert writers==expected
    begin=guard(raw,126,0x82D9,'a9ff8d3901205983')
    end=guard(raw,63,0xB41B,'2031b49006eeff5f4c2bb4a9008dff5f68288d390160')
    bridge=guard(raw,126,0x839A,'ae5807b5dc85dc202be0208f858dde06ad7307c903b00160')
    for b in(119,120,125,127):guard(raw,b,0xE37B,'ce3901')
    game=(ROOT/'src/game.s').read_text()
    start=game.index('.proc GameLoop');stop=game.index('.endproc',start)
    loop=game[start:stop]
    assert loop.index('sta NmiDisable')<loop.index('farcall X5BounceUiDispatch')<loop.index('jsr OperModeExecutionTree')<loop.index('PauseSkip:')
    assert loop.count('sta NmiDisable')==2
    assert 'PauseSkip:\n  lda #0\n  sta NmiDisable\n  rts'in loop
    core=game.split('clabel GameCoreRoutine',1)[1]
    assert core.index('jsr GuestGameRoutinesBridge')<core.index('jsr PlayerOAMReservation')
    assert 'CatchUpOnce:'in game and game.count('jsr GameLoop')==2
    reset=(ROOT/'src/reset.s').read_text()
    assert reset.count('dec NmiDisable')==1
    # Reset's indirect zeroer explicitly excludes the resident stack/mapper
    # area. It cannot be treated as a normal post-Bridge arbitrary RAM clear.
    assert 'cpx #$01'in reset and 'cpy #<StackClear'in reset and 'bcs SkipByte'in reset
    assert Lifetime.Readers.C.Study.T.W.address(Lifetime.Readers.C.Study.T.W.Symbols.bundle(),'StackClear')==0x137
    return dict(passed=True,direct_native_publisher_census=writers,
        busy_begin=begin,only_foreground_ready_publication=end,post_bridge_return=bridge,
        suggested_arm_boundary=dict(bank=126,PC=0x83A4,meaning='Return from genuine GuestGameRoutinesBridge, before PlayerOAMReservation; Selected22 and previous-owner!=25 are separate admission checks.'),
        required_clear_hooks=[dict(bank=126,PC=0x82D9,reason='Every normal and catch-up GameLoop begins off, before pause/UI.'),
            dict(bank=63,PC=0xB42D,reason='Clear before the only foreground ready STA139; preserve incoming A/P. This is inside the retained Main-end tail, not merely a later observer.')],
        normal_NMI_DEC='Four byte-identical E aliases only; these are interrupt publication, not extra foreground STA0. A lease must already be off before Main publishes ready.',
        reset_clear='InitializeMemory page1 stops below0137; reset/newgame and every UI scope begin must explicitly leave the new lease off.',
        boot_UI_and_cold_not_covered_by_postBridge_scope=True)


def own_boundaries(raw):
    own=Lifetime.own_writers(raw)
    scene=guard(raw,62,0xAA00,'8d6a01a9258d6c01a9a38d6d01a984205a0108488a48984820ecae207eaa9006205eac2075ac')
    mux=guard(raw,62,0xAEEC,'adfa7f300aad0260c916f0034ca8ab8d6a01a9508d6c01a9be8d6d01a9dd4c5a01')
    menu=guard(raw,62,0xAEDA,'8d6a01a92f8d6c01a9be8d6d01a9dd4c5a01')
    cold=Lifetime.Four.program()['new_load']
    assert cold['symbols']['FwLoad']==0xAA7E
    # Explicitly distinguish real native code from stale DBG/source labels.
    assert get(raw,62,0xAA18,3)==bytes.fromhex('20ecae')
    calls=[]
    q=get(raw,62,0xA000,8192)
    for i in range(8190):
        if q[i]in(0x20,0x4C)and int.from_bytes(q[i+1:i+3],'little')in(0xAA7E,0xABB7,0xABA8,0xAEEC):
            calls.append((0xA000+i,q[i],int.from_bytes(q[i+1:i+3],'little')))
    return dict(passed=True,writers=own,scene=scene,actual_mux=mux,menu=menu,
        actual_own_bank_near_entry_candidates=calls,
        required_clear_hooks=[dict(bank=0xBE,PC=pc,reason=reason)for pc,reason in(
            (0xAA00,'Scene entry can retire foreign owners, load/replace RAM3 and then publish FF state.'),
            (0xAA7E,'Direct loader API; clear before AACD invalid-first or AAEA full copy, including warm/fault/reject entry.'),
            (0xABB7,'Direct invalidation API can clear a valid FF cookie without changing Selected22.'),
            (0xABA8,'Retirement/public boundary; Selected22 normally returns, but scope should not survive an external lifecycle operation.'),
            (0xAEDA,'Menu-resolution lifecycle entry can reach foreign retirement before a new Selected publication.'),
            (0xAEEC,'Actual current scene mux, not the old direct ABA8 source call. It can forward DD:BE50.') )],
        source_only_FwSceneInit_call_is_stale='Original source says JSR FwRetire; current AA18 is JSR AEEC and the exact overlay is bound here.',
        public_query_contract=dict(entry=0xAA2D,stays_full_cookie=True,
            failure_revoke_before_return=Lifetime.Four.program()['new_check']['symbols']['Reject'],
            success_is_not_a_header_writer=True,
            rule='A public full-query failure must disable the current lease. A successful pure query need not revoke merely because it is public; never turn the public checker itself into a cached guard.'),
        private_FF_writer_domain=Lifetime.private_packet(raw),
        private_packet_entry_scope='Only the loaded FF packet with intact source-valid pointers; arbitrary other-owner private packets/raw entries are not the FF domain.')


def foreign_admissions(raw):
    # These are exact current guards at genuine typed outer/helper entries,
    # not a claim that the low-level copy cores themselves check Selected.
    rows=[]
    entries=(
      ('Karnov selector',29,0xB630,'ad0260c922f00bc907d009ade55f2901f00238601860','raw34 or raw7/alt1; raw22 rejects'),
      ('Thomas selector',85,0xB33A,'ad0260c90ad00bade55f2944c940d00238601860','raw10 and alt44==40; raw22 rejects'),
      ('Battletoads load',93,0xAE15,'ad0260c921f0034cffae','raw33; raw22 jumps rejection AEFF'),
      ('WWF Identity',96,0xA936,'ad0260c91dd019ade85f2907c906b010ad7107c901d009adff5f2901f00238601860','raw29; raw22 rejects before header/code copy'),
      ('ContraForce load',115,0xBF3E,'ad0260c91ff0034cb6bf','raw31; raw22 jumps rejection BFB6'),
      ('Shinobi load',65,0xA8A5,'ad0260c924f0034cc5a9','raw36; raw22 jumps rejection A9C5'),
      ('MetalStorm check',21,0xBF8A,'ad0260c923d039ad7107','raw35; raw22 rejects before its typed Work/Finish chain'),
      ('Bowser check',84,0xB568,'ad0260c91bd025ad7107','raw27; raw22 rejects before the C4:BF20 loader can proceed'),
      ('Arthur load',70,0xD9B8,'ad0260c920f0034c47dc','raw32; raw22 rejects; this particular loader writes RAM2 rather than FF RAM3'),
    )
    for name,b,pc,value,domain in entries:rows.append(dict(name=name,**guard(raw,b,pc,value),admission=domain))
    # Current common cold selector has an added Chip special-case. For22 it
    # takes the original range-reject path, not an arbitrary descriptor.
    common=[guard(raw,65,0xAF00,'4ce0a6'),
      guard(raw,65,0xA6E0,'2010a79025'),
      guard(raw,65,0xA710,'ad0260c910d008ad0b73691f0a0a601860'),
      guard(raw,65,0xA70A,'ad02604c03af'),
      guard(raw,65,0xAF03,'38e925c907b017aabd91ab8506bd98ab8507bdafab8508bdb7ab850938601860'),
      guard(raw,65,0xAE40,'2000af90f8')]
    # Actual C3 data/cold cores have no per-entry owner validation. Hooking
    # their entry is a conservative alternative to a complete caller theorem.
    cores=[dict(name=name,**guard(raw,b,pc,value),required_action='End/revoke an active lease before any direct/raw invocation; normal typed wrappers reject22. Do not infer that a raw core is public-owner-safe.')for name,b,pc,value in(
      ('Common CHR scatter worker',123,0xAF40,'a9028da17d8d1651a9c08504a002b106aa'),
      ('Common unconditional invalidator',65,0xAF84,'a2038ea17d8e1651a9008de0dfcae001d0f060'),
      ('ContraForce C copier',78,0xCE68,'ad450148a9be8d45018d1551203da0'),
      ('WWF C copier',96,0xDD00,'ad450148a9be8d45018d1551203da0'),
    )]
    return dict(passed=True,typed_selected_guard_rows=rows,
        common_selector=dict(bytes=common,Selected22_path='A710 CLC -> A70A loads22 -> AF03 SEC/SBC37 givesF1 -> CMP7/BCS AF22 CLC/RTS -> AE43 BCC reject. No descriptor/ROM header write is admitted.',
            selected_domain='Current special raw10/alt plus raw37..43; valid descriptor/normalized public entry required.'),
        deliberately_unguarded_copy_cores=cores,
        postBridge_reachability='These exact source-valid outer guards exclude22. This catalog does not by itself prove every possible foreground call reaches a listed outer first.',
        unresolved_foreground_entry_contract='Integration must bind the actual internal GameCore callback routing whitelist and revoke before every cold/scene/public/foreign route outside it; direct raw/interior/forged descriptor calls are not admitted.')


def selected_publications(raw):
    """Do not confuse the old source census with delivered overlay stores."""
    rows=[]
    for bank in range(128):
        q=get(raw,bank,0xA000,8192)
        for i in range(8190):
            if q[i]in(0x8D,0x8E,0x8C,0xEE,0xCE)and q[i+1:i+3]==b'\x02\x60':
                rows.append((bank,0xA000+i,q[i]))
    assert rows==[(5,0xB7F8,0x8D),(5,0xB886,0x8D),(10,0xA1BA,0x8D),
      (29,0xB3D4,0x8D),(29,0xB974,0x8D),(29,0xB98B,0x8D),
      (65,0xADAE,0x8D),(65,0xB087,0x8D),(66,0xAD4C,0x8D),(66,0xB046,0x8D),
      (66,0xB092,0x8D),(76,0xBA71,0x8D),(76,0xBF1A,0x8D),(81,0xBE9B,0x8D),
      (99,0xA243,0x8D),(99,0xA259,0x8D)]
    contexts=[dict(bank=b,PC=pc,op=op,prior12_and_store_plus6=get(raw,b,pc-12,21).hex())for b,pc,op in rows]
    return dict(passed=True,actual_direct_native_publications=contexts,
        census_is_not_reachability_proof=True,
        interrupt_temporary_owner='SoundTest source push/temporary owner/restore remains separately covered by7132; it is not a foreground owner replacement.',
        foreground_rule='Every actual selector/menu/newgame/owner-materialization transition must occur with lease off or explicitly revoke it before changing ownership. In particular an unclassified22->foreign->22 history cannot inherit positive eligibility solely from the per-call Selected22 test.',
        source_snapshot_warning='Several current publishers are native overlay recipes absent from src-only STASelected lists; all16 actual byte contexts are retained, not silently classified as impossible.',
        whitelist_obligation='Actual post-Bridge native call routing must exclude these publisher contexts or identify a prior scope-ending boundary. This function does not claim all16 are reachable in an FF gameplay Main.')


def rda_and_E(raw):
    # Delivered RDA table compaction stores some low physical IDs. The actual
    # BPL veneer OR80 is essential: do not interpret the low IDs as RAM maps.
    reader=guard(raw,97,0xC410,'a5e9c9a0b02ea5230a0a0a0a0a1865e938e980aabd67bc85e9bda7bb103b8d45018d1551a000b1e88d5170a9be8d45018d155160e9a0aabd5fbe85e9bd3fbeb0db')
    veneer=guard(raw,97,0xC469,'09808d45018d1551a00049dad0062005b74c38c44c00bf')
    from check_shared_wwf_proxy_stack_1203 import pointer_complement
    # Reuse exact current thunk hashes, not the old source's direct-read
    # spelling: tags33/84/90 contain retained BF00/B705 read-only veneers.
    pointers=pointer_complement(raw)
    from check_shared_tail_residency_1130 import RDA_TABLES,E_STORES
    descriptors=[]
    for kind,count,bo,ho in RDA_TABLES:
        for i in range(count):
            tag,high=raw[bo+i],raw[ho+i]
            assert 0xA0<=high<=0xBF
            descriptors.append((kind,i,tag,high))
    writers=[]
    for bank in range(128):
        q=get(raw,bank,0xA000,8192)
        for i in range(8190):
            if q[i]in(0x8D,0x8E,0x8C)and q[i+1:i+3]==b'\x17\x51':writers.append((bank,i))
    assert writers==E_STORES
    return dict(passed=True,RDA_reader=reader,delivered_low_tag_ROM_veneer=veneer,
        descriptors=descriptors,descriptor_count=len(descriptors),actual_thunk_contract=pointers,
        load_vs_read='RDA pages are immutable ROM views temporarily mapped into A; actual code reads(RdaPtr),Y and stores only its scalar return7051. Low table tags take OR80 before5115; no physicalRAM3 code/header copy.',
        C5116_or_E5117_writes_in_this_reader=0,
        actual_global_E_direct_writers=writers,
        FFE0_scope='Global initialized E lineage remains the fixed ROM aliases or typed SMB2/CV3 ROM sample maps. Numeric FFE0 stores in foreign data are not physicalRAM3 aliases. Arbitrary mapper/pointer corruption is excluded.')


def qualify(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    assert H(Path(Lifetime.__file__).read_bytes())=='9ff72ca019ae175f5a85fd160b36ea4ca3e6635f92e4e4ae29e5267c1b18f48c'
    nd=nd_boundaries(raw);own=own_boundaries(raw);foreign=foreign_admissions(raw);rda=rda_and_E(raw)
    selected=selected_publications(raw)
    paths=[Path(__file__),Path(Lifetime.__file__),Lifetime.Four.SOURCE,
      ROOT/'src/game.s',ROOT/'src/reset.s',ROOT/'src/guest_injury.s',ROOT/'src/screen_render.s',
      ROOT/'src/mmc5.s',ROOT/'src/character_select.s',ROOT/'src/celeste_mario_host.s',
      ROOT/'src/full_roster_menu.s',ROOT/'src/characters.s',ROOT/'src/sound_test.s',
      ROOT/'src/rogue_dawn_audio_reader_v6.s',ROOT/'tools/reference/bubble_bobble_common_cold_1102_v4.inc',
      ROOT/'tools/reference/bubble_bobble_common_owner_1102_v5.inc',
      ROOT/'tools/reference/karnov_cache_resident_1101_v1.inc',ROOT/'tools/reference/thomas_resident_1031_v3.s',
      ROOT/'tools/reference/shinobi_resident_loader_1101_v1.inc',ROOT/'tools/reference/metal_storm_resource_host_1101_v8.inc',
      ROOT/'tools/reference/contra_force_loader_checkpoint_v1.s',ROOT/'tools/reference/wwf_first_hogan_owner_v2.s',
      ROOT/'tools/audit/check_shared_tail_residency_1130.py',ROOT/'tools/audit/check_shared_wwf_proxy_stack_1203.py']
    return dict(passed=True,boundary_catalog_verified=True,source_CPU_only=True,CPU_matrix_cases=0,
      parent_SHA256=H(raw),ROM_edits=False,RAM_allocated=False,lease_implemented=False,
      ND_and_Main_boundaries=nd,FF_own_boundaries=own,foreign_typed_loader_inventory=foreign,RDA_E_mapping=rda,
      current_Selected_publication_inventory=selected,
      foreground_header_lifetime_qualified=False,
      limitation='The native hook/guard catalog is verified. A complete post-Bridge foreground lifetime theorem still requires the actual internal callback-routing whitelist and its public/cold/foreign exclusions. This receipt is NOT permission to reuse a positive lease across arbitrary native/private/direct copier entries.',
      required_integration_contract=['Lease off at every GameLoop82D9, reset/newgame and cold/UI or mutating public boundary.',
        'Arm only after genuine GuestGameRoutinesBridge returns83A4, selected22/previous25 exclusion and initialized FF state.',
        'Clear before BF:B42D publishes ready0 and before every listed own invalidator/load/scene/menu entry.',
        'Retarget only separately qualified internal callback rows; every unclassified foreign/mutating-public/cold call ends the lease. Pure successful full-header queries need not revoke, but public failures must.',
        'No raw copier/interior call may bypass its typed outer admission while retaining an armed lease.',
        'Remaining7132 supplies admitted IRQ/audio/video and FF-private writer domains; it is not a universal foreground CFG proof.'],
      source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths})


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    result=qualify(ROM.read_bytes());args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=result['passed'],foreground_header_lifetime_qualified=result['foreground_header_lifetime_qualified'],
      source_SHA256=H(Path(__file__).read_bytes()),receipt_SHA256=H(args.output.read_bytes()),output=args.output.as_posix()),separators=(',',':')),flush=True)
