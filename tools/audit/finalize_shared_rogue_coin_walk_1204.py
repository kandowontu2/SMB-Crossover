"""Seal completed Rogue source stages and exact flat current dependencies.

Metadata/static completeness only: no CPU replay, image writer or emulator.
The one unfinished receipt is replaced in place after all gates verify.
"""
import json
from pathlib import Path
import re
import sys

import check_shared_rogue_coin_walk_1204 as Q
import check_shared_rogue_coin_walk_isr_1204 as ISR
import check_shared_rogue_coin_walk_isr_edges_1204 as Edges
import check_shared_rogue_coin_walk_readers_1204 as Readers
import check_shared_rogue_coin_walk_contracts_1204 as Contracts
import check_shared_rogue_coin_walk_stack_1204 as Stack

C,T,H,ROOT=Q.C,Q.T,Q.H,Q.ROOT
REQUIRED={'prepare','natural','finite','ISR_smoke','ISR_busy_and_normal','ISR_edge_heads','readers','scratch_contract','future_stack'}

def static_completeness(raw,image,data):
    rows=data['stages']['readers']['current_conservative_inventory']
    # Explicitly close every operand-class C lead, not merely one example
    # for each bank. These three byte patterns extend the older118B audit.
    patterns={
      (6,0xa448):'7db16c9dd47d',
      (25,0xbb4d):'bdcf6c9dd47d',
      (60,0xa294):'fed96cbdd47d',
      (60,0xa846):'bd896c9dd47d',
      (60,0xb2f3):'9ded6c9dd47d'}
    assert {(bank,pc)for bank,pc,op,target in rows['C_alias']if bank in(6,25,60)}==set(patterns)
    for(bank,pc),code in patterns.items():
        actual=Readers.get(raw,bank,pc-2,6);assert actual==bytes.fromhex(code)
        # The apparent6C/JMP byte is the high operand of this real abs,X
        # instruction. The following opcode begins at+1, after that operand.
        assert actual[2]==0x6c and actual[3]in(0x9d,0xbd)
    # The new native window performs only private geometry stores and the
    # existing JSRs. No source packet/header/cookie, mapper, or SMC byte moved.
    C.static_extents(raw,image)
    assert raw[:C.off(C.START)]==image[:C.off(C.START)]
    assert raw[C.off(C.END):]==image[C.off(C.END):]
    assert raw[C.off(0xaf3d):C.off(0xaf4f)]==image[C.off(0xaf3d):C.off(0xaf4f)]
    assert Readers.get(raw,95,0xaf3d,18)==bytes.fromhex('ad0260c902d009adee5fc901d00238601860')
    expected={r['pc']for r in C.Study.program()['instructions']if C.START<=r['pc']<C.END and r['pc']not in(0xb50d,0xb510)}
    assert expected==set(data['stages']['ISR_edge_heads']['expected_source_heads'])
    assert expected<=set(data['stages']['ISR_edge_heads']['full_changed_head_union'])
    return dict(passed=True,all_operand_C_aliases_exact=[dict(bank=b,apparent_PC=pc,actual_six_bytes=code)
       for(b,pc),code in sorted(patterns.items())],complete_changed_instruction_heads=len(expected),
       unchanged_exact_owner_gate='SelectedCharacter2 and RdVariant1; every other identity declines before the changed loop.',
       no_public_native_header_auth_or_mapper_guard_changes=True)

