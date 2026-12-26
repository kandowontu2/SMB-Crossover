"""Compiled incoming-C closure for the exact-A Browser1332 handoff.

Keep the completed Options/guard CPU receipt literal. This separate proof
closes its explicitly pending mixed-input carry obligation, using only the
installed source bytes and bounded instruction prefixes/CFGs.
"""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,json
from verify_native_relocation import NesMPU
import qualify_options_cursor_and_bgm_flags_1225 as Q

ROOT,H=Q.ROOT,Q.H
KEY='Options_BGM_1332_mixed_C_first_use_1225'
QUALIFIER='6964bce12374f55c1e6dfb0867e8aab5bb7226046398ec015474ab730cac9f33'
ENTRIES={0xa145:'B',0xa366:'Dpad',0xa192:'Select',0xa1a9:'Track'}
KILL={'CMP','CPX','CPY','CLC','SEC','ASL','LSR'}
READ={'ADC','SBC','ROL','ROR','BCC','BCS'}
BRANCH={'BEQ','BNE','BMI','BPL','BVC','BVS'}


def compiled(raw,ebank):
    memory=[0]*65536
    for base,bank in ((0x8000,126),(0xa000,99),(0xc000,116),(0xe000,ebank)):
        memory[base:base+8192]=raw[16+8192*bank:16+8192*(bank+1)]
    return memory


def prefix(raw,pad):
    results=[]
    for carry in (0,1):
        m=compiled(raw,127);m[0x7308]=pad
        c=NesMPU(memory=m,pc=0xa13e);c.p=0x34|carry;c.a,c.x,c.y,c.sp=0xe3,57,103,222
        heads=[]
        for _ in range(40):
            if c.pc in ENTRIES:break
            mn,mode=c.disassemble[m[c.pc]]
            assert mn in {'LDA','AND','BEQ','JMP'},(hex(c.pc),mn)
            if mn=='LDA':assert m[c.pc+1:c.pc+3]==[8,0x73]
            heads.append(c.pc);c.step()
        else:raise AssertionError(('Input priority prefix bound',pad))
        assert c.p&1==carry
        results.append((c.pc,(c.a,c.x,c.y,c.p&254,c.sp),heads))
    assert results[0]==results[1]
    expected='B'if pad&64 else'Dpad'if pad&12 else'Select'if pad&32 else'Track'
    assert ENTRIES[results[0][0]]==expected
    return dict(input=pad,entry=results[0][0],priority=expected,heads=results[0][2])


