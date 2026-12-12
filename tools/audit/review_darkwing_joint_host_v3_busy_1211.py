"""Registered busy-NMI cuts at V3's changed E20 and six-cell loan heads."""
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import review_darkwing_joint_host_v3_1211 as R

C,T,CPU,B=R.C,R.T,R.CPU,R.B
SELF=Path(__file__).resolve();SHA=C.H(SELF.read_bytes())


def protected(m,s):
    rows=[T.peek(m,3,5),T.peek(m,0xde,0xec),T.peek(m,0x15a,0x17b),T.peek(m,0x7400,0x74a4),
        T.peek(m,s['JZpImage'],s['JZpImage']+14)]
    for name,size in(('GuestNativeApu',16),('GuestNativeDirty',16),('GuestApuLast',16),('GuestNativeEnable',1),
        ('GuestCombinedEnable',1),('GuestMixMask',1),('CurrentBank',1),('CurrentBankC',1)):
        rows.append(T.peek(m,s[name],s[name]+size))
    return tuple(rows)


def check(image):
    p=C.program();s=p['symbols'];loan=p['dw']['symbols']['DwLoanBridge'];end=loan+44
    heads={0xb3:{r['pc']for r in p['dw']['instructions']if loan<=r['pc']<end}}
    for tag in(0xed,0xee):heads[tag]={r['pc']for r in p['e']['instructions']if r['pc']>=s['JDwCallBridge']}
    seen=set();counts=Counter();mismatches=Counter();minimum=255
    def watch(c):
        nonlocal minimum
        tag,pc=T.point(c)
        if pc not in heads.get(tag,()):return
        m=c.memory;mode=m[s['JMode']];logical=T.N.get(m,'CurrentBankC');physical=m.rawtags[2]
        key=(tag,pc,c.sp,mode,physical,logical,bool(c.p&4))
        if key in seen:return
        seen.add(key);minimum=min(minimum,c.sp)
        if physical!=logical:mismatches[(tag,pc,physical,logical)]+=1
        CPU.watch=None
        try:
            for busy in(1,255):
                direct,cut=B.clone(c),B.clone(c)
                for cpu in(direct,cut):T.N.put(cpu.memory,NmiDisable=busy);T.clear(cpu.memory)
                before=T.regs(cut);state=protected(cut.memory,s);maps=tuple(cut.memory.rawtags)
                live=T.peek(cut.memory,0x101+cut.sp,0x200)
                cut.nmi();T.execute(cut,(before[5],before[4]),bound=400000)
                assert T.regs(cut)==before and tuple(cut.memory.rawtags)==maps
                assert protected(cut.memory,s)==state and T.peek(cut.memory,0x101+cut.sp,0x200)==live
                T.execute(direct,(0x5b00,224),bound=400000);T.execute(cut,(0x5b00,224),bound=400000)
                assert T.regs(direct)==T.regs(cut)and direct.memory.rawtags==cut.memory.rawtags
                assert protected(direct.memory,s)==protected(cut.memory,s)
                apu=lambda bus:[(at,value)for at,value in bus.joint_io_writes if 0x4000<=at<=0x4017]
                assert apu(direct.memory)==apu(cut.memory)
                counts[str(busy)]+=1
        finally:CPU.watch=watch
    CPU.watch=CPU.recorder=None;m=T.Q.P.start(image,'DARKWING DUCK');T.N.put(m,XgAudioCharacter=255)
    CPU.watch=watch
    try:
        for _ in range(4):T.normal_nmi(m)
    finally:CPU.watch=None
    assert seen and mismatches and counts['1']==counts['255']==len(seen)
    assert {key[3]for key in seen}=={6,7}
    return dict(passed=True,unique_PC_SP_mode_maps_I_states=len(seen),cases=dict(counts),minimum_SP=minimum,
        reached_PC=sorted({pc for tag,pc,sp,mode,physical,logical,i in seen}),
        physical_logical_C_mismatches=[dict(tag=tag,PC=pc,physical=physical,logical=logical,cases=count)for(tag,pc,physical,logical),count in sorted(mismatches.items())],
        source160_helper4_JZpImage14_all14callerZP_0304_SMC_mixers_banks_live_stack_AXYP_SP_exact=True,
        complete_outer_NMI_resume_and_ordered_APU_equal=True,
        scope='Registered busy-NMI admission with NmiDisable1/255 at reached new E20/loan heads for actual Init/Play. No nested normal-NMI or arbitrary stack/RAM claim.')


def main():
    raw=C.parent();image=C.compose(raw);assert C.H(image)==R.PIN
    old=R.OUT.read_bytes();q=json.loads(old)
    assert q['passed']and q['source_review_complete']and q['writer_stopped']
    for name,h in q['bindings'].items():assert C.H((C.ROOT/name).read_bytes())==h
    q['pre_busy_checkpoint']=dict(SHA256=C.H(old),bindings=q['bindings'],source_review_complete=True)
    q.update(passed=False,source_review_complete=False,writer_stopped=False)
    q['bindings'][SELF.relative_to(C.ROOT).as_posix()]=SHA
    def save():R.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi),patch.object(B,'C',C):
            q['stages']['busy_NMI_new_bridge']=check(image)
        assert all(C.H((C.ROOT/name).read_bytes())==h for name,h in q['bindings'].items())
        q['source_unchanged']=True;q['verified_bindings_at_end']=len(q['bindings'])
        q['passed']=all(row['passed']for row in q['stages'].values());q['source_review_complete']=len(q['stages'])==10;q['writer_stopped']=True
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.watch=CPU.recorder=None
    save();print('DW_V3_BUSY '+json.dumps(dict(passed=q['passed'],complete=q['source_review_complete'],SHA256=C.H(R.OUT.read_bytes()),bindings=len(q['bindings']),writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
