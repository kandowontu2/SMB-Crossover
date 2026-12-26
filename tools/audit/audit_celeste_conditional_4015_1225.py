"""Exact candidate conditional-enable window and I0 IRQ/race witnesses.

No song/frame schedule, emulator or ROM output. Functional DMC state is taken
from the frozen full-call qualifier; NMI phase remains a native admission gate.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_celeste_dmc_entry_1225 as Q
import study_card_music_bpl_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
KEY='EB8C_Celeste_conditional_4015_race_1225'
H=lambda b:sha256(b).hexdigest()


def witness(image,obj,remaining,cut=None):
    m=Q.Bus(image,obj['revised_banks']);m.tags=[254,133,6,253];m.pc=0xdb1d
    m.enabled=0;m.remaining=remaining;m.period=m.timer=54;m.base[0x4010]=15;m.base[0x4012]=224;m.base[0x4013]=3
    if remaining:m.pending=4;m.ptr=0xf800
    else:
        # Bytesstatus0whilethelastbyte/outputstilldrains islegitimate.
        m.buffer=0x55;m.shift=15;m.bits=4;m.silence=False;m.timer=1
    c=Q.NesMPU(memory=m,pc=0xdb1d);c.a,c.x,c.y,c.p,c.sp=73,37,91,0x30,208
    m.events=[];m.starts=0;injected=False;heads=[];irqcycles=0
    for _ in range(8):
        if c.pc==0xdb29:break
        m.pc=c.pc;heads.append(c.pc)
        if cut==c.pc:
            before=(c.a,c.x,c.y,c.p,c.sp,c.pc);start=c.processorCycles
            m.irq_push=True;c.irq();m.irq_push=False;assert c.pc==0x8000
            for _ in range(50):
                m.pc=c.pc;old=c.processorCycles;c.step();m.advance(c.processorCycles-old)
                if(c.pc,c.sp)==(before[-1],before[-2]):break
            else:raise AssertionError('IRQbound')
            assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==before
            irqcycles=c.processorCycles-start;injected=True;m.pc=c.pc
        old=c.processorCycles;c.step();m.advance(c.processorCycles-old)
    assert c.pc==0xdb29 and(c.x,c.y,c.sp)==(37,91,208)
    if cut is not None:assert injected
    read=[e for e in m.events if e[1]==0x4015 and e[3]=='read']
    writes=[e for e in m.events if e[1]==0x4015 and e[3]=='write']
    assert len(read)==1
    read_bit=bool(read[0][2]&16)
    assert m.starts==0
    if read_bit:
        assert not writes and m.remaining<=remaining
    else:
        assert len(writes)==1 and writes[0][2]==15 and m.enabled==15 and m.remaining==0
        assert m.buffer is not None or not m.silence,'Constant0FmustnotclearalreadybufferedDMCoutput'
    assert all(not e[2]&16 for e in writes)
    return dict(input_bytes_remaining=remaining,IRQ_cut=cut,executed_heads=heads,read_status=read[0][2],
        constant_enable_writes=[e[2]for e in writes],remaining_after=m.remaining,DMC_starts=0,
        IRQ_CPU_cycles=irqcycles,output_still_draining=m.buffer is not None or not m.silence,
        read1_then_autonomous_finish=read_bit and remaining==1 and m.remaining==0)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Q.P.PIN
    obj=Q.P.program(raw);records,_=Q.P.local_records(raw);image=Q.P.apply(raw,records)
    assert obj['host'][0x1d:0x29]==bytes.fromhex('ad15402910d005a90f8d1540')
    rows=[]
    for remaining in(0,1,2):
        rows.append(witness(image,obj,remaining))
        for cut in((0xdb1d,0xdb20,0xdb22,0xdb24,0xdb26)if not remaining else(0xdb1d,0xdb20,0xdb22)):
            rows.append(witness(image,obj,remaining,cut))
    body=raw[Q.P.off(126,0x8000):Q.P.off(126,0x8000)+68]
    assert H(body)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    q=dict(source_only=True,passed=True,Mesen=False,ROM_files=0,new_allocation=False,source_SHA256=H(Path(__file__).read_bytes()),
        parent_SHA256=Q.P.PIN,candidate_SHA256=H(image),plan_source_SHA256=H(Path(Q.P.__file__).read_bytes()),
        model_source_SHA256=H(Path(Q.__file__).read_bytes()),conditional_hex=obj['host'][0x1d:0x29].hex(),cases=rows,
        I0_IRQ_source_SHA256=H(body),actual_fixed_IRQ_has_no_4010_4015_or_PRG_mapper_writer=True,
        initial_model_correction='IRQbeforeLDAcancompleteonependingbytebeforeread, sovalidationusesactualreadbitratherthaninitialremaining. NoDMCstartorwrongcodebranchwasobserved.',
        scope='Isolatedactual12Bconditionalcode withfunctionalDMCbytesstatus, bufferedoutput andautonomousfetchcompletion. Read1skipcoversfinishbetweenreadandbranch; read0constant0Fdoesnotrestartorclearbuffer. ActualI0fixedIRQexecutedateveryreachedinstructionhead.',
        nonnested_NMI_proven=False,NMI_phase_scope='Currentnative512windowdepthmax1supportsobservedrouteonly. NoPPUCTRLtoggle/lockfieldoruniversalphaseclaim.')
    with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('CELESTE_CONDITIONAL_4015',len(rows),H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
