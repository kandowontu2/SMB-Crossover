"""Typed source function continuations for the FF empty-contact recipe.

Isolated private function APIs; genuine cold/Main and future-history/ISR
qualification remain separate. No ROM image is mounted by this fixture.
"""
from collections import Counter
import ctypes
import json
import os
from pathlib import Path

import check_shared_ff_empty_contact_1204 as F

C=F.C;T=F.T;H=F.H;ROOT=F.ROOT;OUT=F.OUT


def qualify(raw):
    cases=[]
    for variant in range(4):
        cases.append(dict(name=f'class{variant}_empty',variant=variant,flags=range(256)))
        for slot in range(6):cases.append(dict(name=f'class{variant}_actor{slot}',variant=variant,slot=slot,flags=(0x24,0x65,0xa9)))
    for field,value in((0x6002,0),(0x6002,43),(0xf,9),(0x777,1),(0x74a,255),(0x6007,1)):
        cases.append(dict(name=f'guard_{field:04x}_{value}',field=field,value=value,flags=(0x24,0x65,0xa9)))
    pair=[T.Strict.Strict(memory=F.Arena(raw,z),pc=0xb877)for z in(False,True)]
    pair[1].memory[0xb8a0:0xb8a3]=bytes.fromhex('2090b7')
    hist=Counter();n=0;dead={};minimum=255;weapon_calls=Counter()
    with T.J.strict_context():
        for case in cases:
            for flags in case['flags']:
                ends=[];cycles=[];calls=[];mins=[]
                for c in pair:
                    m=c.memory
                    list.__setitem__(m,slice(0,0x8000),[0]*0x8000)
                    for at,value in((0x6002,22),(0xf,8),(0x5fef,case.get('variant',0)),
                                     (0x5fc1,0xf7),(0x75,80),(0x5c,0),(0xbd,176),(0xa4,1)):
                        m[at]=value
                    if'slot'in case:
                        slot=case['slot'];m[0x10+slot]=1;m[0x17+slot]=6
                        m[0xa5+slot]=1;m[0xbe+slot]=120;m[0x76+slot]=240;m[0x5d+slot]=3
                    if'field'in case:m[case['field']]=case['value']
                    c.pc,c.sp,c.a,c.x,c.y,c.p=0xb877,0xcf,0x87,0x23,0xa5,flags
                    c.stPushWord(0x5aff);m.writes.clear();c.processorCycles=0
                    count=0;low=c.sp
                    for _ in range(15000):
                        if(c.pc,c.sp)==(0x5b00,0xcf):break
                        if c.pc==0xb030:count+=1
                        c.step();low=min(low,c.sp)
                    else:raise AssertionError(('Weapons callback bound',case['name'],flags,hex(c.pc)))
                    ends.append(T.regs(c));cycles.append(c.processorCycles);calls.append(count);mins.append(low)
                assert ends[0]==ends[1],('Weapons complete AXYP/PC/SP',case['name'],flags,ends)
                assert calls[0]==calls[1],('Source weapon-update call count',case['name'],calls)
                expected_calls=0 if'field'in case else 1
                assert calls==[expected_calls,expected_calls],(case['name'],calls)
                a,b=[c.memory for c in pair]
                changed=[i for i in range(0x8000)if a[i]!=b[i]]
                allowed=set(range(0x101+min(mins),0x1d0))
                assert all(i>=0x17b and i in allowed for i in changed),('Nonretired state delta',case['name'],flags,changed)
                assert a[0x100:0x17b]==b[0x100:0x17b]and a[0x1d0:0x200]==b[0x1d0:0x200]
                wa=[r for r in a.writes if not 0x100<=r[0]<0x200]
                wb=[r for r in b.writes if not 0x100<=r[0]<0x200]
                assert wa==wb,('Ordered nonstack RAM/MMIO writes',case['name'],flags,wa,wb)
                for i in changed:dead[i]=dead.get(i,0)+1
                minimum=min(minimum,*mins);hist[cycles[0]-cycles[1]]+=1
                weapon_calls[tuple(calls)]+=1;n+=1
    return dict(passed=True,pairs=n,all_four_FF_classes=True,
        empty_all256P_and_each_single_actor_and_original_guard_declines=True,
        fullAXYP_SP_PC_all_native0100through017A_SMC_liveframe_appRAM_MMIO_exact=True,
        ordered_nonstack_writes_exact=True,weapon_update_call_pairs={str(k):v for k,v in weapon_calls.items()},
        minimum_API_SP=minimum,cycle_saving_histogram=dict(sorted(hist.items())),
        retired_history_differences={f'{k:04X}':v for k,v in sorted(dead.items())},
        retired_history_NOT_masked_as_equal_future_source_closure_pending=True,
        actual_Main_projectile_power_lifecycle_ISR_still_pending=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.PARENT
    q=json.loads(OUT.read_bytes());assert q['parent_SHA256']==C.PARENT
    q.setdefault('stage_sources',{})['target_finite']=dict(q['source_SHA256'])
    try:
        row=qualify(raw);q['stages']['typed_weapon_callbacks']=row
        q['stage_sources']['typed_weapon_callbacks']={p.relative_to(ROOT).as_posix():H(p.read_bytes())
            for p in(Path(__file__),Path(F.__file__),Path(C.__file__),Path(T.__file__))}
    except Exception as error:q['failure']=dict(type=type(error).__name__,message=str(error));raise
    finally:OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('FF_EMPTY_TYPED_CALLBACKS '+json.dumps(dict(result=row,receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
