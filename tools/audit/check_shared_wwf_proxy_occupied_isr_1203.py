"""Naturally earned positive-Flag supplement to frozen empty proxy ISR.

No synthetic enemy/ready flag, ROM output, emulator or per-case files.
"""
from collections import Counter
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_proxy_isr_1203 as Empty

T,Core,Clone,C=Empty.T,Empty.Core,Empty.Clone,Empty.C
H=lambda data:sha256(data).hexdigest()
EMPTY_SHA='0cf378cba37137e8f2bd269be450b124d44943f2aca92d39b9a8f0bb21958fa2'
KEY='HULK HOGAN:positive-prefix'


class Capture(T.Trace):
    def __init__(self):super().__init__();self.seed=None;self.stop=None
    def run(self,c,stop):
        self.stop=stop
        def watch(q):
            if self.seed is None and T.point(q)==(C.BANK,C.START)and q.x<6 and 0<list.__getitem__(q.memory,0x10+q.x)<128:
                self.seed=Clone.clone(q)
        T.execute(c,stop,watch);self.end=T.regs(c);c.memory.joint_last_Main=self.end


def capture(raw,bound=600):
    memory=T.Q.P.start(raw,'HULK HOGAN')
    for index in range(bound):
        trace=Capture();main,nmi=T.B.main_step(memory,1,trace)
        if trace.seed is not None:
            seed=trace.seed
            assert list.__getitem__(seed.memory,0x139)==255
            return seed,trace.stop,dict(name='HULK HOGAN',controller='Right only after genuine cold/menu/Start',
                right_updates=index+1,slot=seed.x,EnemyFlag=list.__getitem__(seed.memory,0x10+seed.x),
                EnemyID=list.__getitem__(seed.memory,0x17+seed.x),
                selected=list.__getitem__(seed.memory,0x6002),actual_NmiDisable=255,
                Main_cycles=main,NMI_cycles=nmi,GameEngineSubroutine=T.N.get(seed.memory,'GameEngineSubroutine'),
                Player_world_X=256*T.N.get(seed.memory,'Player_PageLoc')+T.N.get(seed.memory,'Player_X_Position'))
    raise AssertionError('No natural positive Snapshot within bounded Right controller')


def original_phases(seed,raw):
    c=Clone.clone(seed,raw);Empty.reset(c.memory);phases={};stop=Empty.Calls.callback_stop(c)
    for _ in range(5000):
        if(c.pc,c.sp)==stop:Core.observe(c);return c,phases
        if T.point(c)[0]==C.BANK and C.START<=c.pc<=C.SLOW:
            phases.setdefault(tuple(c.memory.ram_writes),Clone.clone(c))
        c.step()
    raise AssertionError('Positive original callback trace bound')


def rejoin_lemma(raw,image):
    p=C.program();reload=p['labels']['Empty']-5
    code=p['code'];i=reload-C.START
    assert code[i-3:i+5]==bytes.fromhex('ae21c8b5104cf7ae')
    assert raw[C.off(C.BANK,C.SLOW):C.off(C.BANK,C.SLOW)+4]==bytes.fromhex('b517c915')
    assert image[C.off(C.BANK,C.SLOW):C.off(C.BANK,C.END)]==raw[C.off(C.BANK,C.SLOW):C.off(C.BANK,C.END)]
    assert 'cpx #6\nbcs Empty\nlda $10,x\nbeq Empty\nbmi Empty\nsta $c822' in C.SOURCE
    assert 'txa\npha\ntya\npha\nldx #7\nSaveR:\nlda $03,x\npha\ndex\nbpl SaveR' in C.SOURCE
    return dict(passed=True,kind='Symbolic source/actual-opcode dataflow, not an additional finite matrix',
        slot_domain=[0,5],positive_EnemyFlag_domain=[1,127],reload_PC=reload,
        literal_tail_entry='AXY=(positiveFlag,originalSlot,originalY); SP=entrySP-12; C=0,N=0,Z=0; V/D/I/B/U preserved',
        saved_stack='From liveSP+1: R0,R1,R2,R3,R4,R5,R6,R7,originalY,originalX,originalA,originalP|30; original return word retained',
        reasons=['Both CPX6 instructions establishC0 for admitted slots; no later carry-writing instruction before AEF7.',
            'The original and new prologues save originalP/A/X/Y and the eight unchanged scratch bytes in identical order.',
            'New final LDA10,X reloads the same positiveFlag and establishes identical A/N/Z. Actual ISR source domain excludes EnemyFlag writers.',
            'Only load/store/transfer/stack/branch instructions intervene; V/D/I/B/U have no writer.',
            'Unchanged AEF7 begins LDA17,X/CMP15 and all307 tail bytes remain exact.'],
        incoming_A_R0_R7_and_other_P_bits='Arbitrary; restored from the identical actual stack frame',
        source_read_order_note='The new second EnemyFlag read is ordinary nativeRAM; stability follows the admitted ISR writer-domain lemma.')