def finalize():
    raw=C.ROM.read_bytes();image=C.compose(raw);original=Q.OUT.read_bytes();data=json.loads(original)
    assert not data['passed']and set(data['stages'])==REQUIRED
    assert all(row['passed']for row in data['stages'].values())
    assert data['parent_SHA256']==C.PARENT and data['candidate_SHA256']==C.CANDIDATE
    assert C.inverse(image)==raw
    assert data['stages']['finite']['cases']==809 and data['stages']['finite']['all256_inputP_full_endpoint']
    assert data['stages']['natural']['paired_Mains']==29
    assert data['stages']['ISR_busy_and_normal']['vectors']=={'nmi0':55,'irq0':55,'irq128':55,'normal_nmi_synthetic':55}
    assert data['stages']['ISR_edge_heads']['vectors']=={'nmi0':4,'irq0':4,'irq128':4,'synthetic_normal_nmi':4}
    cells=set()
    for stage in data['stages'].values():cells.update(stage.get('retired_cells',()))
    assert cells=={0x1cc,0x1ce,0x1cf,0x1d0}
    assert cells<=set(data['stages']['future_stack']['covered_retired_cells'])
    extra=static_completeness(raw,image,data)
    bindings={};groups=0
    def add(path,digest):
        p=Path(path);p=(p if p.is_absolute()else ROOT/p).resolve()
        assert p.is_file(),('Missing actual source binding',path)
        assert H(p.read_bytes())==digest,('Changed actual source binding',str(p),digest,H(p.read_bytes()))
        key=p.as_posix();assert key not in bindings or bindings[key]==digest,('Conflicting binding',key)
        bindings[key]=digest
    def visit(value):
        nonlocal groups
        if isinstance(value,dict):
            for key,item in value.items():
                if key in('bindings','source_bindings','source_SHA256','sourcepins','files')and isinstance(item,dict):
                    for path,digest in item.items():
                        if isinstance(digest,str)and re.fullmatch('[0-9a-f]{64}',digest):
                            p=Path(path);p=p if p.is_absolute()else ROOT/p
                            if p.is_file():add(path,digest)
                            else:assert p.suffix.lower()not in('.py','.s','.inc','.bin','.json','.zip'),('Unresolved source dependency',path)
                    groups+=1
                visit(item)
        elif isinstance(value,list):
            for item in value:visit(item)
    visit(data)
    for path,digest in Q.bindings().items():add(path,digest)
    for module in(Q,ISR,Edges,Readers,Contracts,Stack,C,C.Study):add(module.__file__,H(Path(module.__file__).read_bytes()))
    add(__file__,H(Path(__file__).read_bytes()))
    assert Q.OUT.read_bytes()==original,'Exclusive receipt writer changed unexpectedly'
    data.update(passed=True,qualification_complete=True,outstanding=[],bindings=bindings,
        static_final_review=extra,binding_groups_flattened=groups,source_CPU_only=True,Mesen=False,
        qualified_component=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),ROM_files=0,output_files=1,
            changed_physical_bank=95,changed_native_half_open=[C.START,C.END],bytes=171,
            full_window_old_SHA256=C.Study.OLD_SHA,new_window_SHA256=H(image[C.off(C.START):C.off(C.END)]),
            genuine_coin_JSR_PC=[0xb50d,0xb510],unchanged_pipe_PC=0xb513),
        coverage=dict(genuine_separate_cold_menu_Start_images=2,genuine_source_Main_pairs=29,
            finite_full_callback_pairs=809,changed_source_instruction_heads=59,
            unique_head_IRQ_NMI_vectors=236,additional_smoke_vectors=8,
            actual_busy_vectors=177,synthetic_normal_ready_vectors=59,
            observed_retired_cells=sorted(cells),future_reader_gate='Fresh current-source/frame query passed; observed remaining_unread arrays remain literal.'),
        cycle_scope='Source only. Corrected Main counters retain actual DECabs counts; no global py65 source changes. Native cadence/lag is Root-owned separate evidence; the1039 source idle sample is not a universal native saving.',
        exclusions=['No arbitrary corrupt geometry/audio/VRAM/ROM descriptor or forged mapper/SMC/private interior admission.',
            'Typed coordinate/radius/coin/pipe/deferred-head fixtures are not labelled controller-generated gameplay.',
            'Normal-video ND0 changed-loop injections are conservative synthetic cases, not a claim of normal-ready Main reachability.',
            'Original nonnested AudioUpdate and valid nonwrapped hardware/private-frame contracts are retained.',
            'Retired bytes are not called zero, identical or overwritten merely because bounded continuations do not read them.'],
        checker_sources={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Q,ISR,Edges,Readers,Contracts,Stack,C,C.Study)},
        finalizer_SHA256=H(Path(__file__).read_bytes()),python_version=sys.version)
    with Q.OUT.open('w',encoding='utf-8',newline='\n')as f:json.dump(data,f,separators=(',',':'));f.write('\n')
    print('ROGUE_COIN_SOURCE_FINAL '+json.dumps(dict(passed=True,path=str(Q.OUT),SHA256=H(Q.OUT.read_bytes()),
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,flat_bindings=len(bindings),
        retired_cells=sorted(cells)),separators=(',',':')),flush=True)

if __name__=='__main__':finalize()
