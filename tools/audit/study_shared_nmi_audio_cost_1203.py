"""Read-only mapped instruction/call cost study on current parser candidate.

Actual menu/Start worlds and one genuine busy Main cut are used. No ROM,
receipt, capture, forced game-state field, or emulator is written/launched.
Instruction counts exclude hardware DMA stalls and asynchronous IRQ timing.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_parser_batch_1203 as B
import compose_shared_parser_current_1203 as Current

T, Shared = B.T, B.Shared
H = lambda data: sha256(data).hexdigest()


def profile(raw, names=('HULK HOGAN','FF FIGHTER','SONIC','PRINCE PERSIA','MARIO')):
    raw = bytes(raw)
    if H(raw) == Current.PARENT:
        raw = Current.compose(raw)
    assert H(raw) == Current.CANDIDATE
    active = False
    records = []

    class Spy(T.AuditCPU):
        def step(self):
            nonlocal active
            p = T.point(self)
            if self.pc == 0xE33C and p[0] in (0xF7,0xF8,0xFD,0xFF):
                assert not active, 'No fabricated nested NMI'
                active = True
                self.cost_start = self.processorCycles
                self.correct_DEC = 0
                self.calls = Counter();self.inclusive = Counter();self.exclusive = Counter()
                self.pages = Counter();self.heads = Counter();self.frames = [];self.nonlocal_exits=[]
                self.sample_mode = 'busy' if list.__getitem__(self.memory,0x139)&128 else 'normal'
            if not active:
                return super().step()
            now = self.processorCycles+3*self.correct_DEC
            while self.frames and (self.pc,self.sp) == self.frames[-1]['stop']:
                frame = self.frames.pop()
                elapsed = now-frame['start']
                self.inclusive[frame['entry']] += elapsed
                self.exclusive[frame['entry']] += elapsed-frame['children']
                if self.frames:
                    self.frames[-1]['children'] += elapsed
            opcode = self.memory[self.pc]
            before = self.processorCycles
            return_frame = None
            if opcode == 0x20:
                # Instruction operands come from the actual mapped bus, not
                # the backing-list snapshot used for non-I/O RAM comparison.
                target = self.memory[self.pc+1]+256*self.memory[self.pc+2]
                return_frame = dict(stop=(self.pc+3,self.sp),start=now,children=0,target=target)
            result = super().step()
            delta = self.processorCycles-before+(3 if opcode==0xCE else 0)
            self.correct_DEC += opcode==0xCE
            self.pages[p[0],p[1]&0xFFE0] += delta
            self.heads[p] += delta
            if return_frame is not None:
                assert self.pc == return_frame['target'], ('Live JSR target',p,self.pc,return_frame)
                return_frame['entry'] = T.point(self)
                self.frames.append(return_frame)
                self.calls[return_frame['entry']] += 1
            if opcode == 0x40:
                # Existing owning-family atomic epilogues deliberately
                # discard the outer AudioUpdate return and JMP ExitNMI.
                # Retain that real ancestry explicitly, rather than invent
                # an RTS or omit its remaining cost.
                now = self.processorCycles+3*self.correct_DEC
                while self.frames:
                    frame=self.frames.pop();elapsed=now-frame['start']
                    self.inclusive[frame['entry']]+=elapsed
                    self.exclusive[frame['entry']]+=elapsed-frame['children']
                    self.nonlocal_exits.append(frame['entry'])
                    if self.frames:self.frames[-1]['children']+=elapsed
                elapsed = self.processorCycles-self.cost_start+3*self.correct_DEC
                assert elapsed == sum(self.pages.values())
                records.append(dict(mode=self.sample_mode,cycles=elapsed,
                    DECabs=self.correct_DEC,calls=self.calls,inclusive=self.inclusive,
                    exclusive=self.exclusive,pages=self.pages,heads=self.heads,
                    nonlocal_exits=self.nonlocal_exits))
                active = False
            return result

    class BusyCut(B.JointTrace):
        def run(self, cpu, stop):
            self.busy = None
            for _ in range(2500000):
                if (cpu.pc,cpu.sp) == stop:
                    cpu.memory.joint_last_Main = T.regs(cpu)
                    return
                if self.busy is None and T.point(cpu)==(0x82,0xA6FC) and not cpu.p&1:
                    self.busy = Shared.clone(cpu)
                cpu.step()
            raise AssertionError('Busy cut bound')

    def top(counter, count=16):
        return [dict(tag=f'{tag&255:02X}' if tag>=0 else str(tag),PC=f'{pc:04X}',cycles=value)
                for (tag,pc),value in counter.most_common(count)]

    rows=[]
    with T.context(),patch.object(T.N,'NesMPU',Spy):
        for name in names:
            memory = T.Q.P.start(raw,name)
            records.clear()
            trace = BusyCut()
            for index,pad in enumerate((0,0,1,1)):
                T.B.main_step(memory,pad,trace if index==0 else T.Trace())
            assert trace.busy is not None and list.__getitem__(trace.busy.memory,0x139)==255
            cpu = trace.busy
            resume=cpu.pc,cpu.sp
            cpu.nmi()
            for _ in range(1000000):
                if (cpu.pc,cpu.sp)==resume:
                    break
                cpu.step()
            else:
                raise AssertionError('Genuine busy NMI bound')
            phases={}
            for mode in ('normal','busy'):
                selected=[r for r in records if r['mode']==mode]
                assert len(selected)==(4 if mode=='normal' else 1),(name,mode,len(selected))
                calls=Counter();inclusive=Counter();exclusive=Counter();pages=Counter()
                for r in selected:
                    calls.update(r['calls']);inclusive.update(r['inclusive'])
                    exclusive.update(r['exclusive']);pages.update(r['pages'])
                phases[mode]=dict(samples=len(selected),cycles=[r['cycles']for r in selected],
                    top_inclusive_calls=[dict(tag=f'{tag&255:02X}'if tag>=0 else str(tag),
                        PC=f'{pc:04X}',calls=calls[tag,pc],cycles=value,
                        exclusive=exclusive[tag,pc])for(tag,pc),value in inclusive.most_common(18)],
                    top_32B_regions=top(pages))
            row=dict(name=name,raw=T.N.get(memory,'SelectedCharacter'),phases=phases)
            rows.append(row)
            print('SHARED_NMI_PROFILE '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,source_CPU_only=True,Mesen=False,ROM_files=0,
        ROM_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),rows=rows,
        hardware_DMA_and_asynchronous_IRQ_cycles_excluded=True,
        actual_mapped_entries_live_JSR_operands_and_return_PC_SP_or_explicit_nonlocal_RTI=True,
        native_lag_counts_not_measured=True,DECabs_model3_hardware6_corrected=True)


if __name__=='__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    result=profile(T.ROM.read_bytes())
    print('SHARED_NMI_PROFILE_COMPLETE '+json.dumps(dict(passed=result['passed'],
        ROM_SHA256=result['ROM_SHA256'],source_SHA256=result['source_SHA256'],
        names=[r['name']for r in result['rows']],source_CPU_only=True,Mesen=False),separators=(',',':')),flush=True)
