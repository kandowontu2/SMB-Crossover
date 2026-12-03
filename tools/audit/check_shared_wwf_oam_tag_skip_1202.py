"""Source-only WWF tag-filter experiments; one durable aggregate, no ROMs.

Stages remain individually scoped. An incomplete aggregate is not a source
qualification or a native gameplay/cadence claim.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

import compose_shared_wwf_oam_tag_skip_1202 as C
import check_shared_callback_joint_1130 as J
import check_shared_header_pair_1130 as Shared
import profile_current_cpu_pages_1130 as P

N,W,B = P.N,P.W,P.B
H = lambda q: sha256(q).hexdigest()
ROOT = Path(__file__).resolve().parents[2]
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
OUTPUT = ROOT/'build/shared-wwf-auth-study-1202/receipt.json'
NAMES = ('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN',
         'RANDY SAVAGE','ANDRE THE GIANT')


class Flat(list):
    rawtags=(254,224,2,255)


def point(c):
    return (c.memory.rawtags[(c.pc-0x8000)//8192] if c.pc>=0x8000 else -1,c.pc)


def regs(c):
    return c.a,c.x,c.y,c.p,c.sp,c.pc


def run(c,stop,bound=3000000):
    for _ in range(bound):
        if (c.pc,c.sp)==stop:
            return
        c.step()
    raise AssertionError(('WWF filter bound',point(c),c.sp))


def normalized(m,trial):
    state = list(J.state(m))
    ram = [bytearray(q) for q in state[3]]
    expected = C.program()[0] if trial else C.OLD
    assert ram[2][0x1F20:0x1FC5] == expected
    ram[2][0x1F20:0x1FC5] = C.OLD
    role = list.__getitem__(m,0x5FE8)&7
    assert role<6
    source = m.bundle['raw']
    cookie = C.cookies(source)[16*role:16*(role+1)]
    old_cookie = C.cookies(ROM.read_bytes())[16*role:16*(role+1)]
    # The genuine cold loader publishes the complete selected identity in
    # both RAM2/RAM3 trailers. Admit only their exact expected build hash.
    for bank in (2,3):
        actual = bytes(ram[bank][0x1FE0:0x1FF0])
        assert actual == cookie, ('Actual selected source cookie',bank,role,actual.hex(),cookie.hex())
        ram[bank][0x1FE0:0x1FF0] = old_cookie
    state[3] = tuple(map(bytes,ram))
    return tuple(state),J.Strict.peek(m,0x100,0x140)


def equal(a,z,label,cold=False):
    assert normalized(a,False)==normalized(z,True),(label,'State/0100..013F')
    assert a.joint_last_Main == z.joint_last_Main,(label,'Main AXYP/PC/SP')
    sp=a.joint_last_Main[4]
    assert J.Strict.peek(a,0x101+sp,0x200)==J.Strict.peek(z,0x101+sp,0x200),(label,'Live stack')
    fields=('joint_reads','joint_io_writes','joint_oam_dma','ppu_log')
    if cold:
        # The cold worker reads the deliberately changed CHR-resident code
        # through2007 while copying and verifying it. Preserve every read's
        # address/order and permit only exact declared old/new source bytes.
        assert len(a.joint_reads)==len(z.joint_reads)
        allowed={(x,y) for _,old,new in C.static_extents(ROM.read_bytes())
                 for x,y in zip(old,new) if x!=y}
        for (at,x),(bt,y) in zip(a.joint_reads,z.joint_reads):
            assert at==bt,(label,'Cold read address/order')
            assert x==y or at==0x2007 and (x,y) in allowed,(label,'Cold source readback',at,x,y)
        fields=('joint_io_writes','joint_oam_dma')
    for field in fields:
        assert getattr(a,field)==getattr(z,field),(label,field)
    assert not a.blocked and not z.blocked


def primitives(raw):
    # One paint slot plus its genuine loop exit and following CMP2. This is
    # the first common boundary where all transient paint A/NZ/C are dead.
    hist=Counter();count=0
    memories=[]
    for code in (C.OLD,C.program()[0]):
        memory=Flat([0]*65536);memory[0xDF20:0xDFC5]=code;memories.append(memory)
    with J.strict_context():
        for attr in range(256):
            for choice in range(256):
                for status in (0x20,0x61,0xA4,0xE9):
                    out=[]
                    for trial,memory in enumerate(memories):
                        memory[0x2FE]=attr
                        memory[0x2FC]=123
                        memory[0xDEB6]=choice
                        c=N.NesMPU(memory=memory,pc=0xDF8A if trial else 0xDF8C)
                        c.a,c.x,c.y,c.p,c.sp=173,252,91,status,224
                        run(c,(0xDFBF,224),100)
                        out.append((regs(c),bytes(memory[0x200:0x300]),c.processorCycles))
                    assert out[0][:2]==out[1][:2],('Paint slot',attr,choice,status,out)
                    expected=17 if not attr&0x18 else -2
                    assert out[0][2]-out[1][2]==expected
                    hist[expected]+=1;count+=1
    # The two-byte funder does not alter any failed-epoch return output.
    rejected=0
    with J.strict_context():
        for epoch in range(256):
            if epoch==0xA7:continue
            for status in range(256):
                out=[]
                for memory in memories:
                    memory[0xDEB4]=epoch
                    c=N.NesMPU(memory=memory,pc=0xDF20)
                    c.a,c.x,c.y,c.p,c.sp=173,91,61,status,224;c.stPushWord(0x5AFF)
                    run(c,(0x5B00,224),20);out.append((regs(c),c.processorCycles))
                assert out[0][0]==out[1][0]
                assert out[0][1]-out[1][1]==3
                rejected+=1
    return dict(passed=True,paint_pairs=count,all256_attr_choice=True,
        flag_samples=[0x20,0x61,0xA4,0xE9],paint_saved_cycles=dict(hist),
        rejected_epoch_all256_P_pairs=rejected,invalid_epoch_saved_cycles=3,
        native_OAM_and_exact_AXYP_SP_at_genuine_CMP2_boundary=True,
        transient_A_NZC_not_claimed_equal=True)


class Trace(J.Trace):
    def __init__(self,capture=False):
        super().__init__();self.capture=capture;self.seeds=[];self.slots=Counter()
    def run(self,c,stop):
        for _ in range(3000000):
            if (c.pc,c.sp)==stop:
                self.end=regs(c);c.memory.joint_last_Main=self.end;return
            if point(c)==(2,0xDF20) and self.capture:
                self.seeds.append((Shared.clone(c),stop))
            if point(c) in ((2,0xDF8A),(2,0xDF8C)):
                # Only the actual LDA attr is a paint-slot entry.
                if c.memory[c.pc]==0xBD:
                    attr=list.__getitem__(c.memory,0x202+c.x)
                    self.slots['tagged' if attr&0x18 else 'untagged']+=1
            c.step()
        raise AssertionError(('WWF actual Main bound',point(c)))


def mains(raw,names=NAMES):
    image=C.compose(raw);rows=[]
    with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',Trace):
        for name in names:
            models=[P.start(code,name) for code in (raw,image)]
            equal(*models,(name,'cold/menu/Start'),cold=True)
            samples=[]
            for phase,pad in (('idle',0),('right',1),('A',128),('release',0)):
                traces=[Trace(True),Trace()]
                costs=[]
                for m,t in zip(models,traces):
                    J.clear(m);costs.append(B.main_step(m,pad,t))
                equal(*models,(name,phase))
                assert costs[0][1]==costs[1][1],(name,phase,'Normal NMI')
                assert traces[0].slots==traces[1].slots
                slots=traces[0].slots
                expected=17*slots['untagged']-2*slots['tagged']
                saved=costs[0][0]-costs[1][0]
                assert saved==expected,(name,phase,saved,expected,slots)
                assert sum(slots.values())==64
                samples.append(dict(phase=phase,pad=pad,Main=[c[0] for c in costs],
                    NMI=costs[0][1],saved=saved,slots=dict(slots)))
            row=dict(name=name,passed=True,samples=samples);rows.append(row)
            flush('mains_'+name.replace(' ','_'),dict(passed=True,row=row))
            print('WWF_FILTER_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,rows=rows,Main_pairs=4*len(rows),
        actual_separate_cold_starts=True,exact_all_native_0100_017A_live_stack_private_RAM_maps_IO_OAM=True,
        normalized_only_declared_code165_and_two_complete_selected_build_cookies=True)


def bindings():
    files=(__file__,C.__file__,J.__file__,Shared.__file__,P.__file__,N.__file__,
           J.Strict.__file__,'tools/reference/wwf_hogan_palette_v4.s',
           'tools/reference/wwf_roster_native_support_v1.s','src/reset.s')
    return {str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes()) for p in files}


def public_ready(raw):
    """Resident late-dispatch supplement on a natural postMain ND0/Epoch0.

    This covers the conservative public normal-NMI seam without fabricating
    a normal-ready Main or a warmA7 epoch. Genuine warm paints are the owning
    Main cases; the source writer proof covers the retained audio route.
    """
    import check_shared_wwf_oam_tag_isr_1202 as ISR
    image=C.compose(raw)
    with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',Trace):
        m=P.start(raw,'HULK HOGAN')
        assert N.get(m,'NmiDisable')==0 and m.ram[2][0x1EB4]==0
        base=N.NesMPU(memory=m,pc=0x5B00)
        def call(blob,trial,status=0x31,args=(83,71,109),capture=False):
            c=ISR.rebind(base,blob,trial);q=c.memory
            q[0x16A]=args[0];q[0x16C:0x16E]=bytes.fromhex('e8b9')
            c.pc,c.sp,c.a,c.x,c.y,c.p=0x15A,224,0xE0,args[1],args[2],status
            c.stPushWord(0x5AFF);cuts={}
            for _ in range(20000):
                if (c.pc,c.sp)==(0x5B00,224):
                    q.joint_last_Main=regs(c);return c,cuts
                tag,pc=point(c)
                watched=tag==2 and 0xDF20<=pc<=0xDF27 or tag==0xE0 and (0xA979<=pc<0xA9A5 or 0xB9E8<=pc<0xBA46)
                if capture and watched:
                    key=tag,pc,c.x,c.y,c.sp
                    if key not in cuts:cuts[key]=Shared.clone(c)
                c.step()
            raise AssertionError(('Normal public late-dispatch bound',point(c)))
        pairs=0
        for status in range(256):
            for args in ((0,0,0),(83,71,109),(255,255,255)):
                a,_=call(raw,False,status,args);z,_=call(image,True,status,args)
                equal(a.memory,z.memory,('Public ready',status,args));pairs+=1
        _,cuts=call(image,True,capture=True)
        vectors=Counter()
        for key,cut in cuts.items():
            # Replay the genuine old public query to the same source phase;
            # no PC/register/flag/mapper field is remapped or forced.
            old=ISR.rebind(base,raw,False);q=old.memory
            q[0x16A]=83;q[0x16C:0x16E]=bytes.fromhex('e8b9')
            old.pc,old.sp,old.a,old.x,old.y,old.p=0x15A,224,0xE0,71,109,0x31
            old.stPushWord(0x5AFF)
            for _ in range(20000):
                if (*point(old),old.x,old.y,old.sp)==key:break
                old.step()
            else:raise AssertionError(('Missing old public cut',key))
            assert N.get(old.memory,'NmiDisable')==N.get(cut.memory,'NmiDisable')==0
            for kind in ('nmi','irq'):
                if kind=='irq' and (old.p|cut.p)&4:continue
                a,z=Shared.clone(old,raw),Shared.clone(cut,image)
                for c in (a,z):
                    J.clear(c.memory);ISR.interrupt(c,kind);run(c,(0x5B00,224));c.memory.joint_last_Main=regs(c)
                equal(a.memory,z.memory,('Public normal ISR',key,kind))
                for c in (a,z):J.clear(c.memory);B.main_step(c.memory,0,Trace())
                equal(a.memory,z.memory,('Public following NMI/Main',key,kind))
                vectors[kind]+=1
        return dict(passed=True,actual_normal_ready_NmiDisable=0,actual_postMain_epoch=0,
            all256_saved_P_pairs=pairs,AXY_samples=[[0,0,0],[83,71,109],[255,255,255]],
            actual_public_instruction_cut_classes=len(cuts),vectors=dict(vectors),
            no_shadow_OAM_writer_during_normal_NMI_or_IRQ=True,
            exact_public_return_then_next_normal_NMI_complete_Main=True,
            native_0100_017A_private_RAM_live_stack_maps_IO_OAM_exact=True,
            named_deferred_fields=[],blanket_masks=0,
            warmA7_normal_context_fabricated=False)


def header_faults(raw):
    """Real resident callback completion, preserving each declared fault."""
    import check_shared_wwf_oam_tag_isr_1202 as ISR
    image=C.compose(raw);count=0
    with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',Trace):
        m=P.start(raw,'HULK HOGAN');base=N.NesMPU(memory=m,pc=0x5B00)
        assert N.get(m,'NmiDisable')==0 and m.ram[2][0x1EB4]==0
        old_cookie=C.cookies(raw)[:16]
        def fault_state(q,trial,bank,index):
            state=list(J.state(q));ram=[bytearray(v) for v in state[3]]
            expected_code=C.program()[0] if trial else C.OLD
            assert ram[2][0x1F20:0x1FC5]==expected_code
            ram[2][0x1F20:0x1FC5]=C.OLD
            cookie=C.cookies(image if trial else raw)[:16]
            for b in (2,3):
                expected=bytearray(cookie);common=bytearray(old_cookie)
                if b==bank:expected[index]^=128;common[index]^=128
                assert ram[b][0x1FE0:0x1FF0]==expected,('Fault must persist',b,index)
                ram[b][0x1FE0:0x1FF0]=common
            state[3]=tuple(map(bytes,ram))
            return tuple(state),J.Strict.peek(q,0x100,0x140)
        for bank in (2,3):
            for index in range(16):
                for status in (0x20,0x61,0xA4,0xE9):
                    pair=[]
                    for trial,blob in enumerate((raw,image)):
                        c=ISR.rebind(base,blob,trial);q=c.memory
                        q.ram[bank][0x1FE0+index]^=128
                        q[0x16A]=83;q[0x16C:0x16E]=bytes.fromhex('e8b9')
                        c.pc,c.sp,c.a,c.x,c.y,c.p=0x15A,224,0xE0,71,109,status;c.stPushWord(0x5AFF)
                        run(c,(0x5B00,224));pair.append(c)
                    a,z=pair;label=('Header fault',bank,index,status)
                    assert regs(a)==regs(z),label
                    assert fault_state(a.memory,False,bank,index)==fault_state(z.memory,True,bank,index),label
                    assert J.Strict.peek(a.memory,0x101+a.sp,0x200)==J.Strict.peek(z.memory,0x101+z.sp,0x200),label
                    for field in ('joint_reads','joint_io_writes','joint_oam_dma','ppu_log'):
                        assert getattr(a.memory,field)==getattr(z.memory,field),(label,field)
                    count+=1
        return dict(passed=True,pairs=count,all32_RAM2_RAM3_signature_bytes_poisoned=True,
            faults_preserved_exactly_after_version_translation=True,signature_guards_not_changed=True,
            exact_resident_return_AXYP_SP_0100_017A_live_stack_all_application_RAM_IO_OAM=True,
            source_contract='The original WWF gate checks its original owning signature(s); no new header check or omission is introduced.')


def controls(raw):
    image=C.compose(raw);rows=[]
    with J.strict_context(),patch.object(P.W,'ControllerBus',J.ObservedBus),patch.object(P.E,'Cold',Trace):
        for name in ('MARIO','BASS','SONIC','FF FIGHTER'):
            models=[P.start(blob,name) for blob in (raw,image)]
            J.equal(*models,(name,'Unaffected cold'))
            assert J.Strict.peek(models[0],0x100,0x140)==J.Strict.peek(models[1],0x100,0x140)
            samples=[]
            for pad in (0,1,129):
                traces=[Trace(),Trace()];costs=[]
                for q,t in zip(models,traces):J.clear(q);costs.append(B.main_step(q,pad,t))
                J.equal(*models,(name,pad))
                assert J.Strict.peek(models[0],0x100,0x140)==J.Strict.peek(models[1],0x100,0x140)
                assert costs[0]==costs[1],(name,pad,costs)
                samples.append(dict(pad=pad,Main=costs[0][0],NMI=costs[0][1],saved=0))
            row=dict(name=name,passed=True,samples=samples);rows.append(row)
            flush('control_'+name.replace(' ','_'),row)
        return dict(passed=True,rows=rows,Main_pairs=12,full_bytes_and_costs_identical_without_any_normalization=True)


def flush(name,value):
    aggregate=json.loads(OUTPUT.read_text())
    aggregate['passed']=False
    aggregate.setdefault('filter_stages',{})[name]=dict(result=value,executed_source_SHA256=bindings())
    with OUTPUT.open('w',encoding='utf-8') as f:
        json.dump(aggregate,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    return H(OUTPUT.read_bytes())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=('primitives','mains','public','faults','controls'),required=True)
    parser.add_argument('--names',nargs='+',default=NAMES)
    args=parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=ROM.read_bytes();assert H(raw)==C.PARENT
    before=bindings()
    result=primitives(raw) if args.stage=='primitives' else public_ready(raw) if args.stage=='public' else header_faults(raw) if args.stage=='faults' else controls(raw) if args.stage=='controls' else mains(raw,args.names)
    assert bindings()==before
    digest=flush(args.stage,result)
    print('WWF_FILTER_STAGE '+json.dumps(dict(stage=args.stage,result=result,receipt_SHA256=digest),separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