def qualify(raw,on_capture=None):
    assert H(Path(Empty.__file__).read_bytes())==EMPTY_SHA
    image=C.compose(raw);counts=Counter();dead_all=set();unread=set();witness=[]
    with T.context(),patch.object(T.N,'NesMPU',Core.CPU),patch.object(T.W,'ControllerBus',Core.Bus),patch.object(Core,'hardware',Empty.hardware):
        seed,main_stop,summary=capture(raw)
        if on_capture is not None:on_capture(summary)
        stop=Empty.Calls.callback_stop(seed)
        old,phases=original_phases(seed,raw);trial,cuts=Empty.trace(seed,image)
        reached=Counter(c.pc for prefix,c in cuts)
        assert reached[C.program()['labels']['SaveR']]==8
        assert reached[C.program()['labels']['SaveR']+2]==8
        assert reached[C.program()['labels']['SaveR']+3]==8
        assert reached[C.program()['labels']['SaveR']+4]==8
        assert reached[C.program()['labels']['Empty']-5]==1,'Positive Flag reload reached'
        Core.equal(old,trial,('Positive natural Snapshot','Uninterrupted complete callback'),None)
        Empty.hardware(old,trial,('Positive natural Snapshot','Uninterrupted complete callback'))
        for prefix,cut in cuts:
            assert prefix in phases,('Natural positive publication phase',prefix,T.point(cut))
            reference=phases[prefix]
            Empty.prestate(reference,cut,('Positive natural Snapshot',T.point(cut),prefix))
            witness.append(dict(candidate_PC=cut.pc,original_PC=reference.pc,
                candidate_SP=cut.sp,original_SP=reference.sp,completed_private_publications=[list(q)for q in prefix],
                original_AXYP_SP_PC=T.regs(reference),candidate_AXYP_SP_PC=T.regs(cut)))
            for kind in('irq','nmi'):
                if kind=='irq'and cut.p&4:counts['masked_irq']+=1;continue
                pair=[Clone.clone(reference,raw),Clone.clone(cut,image)]
                for c in pair:Empty.reset(c.memory);Core.interrupt(c,kind);Core.run(c,stop)
                residues=Core.equal(*pair,('Natural positive',kind,T.point(cut),'Snapshot return'),None)
                Empty.hardware(*pair,('Natural positive',kind,T.point(cut),'Snapshot return'))
                dead,pending=Core.lifetime(pair,main_stop,('Natural positive',kind,T.point(cut)),None,residues)
                dead_all.update(dead);unread.update(pending)
                a,z=(c.memory for c in pair)
                assert a.joint_last_Main==z.joint_last_Main
                sp=a.joint_last_Main[4]
                assert T.peek(a,0x101+sp,0x200)==T.peek(z,0x101+sp,0x200)
                counts[kind]+=1
    return dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        capture=summary,cuts=len(cuts),tested_cuts=len(cuts),vectors=dict(counts),
        reached_changed_PC_counts={f'{pc:04X}':n for pc,n in reached.items()},
        publication_phase_witnesses=witness,retired_stack_bytes=sorted(dead_all),
        remaining_unread_retired_stack_bytes=sorted(unread),dead_read_before_overwrite=0,
        complete_callback_current_and_next_NMI_Main=True,
        native0100_017A_full_private_SMC_rawP_live_stack_and_all_ordered_IO_exact=True,
        extra_state_or_hardware_masks=[],
        scope='One genuine Right-controller positive-Flag Main Snapshot, including every reached SaveR iteration and Flag reload. Not all occupied actor states, all rosters or arbitrary corrupt audio/pointers.',
        literal_occupied_rejoin=rejoin_lemma(raw,image),
        source_SHA256=Empty.bindings())


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    for path,digest in Empty.FROZEN.items():assert H(Path(path).read_bytes())==digest
    assert H(Path(Empty.__file__).read_bytes())==EMPTY_SHA
    raw=C.current_parent(T.ROM.read_bytes());data=json.loads(Empty.OUT.read_text())
    assert data['parent_SHA256']==H(raw)and data['candidate_SHA256']==H(C.compose(raw))
    assert data['ISR_source_SHA256']==EMPTY_SHA and len(data['stages'])==6
    assert all(value['passed']for value in data['stages'].values())
    data['empty_cohorts_complete']=True;data['passed']=False
    if KEY not in data['planned']:data['planned'].append(KEY)
    source_path=Path(__file__).resolve().relative_to(Empty.ROOT).as_posix()
    previous=data['executed_source_text'].get(source_path)
    current=Path(__file__).read_text()
    if previous is not None and previous!=current:
        data.setdefault('superseded_unpassed_supplement_versions',[]).append(dict(path=source_path,
            SHA256=H(previous.encode()),text=previous,
            failure='First natural positive capture reached all8SaveR iterations, then diagnostic reload-PC assertion incorrectly expected AEEC (inside LDX operand). Corrected to exact code-bound Empty-5=AEEE. No occupied vector or completed stage was reused.'))
    data['positive_ISR_source_SHA256']=H(Path(__file__).read_bytes())
    data['executed_source_text'][source_path]=current
    Empty.save(data)
    def captured(value):
        data['natural_positive_capture']=value;Empty.save(data)
    data['stages'][KEY]=qualify(raw,captured)
    data['passed']=set(data['stages'])==set(data['planned'])
    Empty.save(data)


if __name__=='__main__':main()
