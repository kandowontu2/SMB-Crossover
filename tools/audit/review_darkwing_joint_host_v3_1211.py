"""Independent exact V3 six-cell host review; memory fixtures, one aggregate.

Retain the completed V2 proof as provenance for literal A/C38/UI extents.
Execute new C51/E20 bridge, publication and IRQ obligations on the V3 image.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_v3_1211 as C
import review_darkwing_joint_host_v2_1211 as V

B,T,CPU,IRQ=V.B,V.T,V.CPU,V.IRQ
ROOT=C.ROOT;OUT=ROOT/'build/darkwing-joint-independent-review-v3-1211/receipt.json'
PIN='c3baa9a4dca418dd47deede61682484ad99a563925013885f3aa304f12fda260'
COMPOSER='b70f9fe6829a323ee9d6dd9caf9b7be3777d17168d68773167af0a8438dcad18'
PRIOR=ROOT/'build/darkwing-joint-independent-review-v2-1211/receipt.json'
PRIOR_SHA='b572593571dc608ac9e0601474b9b94011cdaa10e85fcb0fec550c4331f38c7e'
PATHS=tuple(dict.fromkeys((__file__,C.__file__,C.Dw.__file__,C.Dw.Base.__file__,*V.PATHS)))
LOADED={Path(x).resolve().relative_to(ROOT).as_posix():C.H(Path(x).read_bytes())for x in PATHS}


def structure(raw,image):
    assert C.H(Path(C.__file__).read_bytes())==COMPOSER
    p=C.program();old=C.Base.compose(raw);op=C.Base.program();authority=C.authority()
    assert p['a']['images']==op['a']['images']and p['gate']['images']==op['gate']['images']
    for name,blob in p['dw']['images'].items():
        pc=0xc000 if name=='DW_CORE'else p['dw']['APIs']['Dispatch']
        assert image[C.off(51,pc):C.off(51,pc)+len(blob)]==blob,('Actual assembled C51 image',name)
    assert p['e']['images']['JBRIDGE'][:125]==op['e']['images']['JBRIDGE'][:125]
    changed=[]
    for bank in range(128):
        at=C.off(bank,0xa000)
        if image[at:at+8192]!=old[at:at+8192]:changed.append(bank)
    assert changed==[51,109,110]
    for bank in(109,110):
        a=C.off(bank,0xe000)
        assert image[a:a+0x1dfd]==old[a:a+0x1dfd]and image[a+0x1e11:a+8192]==old[a+0x1e11:a+8192]
    live=[r['new_span']for r in authority['packing']['placements']]
    live += [[r['offset'],r['offset']+len(r['after'])]for r in C.Base.Base.FROZEN_FF_PLAN()if r['source_pool']]
    leases=[]
    for row in C.plan():
        a,z=row['offset'],row['offset']+len(row['after'])
        assert raw[a:z]==row['before']and image[a:z]==row['after']
        if row['source_pool']:
            assert any(lo<=a<z<=hi for lo,hi in(r['span']for r in authority['packing']['remaining_free_fragments']))
            assert all(z<=lo or hi<=a for lo,hi in live)
            leases.append(dict(bank=row['bank'],PC=row['PC'],span=[a,z],SHA256=C.H(row['after'])))
    assert len(leases)==4
    for row in authority['packing']['placements']:
        a,z=row['new_span'];assert C.H(image[a:z])==row['SHA256']
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    return dict(passed=True,actual_DW_CORE_and_DW_DISPATCH_match_assembled=True,
        changed_vs_V2_banks=changed,V2_A102_C38_all_other_banks_literal=True,
        E_only_owned20B_changes=True,old_E125_prefix_vectors_samples_literal=True,
        leases=leases,all54_retained_payloads_FF_Chip_Mini_UI_literal=True,new_RAM=0,mapper_header_CHR_literal=True)


def carry(raw,image):
    data=PRIOR.read_bytes();assert C.H(data)==PRIOR_SHA;q=json.loads(data)
    assert q['passed']and q['source_review_complete']and q['writer_stopped']and q['candidate_SHA256']==V.PIN
    rows={**q['bindings'],**q.get('continuation_bindings',{})}
    for row in q.get('continuation_history',[]):rows.update(row['bindings'])
    for name,h in rows.items():assert C.H((ROOT/name).read_bytes())==h
    old=C.Base.compose(raw)
    for bank in(38,102,99):
        at=C.off(bank,0xa000);assert image[at:at+8192]==old[at:at+8192]
    return dict(passed=True,receipt=PRIOR.relative_to(ROOT).as_posix(),SHA256=PRIOR_SHA,verified_bindings=len(rows),
        reused_literal_stages=['actual_family_CBC5','actual_C856_admission'],
        actual_first_chain=[0xc854,0xc9c6,0xca74,0xcbc8],first_stack_return=0xc856,later_stack_return=0xc865,
        V2_IRQ_counts_preserved_as_V2_only=3122,
        scope='A102/C38 byte identity carries the finite family/admission proof; V2 C51/E20 IRQ and publication are not relabeled V3 evidence.')


def domain(raw,image):
    p=C.program();dw=p['dw'];heads={r['pc']for r in dw['instructions']};pub=[];calls=[]
    assert set(dw['state_ZP'])==set(range(0xc1,0xc7))and set(dw['state_ZP'].values())==set(range(0xde,0xe4))
    assert dw['pointer_ZP']==C.Dw.Base.Fast.POINTER_ZP
    assert dw['fixed_irq']==raw[C.off(126,0x8000):C.off(126,0x8000)+68]
    assert C.H(dw['fixed_irq'])==IRQ.IRQ_SHA
    assert image[C.off(49,0xa000):C.off(49,0xa000)+68]==dw['fixed_irq']
    head=dw['symbols']['DwOriginalHead'];assert image[C.off(51,head):C.off(51,head)+68]==dw['source_payload'][:68]
    assert image[C.off(49,0xa044):C.off(49,0xa000)+8192]+image[C.off(50,0xa000):C.off(50,0xa000)+8064]==dw['source_payload'][68:]
    stores={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
    for row in dw['instructions']:
        pc,op,mode,value=row['pc'],row['op'],row['mode'],row.get('operand')
        if op in('JSR','JMP'):
            assert mode=='abs'and value in heads and 0xc000<=value<0xd000 or op=='JMP'and mode=='ind'and value==3
            calls.append([pc,op,mode,value])
        if op not in stores or mode=='acc':continue
        assert mode not in('iny','inx','ind')
        if mode in('abs','abx','aby'):
            lo,hi=value,value+(255 if mode in('abx','aby')else 0)
            assert not(lo<=0x5116<=hi or lo<=0x5117<=hi)
            if lo<=0x5114<=hi:
                assert op=='STA'and mode=='abs'and value==0x5114
                prior=image[C.off(51,pc)-2:C.off(51,pc)];assert prior in(b'\xa9\xb1',b'\xa9\xfe')
                pub.append(dict(PC=pc,value=prior[1]))
    assert Counter(r['value']for r in pub)==Counter({0xb1:2,0xfe:2})
    entry=p['symbols']['JDwCallBridge'];loan=dw['symbols']['DwLoanBridge'];ret=dw['symbols']['JDwCoreReturn']
    code=p['e']['images']['JBRIDGE'][125:]
    expected=bytes((0xa9,0xb3,0x8d,0x16,0x51,0x20,loan&255,loan>>8,0x8d,p['symbols']['CurrentBankC']&255,p['symbols']['CurrentBankC']>>8,
        0x8d,0x16,0x51,0xa9,0xe6,0x8d,0x15,0x51,0x60))
    assert code==expected and entry==0xfdfd and loan==0xcc13 and ret==0xcc2c
    return dict(passed=True,all_owned_calls_C51_only=True,call_graph=calls,exact_5114_publishers=pub,
        temporary_lower49_IRQ68_and_normal126_literal=True,full16256_original_bytes_reconstructed=True,
        loan_ZP=[0xde,0xe4],untouched_remaining_old_loan=[0xe4,0xec],new_RAM=0,
        new_E20_SHA256=C.H(code),entry=entry,loan=loan,source_return=ret,
        physical_C51_before_logical_C51=True,restored_logical_C_before_physical_C=True,
        scope='Valid typed6/7 calls, authentic loan state and normal lower126. IRQ and nonnested registered-NMI obligations are checked separately; no nested-NMI grant.')


def fresh_inverse(raw,image):
    class ROM:
        def __init__(self,data):self.data=data
        def read_bytes(self):return self.data
    rows=[]
    for name,data in(('FF_parent',raw),('V2_candidate',C.Base.compose(raw)),('V3_candidate',image)):
        for fun in(C.program,C.plan,C.Base.program,C.Base.plan,C.Base.FROZEN_PROGRAM,C.Base.FROZEN_PLAN,C.FF.FROZEN_PROGRAM,C.FF.FROZEN_PLAN,C.Joint.program,C.Joint.plan):fun.cache_clear()
        with patch.object(C.Joint,'ROM',ROM(data)):
            assert C.inverse(image)==raw and C.compose(raw)==image and C.parent()==raw
        rows.append(name)
    return dict(passed=True,contexts=rows,cold_constructor_and_plan_caches=True,actual_Downloads_untouched=True)


def bridge(image):
    p=C.program();s=p['symbols'];pending=None;snapshots={};calls=Counter()
    def watch(c):
        nonlocal pending
        m=c.memory;tag,pc=T.point(c)
        if pending and(pc,c.sp)==pending['stop']:
            q=pending
            assert T.peek(m,0xde,0xec)==q['ZP']and T.peek(m,3,5)==q['0304']and T.peek(m,0x15a,0x17b)==q['SMC']
            assert m.rawtags[0]==0xfe and m.rawtags[1]==0xe6 and m.rawtags[2]==T.N.get(m,'CurrentBankC')==q['C']
            assert c.x==14 and T.peek(m,s['JZpImage']+6,s['JZpImage']+14)==q['unused_image']
            calls[q['mode']]+=1;pending=None
        if tag in(0xed,0xee)and pc==s['JDwCallBridge']:
            assert pending is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8;mode=m[s['JMode']]
            assert mode in(6,7)
            snapshots.setdefault(mode,B.clone(c))
            pending=dict(stop=(ret+1,c.sp+2),ZP=T.peek(m,0xde,0xec),**{'0304':T.peek(m,3,5)},SMC=T.peek(m,0x15a,0x17b),
                C=m.rawtags[2],mode=mode,unused_image=T.peek(m,s['JZpImage']+6,s['JZpImage']+14))
    CPU.recorder=CPU.watch=None;m=T.Q.P.start(image,'DARKWING DUCK');T.N.put(m,XgAudioCharacter=255)
    CPU.watch=watch
    try:
        for _ in range(16):T.normal_nmi(m)
    finally:CPU.watch=None
    assert pending is None and set(snapshots)=={6,7}and calls[6]and calls[7]
    old=C.Base.compose(C.parent());pairs=0;costs=Counter()
    for mode,snapshot in snapshots.items():
        for flags in range(256):
            pair=[B.clone(snapshot),B.clone(snapshot)]
            pair[0].memory=B.Previous.rebind(pair[0].memory,old)
            ret=snapshot.memory[0x101+snapshot.sp]|snapshot.memory[0x102+snapshot.sp]<<8;stop=(ret+1,snapshot.sp+2)
            for c in pair:c.p=flags;c.processorCycles=0;T.clear(c.memory);T.execute(c,stop,bound=200000)
            a,b=pair
            assert T.regs(a)==T.regs(b)and b.x==14,('Bridge physical caller ABI',mode,flags,T.regs(a),T.regs(b))
            assert T.peek(a.memory,0x7400,0x74a0)==T.peek(b.memory,0x7400,0x74a0)
            assert T.peek(a.memory,0xde,0xec)==T.peek(b.memory,0xde,0xec)==T.peek(snapshot.memory,0xde,0xec)
            assert T.peek(a.memory,3,5)==T.peek(b.memory,3,5)and a.memory.rawtags==b.memory.rawtags
            assert B.Previous.hardware(a.memory)==B.Previous.hardware(b.memory)
            assert T.peek(a.memory,0x101+a.sp,0x200)==T.peek(b.memory,0x101+b.sp,0x200)
            costs[b.processorCycles-a.processorCycles]+=1;pairs+=1
    return dict(passed=True,observed_actual_normal_NMI_bridges=dict(calls),six_cell_and_0304_SMC_all14callerZP_restored=True,
        unused_JZpImage_cells6_through13_untouched=True,source_state160_exact=True,paired_V2_V3_bridges=pairs,
        all256_outer_P_both_Init_Play=True,physical_AXYP_SP_live_stack_and_hardware_exact=True,
        X14_return_ABI=True,cycle_delta_histogram=dict(costs),normal_lower126_A102_and_caller_C_restored=True)


def irq(image,paused):
    p=C.program();heads={0xb3:{r['pc']for r in p['dw']['instructions']}}
    for tag in(0xed,0xee):heads[tag]={r['pc']for r in p['e']['instructions']if r['pc']>=p['symbols']['JDwCallBridge']}
    m=T.Q.P.start(image,'DARKWING DUCK');T.N.put(m,GamePauseStatus=int(paused))
    if not paused:T.N.put(m,AreaMusicQueue=1,EventMusicQueue=0)
    seen=set();counts=Counter();cycles=Counter();mismatches=Counter();minimum=255;reference=None
    def watch(c):
        nonlocal minimum
        tag,pc=T.point(c)
        if pc not in heads.get(tag,()):return
        key=(tag,pc,c.sp,bool(c.p&4))
        if key in seen:return
        seen.add(key);minimum=min(minimum,c.sp)
        shadow=T.N.get(c.memory,'CurrentBankC')
        if c.memory.rawtags[2]!=shadow:mismatches[(tag,pc,c.memory.rawtags[2],shadow)]+=1
        if c.p&4:
            before=T.regs(c);clock=c.processorCycles;c.irq();assert T.regs(c)==before and c.processorCycles==clock
            counts['masked_heads']+=1;return
        for pending in(0,128):
            cost,_=IRQ.vector(c,pending,reference);cycles[cost]+=1;counts['IRQ_'+str(pending)]+=1
    CPU.recorder=CPU.watch=None
    for _ in range(1 if paused else 16):
        seed=T.N.fork(m);reference=IRQ.full(m);IRQ.full(seed,watch)
    if paused:assert not seen
    else:assert counts['IRQ_0']and counts['IRQ_128']and set(cycles)=={120}and mismatches
    return dict(passed=True,paused=paused,changed_domain='All reached C51 and DW-only E20 instruction heads',
        unique_heads_SP_I=len(seen),counts=dict(counts),minimum_SP=minimum,IRQ_cycles=dict(cycles),
        physical_logical_C_mismatches=[dict(tag=tag,PC=pc,physical=physical,logical=logical,cases=count)for(tag,pc,physical,logical),count in sorted(mismatches.items())],
        incoming_I_preserved_not_forced_clear=True,resumed_complete_NMI_state_maps_SMC_ZP_IO_exact=True,
        paused_typed_bridge_not_entered=bool(paused),old_unchanged_V2_cuts_not_rerun=True,no_nested_NMI_claim=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('initial','bridge','publication','irq-normal','irq-paused'),required=True);args=ap.parse_args()
    raw=C.parent();image=C.compose(raw);assert C.H(image)==PIN
    q=json.loads(OUT.read_bytes())if OUT.exists()else dict(source_only=True,Mesen=False,ROM_files=0,stages={})
    assert not q.get('candidate_SHA256')or q['candidate_SHA256']==PIN
    q.update(passed=False,writer_stopped=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN);q.pop('failure',None)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():q['bindings']=LOADED;OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(B,'C',C):
            if args.stage=='initial':
                for name,fun in(('structure',lambda:structure(raw,image)),('V2_literal_provenance',lambda:carry(raw,image)),('5114_and_E20_domain',lambda:domain(raw,image)),('fresh_inverse',lambda:fresh_inverse(raw,image)),('fixed_IRQ',lambda:IRQ.fixed(raw,image))):
                    q['stages'][name]=fun();save();print('DW_V3_REVIEW_STAGE '+name,flush=True)
            elif args.stage=='bridge':q['stages']['six_cell_bridge']=bridge(image)
            elif args.stage=='publication':q['stages']['Main_publication']=B.publication(image)
            elif args.stage=='irq-normal':q['stages']['IRQ_changed_normal']=irq(image,False)
            elif args.stage=='irq-paused':q['stages']['IRQ_changed_paused']=irq(image,True)
        q['source_unchanged']=all(C.H((ROOT/name).read_bytes())==h for name,h in LOADED.items());assert q['source_unchanged']
        q['verified_bindings_at_end']=len(LOADED);q['passed']=all(row['passed']for row in q['stages'].values())
        q['source_review_complete']={'structure','V2_literal_provenance','5114_and_E20_domain','fresh_inverse','fixed_IRQ','six_cell_bridge','Main_publication','IRQ_changed_normal','IRQ_changed_paused'}<=set(q['stages'])
        q['writer_stopped']=True
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.watch=CPU.recorder=None
    save();print('DW_V3_REVIEW '+json.dumps(dict(stage=args.stage,passed=q['passed'],complete=q['source_review_complete'],SHA256=C.H(OUT.read_bytes()),bindings=len(LOADED),writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
