"""Source-only Sonic activation/snapshot proof; one optional aggregate output.

All constructors use the compiled menu/Select/Start route. Runtime code and
complete cookies are the only normalized state. No status/footer/SP mask is
permitted. Snapshot write differences are explicitly the intended copy edit.
"""
import argparse
import ast
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import pickle
from random import Random
from unittest.mock import patch

from py65.devices.mpu6502 import MPU

import compose_shared_sonic_snapshot_activation_1202 as C
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as Shared

N,W,B = J.N,J.W,J.B
ROOT = Path(__file__).resolve().parents[2]
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
RAM_EDITS = ((3,0x1CC7,C.EDITS[0][2],C.EDITS[0][3]),
             (3,0x1F18,C.EDITS[1][2],C.EDITS[1][3]),
             (2,0x1A10,C.EDITS[2][2],C.EDITS[2][3]),
             (2,0x1A88,C.EDITS[3][2],C.EDITS[3][3]))
NAMES = ('SONIC','SUPER SONIC','MARIO','BASS','HULK HOGAN','FF FIGHTER','PRINCE PERSIA','MINI MARIO')
PHASES = (('idle',0,4),('Right',1,6),('Right+A',129,4),('release',0,4),
          ('B+Right',65,3),('Down',4,3),('A',128,3),('Up',8,2))


def parent(raw=None):
    raw=ROM.read_bytes() if raw is None else bytes(raw)
    if C.H(raw)==C.CANDIDATE:raw=C.inverse(raw)
    assert C.H(raw)==C.PARENT
    return raw


def run(cpu,stop,bound=3000000):
    for _ in range(bound):
        if (cpu.pc,cpu.sp)==stop:
            cpu.memory.joint_last_Main=(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc)
            return
        cpu.step()
    raise AssertionError(('Sonic proof bound',J.Scan.failure_cpu(cpu)))


def primitive(raw):
    """AllP, arbitrary values; the constructor and first real snapshot."""
    image=C.compose(raw)
    parts=((0xA000,C.kernel(raw)),(0xD000,C.page(raw,328)),
           (0xD400,C.page(raw,333)),(0xD800,C.page(raw,334)))
    edits=((0xBCC7,C.SYNC_LOOP),(0xBF18,bytes.fromhex('2029da')),
           (0xDA10,C.FIRST+C.SYNC),(0xDA88,C.SECOND))
    rng=Random(1202);times=set();sync_times=set();restore_times=set()
    def execute(mem,pc,stop,flags):
        c=MPU(memory=mem,pc=pc)
        c.a,c.x,c.y,c.p,c.sp=0x86,255,255,flags,224
        c.stPushWord(0xBDBA if pc==0xBF16 else 0x5AFF)
        for _ in range(5000):
            if (c.pc,c.sp)==stop:return c
            opcode=mem[c.pc]
            assert opcode not in J.Strict.KIL and c.disassemble[opcode][0]!='???'
            c.step()
        raise AssertionError(('Primitive bound',hex(c.pc)))
    regs=lambda c:(c.a,c.x,c.y,c.p,c.sp,c.pc)
    for flags in range(256):
        old=[0]*65536
        for at,data in parts:old[at:at+len(data)]=data
        live=bytes(rng.randrange(256) for _ in range(180))
        old[0xC000:0xC0B4]=live
        old[0xC200:0xC2B8]=bytes(rng.randrange(256) for _ in range(184))
        for at in (0xB583,0xB593):old[at:at+2]=bytes(rng.randrange(256) for _ in range(2))
        old[0xC11A]=0
        new=old.copy()
        for at,data in edits:new[at:at+len(data)]=data
        a=execute(old,0xBF16,(0xBDBE,224),flags)
        z=execute(new,0xBF16,(0xBDBE,224),flags)
        assert regs(a)==regs(z),('Constructor continuation',flags,regs(a),regs(z))
        assert bytes(new[0xC200:0xC2B8])==live+bytes(new[0xB583:0xB585])+bytes(new[0xB593:0xB595])
        assert old[0x759]==new[0x759]==0
        assert old[0x101+a.sp:0x200]==new[0x101+z.sp:0x200]
        allowed=set(range(0xC200,0xC2B8))|set(range(0x100,0x101+a.sp))
        for at,data in edits:allowed.update(range(at,at+len(data)))
        assert all(x==y or i in allowed for i,(x,y)in enumerate(zip(old,new)))
        sync_times.add(z.processorCycles-a.processorCycles)
        # The omitted fields retain arbitrary activation values. Every other
        # field can change before the real per-frame snapshot, independently.
        for i in range(180):
            value=live[i] if i in C.OMITTED else rng.randrange(256)
            old[0xC000+i]=new[0xC000+i]=value
        a=execute(old,0xBCC4,(0x5B00,224),flags)
        z=execute(new,0xBCC4,(0x5B00,224),flags)
        assert regs(a)==regs(z)
        assert old[0xC200:0xC2B8]==new[0xC200:0xC2B8]
        assert old[0xC000:0xC0B4]==new[0xC000:0xC0B4]
        times.add((a.processorCycles,z.processorCycles))
        for i in range(180):
            if i not in C.OMITTED:old[0xC000+i]=new[0xC000+i]=rng.randrange(256)
        for at in (0xB583,0xB593):old[at:at+2]=new[at:at+2]=bytes(rng.randrange(256) for _ in range(2))
        a=execute(old,0xBCE3,(0x5B00,224),flags)
        z=execute(new,0xBCE3,(0x5B00,224),flags)
        assert regs(a)==regs(z)
        assert old[0xC000:0xC0B4]==new[0xC000:0xC0B4]
        assert old[0xC200:0xC2B8]==new[0xC200:0xC2B8]
        assert old[0xB583:0xB585]==new[0xB583:0xB585]
        assert old[0xB593:0xB595]==new[0xB593:0xB595]
        restore_times.add((a.processorCycles,z.processorCycles))
    assert times=={(1907,1458)} and sync_times=={2943}
    assert all(a==z for a,z in restore_times)
    assert C.inverse(image)==raw
    return dict(passed=True,all256_P=True,arbitrary180_live_and184_snapshot_values=True,
        constructor_exact_after_BDBB_LDAHaveEpoch=True,live_stack_and_all_other_memory_exact=True,
        activation_sync_bytes=184,mutable_bytes=136,omitted_equal_bytes=44,
        snapshot_cycles=sorted(times),activation_extra_cycles=sorted(sync_times),
        original_Restore_cycles=sorted(restore_times),original_Restore_unchanged=True,
        equality_not_zero_precondition=True,strict_pre_step_unknown_KIL_trap=True)