def cfg(raw,ebank,entry):
    m=compiled(raw,ebank);c=NesMPU(memory=m);todo=[(entry,(),True)];seen=set();nodes={};kills=Counter();edges=0;transports=set()
    while todo:
        pc,stack,origin=todo.pop();state=(pc,stack,origin)
        if state in seen:continue
        seen.add(state);assert len(seen)<1200 and len(stack)<8
        op=m[pc];mn,mode=c.disassemble[op]
        assert op and mn!='???' and (0xa000<=pc<0xc000 or 0xe000<=pc<=0xffff),(ebank,hex(pc),mn)
        assert not(origin and mn in READ)and mn not in {'RTI','BRK'},('Incoming C consumer/unsupported transport',ebank,hex(pc),mn)
        n=1 if mode in ('imp','acc') else 2 if mode in ('imm','zpg','zpx','zpy','inx','iny','rel') else 3
        code=bytes(m[pc:pc+n]);row=dict(PC=pc,opcode=code.hex(),mnemonic=mn,mode=mode)
        if mn in KILL:
            assert mn not in ('ASL','LSR')or mode=='acc','Memory shift scope requires a separate ownership proof'
            origin=False
            if not any(k=='P'and v for k,v in stack):
                kills[pc,mn]+=1;row['first_complete_C_overwrite']=True;nodes[pc]=row;continue
        nexts=[]
        if mn=='PHP':
            stack=stack+(('P',origin),);transports.add(pc);nexts=[(pc+n,stack,origin)]
        elif mn=='PLP':
            assert stack and stack[-1][0]=='P';origin=stack[-1][1];stack=stack[:-1]
            transports.add(pc);nexts=[(pc+n,stack,origin)]
        elif mn=='PHA':nexts=[(pc+n,stack+(('A',False),),origin)]
        elif mn=='PLA':
            assert stack and stack[-1]==('A',False),('Flags escape via PLA',hex(pc),stack)
            nexts=[(pc+n,stack[:-1],origin)]
        elif mn=='JSR':nexts=[(m[pc+1]+256*m[pc+2],stack+(('R',pc+3),),origin)]
        elif mn=='RTS':
            assert stack and stack[-1][0]=='R',('Public return before C overwrite',ebank,hex(pc));nexts=[(stack[-1][1],stack[:-1],origin)]
        elif mn=='JMP':
            assert mode=='abs';nexts=[(m[pc+1]+256*m[pc+2],stack,origin)]
        elif mn in BRANCH:
            d=m[pc+1];d=d-256 if d&128 else d
            nexts=[(pc+2,stack,origin),((pc+2+d)&65535,stack,origin)]
        elif mn in {'BCC','BCS'}:
            assert not origin
            d=m[pc+1];d=d-256 if d&128 else d
            nexts=[(pc+2,stack,origin),((pc+2+d)&65535,stack,origin)]
        else:nexts=[(pc+n,stack,origin)]
        # No normal variant restore writes code or map registers. Its one
        # indirect store is the existing typed variant-RAM publication.
        if mn=='STA'and mode=='iny':assert pc==0xa2bd,(hex(pc),'Unexpected indirect store')
        if mn in {'STA','STX','STY'}and mode=='abs':
            address=m[pc+1]+256*m[pc+2]
            if address>=0x8000:raise AssertionError(('Code write before C overwrite',hex(pc),hex(address)))
            if 0x5113<=address<=0x5117:
                assert pc==0xf050 and address==0x5115
                row['map_contract']='CurrentA E3 from actual SoundTestInput FarCall; F043 LDA0145/PHA, F04F PLA restore the same A99 before returning. CurrentA is not written on this prefix.'
            assert address!=0x145,('Unexpected CurrentA mutation',hex(pc))
        row['successors']=[p for p,s,o in nexts];nodes[pc]=row;edges+=len(nexts);todo.extend(nexts)
    assert kills
    return dict(Ebank=ebank,entry=entry,priority=ENTRIES[entry],states=len(seen),edges=edges,
        instructions=[nodes[p]for p in sorted(nodes)],first_overwrites=[dict(PC=p,mnemonic=mn,contexts=n)for(p,mn),n in sorted(kills.items())],
        incoming_C_consumers=0,public_returns_before_overwrite=0,PHP_PLP_transport_PC=sorted(transports),
        branch_scope='Both outcomes of every non-C branch are explored; repeated loop states are coalesced. C never affects a branch, output, flags transport or address before its first overwrite.')


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Q.C.PIN
    assert H(Path(Q.__file__).read_bytes())==QUALIFIER
    image=Q.C.compose(raw);assert H(image)==Q.CHILD and Q.C.inverse(image)==raw
    path=output/'receipt.json';outer=json.loads(path.read_bytes());prior=outer[Q.KEY]
    assert prior['source_SHA256']==QUALIFIER and prior['candidate_SHA256']==Q.CHILD
    assert all(prior['stages'][k]['passed']for k in ('guard','navigation','actual'))
    assert prior['stages']['guard']['mixed_handoff_C_semantics_pending']
    pads=[p for p in range(256)if p&128 and not p&16 and p!=128];assert len(pads)==63
    rows=[prefix(raw,p)for p in pads];assert {r['priority']for r in rows}==set(ENTRIES.values())
    actual_deltas={r['input']for r in prior['stages']['guard']['mixed_handoff_C_deltas']}
    assert actual_deltas==set(pads)
    graphs=[cfg(raw,e,p)for e in (109,110,127)for p in ENTRIES]
    # Imported E-window copies are independently decoded and bound. The
    # reached code must remain literal across the three existing E carriers.
    for p in ENTRIES:
        same=[g for g in graphs if g['entry']==p]
        assert all(g['instructions']==same[0]['instructions']for g in same)
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,installed=False,native_qualified=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        component_SHA256=H(Path(Q.C.__file__).read_bytes()),frozen_qualifier_SHA256=QUALIFIER,
        frozen_qualifier_receipt_SHA256=H(json.dumps(prior,separators=(',',':')).encode()),
        all256_guard_cases_bound=prior['stages']['guard']['cases'],mixed_inputs=rows,graphs=graphs,
        closed_obligation='All63 mixed A-without-Start input classes dispatch B/Dpad/Select/Track before the A path. The exact handoff can differ only in C; every path overwrites C before any incoming-C semantic read or public return. PackedProfile PHP/PLP preserves/restores the origin while its internal LSR/BCS is independent, then the restored C is killed in the caller. PureA remains exact from the prior76800case proof.',
        combined_Options_and_guard_source_passed=True,
        prior_receipt_retained_literal=True,
        scope='Static compiled input leaf and its native fixed-reset/queue prefixes, using typed normal variant-RAM and native FarCall CurrentA E3 contracts. No whole-Menu8 lifecycle, cold score decoder, SFX residency or native publication/timing claim. Root native Options and BGM gates remain separate.')
    before={k:json.dumps(v,separators=(',',':'))for k,v in outer.items()}
    with patch.object(Q.C.B.Store,'KEY',KEY):Q.C.B.Store.save(path,q)
    after=json.loads(path.read_bytes());assert all(json.dumps(after[k],separators=(',',':'))==v for k,v in before.items())
    assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
    print('OPTIONS_BGM_C_CLOSURE',H(image),q['source_SHA256'],len(rows),len(graphs),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
