"""Analytical controller-loop feasibility only; generate no replacement code.

No assembler, patched executable, changed game state, ROM or emulator is used.
The tables enumerate the documented 6502 bus cycles of the two loop shapes.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json

H=lambda b:sha256(b).hexdigest()


def timeline(indexed):
    clock=23 # unchanged post-DMA mask8 + sentinel/strobe15
    reads=[];writes=[];dummy=[]
    for bit in range(8):
        if indexed:clock+=2 # LDX#2 each outer iteration
        for port in(0x4017,0x4016):
            clock+=4;reads.append((port,clock)) # LDA abs or noncrossing abs,X
            clock+=4 # AND#3,CMP#1
            address=0xdd if port==0x4017 else 0xdc
            if indexed or port==0x4017:
                dummy.append((0xdb if indexed else 0xdd,clock+3))
                writes.extend(((address,clock+5),(address,clock+6)))
                clock+=6 # ROL zp,X: dummy base read, read, write old/write new
            else:
                writes.extend(((address,clock+4),(address,clock+5)))
                clock+=5 # ROL zp
            if indexed:
                clock+=2 # DEX:2->1 or1->0
                clock+=3 # BPL+0 always taken, no page crossing
                clock+=3 if port==0x4017 else 2 # BNE inner
        clock+=3 if bit<7 else 2 # BCC outer, sentinel DC initialized1
    return dict(reads=reads,writes=writes,dummy_RAM_reads=dummy,
                through_last_BCC=clock,loop_cycles=clock-23)


def run(output):
    old,new=timeline(False),timeline(True)
    assert [p for p,t in old['reads']]==[p for p,t in new['reads']]==[0x4017,0x4016]*8
    assert old['loop_cycles']==239 and new['loop_cycles']==383
    assert new['loop_cycles']-old['loop_cycles']==144
    assert new['reads'][0][1]-old['reads'][0][1]==2
    assert all(t&1 for p,t in old['reads']+new['reads'])
    assert sorted({b[1]-a[1]for a,b in zip(old['reads'],old['reads'][1:])})==[14,16]
    assert sorted({b[1]-a[1]for a,b in zip(new['reads'],new['reads'][1:])})==[22,26]
    assert all(p<0x100 for p,t in new['dummy_RAM_reads'])
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['DMA_funding_controller_cycle_analysis_1221']=dict(
        source_only=True,no_patch=True,ROM_files=0,Mesen=False,no_replacement_code_generated=True,
        harness_SHA256=H(Path(__file__).read_bytes()),
        original20B_loop='LDA4017/AND3/CMP1/ROLDD,X; LDA4016/AND3/CMP1/ROLDC; BCC outer',
        proposed18B_loop='outer LDX2; inner LDA4015,X/AND3/CMP1/ROLDB,X/DEX/BPL+0/BNE inner; BCC outer',
        old=old,proposed=new,normal_cost_after_mask=144,space_reduction=2,
        rotation_composition='At X2/1, DB+X is DD/DC. Each port retains the same LDA/AND3/CMP1/ROL sequence on the same operand in the same order. Added LDX/DEX/BPL/BNE do not change C/V/A/Y. This is an instruction-level algebraic observation, not an executed replacement or permutation test.',
        AXCVY_result='Eight identical ordered reads per port. A=last4016 AND3, X0, Y unchanged, C1 from the original DC=1 sentinel, V untouched. Old NZ=final DC; proposed NZ=DEX0. The actual E3D2 LDA0725 kills both NZ.',
        absolute_X_reads='4015+X with X2/1 gives4017/4016 without a page crossing: one peripheral data read each, no preliminary/dummy401x read. ROLDB,X adds dummy read of plain ZP RAM DB; its two writes remain DD then DC.',
        ordinary_DMA_phase='Retaining DMA leaves all sixteen data reads on the old GET parity: first +2 cycles, later intervals22/26 rather than14/16. First read29 and last387 CPU cycles after DMA, versus27/251. Entry DMA-skip branch is before the retained DMA and cannot change its post-DMA phase.',
        DMC_scope='Analytical no-extra-dummy-read/even-spacing evidence only. Shortest NTSC DMC byte interval is8*54=432 cycles; proposed DMA-to-last-read387 is below it before steals. The source MPU has no DMC DMA engine, odd OAM-tail collisions or hardware readback; this is not native DMC qualification. Skipped DMA has no phase anchor and requires a typed DMC-off lifetime.',
        references=['https://www.nesdev.org/wiki/Controller_Reading','https://www.nesdev.org/wiki/Controller_reading_code','https://www.nesdev.org/wiki/DMA','https://www.nesdev.org/wiki/PPU_registers'])
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CONTROLLER_CYCLE_ANALYSIS','old',old['loop_cycles'],'proposed',new['loop_cycles'],'delta144','last-read387',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    run(p.parse_args().output)