def ownership(raw):
    image=C.compose(raw);C.guard(raw);C.guard(image,True)
    allowed={i for at,old,_ in C.static_extents() for i in range(at,at+len(old))}
    assert all(a==z or i in allowed for i,(a,z)in enumerate(zip(raw,image)))
    assert raw[:C.COOKIE_AT]==image[:C.COOKIE_AT]
    assert raw[C.COOKIE_AT+16:C.CHR]==image[C.COOKIE_AT+16:C.CHR]
    images=((0xA000,C.kernel(raw)),(0xD000,C.page(raw,328)),
            (0xD400,C.page(raw,333)),(0xD800,C.page(raw,334)))
    spans=((0xBCC6,0xBCD1),(0xDA29,0xDA31),(0xDA88,0xDAAF))
    inside=lambda pc:any(lo<=pc<hi for lo,hi in spans)
    near=[];relative=[];readers=[];pairs=[];indexed=[];ctor=[];snapshot=[]
    reader_ops={0xAD,0xAE,0xAC,0x2C,0x6D,0x2D,0x0D,0x4D,0xED,0xCD,0xEC,0xCC,0x8D,0x8C,0x8E}
    ixops={0xBD,0xB9,0xBC,0xBE,0x1D,0x19,0x3D,0x39,0x5D,0x59,0x7D,0x79,
           0xDD,0xD9,0xFD,0xF9,0x9D,0x99,0x1E,0x3E,0x5E,0x7E,0xDE,0xFE}
    for base,data in images:
        for i in range(len(data)-2):
            pc=base+i;target=data[i+1]|data[i+2]<<8
            if data[i]in(0x20,0x4C,0x6C):
                if inside(target)and not inside(pc):near.append((pc,target))
                if target==0xBEBB:ctor.append(pc)
                if target in(0xBCC4,0xDA10):snapshot.append((pc,target))
            if data[i]in reader_ops and inside(target):readers.append((pc,target))
            if data[i]in ixops and any(target<hi and target+255>=lo for lo,hi in spans):
                indexed.append((pc,data[i],target))
            if data[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
                dest=(pc+2+(data[i+1]if data[i+1]<128 else data[i+1]-256))&65535
                if inside(dest)and not inside(pc):relative.append((pc,dest))
        pairs += [(base+i,data[i]|data[i+1]<<8) for i in range(len(data)-1)
                  if inside(data[i]|data[i+1]<<8)]
    assert not near and not readers and not pairs
    assert relative==[(0xDA7C,0xDA96)]
    assert C.page(raw,334)[0x27A:0x281]==bytes.fromhex('4c82b0184c8ab0')
    assert indexed==[(0xD594,0xBD,0xBC20),(0xD86E,0xBD,0xD9F0),
                     (0xD87C,0xBD,0xD9F0),(0xD981,0xBD,0xD9FB),(0xD987,0xBD,0xD9FA)]
    assert C.page(raw,333)[0x192:0x198]==bytes.fromhex('4c6ebd20bcd5')
    assert ctor==[0xBDB8] and snapshot==[(0xBBC9,0xBCC4),(0xBCC4,0xDA10)]
    table=C.page(raw,328)[0x100:0x172]
    assert len(table)==114 and all(table[i]==0x4C for i in range(0,114,3))
    assert not any(inside(table[i+1]|table[i+2]<<8) for i in range(0,114,3))
    far=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8180):
            if(data[i]==data[i+5]==data[i+10]==0xA9
               and data[i+2:i+5]==bytes.fromhex('8d6c01')
               and data[i+7:i+10]==bytes.fromhex('8d6d01')
               and data[i+11]in(2,3)and inside(data[i+1]|data[i+6]<<8)):
                far.append((bank,i))
    assert not far
    return dict(passed=True,inverse_exact=True,changed_bytes=sum(a!=z for a,z in zip(raw,image)),
        extents=[dict(file=at,bytes=len(old),old_SHA256=C.H(old),new_SHA256=C.H(new))
                 for at,old,new in C.static_extents()],
        all_native_except_exact_cookie_unchanged=True,original_Restore_SaveSMC_public_entries_unchanged=True,
        no_external_private_control_read_or_pointer_ingress=True,native_tagged02_03_far_entries=[],
        relative_operand_alias='DA7C is high byte of JMPB082, not BCS into DA96',
        indexed_operand_alias='D594 is high byte of JMPBD6E followed by JSRD5BC',
        bounded_readers='digits D9F0 indexed0..15 endsD9FF; drops D9FA/B indexed0,2,4,6,8,10 endsDA05',
        source_packet_bindings=[dict(origin=base,SHA256=C.H(data))for base,data in images],
        public_D100_38_JMP_rows_exclude_lease=True,
        source_scope='Authenticated current Sonic packet and public loader domains, not arbitrary pointer/SMC corruption.')


