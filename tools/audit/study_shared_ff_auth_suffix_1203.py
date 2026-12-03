"""Read-only FF terminal factoring ABI/byte ledger, NOT funded auth rewrite.

The released pieces are five bytes each. No executable full-unroll layout,
reader/ingress qualification, ROM image, or installation is produced here.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path

import study_shared_main_calls_1203 as Main

T=Main.T
PARENT='daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
H=lambda value:sha256(value).hexdigest()
BASE=16+62*8192
LONG=bytes.fromhex('08202daab0034c0aac28')
PREFERRED={0xae:0xad88,0xb9:0xaf7e,0xba:0xaf98,0xb8:0xb068,
           0xbc:0xb0ea,0xb4:0xb138}


def ledger(raw):
    assert H(raw)==PARENT
    q=raw[BASE:BASE+8192];bundle=T.W.Symbols.bundle();names=defaultdict(list)
    for name in bundle['syms']:
        try:
            if (T.W.location(bundle,name)-16)//8192==62:
                names[T.W.address(bundle,name)].append(name)
        except (KeyError,TypeError,ValueError):pass
    rows=[];special=[]
    for i in range(18,len(q)-8):
        if q[i]!=0xa9 or q[i+2:i+8]!=bytes.fromhex('8d6d014c0dac'):continue
        pc=0xa000+i
        if q[i-18:i-8]==LONG:head=pc-18;kind='26B long-failure FW_GATE'
        elif q[i-15:i-10]==bytes.fromhex('08202daa90')and q[i-9]==0x28:
            head=pc-15;kind='23B short-failure FW_GATE'
            assert head+6+(q[i-10]-256 if q[i-10]&128 else q[i-10])==0xac0a
        else:
            special.append(pc);continue
        assert names[head],('No source symbol for gate head',hex(head))
        assert q[i-8:i]==bytes((0x8d,0x6a,1,0xa9,q[i-4],0x8d,0x6c,1))
        rows.append(dict(head=head,names=names[head],kind=kind,suffix=pc,high=q[i+1],old=q[i:i+8].hex()))
    assert Counter(row['kind']for row in rows)=={
        '26B long-failure FW_GATE':32,'23B short-failure FW_GATE':2}
    groups=defaultdict(list)
    for row in rows:groups[row['high']].append(row)
    edits=[]
    for high,group in sorted(groups.items()):
        keep=PREFERRED.get(high,group[0]['suffix'])
        assert any(row['suffix']==keep for row in group)
        for row in group:
            row['retained_suffix']=keep
            if row['suffix']==keep:continue
            edits.append(dict(**row,new_jump=(b'\x4c'+keep.to_bytes(2,'little')).hex(),
                conditional_released_range=[row['suffix']+3,row['suffix']+8],extra_cycles=3))
    assert len(edits)==20
    return dict(qualified=False,source_CPU_only=True,parent_SHA256=H(raw),
        source_SHA256=H(Path(__file__).read_bytes()),BE_SHA256=H(q),
        exact_gate_count=len(rows),long_gate_count=32,short_gate_count=2,
        retained_high_groups=len(groups),rows=rows,terminal_only_edits=edits,
        excluded_specialized_suffixes=special,released_bytes=100,
        released_piece_sizes=[5]*20,executable_unroll_layout_found=False,
        fit_blocker='100 total bytes are twenty separate5B pieces; no81B hot expansion is funded merely by that total.',
        known_interior_contract='Eight FwSvc typed entries target FW_GATE+10; terminal-only edits retain them. Prefix reflow is a separate obligation.',
        unresolved=['All alternate native/private/public/interior and parallel-array/data readers of changed bytes.',
            'Precise interrupt phase/SMC convergence for any eventual candidate.',
            'An executable beneficial all-input unroll layout within genuine owned bytes.'],
        candidate_image_built=False,ROM_copies=0,Mesen=False,output_files=0)


def terminal_abi(raw,record):
    """Every input P; A/X/Y dataflow independence is explicit, not sampled tuple coverage."""
    bank=raw[BASE:BASE+8192];trial=bytearray(bank)
    for row in record['terminal_only_edits']:
        at=row['suffix']-0xa000;trial[at:at+3]=bytes.fromhex(row['new_jump'])
    pair=[]
    for code in(bank,trial):
        bus=T.FlatBus(raw);bus.rawtags[1]=0xbe
        list.__setitem__(bus,slice(0xa000,0xc000),code)
        pair.append(T.Strict.Strict(memory=bus,pc=0xac0d))
    hist=Counter();count=0
    for row in record['rows']:
        for status in range(256):
            for cpu in pair:
                T.seed_flat(cpu,row['suffix'],status,index=status)
                T.execute(cpu,(0xac0d,cpu.sp))
            saving=T.flat_equal(pair,('Terminal only',row['suffix'],status))
            assert saving==(0 if row['retained_suffix']==row['suffix']else-3)
            hist[saving]+=1;count+=1
    assert count==8704 and hist==Counter({-3:5120,0:3584})
    return dict(passed=True,pairs=count,all256_input_P_per_suffix=True,cycle_saving_histogram=dict(hist),
        AXY_domain='Unchanged A9-high/STA016D/JMPAC0D overwrite A before use; X/Y are neither read nor written. Added JMP changes no register/flag/stack. This instruction proof is independent of all input A/X/Y.',
        endpoint='Exact AXYP/PC/SP, native0100..017A/live-stack/allRAMbelow8000 and orderedI/O at unchanged AC0D.',
        ingress_reader_or_interrupt_qualification=False,full_auth_rewrite_or_candidate=False)


if __name__=='__main__':
    raw=T.ROM.read_bytes();result=ledger(raw);result['terminal_ABI']=terminal_abi(raw,result)
    print('FF_AUTH_SUFFIX_STUDY '+json.dumps(result,separators=(',',':')),flush=True)
