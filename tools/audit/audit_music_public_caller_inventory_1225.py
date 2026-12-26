"""Current typed music caller inventory; static bytes/source only.

No CPU fixture, state synthesis, full composer, native emulator or ROM output.
The literal descriptor set and authored Main predicates are distinguished
from a whole-program proof of every computed RAM far-call operand.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,json,time
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
import observe_music_c108_pair_speed_periodic_1225 as Gate
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Gate.O.ROOT;H=Gate.H
KEY='Music_current_public_caller_inventory_1225'


def at(raw,bank,pc,n):
    p=16+bank*8192+(pc&8191);return raw[p:p+n]


def hits(raw,needle):
    prg=raw[16:1048592];positions=[];pos=0
    while True:
        pos=prg.find(needle,pos)
        if pos<0:break
        positions.append(dict(physical_PRG=pos//8192,physical_offset=pos%8192,
            A_alias=0xa000+pos%8192,file_offset=16+pos));pos+=1
    return positions


def span(raw,bank,pc,n):
    data=at(raw,bank,pc,n)
    return dict(physical_PRG=bank,PC=pc,bytes=n,hex=data.hex(),SHA256=H(data))


def instructions(raw,bank,pc,n,window=0xa000):
    m=[0]*65536;m[window:window+8192]=raw[16+bank*8192:16+(bank+1)*8192]
    d=Disassembler(MPU(memory=m));rows=[];end=pc+n
    while pc<end:
        count,text=d.instruction_at(pc)
        assert pc+count<=end and '???'not in text
        rows.append(dict(PC=pc,hex=bytes(m[pc:pc+count]).hex(),instruction=text));pc+=count
    return rows


def run(args):
    begun=time.monotonic();raw,child,p,facade,binding=Gate.reviewed(args)
    path=args.output/'receipt.json';outer=json.loads(path.read_bytes())
    frozen={k:H(Gate.O.COMPACT(v))for k,v in outer.items()if k!=KEY}
    bundle=Store.T.W.Symbols.bundle();syms=bundle['syms'];segments=bundle['segs']
    z=p['obj']['symbols'];old=p['parent']['before'];oz=old['symbols']
    assert at(raw,14,0xa2ec,660)==old['images']['HOOK']
    assert (z['Browser'],z['Game'],z['LoadIfNeeded'])==(0xa2ec,0xa34b,0xa3e5)
    assert all(oz[n]==z[n]for n in('Browser','Game','LoadIfNeeded'))
    assert at(child,66,0xa4a8,0xc8c)==at(raw,66,0xa4a8,0xc8c)
    assert at(child,9,0xbbef,0x59)==at(raw,9,0xbbef,0x59)
    assert at(child,126,0x8798,0x37)==at(raw,126,0x8798,0x37)
    # Current physical scan includes every PRG bank, including imported E
    # copies; it does not reinterpret an A alias as its current execution map.
    selectors=hits(raw,bytes.fromhex('a98e205a01'))
    assert [(r['physical_PRG'],r['A_alias'])for r in selectors]==[(66,0xa782),(66,0xa825)]
    assert not hits(raw,bytes.fromhex('a98e4c5a01'))
    descriptors=[]
    for pc,label,context in((0xa778,'Browser','Mode0, menu8 SoundInput'),(0xa81b,'Game','Mode0, menu2 CheckConfirm before mode increment')):
        target=z[label]
        code=bytes((0xa9,target&255,0x8d,0x6c,1,0xa9,target>>8,0x8d,0x6d,1,0xa9,0x8e,0x20,0x5a,1))
        assert at(raw,66,pc,15)==code and len(hits(raw,code))==1
        descriptors.append(dict(label=label,target=[0x8e,target],context=context,**span(raw,66,pc,15)))
    load_calls=hits(raw,b'\x20\xe5\xa3');assert [(r['physical_PRG'],r['A_alias'])for r in load_calls]==[(14,0xa335),(14,0xa3cd)]
    assert not hits(raw,b'\x4c\xe5\xa3')
    assert not hits(raw,b'\x20\x4b\xa3')and not hits(raw,b'\x4c\x4b\xa3')and not hits(raw,b'\x4b\xa3')
    for obj in(old,p['obj']):
        calls=[r for r in obj['instructions']if r['op']in('JSR','JMP')and r.get('operand')==0xa3e5]
        assert len(calls)==2 and all(r['op']=='JSR'for r in calls)
    # JumpEngine indexes the two inline authored four-entry tables.
    assert at(raw,126,0x8798,6)==bytes.fromhex('ad710720098a')
    mode_table=[int.from_bytes(at(raw,126,0x879e+2*i,2),'little')for i in range(4)]
    assert mode_table==[0x87a6,0x8738,0x88ea,0x887c]
    assert at(raw,126,0x87a6,6)==bytes.fromhex('ad730720098a')
    title_table=[int.from_bytes(at(raw,126,0x87ac+2*i,2),'little')for i in range(4)]
    assert title_table==[0x87b4,0x8746,0x8758,0x88c0]
    assert at(raw,126,0x8738,6)==bytes.fromhex('ad730720098a')
    game_table=[int.from_bytes(at(raw,126,0x873e+2*i,2),'little')for i in range(4)]
    assert game_table==[0x87d2,0x8746,0x8768,0x839a]and 0x88c0 not in game_table
    assert at(raw,126,0x88c0,18)==bytes.fromhex('8d6a01a9ef8d6c01a9bb8d6d01a9894caa94')
    assert len(hits(raw,at(raw,126,0x88c3,15)))==1
    assert at(raw,9,0xbbef,3)==bytes.fromhex('20fbbb')
    assert at(raw,9,0xbbfb,25)==bytes.fromhex('8d6a01a9a88d6c01a9a48d6d01a9c2205a01c900f0334c14bc')
    assert len(hits(raw,at(raw,9,0xbbfe,15)))==1
    assert at(raw,9,0xbc29,3)==bytes.fromhex('ee7107')
    assert at(raw,66,0xa4c9,59)==bytes.fromhex('ad0773c901d0034c67a5c902d0034cb1a7c903d0034cc1a5c904d0034ceaa6c905d0034cc1a5c906d0034c9ca7c907d0034cc1a5c908d0034c75a7')
    assert at(raw,66,0xa775,3)==bytes.fromhex('8d6a01')and at(raw,66,0xa787,3)==bytes.fromhex('4c5da7')
    assert at(raw,66,0xa7b1,7)==bytes.fromhex('ad08732940f02b')
    assert at(raw,66,0xa7e3,7)==bytes.fromhex('ad08732990f072')
    assert at(raw,66,0xa832,8)==bytes.fromhex('a9008d07738d4707')
    # The title's own Start/A confirmation opens a page and returns zero;
    # the selected-character wrapper runs later in menu2, before BC29.
    title_confirm=instructions(raw,66,0xa526,65)
    assert not any(r['instruction'].startswith(('JSR $015a','JMP $015a'))for r in title_confirm)
    # Current edge helper has no direct mode/menu writes. Its one outbound
    # CheckDirection call remains an existing menu-input contract, not a new
    # synthetic caller or an unrestricted transitive call-graph proof.
    edges=instructions(raw,66,0xb0c0,107)
    assert not any(r['instruction'].startswith(('STA $0771','STX $0771','STY $0771','INC $0771','DEC $0771','STA $7307','INC $7307','DEC $7307'))for r in edges)
    # Bind the real initialized 33-byte foreground SMC transport image.
    smc=raw[8208:8241]
    assert smc==bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    assert any(g.get('name')=='"SMCCODE"'and int(g['start'],0)==0x15a and int(g['size'],0)==33 and int(g['ooffs'],0)==8208 for g in segments.values())
    aliases=[]
    for label,needle,expected,owner in(('Browser_JSR',b'\x20\xec\xa2',(81,0xa23d),'CD_MOTION local X5ChipReleaseBridge'),
            ('Browser_JMP',b'\x4c\xec\xa2',(9,0xa6fb),'MM2_AUDIO local Mm2::_handle_played')):
        found=hits(raw,needle);assert [(r['physical_PRG'],r['A_alias'])for r in found]==[expected]
        aliases.append(dict(label=label,occurrence=found[0],current_owner=owner,
            local_target=span(raw,expected[0],0xa2ec,18),source_bank_context='Existing owner executes in its own A window; numeric A2EC is not physicalPRG14. Imported/untyped mappings are not inferred from byte aliases.'))
    source_paths=['src/game.s','src/character_select.s','src/bill_native_rare.s','src/mmc5.s','src/sound_test.s',
        'tools/reference/menu_input_1101_v3.inc','src/chip_dale_motion.s','src/megaman_audio.s','audio/megaman2/imported.s',
        'tools/audit/compose_music_switch_1214.py','tools/audit/select_music_cache_1214.py',
        'tools/audit/qualify_music_c108_pair_speed_foreign_1225.py','tools/audit/qualify_music_c108_pair_speed_continuation_1225.py']
    sources={n:H((ROOT/n).read_bytes())for n in source_paths}
    texts={n:(ROOT/n).read_text()for n in source_paths[:5]}
    assert '  .word TitleScreenMode\n  .word GameMode'in texts['src/game.s']
    assert '  .word GameMenuRoutine'in texts['src/game.s']
    assert '  farcall CrossoverMenuInput'in texts['src/bill_native_rare.s']
    assert '  inc OperMode'in texts['src/bill_native_rare.s']
    assert texts['src/character_select.s'].count('  farcall SoundTestInput')==1
    wrapper=p['source'][p['source'].index('Browser:'):p['source'].index('LoadIfNeeded:')]
    assert ' cmp #16\n bne Skip16\n lda $730b\n and #96\n cmp #32'in wrapper
    q=dict(schema='music-current-public-caller-inventory-1225/v1',passed=True,source_only=True,
        CPU_executions=0,state_or_cache_edits=0,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),current_ROM_SHA256=H(raw),candidate_SHA256=H(child),bindings=binding,
        bound_sources=sources,external_current_callers_literal_in_child=True,
        source_compiled_A14_current_HOOK660_SHA256=H(old['images']['HOOK']),wrapper_source=wrapper,
        public_entries={n:z[n]for n in('Browser','Game','LoadIfNeeded')},literal_A14_foreground_descriptors=descriptors,
        all128_physical_PRG_banks_scanned=True,including_imported_E_physical_copies=True,
        A14_literal_selector_JSR_sites=selectors,A14_literal_selector_tail_sites=[],
        direct_LoadIfNeeded_JSRs=load_calls,direct_LoadIfNeeded_JMPs=[],
        no_contiguous_Game_pointer_or_direct_JSR_JMP_literal=True,
        dispatcher=dict(OperMode_tree=span(raw,126,0x8798,14),mode_table=mode_table,
            Title_task_tree=span(raw,126,0x87a6,14),title_table=title_table,
            Mode1_task_tree=span(raw,126,0x8738,14),game_table=game_table,
            JumpEngine=span(raw,126,0x8a09,21),title_tail=span(raw,126,0x88c0,18),
            native_menu=span(raw,9,0xbbef,0x59),menu_state_dispatch=span(raw,66,0xa4c9,59),
            initial_title_Confirm_instructions=title_confirm,edge_helper=span(raw,66,0xb0c0,107),
            edge_helper_no_direct_mode_or_menu_write=True),
        normal_authored_Main_contexts=[dict(entry='Game',predicate='OperMode0, OperMode_Task3, CrossoverMenuState2; B priority already refused, Start/A edge nonzero, existing ready gates accepted.',
                order='title dispatcher ->9:BBEF ->9:BBFB ->66:A4A8/menu2 ->66:A81B ->14:Game ->14:GameLoad ->LoadIfNeeded ->Game Confirm tail94:BE58. Only after menu returns confirmed does9:BC29 INC0771.',
                scores10_11='SelectedCharacter6002=16;730B&60=20 selects10,40 selects11; other masked values refuse. Existing constructor/header admission remains separate.'),
            dict(entry='Browser',predicate='OperMode0, OperMode_Task3, CrossoverMenuState8 SoundInput; wrapper loads only when7308&90==80 and row supported.',
                scores10_11='Actual immutable row70 selects10 and row71 selects11; wrapper Prep JSRLoadIfNeeded, then original SoundTestInput tailE3:A13E.',
                order='same title dispatcher ->menu8 SoundInput66:A775 ->Browser14:A2EC ->Prep ->LoadIfNeeded ->original PRG99:A13E ->MenuIdle.')],
        foreground_RAM_transport=dict(run_half_open=[0x15a,0x17b],ROM_load_half_open=[8208,8241],initial_hex=smc.hex(),
            exact_33byte_SHA256=H(smc),NextBank_operand=0x162,SafecallA_operand=0x16a,target_operands=[0x16c,0x16d],
            sequence='Actual descriptors write target low/high and8E immediately before JSR015A; transport writesNextBank, pushesCurrentBank, maps8E, reloadsSafecallA, JSRtarget, savesreturnA, restoresCurrentBank/A map and returns.',
            lifetime='Existing public32, foreignBGM4, periodic37 and complete caller continuation receipts retain initialized native transport/state contracts; no transport patch or new execution here.'),
        numeric_Browser_aliases=aliases,
        prior_actual_observations={k:H(Gate.O.COMPACT(outer[k]))for k in('Music_C108_paired_speed_foreign_callers_1225',
            'Music_C108_paired_speed_caller_continuation_1225_start10','Music_C108_paired_speed_caller_continuation_1225_start11')},
        Mode1_gap_interpretation='Game is the new-game/title selection wrapper label. The current authored producer executes before OperMode changes to1; an extra synthetic Mode1 Game call is not an observed producer and is not required by this typed menu path.',
        whole_program_computed_transport_closure=False,
        explicit_open_scope=['RAM015A is a public variable-target transport. This static inventory does not prove every writer of computed016C/016D/0162, every foreign/corrupted descriptor, old savestate, or arbitrary imported mapping.',
            'No new genuine Mode1 Game caller was found or executed. The two earlier unavailable observations retain their original identities. A future supported computed/Mode1 ingress must be inventoried and qualified rather than relabelled or manufactured.',
            'The literal scan includes every physical PRG bank; compressed CHR bytecode, runtime-generated code and arbitrary data interpreted as instructions are not claimed closed by raw patterns.'],
        conclusion='The bound current authored normal Main producer chain is Mode0/menu2 selection Start/A or Mode0/menu8 browser. Direct literal descriptor/call coverage is complete for the scanned current PRG bytes. Broader computed-transport/Mode1 scope remains explicitly open.',
        seconds=round(time.monotonic()-begun,3))
    with patch.object(Store,'KEY',KEY):Store.save(path,q)
    after=json.loads(path.read_bytes());assert {k:H(Gate.O.COMPACT(v))for k,v in after.items()if k!=KEY}==frozen
    assert H((Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())==H(raw)
    print('MUSIC_PUBLIC_CALLER_INVENTORY',q['passed'],H(Gate.O.COMPACT(q)),q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path)
    a.add_argument('--root-reviewed-sha',required=True);run(a.parse_args())
