"""Exact current carry producers and foreground first-use contracts.

Read/disassemble only. Existing natural-route receipts stay frozen; no CPU
schedule or altered gameplay-field fixture executes.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
from py65.disassembler import Disassembler
from verify_native_relocation import NesMPU
import study_card_music_bpl_1225 as Plan

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_carry_contract_1225'
H=lambda b:sha256(b).hexdigest()
CREAD={'ADC','SBC','ROL','ROR','BCC','BCS'}
CWRITE={'CMP','CPX','CPY','ASL','LSR','CLC','SEC'}


def instruction(raw,bank,pc):
    at=16+bank*8192+(pc&8191);memory=[0]*65536
    memory[pc:pc+3]=raw[at:at+3]
    c=NesMPU(memory=memory);d=Disassembler(c);n,text=d.instruction_at(pc)
    mn,mode=c.disassemble[memory[pc]]
    return dict(physical_PRG=bank,PC=f'{pc:04X}',hex=raw[at:at+n].hex(),instruction=text,
        mnemonic=mn,mode=mode,C_semantic_read=mn in CREAD,C_overwrite=mn in CWRITE)


def firstkill(raw,points,expected):
    rows=[instruction(raw,b,p)for b,p in points]
    assert not any(r['C_semantic_read']for r in rows)
    writes=[r for r in rows if r['C_overwrite']]
    assert len(writes)==1 and(writes[0]['physical_PRG'],int(writes[0]['PC'],16))==expected
    assert rows[-1]==writes[0]
    return dict(passed=True,ordered_current_instructions=rows,first_C_overwrite=rows[-1],
        semantic_C_reads_before_overwrite=0)


def bindings(raw):
    specs=((8,0xbf6f,54,'Complete untouched area-music wrapper/core'),
        (126,0x8d8b,17,'Fixed GetAreaMusic thunk'),(126,0x9495,25,'Exact A/P capture and restoration'),
        (126,0x8a09,21,'JumpEngine establishes C0 for task0..14'),
        (126,0x82b2,39,'Both actual native Main caller continuations'),
        (126,0x82d9,8,'Native Main establishes AFF/Z0 before gate'),
        (126,0x8359,18,'Current Main gate transport'),(63,0xb400,27,'Current begin branch/opaquePHP-PLP pair'),
        (63,0xb5f3,8,'Actual tail wrapper removes its own return pair'),
        (26,0xb0f0,7,'Current native pause begins unconditional CMP2'),
        (127,0xe33c,63,'NMI register save and actual busy prefix'),
        (127,0xe37b,44,'Normal NMI first independent carry overwrite'),
        (126,0x85a5,13,'Current busy-CHR predicate has CMP2 or SEC'),
        (126,0x8000,68,'Complete native IRQ'),(127,0xe403,13,'Actual NMI restores registers and hardware status'),
        (3,0xb62c,34,'Original Task11/12/sharedTopScore tail'),(3,0xbf3f,24,'Title digit parser overwrites Y'))
    out=[]
    for b,p,n,role in specs:
        at=16+b*8192+(p&8191);data=raw[at:at+n]
        out.append(dict(physical_PRG=b,PC=f'{p:04X}',bytes=n,hex=data.hex(),SHA256=H(data),role=role))
    smc=raw[8208:8241]
    assert smc==bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    return dict(spans=out,SMC_33=dict(source_offset=8208,hex=smc.hex(),SHA256=H(smc)))


def prove(raw):
    nonzero=firstkill(raw,[(8,p)for p in(0xbf7b,0xbf7e,0xbf80,0xbf83)],(8,0xbf83))
    zero=[instruction(raw,8,p)for p in(0xbf7b,0xbf7e,0xbfa4)]
    assert all(not r['C_semantic_read']and not r['C_overwrite']for r in zero)
    normal=firstkill(raw,[(126,0x82be),(126,0x82bf)],(126,0x82bf))
    # Exact selected instruction heads up to the native pause CMP. Dynamic
    # JSR operands below are explicitly established by the current stores;
    # original source bytes/mapping and both SMC invocations are bound.
    catchup_points=[(126,p)for p in(0x82d0,0x82d1,0x82d3,0x82d6,0x82b2,0x82b5,
        0x82b7,0x82ba,0x82bb,0x82d9,0x82db,0x82de,0x8359,0x835c,0x835e,
        0x8361,0x8363,0x8366,0x8368)]
    catchup_rows=[instruction(raw,b,p)for b,p in catchup_points]
    gate=[instruction(raw,63,p)for p in(0xb400,0xb401,0xb402,0xb404,0xb407,0xb408,
        0xb409,0xb40c,0xb40e,0xb411,0xb413,0xb416,0xb418,0xb5f3,0xb5f6,0xb5f7,0xb5f8)]
    assert not any(r['C_semantic_read']or r['C_overwrite']for r in catchup_rows+gate)
    assert [(r['PC'],r['mnemonic'])for r in gate if r['mnemonic']in('PHP','PLP')]==[('B400','PHP'),('B408','PLP')]
    pause=firstkill(raw,[(26,0xb0f0),(26,0xb0f3)],(26,0xb0f3))
    # Every path from the saved NMI header to its first working-C overwrite.
    common=[0xe33c,0xe33d,0xe33e,0xe33f,0xe340,0xe341,0xe344,0xe345,0xe348]
    nnormal=firstkill(raw,[(127,p)for p in common+[0xe37b,0xe37e,0xe381,0xe383,0xe386,
        0xe389,0xe38b,0xe38e,0xe390,0xe393,0xe395,0xe398,0xe39a,0xe39d,0xe39f,0xe3a2,0xe3a5]],(127,0xe3a5))
    # E350 may skip the screen-on instructions. They do not read/write C,
    # so both legitimate DisableScreenFlag branches share the same result.
    bprefix=[instruction(raw,127,p)for p in common+[0xe34a,0xe34d,0xe350,0xe352,0xe354,
        0xe357,0xe359,0xe35c,0xe35f,0xe361,0xe364,0xe366,0xe369,0xe36c,0xe36d]]
    assert not any(r['C_semantic_read']or r['C_overwrite']for r in bprefix)
    busy0=firstkill(raw,[(126,p)for p in(0x85a5,0x85a8,0x85aa,0x85ad)],(126,0x85ad))
    busyguest=firstkill(raw,[(126,p)for p in(0x85a5,0x85a8,0x85b0)],(126,0x85b0))
    irq=[];pc=0x8000
    while True:
        r=instruction(raw,126,pc);irq.append((126,pc))
        if r['C_overwrite']:break
        assert not r['C_semantic_read'];pc+=len(bytes.fromhex(r['hex']))
    irqproof=firstkill(raw,irq,irq[-1])
    return dict(nonzero_Mode_leaf=nonzero,Mode0_leaf=dict(instructions=zero,
        preserved='A0/N0/Z1; incoming C, X and Y retained; no AreaMusicQueue store on this branch.'),
        leaf_output_C='For native entrance0..7 and nonzeroMode: C1 iff AltEntranceControl==2 or PlayerEntranceCtrl in{6,7}. OtherwiseC0. AreaType/cloud selectA/Y without changingC. Arbitrary entrance8..255 would retainCMP7 resultC1, but is not relabelled legitimate.',
        Task11_producers='Native JumpEngine ASL(task11=11) givesC0 before targetentry. OriginalCMP AreaStyle,#1 givesC1 iff AreaStyle>=1 (native headerdomain0..2); candidate LDX/DEX preserves dispatchC0 until GetAreaMusic. CandidateMode0 retainsC0; nonzeroMode uses the formula above. A publicC difference outside observedcold1-1 is possible and is not masked.',
        Task12_producers='OriginalnonzeroMode GetAreaMusic returns the header-derivedC; candidate nonzeroMode retains dispatchC0. Mode0 original and candidate bothretainC0, including candidate extra zeroModeGetAreaMusic call. No extraqueue write occurs inMode0.',
        shared_Task14='Bothimages execute the same UpdateNumber/AFA writer. OriginalMode0 GetAreaMusic preserves its C exactly; candidate JMP8794 preserves the same C directly. This holds independently of digit values; the actual naturalcoldtitle publicP match remains bound separately.',
        normal_Main_return=normal,
        catchup_Main_return=dict(passed=True,ordered_foreground_instructions=catchup_rows,
            current_gate_instructions=gate,first_C_overwrite=pause['first_C_overwrite'],
            semantic_C_reads_before_overwrite=0,opaque_flag_transport='B400PHP then PHA; B407PLA restoresAFF; B408PLP restores that same status. No status-byte extraction or retained flag copy in this foreground prefix.',
            exact_dynamic_SMC_chain=['8359 savesAFF in016A and targetB400; tagBF maps physical63',
                'Native33B015A..017A SFC executes B400 withAFF/N1/Z0, so B402BEQ is nottaken',
                'B409 savesAFF; B40C..B416 settargetB0F0/tag9A',
                'B5F3 writes0162/tag9A and removes the current targetJSR returnpair; JMP0161 reuses existing SFC bank frame',
                'SFC0161..016B entersphysical26:B0F0; unconditionalCMP2 atB0F3 kills oldC'],
            branch_contract='82B5 may loop while native0139=0. Once nativeNMI publishes nonzero, control uses the existing82BB normalMain caller; no C condition occurs in the wait loop. All Mode0..3/raw roster values reachB0F3 before any body-specific branch.'),
        interrupt_prefixes=dict(normal=nnormal,busy_common=bprefix,busy_Selected0=busy0,busy_SelectedNonzero=busyguest,IRQ=irqproof,
            contract='These prove that interrupted workingC cannot control an ISR predicate before its own overwrite. Hardware-saved P is interrupt transport restored byRTI; existing exact native-frame/stack contracts and retained normal/busy IRQ observations are referenced, not expanded into arbitrary pending-edge or foreign-stack-reader qualification.'),
        narrow_contract='At these authored nativeMain returns only, changedC is dead to the foreground: normal82BFCMP013A or catchup nextnativePause26:B0F3CMP2 overwrites it before a C consumer. GetAreaMusic nonzeroMode never consumes incomingC; Mode0 preserves it. No globalP mask, no claim of exact publicP on unexecuted area/header combinations, and no direct/corrupted rendercaller grant.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Plan.PIN
    old=json.loads((a.output/'receipt.json').read_bytes())
    required=('AEC2_card_music_BPL_plan_1225','AEC2_card_music_title_route_1225','AEC2_card_music_busy_catchup_transport_1225',
        'AEC2_card_music_dispatch_transport_1225','AEC2_card_music_5FFF_ownership_1225')
    proof_bindings={k:dict(SHA256=H(json.dumps(old[k],separators=(',',':')).encode()),passed=old[k].get('passed'))for k in required}
    assert all(proof_bindings[k]['passed']is True for k in required if k!='AEC2_card_music_BPL_plan_1225')
    q=dict(passed=True,input_SHA256=Plan.PIN,candidate_SHA256='451bc7a99942bae11edcb903d0cf7406025c7ede8665f0dee861efbafdcf7705',
        source_SHA256=H(Path(__file__).read_bytes()),static_only=True,CPU_schedules_executed=0,
        gameplay_fields_written=0,ROM_files=0,Mesen=False,new_allocation=False,proof_bindings=proof_bindings,
        compiled_bindings=bindings(raw),proof=prove(raw),
        retained_scope='Coldtitle/fullMain publicP exact remains its ownobservedcontract. Busy/catchup realcallerY/09 proofs retain their own16cases and interrupt timing limits. Existing7FF4/5/6 rarecall return-transport deltas remain raw; this receipt does not grant a broader memory equality mask or new indirectreader closure.')
    with patch.object(Plan,'KEY',KEY):Plan.save(a.output/'receipt.json',q)
    assert H(rom.read_bytes())==Plan.PIN
    print('CARRY_STATIC_CONTRACT',q['passed'],q['proof']['catchup_Main_return']['first_C_overwrite']['PC'],flush=True)


if __name__=='__main__':main()
