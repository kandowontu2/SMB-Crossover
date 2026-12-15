"""Actual five-stage source, remount and temporary-code retirement census."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import compose_prince_byte_restore_1215 as Change
import qualify_prince_byte_restore_isr_1215 as ISR

Base,T,N,Cold=ISR.Base,ISR.T,ISR.N,ISR.Cold
Mount=ISR.Mount


class Bus(Base.Bus):
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if getattr(self,'life_armed',False)and isinstance(at,int)and self.private_offset(at)in range(254):
            if self.ram[2][Mount.CONFIG_INDEX&8191]==32 and self.prince_point in((2,Mount.DATA_OP),(2,Mount.DATA_OP+2)):
                mode=self.ram[2][Mount.DATA_OP&8191]
                key='verify'if mode==0xd1 else'copy_compare'
                self.life_mount_reads[key][at&8191]+=1
        return value
    def __setitem__(self,at,value):
        if getattr(self,'life_armed',False)and isinstance(at,int):
            off=self.private_offset(at)
            if off is not None and off<254 and self.ram[2][Mount.CONFIG_INDEX&8191]==32 and self.prince_point==(2,Mount.DATA_OP):
                assert self.ram[2][Mount.DATA_OP&8191]==0x91
                self.life_mount_writes[off]+=1
            mon=Cold.monitor
            if off is not None and 0x26a<=off<0x2ba and mon and mon.active and mon.active['index']==2:
                self.life_helper_retired=True;self.life_helper_overwrites.add(off)
        return super().__setitem__(at,value)


def run(output):
    raw=T.ROM.read_bytes();assert Change.H(raw)==Change.Build.C.INSTALLED
    image=Change.compose(raw);info=Change.inspect(image);model_seen=[];parent_actor=[];candidate_actor=[]
    def actor_instruction(c):
        size,text=Disassembler(c).instruction_at(c.pc)
        return c.pc,bytes(c.memory[c.pc+i]for i in range(size)).hex()
    class ParentCapture(Base.CPU):
        def step(self):
            mon=Cold.monitor
            if mon and len(mon.completed)==4 and self.memory.rawtags[2]==2 and 0xc26a<=self.pc<0xc2ba:
                parent_actor.append(actor_instruction(self))
            return super().step()
    with patch.object(Base,'CPU',ParentCapture),patch.object(Base.Change,'inspect',Change.inspect):
        parent_model,parent_cold=Base.cold(raw)
    class Capture(Base.CPU):
        def step(self):
            m=self.memory;mon=Cold.monitor
            if mon and m.rawtags[2]==2:
                if self.pc==0xc100 and not mon.completed and not getattr(m,'life_armed',False):
                    m.life_armed=True;m.life_helper_retired=False;m.life_helper_overwrites=set()
                    m.life_mount_writes=Counter();m.life_mount_reads={'verify':Counter(),'copy_compare':Counter()}
                    m.life_helper_heads=Counter();m.life_restored_actor_heads=Counter();m.life_decoders=[];m.life_stage_entries=[];model_seen.append(m)
                if getattr(m,'life_armed',False):
                    if 0xc26a<=self.pc<0xc2ba:
                        if m.life_helper_retired:
                            # This address range is intentionally reused by
                            # restored actor code (C2B1 is actually reached).
                            # It may execute only once all state has decoded,
                            # with the original initialized actor code/SMC.
                            # Compare against the genuine parent constructor,
                            # not the initial state image: C2B4's operand is
                            # deliberately changed by the native initializer.
                            assert len(mon.completed)==4 and mon.active is None
                            assert m.life_helper_overwrites==set(range(0x26a,0x2ba))
                            instruction=actor_instruction(self);at=len(candidate_actor)
                            assert at<len(parent_actor)and instruction==parent_actor[at],('Restored initialized actor instruction',at,instruction,parent_actor[at:at+1])
                            candidate_actor.append(instruction)
                            m.life_restored_actor_heads[self.pc]+=1
                        else:
                            assert mon.active and mon.active['index']in(0,3,1)
                            m.life_helper_heads[self.pc]+=1
                    if self.pc==Mount.MOVE(0xc130)and len(mon.completed)<4:m.life_stage_entries.append(self.y)
                    if self.pc==0xc000:
                        m.life_decoders.append(Change.P.ORDER[len(mon.completed)])
                        if len(mon.completed)==3:
                            assert m.life_mount_writes==Counter({i:1 for i in range(254)})
                            assert m.life_mount_reads['copy_compare']==Counter({i:1 for i in range(254)})
                            assert m.life_mount_reads['verify']==Counter({i:2 for i in range(254)})
                            assert all(m.ram[2][i]==value for i,value in enumerate(Change.P.NEW)if i not in(0xaa,0xab,0xec,0xed)), 'Exact remounted instructions'
            return super().step()
    # Exact mounted instruction bytes are checked separately from the four
    # mutable input/count fields configured by the last Stage.
    with patch.object(Base,'CPU',Capture),patch.object(Base,'Bus',Bus),patch.object(Base,'Transport',ISR.Transport),\
         patch.object(Base.Change,'inspect',Change.inspect),patch.object(Cold.C,'compatibility',Change.Build.compatibility):
        model,cold=Base.cold(image)
    assert len(model_seen)==1 and model is model_seen[0]
    assert model.life_stage_entries==[0,24,8,32,16]and model.life_decoders==[0,3,1,2],('Stage/decoder entries',model.life_stage_entries,model.life_decoders)
    assert model.life_helper_retired and model.life_helper_overwrites==set(range(0x26a,0x2ba))
    assert candidate_actor==parent_actor and parent_actor
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),
        stages=model.life_stage_entries,decoders=model.life_decoders,remount_bytes=254,
        each_remount_byte_store=1,each_remount_byte_immediate_compare=1,each_remount_byte_independent_reread_compare=2,
        helper_fetched_heads=len(model.life_helper_heads),helper_instructions=sum(model.life_helper_heads.values()),
        helper_bytes_overwritten_after_retirement=len(model.life_helper_overwrites),no_retired_helper_execution=True,
        restored_actor_heads=dict(model.life_restored_actor_heads),restored_actor_instructions_and_operands_exact=True,
        restored_actor_trace=parent_actor,restored_actor_trace_SHA256=Change.H(json.dumps(parent_actor,separators=(',',':')).encode()),
        last_state_source_half_open=[0xc300,0xc300+1268],preserved_metadata_start=0xc800,
        exact_final_source_bytes=True,no_unread_input_overwritten=cold['no_unread_input_overwritten'],
        full_cold_cycles=cold['total_source_CPU_cycles'],
        scope='Genuine current archive/menu/Start full cold constructor. All254 remount bytes are stored, immediately compared, independently reread and compared twice before final state decoder. First3 byte streams honor C2C0 wrap and monitored unread-input alias checks. Final original decoder executes only belowC100 and overwrites all80 helper bytes after last helper use. The addresses are subsequently reused by original actor code and mutable actor variables: reached C2B1 onward is permitted only after all4 outputs complete, every helper byte was overwritten, and every fetched instruction/operand (including original native SMC) matches the complete genuine parent constructor trace. No temporary helper instructions execute after retirement. Existing verified512B bootstrap contains the helper; no new storage lease.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Prince_byte_lifetime_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('PRINCE_BYTE_LIFETIME_PASSED',q,flush=True);return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