def state(memory):
    values=list(J.state(memory));ram=[bytearray(b)for b in values[3]]
    if not hasattr(memory,'sonic_snapshot_candidate'):
        memory.sonic_snapshot_candidate=C.H(memory.bundle['raw'])==C.CANDIDATE
    is_new=memory.sonic_snapshot_candidate
    expected=C.COOKIES[int(is_new)]
    loaded=all(bytes(ram[b][0x1FE0:0x1FF0])==expected for b in(2,3))
    if loaded:
        for bank,at,old,new in RAM_EDITS:
            before=new if is_new else old
            assert bytes(ram[bank][at:at+len(before)])==before,('Runtime code immutable',bank,hex(at))
            ram[bank][at:at+len(old)]=old
        for bank in(2,3):ram[bank][0x1FE0:0x1FF0]=C.COOKIES[0]
    values[3]=tuple(bytes(b)for b in ram)
    return tuple(values)


def digest(memory):
    return C.H(pickle.dumps(state(memory),protocol=4))


def equal(old,new,label,registers=None):
    assert state(old)==state(new),(label,'Complete native/private state')
    if registers is None:registers=(old.joint_last_Main,new.joint_last_Main)
    assert registers[0]==registers[1],(label,'AXYP/SP/PC',registers)
    sp=registers[0][4]
    assert J.Strict.peek(old,0x101+sp,0x200)==J.Strict.peek(new,0x101+sp,0x200),(label,'Live stack')
    assert old.joint_reads==new.joint_reads,(label,'Ordered hardware reads')
    assert old.joint_io_writes==new.joint_io_writes,(label,'Ordered hardware writes')
    assert old.joint_oam_dma==new.joint_oam_dma,(label,'OAM DMA')
    # Only the rollback destination's newly initialized/omitted writes are
    # intentionally different. Every other runtime WRAM write remains exact.
    keep=lambda m:[(b,a,v)for b,a,v in m.ram_writes if not(b==2 and 0x200<=a<0x2B8)]
    assert keep(old)==keep(new),(label,'Ordered non-snapshot WRAM writes')


class Trace(J.Trace):
    def __init__(self,record_cold=False):
        super().__init__();self.events=Counter();self.record_cold=record_cold

    def run(self,c,stop):
        beginning=c.processorCycles
        for _ in range(3000000):
            if(c.pc,c.sp)==stop:
                self.end=(c.a,c.x,c.y,c.p,c.sp,c.pc)
                c.memory.joint_last_Main=self.end
                if self.record_cold:
                    history=getattr(c.memory,'sonic_cold_history',[])
                    history.append(dict(cycles=c.processorCycles-beginning,state=digest(c.memory),events=dict(self.events)))
                    c.memory.sonic_cold_history=history
                return
            tag,pc=J.Strict.point(c)
            if(tag,pc)in((3,0xBEBB),(3,0xBCC4),(3,0xBCE3),(2,0xDA29)):
                self.events[f'{tag}:{pc:04X}']+=1
            c.step()
        raise AssertionError(('Sonic Main bound',J.Scan.failure_cpu(c)))


