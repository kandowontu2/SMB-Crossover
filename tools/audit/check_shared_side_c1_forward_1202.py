"""Strict source-CPU pairs for the typed D9->C1 side forward; no output writer."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import ast
import inspect
import json

import compose_shared_side_c1_forward_1202 as C
import check_shared_a1_admission_1130 as A1
import check_shared_d9_side_admission_1130 as D9
import check_shared_callback_joint_1130 as Joint

N, W, P, B, Shared = A1.N, A1.W, A1.P, A1.B, A1.Shared
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
TYPED = tuple(v for v in range(37,256) if v != 41)
STOPS = D9.BOUND | {(0xC1,0xB0B6)}


def parent():
    raw = ROM.read_bytes()
    if C.H(raw) != C.PARENT:
        import compose_shared_bbox_cf_current_1202 as BBox
        assert C.H(raw) == BBox.CANDIDATE
        raw = BBox.inverse(raw)
    assert C.H(raw) == C.PARENT
    return raw


def run(cpu, stop, watch=None):
    for _ in range(2500000):
        if (cpu.pc,cpu.sp) == stop:
            return
        if watch:
            watch(cpu)
        cpu.step()  # Joint.strict_context supplies the unsupported/KIL trap.
    raise AssertionError(('C1 side CPU bound', A1.point(cpu), stop))


def prefix(parent, image, *, full=False):
    with patch.object(N,'Bus',W.ControllerBus):
        pair = [A1.Prefix.Q.seed(raw,W.Symbols.bundle()) for raw in (parent,image)]
    costs = Counter(); cases = 0

    def one(owner, argument, flags, x=71, y=109):
        nonlocal cases
        cpus = []
        for m in pair:
            m.raw_page(1,129); m.raw_page(2,156); m.raw_page(3,255)
            N.put(m,SelectedCharacter=owner,CurrentBank=129,CurrentBankC=156,
                  CrossoverBehaviorVersion=1)
            m[0x5FE5] = 0
            m[0x16A] = argument; m[0x16C:0x16E] = (0xBC58).to_bytes(2,'little')
            list.__setitem__(m,slice(0x17B,0x200),bytes([0x55])*(0x200-0x17B))
            Shared.clear(m)
            c = N.NesMPU(memory=m,pc=0x15A)
            c.a,c.x,c.y,c.p,c.sp = 0xD9,x,y,flags,224
            c.stPushWord(0x5AFF)
            for _ in range(3000):
                point = A1.point(c)
                if point in STOPS and (owner not in TYPED or point != (0xCF,0xB6E0)):
                    break
                c.step()
            else:
                raise AssertionError(('C1 side prefix bound',owner,argument,flags,A1.point(c)))
            cpus.append(c)
        a,z = cpus; ma,mz = a.memory,z.memory
        assert (a.a,a.x,a.y,a.p,a.pc) == (z.a,z.x,z.y,z.p,z.pc), ('C1 entry AXYP',owner,argument,flags)
        oldlive = bytes(list.__getitem__(ma,slice(0x101+a.sp,0x200)))
        newlive = bytes(list.__getitem__(mz,slice(0x101+z.sp,0x200)))
        if owner in TYPED:
            assert A1.point(a) == A1.point(z) == (0xC1,0xB0B6)
            assert z.sp == a.sp+3 and oldlive[:3] == bytes.fromhex('6d01cf')
            assert oldlive[3:] == newlive, ('Only completed CF far frame removed',owner)
        else:
            assert a.sp == z.sp and oldlive == newlive
        # No status, scratch, mapper or transport field is masked. Only the
        # exact retired3-byte CF far frame is structurally absent at this cut.
        def state(m):
            get=lambda at:list.__getitem__(m,at)
            return (bytes(get(slice(0,0x17B))),bytes(get(slice(0x200,0x8000))),
                    tuple(map(bytes,m.ram)),tuple(m.rawtags),tuple(m.chr_latches),
                    tuple(m.protection),A1.Prefix._peripherals(m))
        assert state(ma) == state(mz), ('C1 prefix full native/SMC/WRAM/maps',owner,argument,flags)
        allowed={0x145,0x162,0x16A,0x16C,0x16D,0x179,0x5115}
        application=[]
        for m in (ma,mz):
            assert not m.ram_writes
            outside=[(at,v) for at,v in m.writes if at not in allowed and not 0x100<=at<0x200]
            application.append(outside)
        assert application[0] == application[1], ('Existing owner side effects',owner,argument,flags)
        if owner in TYPED:
            assert not application[0], ('Typed prefix application writes',owner,argument,flags,application[0][:12])
        costs[owner,z.processorCycles-a.processorCycles] += 1
        cases += 1

    with Joint.strict_context():
        for owner in range(256):
            for flags in (range(256) if full else (0,0x20,0x69,0xFF)):
                one(owner,0x55,flags)
        for argument in range(256):
            for flags in (range(256) if full else (0,0x20,0x69,0xFF)):
                one(43,argument,flags,argument^255,(argument+37)&255)
    hist=Counter()
    for (owner,delta),count in costs.items():
        hist[delta]+=count
    representatives={0,19,22,27,29,31,34,36,37,38,39,40,41,42,43,44,255}
    return dict(passed=True,cases=cases,all256_selectors=True,all256_arguments=True,
                all256_P=full,AXYP_native_SMC_WRAM_maps_exact=True,
                C1_entry_frame_difference='Exactly6D01CF removed; remaining live stack exact',
                cycle_delta_hist=dict(hist),
                representative_cycle_delta=[dict(raw=o,cycles=d,cases=n)
                    for (o,d),n in sorted(costs.items())if o in representatives])


def profiles(parent,image,names=('SONIC','SUPER SONIC','BUB','BOB','EXCITEBIKE',
             'PRINCE PERSIA','DONKEY KONG JR','MEGA GIANT MARIO','MARIO','BASS',
             'SAMUS ARAN','FF FIGHTER','HULK HOGAN','MINI MARIO','LEONARDO','GETSU FUMA',
             'SHINOBI'),frames=2):
    endpoints=[]
    original=A1.Trace
    class EndpointTrace(original):
        def run(self,c,stop):
            super().run(c,stop)
            endpoints.append(((c.a,c.x,c.y,c.p,c.sp,c.pc),
                bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200)))))
    with Joint.strict_context(),patch.object(A1,'Trace',EndpointTrace):
        result,snapshots=A1.profiles(parent,image,names,frames)
    assert len(endpoints)==len(names)*frames*6
    for ix in range(0,len(endpoints),2):
        assert endpoints[ix]==endpoints[ix+1],('Complete Main AXYP/PC/SP/live stack',ix//2)
    result['complete_Main_AXYP_PC_SP_live_stack_exact']=True
    result['complete_Main_pairs']=len(endpoints)//2
    return result,snapshots


def interrupts(parent,image,names=('EXCITEBIKE','BUB','SONIC')):
    """Interrupt real D9 callbacks at every reached rewritten instruction.

    The old foreground remains at its genuine D9 entry while the new one
    reaches each worker/C1 cut. Both resume through the same native caller
    and then its complete Main. No private byte or transport footer is masked.
    """
    import check_shared_side_c1_return_1202 as Return
    counts=Counter();rows=[]
    def contract(c):
        return ((c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),
            bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),
            bytes(list.__getitem__(c.memory,slice(0x15A,0x17B))),
            tuple(c.memory.rawtags))
    with Joint.strict_context():
        for name in names:
            m=P.start(parent,name)
            class Capture(Return.Capture):
                def run(self,c,stop):
                    self.main_stop=stop
                    super().run(c,stop)
            capture=Capture();B.main_step(m,0,capture)
            assert capture.found,(name,'actual D9 query')
            seed=capture.found[0];sp=seed.sp
            stop=(list.__getitem__(seed.memory,0x104+sp)+
                  256*list.__getitem__(seed.memory,0x105+sp)+1,sp+5)
            cuts={}
            def visit(c):
                tag,pc=A1.point(c)
                if (tag==0xD9 and (pc==0xA91A or 0xA9CB<=pc<0xA9D6 or 0xAA06<=pc<0xAA11)) or (tag,pc)==(0xC1,0xB0B6):
                    cuts.setdefault((tag,pc,c.p&5),Shared.clone(c))
            Return.run(Shared.clone(seed,image),stop,visit)
            assert len(cuts)>=9,(name,'rewritten cuts',list(cuts))
            for key,cut in cuts.items():
                for kind,disable in (('irq',255),('nmi',255),('nmi',0)):
                    cpus=[Shared.clone(seed,parent),Shared.clone(cut,image)]
                    for c in cpus:
                        N.put(c.memory,NmiDisable=disable);c.p&=~4
                        before=contract(c);resume=c.pc,c.sp
                        getattr(c,kind)();run(c,resume)
                        assert before==contract(c),('Vector restores foreground',name,key,kind,disable)
                        run(c,stop)
                    a,z=cpus
                    assert A1.Prefix._state(a)==A1.Prefix._state(z),('ISR complete callback',name,key,kind,disable)
                    for c in cpus:run(c,capture.main_stop)
                    assert A1.Prefix._state(a)==A1.Prefix._state(z),('ISR complete Main',name,key,kind,disable)
                    # The next normal NMI and Main also compare every private
                    # byte, including any saved-SP/footer lifetime residue.
                    ends=[]
                    class End:
                        def run(self,c,stop):
                            run(c,stop)
                            ends.append((c.a,c.x,c.y,c.p,c.sp,c.pc))
                    for c in cpus:B.main_step(c.memory,0,End())
                    assert ends[0]==ends[1]
                    A1.equal(a.memory,z.memory,('ISR next complete Main',name,key,kind,disable))
                    counts[kind,disable]+=1
            row=dict(name=name,cuts=len(cuts),vectors=len(cuts)*3)
            rows.append(row);print('C1_SIDE_ISR '+json.dumps(row),flush=True)
    return dict(passed=True,rows=rows,vectors={str(k):v for k,v in counts.items()},
        vector_AXYP_live_stack_all33SMC_maps_restore=True,
        full_callback_and_Main_and_next_Main_exact=True,
        private_footer_or_stored_SP_masks=0,normal_and_busy_NMI=True)


def fallback_queries(parent,image,names=('PRINCE PERSIA','DONKEY KONG JR','GETSU FUMA')):
    """Keep upstream owner fast paths and their fault fallback semantics."""
    rows=[]
    with Joint.strict_context():
        for name in names:
            m=P.start(parent,name);trace=A1.Trace(capture=True)
            B.main_step(m,0,trace);seed=trace.snapshot
            assert seed is not None,(name,'actual public side caller')
            mutations=[('actual',lambda m:None),
                ('pause',lambda m:N.put(m,GamePauseStatus=1)),
                ('timer',lambda m:N.put(m,TimerControl=1)),
                ('engine7',lambda m:N.put(m,GameEngineSubroutine=7))]
            mutations += [(f'header{bank}_{i}',lambda m,b=bank,k=i:
                m.ram[b].__setitem__(0x1FE0+k,m.ram[b][0x1FE0+k]^128))
                for bank in (2,3)for i in range(16)]
            hist=Counter();entries=Counter()
            for label,mutate in mutations:
                for flags in (0x20,0x21,0x69,0xE5):
                    cpus=[]
                    for code in(parent,image):
                        c=Shared.clone(seed,code);c.p=flags;mutate(c.memory)
                        sp=c.sp
                        stop=((list.__getitem__(c.memory,0x101+sp)+
                            256*list.__getitem__(c.memory,0x102+sp)+1)&65535,sp+2)
                        def visit(z):
                            if A1.point(z)==(0xD9,0xBC58):entries[label]+=1
                        run(c,stop,visit);cpus.append(c)
                    a,z=cpus
                    assert A1.Prefix._state(a)==A1.Prefix._state(z),('Upstream owner/fault callback',name,label,flags)
                    hist[z.processorCycles-a.processorCycles]+=1
            row=dict(name=name,cases=sum(hist.values()),cycle_hist=dict(hist),
                actual_and_32_header_faults_and_pause_timer_engine=True,
                observed_D9_entries_both_images=dict(entries))
            rows.append(row);print('C1_SIDE_FALLBACK '+json.dumps(row),flush=True)
    return dict(passed=True,rows=rows,whole_callback_AXYP_live_stack_every_private_byte_exact=True)


FUNDERS=((0xA9C7,0xA8F0),(0xAA02,0xA843))


def funder_entry(m,start,shape,flags,arg,x=71,y=109):
    N.put(m,CurrentBank=0xD9,CurrentBankC=156)
    # Establish the public hardware/shadow entry coherently. raw_page alone
    # changes the model's view without publishing its mapper register value.
    m[0x5115]=0xD9;m[0x5116]=156;m[0x5117]=255
    m[0x16A]=arg;Shared.clear(m)
    c=N.NesMPU(memory=m,pc=start)
    c.a,c.x,c.y,c.p,c.sp=0x37,x,y,flags,224;c.stPushWord(0x5AFF)
    if shape=='far':c.stPush(129);c.stPushWord(0x16D)
    return c


def run_boundary(c,boundary,watch=None):
    for _ in range(300):
        if A1.point(c)==boundary:return
        if watch:watch(c)
        c.step()
    raise AssertionError(('Funding entry bound',A1.point(c),boundary))


def funding(parent,image):
    with patch.object(N,'Bus',W.ControllerBus):
        models=[A1.Prefix.Q.seed(code,W.Symbols.bundle())for code in(parent,image)]
    count=0;costs=Counter()
    with Joint.strict_context():
        for start,target in FUNDERS:
            for shape in('near','far'):
                for flags in range(256):
                    for arg in (0,0x55,0xA5,0xFF):
                        cpus=[funder_entry(m,start,shape,flags,arg)for m in models]
                        for c in cpus:run_boundary(c,(0xCF,target))
                        a,z=cpus
                        assert A1.Prefix._state(a)==A1.Prefix._state(z),('Funding allP',start,shape,flags,arg)
                        assert bytes(list.__getitem__(a.memory,slice(0x100,0x200)))==bytes(list.__getitem__(z.memory,slice(0x100,0x200)))
                        delta=z.processorCycles-a.processorCycles
                        assert delta==(3 if start==0xA9C7 else 4),('Funding cost',start,shape,flags,arg,delta)
                        costs[start,delta]+=1
                        count+=1
    return dict(passed=True,pairs=count,all256_P=True,near_far=True,
        complete_page1_AXYP_SMC_WRAM_maps_peripherals_exact=True,
        cycle_hist={str(k):v for k,v in costs.items()},
        page_cross_note='AA04 BNE A991 crosses one page: Injury+4; Draw+3.')


def funding_interrupts(parent,image):
    counts=Counter();cohorts=[]
    with Joint.strict_context():
        for name in ('MARIO','HULK HOGAN'):
            base=P.start(parent,name);total=0
            for start,target in FUNDERS:
                for shape in('near','far'):
                    paths=[]
                    for code in(parent,image):
                        m=N.fork(base);m.bundle=dict(m.bundle,raw=code)
                        c=funder_entry(m,start,shape,0x69,0x55)
                        path=[]
                        run_boundary(c,(0xCF,target),lambda z:
                            path.append(Shared.clone(z))if A1.point(z)[0]==0xD9 else None)
                        paths.append(path)
                    for cut in paths[1]:
                        # Match actual old foreground state after the same
                        # transport stores. This preserves arbitrary incoming
                        # header/audio state rather than masking an NMI backup.
                        def signature(c):
                            state=A1.Prefix._state(c)
                            return (state[0][:-1],)+state[1:]
                        matches=[c for c in paths[0]if signature(c)==signature(cut)]
                        assert matches,('Old equivalent funding cut',name,start,shape,A1.point(cut))
                        old=matches[0]
                        for kind,disable in (('irq',255),('nmi',255),('nmi',0)):
                            cpus=[Shared.clone(old,parent),Shared.clone(cut,image)]
                            for c in cpus:
                                N.put(c.memory,NmiDisable=disable);c.p&=~4
                                before=signature(c);resume=c.pc,c.sp
                                maps=tuple(c.memory.rawtags),list.__getitem__(c.memory,0x145),list.__getitem__(c.memory,0x5115)
                                getattr(c,kind)();run(c,resume)
                                after=signature(c)
                                # py65 represents the non-hardware B status
                                # bit as set after RTI, as in the frozen ISR
                                # checker. Every architectural status bit and
                                # the complete paired return P remain exact.
                                regs=lambda q:q[0][:3]+(q[0][3]&0xEF,)+q[0][4:]
                                assert regs(before)==regs(after) and before[1:3]==after[1:3],('Funding ISR restores foreground',name,start,shape,kind)
                                assert maps==(tuple(c.memory.rawtags),list.__getitem__(c.memory,0x145),list.__getitem__(c.memory,0x5115))
                                run_boundary(c,(0xCF,target))
                            assert A1.Prefix._state(cpus[0])==A1.Prefix._state(cpus[1]),('Funding ISR owning entry',name,start,shape,kind,disable)
                            counts[kind,disable]+=1;total+=1
            cohorts.append(dict(name=name,vectors=total))
            print('C1_SIDE_FUNDING_ISR '+json.dumps(cohorts[-1]),flush=True)
    return dict(passed=True,rows=cohorts,vectors={str(k):v for k,v in counts.items()},
        near_far=True,matched_old_foreground_transport_cuts=True,
        AXYP_live_stack_all33SMC_maps_private_footer_exact=True,footer_masks=0)


CURRENT_PARENT='f79b2e30881832f26692fc0c723798531b8d44ee8b92576135539513808dbe97'
CURRENT_IMAGE='84cf6c64c37f79eb5e08900e10470b5aaa411f1c4df5e50af0ba7f29a7bad2de'
RETURN_PROOF=Path('docs/qa/shared-side-c1-return-source-1202.json')
RETURN_PROOF_SHA256='639de49e3840b36f8988c108aa09e805fc89c2ff8b1cfdee3d3bd0eca6e33891'
STAGE_FUNCTIONS={
    'prefix':('prefix',),'Main':('profiles',),
    'typed_ISR':('interrupts','run'),
    'owner_fallback':('fallback_queries','run'),
    'funding':('funding','funder_entry','run_boundary'),
    'funding_ISR':('funding_interrupts','funder_entry','run_boundary','run')}


def stage_protocols():
    """Append-only checker extensions do not invalidate executed functions."""
    return {stage:{name:C.H(ast.dump(ast.parse(inspect.getsource(globals()[name])),
                 include_attributes=False).encode())for name in names}
            for stage,names in STAGE_FUNCTIONS.items()}


def prefix_stage_provenance():
    """Recover the exact initial checker tail retained in the review log.

    The131072-case run predates only the later Main/ISR/funding functions.
    Its prefix, imports and constants were never edited. The reconstructed
    file hash is labeled explicitly; the normalized prefix AST is checked.
    """
    tail='''def profiles(parent,image,names=('SONIC','SUPER SONIC','BUB','BOB','EXCITEBIKE',
             'PRINCE PERSIA','DONKEY KONG JR','MEGA GIANT MARIO','MARIO','BASS',
             'SAMUS ARAN','FF FIGHTER','HULK HOGAN','MINI MARIO','LEONARDO','GETSU FUMA'),frames=2):
    with Joint.strict_context():
        return A1.profiles(parent,image,names,frames)


if __name__ == '__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--part',choices=('prefix','main'),default='prefix')
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--names',nargs='*')
    args=ap.parse_args();raw=parent();image=C.compose(raw)
    assert C.inverse(image,raw) == raw
    result = prefix(raw,image,full=args.full) if args.part=='prefix' else profiles(raw,image,**({'names':args.names}if args.names else{}))[0]
    print('C1_SIDE_RESULT '+json.dumps(result,separators=(',',':')),flush=True)
'''
    final=Path(__file__).read_text()
    head=final[:final.index('def profiles(')].replace('import ast\n','').replace('import inspect\n','')
    initial=head+tail
    trees=[ast.parse(s)for s in(initial,final)]
    node=lambda tree:next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='prefix')
    normalized=[ast.dump(node(t),include_attributes=False)for t in trees]
    assert normalized[0]==normalized[1]
    globals_of=lambda tree:[ast.dump(n,include_attributes=False)for n in tree.body
        if isinstance(n,(ast.Import,ast.ImportFrom,ast.Assign)) and not
        (isinstance(n,ast.Import)and any(a.name in('ast','inspect')for a in n.names))]
    # Later module constants describe the new receipt; only the original
    # top-level imports/assignments can affect the retained prefix protocol.
    old=globals_of(trees[0]);new=globals_of(trees[1])
    assert new[:len(old)]==old
    return dict(reconstructed_initial_checker_SHA256=C.H(initial.encode()),
        initial_and_final_prefix_AST_SHA256=C.H(normalized[0].encode()),
        initial_imports_and_constants_AST_unchanged=True,
        reconstructed_source_not_a_new_CPU_run=True)


def make_receipt(raw,stages):
    """Bind retained stdout results to their unchanged executed function ASTs."""
    import check_shared_side_c1_funding_1202 as Funding
    import check_shared_side_c1_return_1202 as Return
    import compose_shared_bbox_cf_current_1202 as BBox
    assert C.H(raw)==CURRENT_PARENT
    image=C.compose(raw);assert C.H(image)==CURRENT_IMAGE
    assert C.inverse(image,raw)==raw
    base=BBox.inverse(raw)
    assert C.H(base)==C.PARENT and C.H(C.compose(base))==C.CANDIDATE
    assert BBox.BBox.transform(C.compose(base))==image
    assert C.inverse(C.compose(base),base)==base
    protocols=stage_protocols()
    assert set(stages)==set(protocols)
    for name,row in stages.items():
        assert row['function_AST_SHA256']==protocols[name],('Retained stage changed',name)
        assert row['result']['passed'],name
    assert stages['prefix']['result']['cases']==131072
    assert stages['Main']['result']['complete_Main_pairs']==102
    assert stages['owner_fallback']['result']['cases']==432
    assert stages['funding']['result']['pairs']==4096
    assert stages['typed_ISR']['result']['vectors']==99
    assert stages['funding_ISR']['result']['vectors']==168
    assert C.H(RETURN_PROOF.read_bytes())==RETURN_PROOF_SHA256
    independent=json.loads(RETURN_PROOF.read_text())
    assert independent['passed']and independent['parent_SHA256']==CURRENT_PARENT
    assert independent['candidate_SHA256']==CURRENT_IMAGE
    assert independent['composer_SHA256']==C.H(Path(C.__file__).read_bytes())
    assert independent['checker_SHA256']==C.H(Path(Return.__file__).read_bytes())
    binding=Return.dependency_bindings()
    before=C.H(Path(__file__).read_bytes())
    ownership=Funding.qualify_funding(raw)
    assert C.H(Path(__file__).read_bytes())==before
    return dict(passed=True,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),
        baseline_prefix_parent_SHA256=C.PARENT,baseline_prefix_candidate_SHA256=C.CANDIDATE,
        composer_SHA256=C.H(Path(C.__file__).read_bytes()),checker_SHA256=before,
        exact_inverse=True,bbox_both_orders_exact=True,CHR_and_all_other_banks_exact=True,
        native_extents=[dict(file_offset=at,length=len(old),old=old.hex(),new=new.hex())
            for at,old,new in C.static_extents()],
        stages=stages,prefix_provenance=prefix_stage_provenance(),
        independent_callback_proof=dict(path=RETURN_PROOF.as_posix(),SHA256=RETURN_PROOF_SHA256,
            pairs=independent['paired_callback_returns'],private_footer_masks=0),
        funding_ownership=ownership,source_SHA256=binding,
        source_CPU_only=True,Mesen=False,ROM_copies=0,captures=0,
        stack_contract='Exactly the retired6D01CF frame is absent at C1 entry. Complete native caller return, completed Main and following Main converge without private footer/stored-SP masks.',
        benefit='Four side probes:672cycles/Main saved for current Sonic/Super Sonic,Bub/Bob and Excitebike.',
        cost='Non-C1 rare side arm adds5/probe (Hogan/Shinobi20/Main observed); foreign Draw factor+3,InjuryStatus+4 each reached call.',
        scope='Pinned current native/source/public/private/RDA pointer domains and declared CPU/peripheral model; not arbitrary corrupted indirect pointers, native cadence, all101 gameplay, or complete1-1.',
        protocol_note='Previously executed stdout stages are retained only with unchanged normalized function ASTs. Main/ISR/fault/funder stages use actualf79 joint; retained full-prefix stage uses9bcd with exact same D9/CF envelope.')


def qualify(raw):
    """Reproduce all component stages in memory; caller owns any one receipt."""
    import compose_shared_bbox_cf_current_1202 as BBox
    image=C.compose(raw);base=BBox.inverse(raw)
    outputs={
        'prefix':prefix(base,C.compose(base),full=True),
        'Main':profiles(raw,image)[0],
        'typed_ISR':interrupts(raw,image),
        'owner_fallback':fallback_queries(raw,image),
        'funding':funding(raw,image),
        'funding_ISR':funding_interrupts(raw,image)}
    outputs['owner_fallback']['cases']=sum(r['cases']for r in outputs['owner_fallback']['rows'])
    for stage in('typed_ISR','funding_ISR'):
        outputs[stage]['vectors']=sum(r['vectors']for r in outputs[stage]['rows'])
    protocols=stage_protocols()
    return make_receipt(raw,{name:dict(result=value,function_AST_SHA256=protocols[name])
        for name,value in outputs.items()})


if __name__ == '__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--part',choices=('prefix','main','isr','fallback','funding'),default='prefix')
    ap.add_argument('--full',action='store_true')
    ap.add_argument('--names',nargs='*')
    args=ap.parse_args();raw=parent();image=C.compose(raw)
    assert C.inverse(image,raw) == raw
    if args.part=='prefix':result=prefix(raw,image,full=args.full)
    elif args.part=='main':result=profiles(raw,image,**({'names':args.names}if args.names else{}))[0]
    elif args.part=='isr':result=interrupts(raw,image,**({'names':args.names}if args.names else{}))
    elif args.part=='fallback':result=fallback_queries(raw,image,**({'names':args.names}if args.names else{}))
    else:result=dict(finite=funding(raw,image),interrupts=funding_interrupts(raw,image))
    print('C1_SIDE_RESULT '+json.dumps(result,separators=(',',':')),flush=True)
