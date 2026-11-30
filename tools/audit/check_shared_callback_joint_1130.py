"""Strict whole-Main comparison of the four callback components.

Cold fixtures, candidates, bus logs and aggregate proof remain in memory.
Only compiled inputs and the normal logical NMI scheduler drive gameplay.
This checker writes no ROM, receipt, capture or game-state fixture.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_callback_current_1130 as C
import check_mike_draw_return_1130 as Strict
import scan_roster_strict_main_1130 as Scan

P,N,W,B=Strict.P,Strict.N,Strict.W,Strict.B
ROOT=Path(__file__).resolve().parents[2]
BUS=W.ControllerBus
COHORTS=(
    'HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN',
    'RANDY SAVAGE','ANDRE THE GIANT',
    'MIKE JONES','JAY MCCRAY','STEVE HERMANN',
    'SUNNY','CELESTE MARIO','RASH',
    'FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
    'SONIC','SUPER SONIC','SHINOBI','PRINCE PERSIA','DONKEY KONG JR',
    'BUB','BOB','EXCITEBIKE',
    'MARIO','SAMUS ARAN','BASS','MINI MARIO','BURNS','GETSU FUMA')
PHASES=(('idle',0,3),('Right',1,4),('release_before_jump',0,1),
        ('Right+A',129,3),('release',0,3),('B',64,2))


def H(data):
    return sha256(data).hexdigest()


def io(address):
    return 0x2000<=address<=0x4017 or 0x5000<=address<=0x5130


class ObservedBus(BUS):
    def __init__(self,*args,**kwargs):
        self.joint_reads=[]
        self.joint_io_writes=[]
        self.joint_oam_dma=[]
        super().__init__(*args,**kwargs)

    def __getitem__(self,address):
        value=super().__getitem__(address)
        if isinstance(address,int) and io(address):
            self.joint_reads.append((address,value))
        return value

    def __setitem__(self,address,value):
        if isinstance(address,int):
            if io(address):
                self.joint_io_writes.append((address,value&255))
            if address==0x4014:
                assert value==2,('Actual OAM DMA page',value)
                self.joint_oam_dma.append(Strict.peek(self,0x200,0x300))
        return super().__setitem__(address,value)


class Trace:
    def __init__(self):
        self.end=None
        self.counts=Counter()

    def run(self,cpu,stop):
        for _ in range(3000000):
            if (cpu.pc,cpu.sp)==stop:
                self.end=(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc)
                cpu.memory.joint_last_Main=self.end
                return
            memory=cpu.memory
            tag=memory.rawtags[(cpu.pc-0x8000)//8192] if cpu.pc>=0x8000 else -1
            if (tag,cpu.pc)==(0xE0,0xB7BF):
                self.counts['E0_ready']+=1
            elif (tag,cpu.pc)==(0xC1,0xAAF7):
                self.counts['C1_frame']+=1
            elif (tag,cpu.pc)==(0xD5,0xA8DC):
                self.counts['D5_epoch']+=1
            cpu.step()
        raise AssertionError(('Strict joint Main bound',Scan.failure_cpu(cpu)))


def clear(memory):
    for name in ('writes','ram_writes','ppu_log','blocked',
                 'joint_reads','joint_io_writes','joint_oam_dma'):
        getattr(memory,name).clear()


def state(memory):
    # These observations never call peripheral-aware __getitem__.
    peek=lambda lo,hi:Strict.peek(memory,lo,hi)
    return (peek(0,0x100),peek(0x140,0x17B),peek(0x200,0x8000),
        tuple(map(bytes,memory.ram)),tuple(memory.rawtags),tuple(memory.banks),
        tuple(memory.chr_latches),bytes(memory.vram),memory.ppuctrl,memory.ppu_addr,
        memory.toggle,memory.buffer,memory.ppu_reads,memory.upper,memory.lastset,
        tuple(memory.protection),getattr(memory,'controller_pad',None),
        tuple(getattr(memory,'serial_index',())))


def equal(old,new,label,*,registers=None):
    before=state(old),state(new)
    differences=[index for index,(a,b) in enumerate(zip(*before)) if a!=b]
    assert not differences,(label,'state sections',differences,
        [(bank,hex(i),x,y) for bank in range(4)
         for i,(x,y) in enumerate(zip(old.ram[bank],new.ram[bank])) if x!=y][:12],
        [(hex(i),list.__getitem__(old,i),list.__getitem__(new,i))
         for i in range(0x800) if (i<0x100 or 0x140<=i<0x17B or i>=0x200)
         and list.__getitem__(old,i)!=list.__getitem__(new,i)][:12])
    if registers is not None:
        assert registers[0]==registers[1],(label,'AXYP/SP/PC',registers)
        sp=registers[0][4]
    else:
        assert old.joint_last_Main==new.joint_last_Main,(label,'constructor Main registers')
        sp=old.joint_last_Main[4]
    assert Strict.peek(old,0x101+sp,0x200)==Strict.peek(new,0x101+sp,0x200),(label,'live stack')
    assert old.joint_reads==new.joint_reads,(label,'ordered actual PPU/APU/controller reads')
    # E0's proven direct exit removes a round trip through A-window maps.
    # Their final hardware/shadow maps are compared above; this deliberately
    # does not assert that removed mapper transactions still occurred.
    retained=lambda m:[(at,value)for at,value in m.joint_io_writes if not 0x5114<=at<=0x5117]
    assert retained(old)==retained(new),(label,'ordered retained hardware writes')
    assert old.joint_oam_dma==new.joint_oam_dma,(label,'actual complete OAM DMA images')
    assert old.ppu_log==new.ppu_log,(label,'ordered PPU transactions')
    assert old.ram_writes==new.ram_writes,(label,'ordered private WRAM writes')
    assert not old.blocked and not new.blocked,(label,'blocked WRAM write')


def proof_bindings():
    C.evidence()
    return {path.as_posix():digest for path,(digest,_,_) in C.PROOFS.items()}


@contextmanager
def strict_context():
    # UI.key delegates to F.invoke, whose local imported class is separate
    # from N.NesMPU. Patch that exact alias as well as the frozen Main/NMI
    # context. Neither source file or base CPU implementation is modified.
    with Strict.strict_opcodes(),patch.object(P.O.UI.F,'NesMPU',Strict.Strict):
        yield


def menu_alias(raw):
    assert H(raw)==C.PARENT
    frozen=proof_bindings()
    image=C.compose(raw)
    roster=P.Current.Cadence.Previous.roster(raw)
    assert len(roster)==101
    names=[]
    inputs=0
    with strict_context(),patch.object(W,'ControllerBus',ObservedBus):
        for name,row in roster.items():
            models=[]
            results=[]
            contracts=[]
            directions=[4]*(row['slot']//8)+[1]*(row['slot']%8)
            for code in (raw,image):
                with patch.object(N,'Bus',W.ControllerBus):
                    memory=P.O.UI.seed(dict(W.Symbols.bundle(),raw=code),0)
                for button in directions:P.O.UI.key(memory,button)
                for _ in range(row['cycle']):P.O.UI.key(memory,32)
                assert P.O.UI.menu_name(memory)[0]==name
                contract=Scan.identity_contract(memory,row)
                Scan.identity(memory,contract,menu=True)
                output=P.O.UI.key(memory,16)
                Scan.identity(memory,contract)
                models.append(memory)
                contracts.append(contract)
                results.append(tuple(output[key]for key in ('A','X','Y','P')))
                # F.invoke's authentic return SP is224, checked by F.invoke.
                memory.joint_last_Main=results[-1]+(224,0x5B00)
            assert contracts[0]==contracts[1] and results[0]==results[1]
            equal(*models,(name,'strict imported menu class'))
            names.append(name)
            inputs+=2*(len(directions)+row['cycle']+1)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_CPU_only=True,Mesen=False,files_written=0,names=names,
        distinct_names=len(names),images=2,menu_Start_cases=2*len(names),
        explicit_navigation_Select_Start_inputs=inputs,
        alias='P.O.UI.F.NesMPU (audit_bub_menu_frontend_1102_v1)',
        strict_pre_step_unknown_and_KIL_trap=True,
        actual_F_invoke_AXYP_SP_live_stack_all_native_WRAM_IO_OAM_PPU_exact=True,
        original_roster_receipt_immutable=True,
        scope='Supplement closes the independently imported menu CPU class. Runs fresh menu factory, actual navigation from slot0, Select cycles and Start for all101 names in both images; no post-Start gameplay in this supplement.',
        component_proofs=frozen,
        bindings={str(path.relative_to(ROOT)).replace('\\','/'):H(path.read_bytes())for path in
            (Path(__file__).resolve(),Path(Strict.__file__).resolve(),Path(Scan.__file__).resolve(),
             Path(P.O.UI.__file__).resolve(),Path(P.O.UI.F.__file__).resolve())})


def qualify(raw,names=None):
    assert H(raw)==C.PARENT
    frozen=proof_bindings()
    image=C.compose(raw)
    assert H(image)==C.CANDIDATE and C.inverse(image)==raw
    roster=P.Current.Cadence.Previous.roster(raw)
    names=COHORTS if names is None else tuple(names)
    assert names and len(set(names))==len(names) and set(names)<=set(roster)
    rows=[]
    with strict_context(),patch.object(W,'ControllerBus',ObservedBus),\
         patch.object(Scan,'CompleteMain',Trace):
        for name in names:
            row=roster[name]
            models=[]
            constructors=[]
            contracts=[]
            for code in (raw,image):
                model,contract,constructor=Scan.start(code,row,dict(phase='joint cold'))
                models.append(model)
                constructors.append(constructor)
                contracts.append(contract)
            assert constructors[0]==constructors[1],(name,'constructor endpoints')
            assert contracts[0]==contracts[1],(name,'selected identity')
            equal(*models,(name,'actual cold/menu/Start'))
            assert all(memory.rawtags[3]==255 for memory in models),(name,'genuine constructor E map')
            samples=[]
            counts=Counter()
            totals=[0,0]
            for phase,pad,updates in PHASES:
                for age in range(updates):
                    traces=[Trace(),Trace()]
                    cycles=[]
                    for i,(memory,trace) in enumerate(zip(models,traces)):
                        clear(memory)
                        cycles.append(B.main_step(memory,pad,trace))
                        Scan.identity(memory,contracts[i])
                    equal(*models,(name,phase,age),registers=[trace.end for trace in traces])
                    assert all(memory.rawtags[3]==255 for memory in models),(name,phase,age,'genuine Main endpoint E map')
                    assert traces[0].counts==traces[1].counts,(name,phase,age,'retained callback entries')
                    assert cycles[0][1]==cycles[1][1],(name,phase,age,'normal NMI cycles')
                    for i,cost in enumerate(cycles):totals[i]+=cost[0]
                    counts.update(traces[1].counts)
                    samples.append(dict(phase=phase,pad=pad,age=age,
                        parent_Main=cycles[0][0],candidate_Main=cycles[1][0],NMI=cycles[0][1],
                        saved=cycles[0][0]-cycles[1][0],
                        OAM_DMA_images=len(models[0].joint_oam_dma),
                        actual_IO_reads=len(models[0].joint_reads),
                        private_WRAM_writes=len(models[0].ram_writes)))
            record=dict(name=name,updates=len(samples),cycles=totals,
                saved_total=totals[0]-totals[1],saved_per_Main=(totals[0]-totals[1])/len(samples),
                retained_calls=dict(counts),samples=samples,terminal=Scan.snapshot(models[0]))
            rows.append(record)
            print('CALLBACK_JOINT_CASE '+json.dumps(record,separators=(',',':')),flush=True)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_CPU_only=True,Mesen=False,files_written=0,ROM_copies=0,
        names=list(names),cohorts=len(rows),paired_Main=sum(row['updates']for row in rows),rows=rows,
        exact_AXYP_live_stack_ZP_reserved_globals_all33SMC_native_RAM_all4WRAM_banks=True,
        exact_OAM_DMA_images_CHR_VRAM_controller_ordered_IO_reads_and_retained_hardware_writes=True,
        exact_private_WRAM_write_order=True,strict_pre_step_unknown_and_KIL_trap=True,
        footer_masks_used=0,
        menu_imported_class_explicitly_guarded=True,
        E_window_endpoints='All real constructor/Main endpoints verifiedFF; no fabricated E-window alias or return-chain replacement.',
        status_lifetime_review=dict(E0='Only declared post-asynchronous-NMI saved argument/returnedA/SavedP residues, with overwrite-before-read proof.',
            FC='Only declared three saved SMC fields and SavedP N/Z under matched interrupt phases.',
            C1='No private status/footer exception; full restore and original live flag/stack protocol.',
            D5='Full RAM/audio state exact, no masks.',
            joint='No exception used: all private banks and saved fields compare strictly at whole-Main boundaries.'),
        mapping_contract='Removed E0 A-window transactions are not compared as retained writes; all final hardware/shadow maps and other retained ordered IO are exact.',
        native_dead_stack='Only dead stack below actual SP is excluded; source-owned0140..017A stays exact and actual live stack is explicit.',
        component_proofs=frozen,
        bindings={str(path.relative_to(ROOT)).replace('\\','/'):H(path.read_bytes()) for path in
            (Path(__file__).resolve(),Path(C.__file__).resolve(),Path(Strict.__file__).resolve(),
             Path(Scan.__file__).resolve(),ROOT/'docs/qa/roster-strict-main-source-1130.json')},
        scope='Strict actual whole-Main source comparison with compiled menu/Select/Start, real controller peripherals and normal logical NMI. No native cadence, occupied route or full1-1 claim.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,default=C.ROM)
    parser.add_argument('--names',nargs='+')
    parser.add_argument('--offset',type=int,default=0)
    parser.add_argument('--count',type=int)
    parser.add_argument('--menu-alias-only',action='store_true')
    args=parser.parse_args()
    names=args.names or COHORTS[args.offset:(None if args.count is None else args.offset+args.count)]
    result=(menu_alias(args.parent.read_bytes()) if args.menu_alias_only else
            qualify(args.parent.read_bytes(),names))
    print('CALLBACK_JOINT_AGGREGATE '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