def main_profiles(raw,names=NAMES):
    image=C.compose(raw);roster=J.P.Current.Cadence.Previous.roster(raw);rows=[]
    class Cold(Trace):
        def __init__(self):super().__init__(True)
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Cold):
        for name in names:
            pairs=[J.Scan.start(code,roster[name],{'phase':'Sonic paired cold'})for code in(raw,image)]
            models=[p[0]for p in pairs]
            assert pairs[0][1:]==pairs[1][1:],(name,'Genuine constructor/identity')
            histories=[m.sonic_cold_history for m in models]
            assert len(histories[0])==len(histories[1])
            assert [x['state']for x in histories[0]]==[x['state']for x in histories[1]],(name,'Every constructor Main state')
            cold_delta=Counter(a['cycles']-z['cycles']for a,z in zip(*histories))
            # Start's four settled Main steps have already completed the
            # activation and its first real snapshot on both images.
            assert state(models[0])==state(models[1]),(name,'Cold endpoint')
            samples=[];counts=Counter()
            for phase,pad,length in PHASES:
                for age in range(length):
                    traces=[Trace(),Trace()];costs=[]
                    for m,t in zip(models,traces):
                        J.clear(m);costs.append(B.main_step(m,pad,t))
                    equal(*models,(name,phase,age),[t.end for t in traces])
                    assert costs[0][1]==costs[1][1],(name,'Logical NMI cycles')
                    assert traces[0].events==traces[1].events,(name,'Original constructor/snapshot/restore counts')
                    counts.update(traces[1].events)
                    samples.append(dict(phase=phase,pad=pad,age=age,saved=costs[0][0]-costs[1][0]))
            record=dict(name=name,constructor_Main=len(histories[0]),constructor_delta_hist=sorted(cold_delta.items()),
                measured_Main=len(samples),saved_hist=sorted(Counter(s['saved']for s in samples).items()),
                events=dict(counts),terminal=J.Scan.snapshot(models[0]),samples=samples)
            rows.append(record);print('SONIC_SNAPSHOT_MAIN '+json.dumps(record,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,constructor_Main=sum(r['constructor_Main']for r in rows),
        paired_Main=sum(r['measured_Main']for r in rows),strict_UI_Main_unknown_KIL_trap=True,
        every_constructor_Main_and_measured_Main_state_exact=True,
        exact_AXYP_live_stack_native_all4WRAM_SMC_maps_CHR_VRAM_OAM_ordered_IO=True,
        only_code_cookie_and_intended_snapshot_write_differences=True,footer_masks=0)


def loaded_state(memory):
    """Known-loaded fixture only: preserve every header error relative to its cookie."""
    values=list(J.state(memory));ram=[bytearray(b)for b in values[3]]
    is_new=C.H(memory.bundle['raw'])==C.CANDIDATE
    for bank,at,old,new in RAM_EDITS:
        expected=new if is_new else old
        assert bytes(ram[bank][at:at+len(expected)])==expected
        ram[bank][at:at+len(old)]=old
    if is_new:
        delta=bytes(a^b for a,b in zip(*C.COOKIES))
        for bank in(2,3):
            header=bytes(ram[bank][0x1FE0:0x1FF0])
            # Zero is the actual invalidation result, not a poisoned cookie.
            if any(header):ram[bank][0x1FE0:0x1FF0]=bytes(a^b for a,b in zip(header,delta))
    values[3]=tuple(bytes(b)for b in ram)
    return tuple(values)


def public(memory,row,flags=0x31,watch=None):
    memory[0x16A]=0
    memory[0x16C:0x16E]=(0xB08C+3*row).to_bytes(2,'little')
    c=N.NesMPU(memory=memory,pc=0x15A)
    c.a,c.x,c.y,c.p,c.sp=0xC1,7,11,flags,224
    c.stPushWord(0x5AFF)
    for _ in range(1500000):
        if(c.pc,c.sp)==(0x5B00,224):
            memory.joint_last_Main=(c.a,c.x,c.y,c.p,c.sp,c.pc)
            return c
        if watch:watch(c)
        c.step()
    raise AssertionError(('Public Sonic bound',J.Scan.failure_cpu(c)))


def header_negatives(raw):
    image=C.compose(raw);roster=J.P.Current.Cadence.Previous.roster(raw)
    counts=Counter();cold_rows=[]
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        seeds=[J.Scan.start(code,roster['SONIC'],{'phase':'Sonic header base'})[0]
               for code in(raw,image)]
        for bank in(2,3):
            for offset in range(16):
                for flags in(0x20,0x69):
                    cpus=[]
                    for seed in seeds:
                        m=N.fork(seed);m.ram[bank][0x1FE0+offset]^=0x80
                        J.clear(m);before=tuple(map(bytes,m.ram));entered=[]
                        c=public(m,0,flags,lambda q:entered.append(J.Strict.point(q))
                            if J.Strict.point(q)[0]in(2,3)else None)
                        assert not entered and not m.ram_writes
                        assert tuple(map(bytes,m.ram))==before
                        assert not c.p&1
                        cpus.append(c)
                    a,z=cpus
                    assert (a.a,a.x,a.y,a.p,a.sp,a.pc)==(z.a,z.x,z.y,z.p,z.sp,z.pc)
                    assert loaded_state(a.memory)==loaded_state(z.memory)
                    assert a.memory.joint_reads==z.memory.joint_reads
                    assert a.memory.joint_io_writes==z.memory.joint_io_writes
                    counts['both16byte_headers_twoP']+=1
        # The loader is unmodified. A fault at each changed code interval is
        # applied on the physical destination readback, before any code runs.
        # Payload constants in PPUDATA/read buffers deliberately differ; the
        # safety contract here is paired rejection, unpublished headers,
        # restored public ABI/maps and no private opcode admission.
        for bank,at,old,new in RAM_EDITS:
            for offset in(0,len(old)-1):
                cpus=[];work=[]
                for seed in seeds:
                    m=N.fork(seed)
                    for b in(2,3):m.ram[b][0x1FE0:0x1FF0]=bytes(16)
                    N.put(m,DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255)
                    m.corrupt_at=bank,at+offset
                    J.clear(m);entered=[]
                    c=public(m,0,0x31,lambda q:entered.append(J.Strict.point(q))
                        if J.Strict.point(q)[0]in(2,3)else None)
                    assert not entered and not c.p&1
                    assert all(bytes(m.ram[b][0x1FE0:0x1FF0])==bytes(16)for b in(2,3))
                    cpus.append(c);work.append((m.rawtags[:],m.ram_writes[-8:]))
                a,z=cpus
                assert (a.a,a.x,a.y,a.p,a.sp,a.pc)==(z.a,z.x,z.y,z.p,z.sp,z.pc)
                assert a.memory.rawtags==z.memory.rawtags
                cold_rows.append(dict(bank=bank,offset=at+offset,headers_unpublished=True,
                    public_ABI_maps_exact=True,private_execution=False))
        return dict(passed=True,cases=sum(counts.values()),counts=dict(counts),cold_readback_faults=cold_rows,
            header_error_bits_preserved_by_cookie_relative_XOR=True,
            rejected_header_physical_WRAM_unchanged=True,header_rejection_full_state_IO_AXYP_exact=True,
            cold_scope='Changed-interval destination readback rejection/ABI/maps/no-private-execution. New payload byte constants are not mislabeled equal PPU-buffer contents.',
            no_footer_or_stored_SP_masks=True,strict_opcodes=True)


def clone_logs(cpu):
    result=Shared.clone(cpu)
    for name in('writes','ram_writes','ppu_log','joint_reads','joint_io_writes','joint_oam_dma'):
        setattr(result.memory,name,list(getattr(cpu.memory,name)))
    return result


def interrupt_contract(cpu):
    return ((cpu.a,cpu.x,cpu.y,cpu.p&0xEF,cpu.sp,cpu.pc),
        J.Strict.peek(cpu.memory,0x101+cpu.sp,0x200),
        J.Strict.peek(cpu.memory,0x15A,0x17B),tuple(cpu.memory.rawtags))


def interrupts(raw,names=('SONIC','SUPER SONIC')):
    image=C.compose(raw);roster=J.P.Current.Cadence.Previous.roster(raw)
    counts=Counter();rows=[];total=0
    ctor_pcs={0xBF18,0xDA29,0xDA2C,0xDA2E,0xBCC7,0xBCC8,0xBCCB,0xBCCE,0xBCCF,
              0xBCD1,0xBCD3,0xBCD6,0xBCD9,0xBCDC,0xBCDF,0xBCE0,0xBCE2}
    snapshot_pcs={0xBCC4,0xDA10,0xDA12,0xDA15,0xDA18,0xDA1B,0xDA1E,0xDA21,
                  0xDA24,0xDA25,0xDA27,0xDA88,0xDA8A,0xDA8D,0xDA90,0xDA93,
                  0xDA96,0xDA99,0xDA9C,0xDA9F,0xDAA2,0xDAA5,0xDAA8,0xDAA9,
                  0xDAAB,0xDAAC,0xBCD1,0xBCE2}
    with J.strict_context(),patch.object(W,'ControllerBus',J.ObservedBus),patch.object(J.Scan,'CompleteMain',Trace):
        for name in names:
            seeds=[];models=[];step=J.Strict.Strict.step
            for code in(raw,image):
                found=[]
                def capture(c):
                    if J.Strict.point(c)==(3,0xBF18)and not found:
                        found.append(clone_logs(c))
                    return step(c)
                with patch.object(J.Strict.Strict,'step',capture):
                    m=J.Scan.start(code,roster[name],{'phase':'Sonic ISR cold'})[0]
                assert len(found)==1
                seeds.append(found[0]);models.append(m)
            # Capture a warm snapshot on each real image with the same inputs.
            warm=[]
            for m in models:
                found=[]
                def capture(c):
                    if J.Strict.point(c)==(3,0xBCC4)and not found:found.append(clone_logs(c))
                    return step(c)
                t=Trace()
                with patch.object(J.Strict.Strict,'step',capture):B.main_step(m,0,t)
                assert len(found)==1
                warm.append(found[0])
            name_cuts=0
            for phase,pair,watched in(('activation',seeds,ctor_pcs),('snapshot',warm,snapshot_pcs)):
                original,candidate=[clone_logs(c)for c in pair]
                assert original.memory.rawtags[3]==candidate.memory.rawtags[3]==255
                main_stop=(J.P.W.address(original.memory.bundle,'IdleLoop')+12,252)
                if phase=='activation':goal=(0xBDBE,original.sp+2)
                else:
                    ret=J.Strict.peek(original.memory,0x101+original.sp,0x103+original.sp)
                    goal=((int.from_bytes(ret,'little')+1)&65535,original.sp+2)
                J.clear(original.memory);J.clear(candidate.memory)
                cuts={}
                def visit(c):
                    tag,pc=J.Strict.point(c)
                    if tag in(2,3)and pc in watched:
                        loop=pc in(0xBCC7,0xBCC8,0xBCCB,0xBCCE,0xBCCF)
                        snap_loop=0xDA12<=pc<=0xDA25 or 0xDA8A<=pc<=0xDAA9
                        if loop and c.x not in(180,179,128,127,1,0):return step(c)
                        if snap_loop and c.x not in(23,5,0,255):return step(c)
                        cuts.setdefault((tag,pc,c.x if loop or snap_loop else-1),clone_logs(c))
                    return step(c)
                with patch.object(J.Strict.Strict,'step',visit):run(candidate,goal)
                assert cuts
                name_cuts+=len(cuts)
                for key,cut in cuts.items():
                    for vector,disable in(('irq',255),('nmi',255),('nmi',0)):
                        if vector=='irq'and(original.p&4 or cut.p&4):
                            counts['masked_IRQ_not_injected']+=1;continue
                        cpus=[clone_logs(original),clone_logs(cut)]
                        prefixes=[];vector_io=[];vector_cycles=[]
                        for c in cpus:
                            m=c.memory;N.put(m,NmiDisable=disable)
                            prefixes.append({n:list(getattr(m,n))for n in('writes','ram_writes','ppu_log',
                                'joint_reads','joint_io_writes','joint_oam_dma')})
                            J.clear(m);before=interrupt_contract(c);resume=c.pc,c.sp;begin=c.processorCycles
                            getattr(c,vector)();run(c,resume,200000)
                            assert before==interrupt_contract(c),(name,phase,key,vector,disable,'ISR contract')
                            vector_io.append((list(m.joint_reads),list(m.joint_io_writes),list(m.joint_oam_dma)))
                            vector_cycles.append(c.processorCycles-begin)
                        assert vector_io[0]==vector_io[1],(name,phase,key,vector,disable,'ISR ordered IO')
                        assert vector_cycles[0]==vector_cycles[1],(name,phase,key,vector,disable,'ISR cycles')
                        for c,prefix in zip(cpus,prefixes):
                            for n,v in prefix.items():setattr(c.memory,n,v)
                            run(c,goal)
                            run(c,main_stop)
                        equal(cpus[0].memory,cpus[1].memory,(name,phase,key,vector,disable,'Complete Main'))
                        for c in cpus:
                            J.clear(c.memory);B.main_step(c.memory,0,Trace())
                        equal(cpus[0].memory,cpus[1].memory,(name,phase,key,vector,disable,'Next NMI and Main'))
                        counts[vector+':'+str(disable)]+=1;total+=1
            rows.append(dict(name=name,cuts=name_cuts))
            print('SONIC_SNAPSHOT_ISR '+json.dumps(rows[-1]),flush=True)
    return dict(passed=True,rows=rows,vectors=dict(counts),completed_interrupt_cases=total,
        exact_foreground_AXYP_live_stack_SMC_maps_and_vector_IO_cycles=True,
        completed_actual_Main_and_next_NMI_Main_exact=True,only_real_FF_Main_chains=True,
        includes_sync_indices_179_128_127_1_0=True,normal_and_busy_NMI=True,
        no_footer_or_stored_SP_masks=True,strict_opcodes=True)


def bindings(extra=None):
    modules=(C,J,J.Strict,J.Scan,J.P,J.P.O,J.P.O.UI,J.P.O.UI.F,N,W,B,Shared)
    paths={Path(m.__file__).resolve()for m in modules}
    paths.add(Path(__file__).resolve())
    paths.update(ROOT/p for p in('tools/audit/arthur_cache_host_controls_v1.py',
        'tools/reference/sonic_sms_fast_snapshot_1111.s',
        'tools/reference/sonic_sms_native_host_services_1110.py',
        'tools/reference/sonic_sms_native_frame_bridge_1110.py',
        'tools/reference/sonic_sms_ring_feedback_1110.s',
        'tools/reference/sonic_drop_projection_1110.s',
        'tools/reference/sonic_sms_ring_live_1110.s',
        'tools/reference/sonic_current_auth_epoch_1122.s'))
    result={p.relative_to(ROOT).as_posix():C.H(p.read_bytes())for p in paths}
    if extra:result.update(extra)
    return result


def function_AST():
    return {n.name:C.H(ast.dump(n,include_attributes=False).encode())
            for n in ast.parse(Path(__file__).read_text()).body
            if isinstance(n,(ast.FunctionDef,ast.ClassDef))}


def proof_sources(proof):
    """Collect declared file bindings, including nested lifecycle images."""
    result={}
    def visit(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key in('bindings','source_SHA256')and isinstance(item,dict):
                    for path,digest_value in item.items():
                        if isinstance(digest_value,str)and len(digest_value)==64:
                            if key=='bindings'and not('/'in path or '\\'in path or Path(path).suffix):
                                continue  # Nested lifecycle ROM/packet metadata, not a file binding.
                            target=Path(path)
                            assert target.is_file(),('Bound source missing',path)
                            assert C.H(target.read_bytes())==digest_value,('Bound source changed',path)
                            assert path not in result or result[path]==digest_value
                            result[path]=digest_value
                visit(item)
        elif isinstance(value,(tuple,list)):
            for item in value:visit(item)
    visit(proof)
    return result


def adopt_stage(record,stage):
    """Reuse completed phases only when their executable functions are exact.

    Adding the final dispatcher or bindings must not force another expensive
    Main/ISR run. The aggregate records the actually executed source version
    and verifies every executed comparator/trace/function AST and dependency.
    Calling qualify_all without completed phases reproduces the full proof.
    """
    assert record['passed']and record['stage']==stage
    assert (record['parent_SHA256'],record['candidate_SHA256'])==(C.PARENT,C.CANDIDATE)
    assert record['bindings']['tools/audit/compose_shared_sonic_snapshot_activation_1202.py']==C.H(Path(C.__file__).read_bytes())
    required={
        'main':('state','digest','equal','Trace','main_profiles'),
        'headers':('loaded_state','public','header_negatives'),
        'ISR':('run','state','equal','Trace','clone_logs','interrupt_contract','interrupts'),
    }[stage]
    current=function_AST()
    assert all(record['function_AST'][name]==current[name]for name in required),(stage,'Executed AST changed')
    path=Path(__file__).resolve().relative_to(ROOT).as_posix()
    for name,digest_value in record['bindings'].items():
        if name!=path:assert C.H(Path(name).read_bytes())==digest_value,('Executed dependency changed',name)
    if stage=='main':
        expected=[(phase,pad,age)for phase,pad,n in PHASES for age in range(n)]
        for row in record['proof']['rows']:
            assert [(s['phase'],s['pad'],s['age'])for s in row['samples']]==expected
    return record['proof'],dict(stage=stage,executed_checker_SHA256=record['bindings'][path],
        executable_function_AST={name:current[name]for name in required},
        same_component_and_other_dependencies=True)


def qualify_all(raw=None,completed=None):
    raw=parent(raw);image=C.compose(raw);completed=completed or {}
    results=dict(primitive=primitive(raw),ownership=ownership(raw));executed=[]
    if 'main' in completed:
        proofs=[]
        for record in completed['main']:
            proof,binding=adopt_stage(record,'main');proofs.append(proof);executed.append(binding)
        rows=[row for proof in proofs for row in proof['rows']]
        assert len(rows)==len(NAMES)and {row['name']for row in rows}==set(NAMES)
        results['Main']=dict(passed=True,rows=rows,paired_Main=sum(r['measured_Main']for r in rows),
            constructor_Main=sum(r['constructor_Main']for r in rows),
            exact_AXYP_live_stack_all_physical_state_maps_OAM_IO=True,
            retained_non_snapshot_WRAM_write_order=True,footer_masks=0)
    else:results['Main']=main_profiles(raw)
    for name,stage,producer in(('headers','headers',header_negatives),('interrupts','ISR',interrupts)):
        if stage in completed:
            results[name],binding=adopt_stage(completed[stage],stage);executed.append(binding)
        else:results[name]=producer(raw)
    modules=('check_shared_sonic_snapshot_ingress_1202',
             'check_shared_sonic44_lifecycle_1202',
             'check_shared_sonic44_packet_writers_1202')
    for name,module in zip(('independent_ingress','lifecycle_borrowers','packet_writers'),modules):
        helper=import_module(module)
        if name=='lifecycle_borrowers'and 'lifecycle_receipt' in completed:
            path=Path(completed['lifecycle_receipt'])
            assert path.resolve()==(ROOT/'docs/qa/shared-sonic44-lifecycle-source-1202.json').resolve()
            assert C.H(path.read_bytes())=='a7a27f0abd12777192dbc4c8a6dd9f4dc96a5bcc614b0be62de468699974ecd0'
            results[name]=json.loads(path.read_text())
            assert results[name]['images']['parent']['bindings']['ROM_SHA256']==C.PARENT
            assert results[name]['images']['candidate']['bindings']['ROM_SHA256']==C.CANDIDATE
            declared=proof_sources(results[name])
            key=Path(helper.__file__).resolve().relative_to(ROOT).as_posix()
            assert declared[key]==C.H(Path(helper.__file__).read_bytes())
            executed.append(dict(stage=name,retained_receipt=str(path),receipt_SHA256=C.H(path.read_bytes()),
                executed_helper_SHA256=declared[key],all_declared_dependencies_rechecked=True))
        else:results[name]=helper.qualify(raw,image)
        assert results[name]['passed']
    assert all(proof['passed']for proof in results.values())
    sources=bindings()
    for proof in results.values():sources.update(proof_sources(proof))
    if 'lifecycle_receipt' in completed:
        path=Path(completed['lifecycle_receipt'])
        sources[path.as_posix()]=C.H(path.read_bytes())
    for module in modules:
        path=Path(import_module(module).__file__).resolve()
        sources[path.relative_to(ROOT).as_posix()]=C.H(path.read_bytes())
    return dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_CPU_only=True,Mesen=False,results=results,bindings=sources,function_AST=function_AST(),
        reused_completed_stages=executed,source_reproduction='qualify_all(parent) reproduces every stage without supplied completed records.',
        qualified_complete_writer_invariant=True,
        equality_induction=dict(
            base='At genuine activation the same-size BF18 hook preserves PlayerSize and copies arbitrary live180+SMC4 to snapshot. Stable Ready0 implies HaveEpoch0; first genuine BCC4/BBCC snapshot completes before constructed HostMain return.',
            step='The packet writer graph changes no omitted live44 except original Restore, and no omitted snapshot44 except activation. Restore writes their equal saved values. Native/public/foreign borrowers preserve the valid-header lifetime or invalidate before replacement.',
            concurrency='Ctor/Fresh sequential Ready/HaveEpoch transient states are not stable callback contracts. Native IRQ/NMI has no Snapshot consumer there; actual rewritten-boundary cuts restore foreground and complete Main/next Main exactly.',
            scope='Real authenticated public-entry and source-owned pointer/mapper graph. Arbitrary corrupt indirect pointers/SMC, detached internal entries and arbitrary audio cue/state exploration are not admitted.'),
        explicit_cost=dict(steady_Sonic_Main_saved=449,activation_sync_extra=2943,
            first_activation_Main_extra=2494,amortization_Main=7,foreign_measured_Main_delta=0,
            original_Restore_cycles=2935),
        footer_or_stored_SP_masks=0,files_written=0,ROM_copies=0,captures=0,
        scope='Source CPU proof only. No native cadence, full1-1, all-powerup or all-audio-cue claim.')


def qualify(raw=None,stage='primitive',names=None,lifecycle_module=None,review_module=None):
    raw=parent(raw);image=C.compose(raw)
    if stage=='all':return qualify_all(raw)
    if stage=='primitive':proof=primitive(raw)
    elif stage=='ownership':proof=ownership(raw)
    elif stage=='main':proof=main_profiles(raw,NAMES if names is None else tuple(names))
    elif stage=='headers':proof=header_negatives(raw)
    elif stage=='ISR':proof=interrupts(raw,('SONIC','SUPER SONIC')if names is None else tuple(names))
    elif stage=='lifecycle':
        assert lifecycle_module
        proof=import_module(lifecycle_module).qualify(raw,image)
    elif stage=='review':
        assert review_module
        proof=import_module(review_module).qualify(raw,image)
    else:raise ValueError(stage)
    assert proof['passed']
    return dict(passed=True,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        source_CPU_only=True,Mesen=False,stage=stage,proof=proof,
        bindings=bindings(proof_sources(proof)),function_AST=function_AST(),
        files_written=0,ROM_copies=0,captures=0,
        scope='Source-only stage proof; no native cadence, occupied route or full1-1 claim.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',choices=('all','primitive','ownership','main','headers','ISR','lifecycle','review'),default='primitive')
    p.add_argument('--names',nargs='+')
    p.add_argument('--lifecycle-module')
    p.add_argument('--review-module')
    p.add_argument('--receipt',type=Path)
    args=p.parse_args()
    proof=qualify(stage=args.stage,names=args.names,lifecycle_module=args.lifecycle_module,
                  review_module=args.review_module)
    if args.receipt is not None:
        assert args.stage=='all'
        target=args.receipt.resolve()
        assert target==(ROOT/'build/sonic-snapshot-activation-1202/receipt.json').resolve()
        assert not target.exists()
        target.parent.mkdir(parents=True,exist_ok=True)
        proof['files_written']=1
        target.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
    print('SONIC_SNAPSHOT_AGGREGATE '+json.dumps(proof,separators=(',',':')),flush=True)


if __name__=='__main__':main()
