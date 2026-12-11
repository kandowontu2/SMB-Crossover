"""Narrow static fixed-call-graph closure for V4's source25 pointer publisher.

Valid ordinary source call/return discipline; no corrupt stack or raw interior
entry claim. Complements the actual publisher and paired CPU tests in V4.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import port_kirby_original_music_v4_1211 as V4
V1=V4.V1;ROOT=V1.ROOT;H=V1.H


def qualify():
    raw,_=V1.source();heads=V1.closure(raw);edges={};incoming=defaultdict(set)
    for pc,row in heads.items():
        mn,mode,v=row['op'],row['mode'],row['operand'];out=[]
        if mn not in('RTS','RTI','JMP'):out.append(pc+row['n'])
        if mn in('JSR','JMP'):assert mode=='abs';out.append(v)
        if mode=='rel':out.append(pc+2+(v if v<128 else v-256))
        assert all(target in heads for target in out),(hex(pc),out)
        edges[pc]=set(out)
        for target in out:incoming[target].add(pc)
    assert incoming[0x8167]=={0x8164}
    loop=set(pc for pc in heads if 0x815a<=pc<0x81a7)
    outside_loop=[(pc,target)for pc,out in edges.items()for target in out if target in loop and pc not in loop]
    assert outside_loop==[(0x8158,0x815a)],outside_loop
    calls=sorted(heads[pc]['operand']for pc in loop if heads[pc]['op']=='JSR')
    reached=set();todo=list(calls)
    while todo:
        pc=todo.pop()
        if pc in reached:continue
        reached.add(pc);todo.extend(edges[pc])
    writes=sorted(pc for pc in reached if heads[pc]['op']in('LDX','TAX','INX','DEX','TSX'))
    assert writes==[0x82cd,0x82d3,0x82da],writes
    block=set(pc for pc in heads if 0x82c9<=pc<0x82db)
    entering=[(pc,target)for pc,out in edges.items()for target in out if target in block and pc not in block]
    leaving=[(pc,target)for pc in block for target in edges[pc]if target not in block]
    assert entering==[(0x82c7,0x82c9)],entering
    assert leaving==[(0x82da,0x82db)],leaving
    assert [heads[pc]['op']for pc in(0x82c9,0x82ca,0x82d9,0x82da)]==['TXA','PHA','PLA','TAX']
    assert not any(heads[pc]['op']in('JSR','JMP','RTS','RTI','PHA','PLA')for pc in block-{0x82ca,0x82d9})
    caller_writes=[(pc,heads[pc]['op'])for pc in sorted(loop)if heads[pc]['op']in('LDX','TAX','INX','DEX','TSX')]
    assert caller_writes==[(0x81a4,'DEX')]
    assert heads[0x8158]['op']=='LDX'and heads[0x8158]['operand']==9
    assert heads[0x81a5]['op']=='BPL'and edges[0x81a5]=={0x815a,0x81a7}
    assert raw[128+0x71a:128+0x724]==b'\x06'*10
    direct25=[row for row in heads.values()if row['mode']in('zpg','zpx','zpy','inx')and row['operand']==0x25]
    assert [(r['pc'],r['op'])for r in direct25]==[(0x8167,'STA')]
    return dict(passed=True,static_source_call_graph_only=True,static_heads=len(heads),
        source25_publisher=0x8167,sole_predecessor_table_load=0x8164,source_table_half_open=[0x871a,0x8724],
        valid_X_values=list(range(10)),LDX9_entry=0x8158,DEX_BPL_backedge=[0x81a4,0x81a5,0x815a],
        external_loop_ingress=outside_loop,loop_calls=calls,callee_heads=len(reached),
        callee_X_writes=writes,X_save_restore_half_open=[0x82c9,0x82db],
        save_block_external_ingress=entering,save_block_external_egress=leaving,
        no_intervening_call_or_extra_stack_push_pop=True,
        normal_call_return_contract_only=True,no_forged_stack_or_interior_entry_claim=True,
        V4_canonical_projection_06_76_source_domain_qualified=True,
        source_NSF_SHA256=H(raw),ROM_files=0,Mesen=False,
        bindings={str(p.relative_to(ROOT)).replace('\\','/'):H(p.read_bytes())for p in(Path(__file__),Path(V4.__file__),Path(V1.__file__))})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args();result=qualify()
    if args.output:
        old=json.loads(args.output.read_bytes());old['Kirby_V4_pointer_static_domain']=result
        args.output.write_text(json.dumps(old,separators=(',',':'))+'\n')
    print('KIRBY_POINTER_DOMAIN '+json.dumps(result,separators=(',',':')),flush=True)
